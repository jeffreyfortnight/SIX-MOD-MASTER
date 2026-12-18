/*
 * konchelga_c208_hook.c - read-only VISE plugin that observes the two class-208
 * stream/voice object constructors for the session-32 descriptor-clone experiment.
 *
 * What it does:
 *   - asks VISE for the "hooks" capability and registers two hooks through
 *     host->register_hook with expected prolog bytes:
 *       A: RVA 0x11746D0  (vtable 0x61DA2D0 written at +0x15)
 *       B: RVA 0x00807D40 (vtable 0x61DA2D0 written at +0x07)
 *     VISE refuses the hook if the bytes at the target differ (VISE_ERR_NOT_FOUND);
 *     this plugin never patches game memory itself.
 *   - the detour only logs caller RVA + raw register arguments (rcx..r9), with a
 *     small safe hint when an argument points to a readable class-16 descriptor
 *     (first byte 16, hash at +0x08), then calls the original function with the
 *     same arguments and returns its result unchanged;
 *   - throttling: at most one line per (constructor, caller RVA, hint hash) every
 *     250 ms; every call is counted. Shutdown writes a summary line.
 *
 * Output: <runner dir>\konchelga_c208_hook.log (TSV after the '#' header lines).
 * The plugin is observation-only: no game writes, no value changes, no WASAPI.
 */

#define _CRT_SECURE_NO_WARNINGS
#include <vise.h>
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <intrin.h>

#define RVA_CTOR_A 0x11746D0ull
#define RVA_CTOR_B 0x807D40ull
#define EXPECTED_LEN 16u
#define THROTTLE_MS 250ull
#define KEY_CAP 128u
#define LOG_NAME L"konchelga_c208_hook.log"

static const uint8_t kExpectedA[EXPECTED_LEN] = {
    0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x30, 0xC5,
    0xF8, 0x29, 0x74, 0x24, 0x20, 0x48, 0x89, 0xCE
};
static const uint8_t kExpectedB[EXPECTED_LEN] = {
    0x56, 0x57, 0x48, 0x83, 0xEC, 0x28, 0x48, 0x8D,
    0x05, 0x83, 0x25, 0x9D, 0x05, 0x48, 0x89, 0xCE
};

typedef void* (VISE_CALL* ctor_fn)(void* self, uint64_t a2, uint64_t a3, uint64_t a4);

static const vise_host_api_v1* g_host = NULL;
static uint64_t g_base = 0;
static uint64_t g_image_size = 0;
static void* g_orig_a = NULL;
static void* g_orig_b = NULL;
static vise_handle_t g_hook_a = {0, 0};
static vise_handle_t g_hook_b = {0, 0};
static wchar_t g_log_path[MAX_PATH];
static CRITICAL_SECTION g_cs;
static int g_cs_init = 0;
static ULONGLONG g_t0 = 0;
static uint64_t g_calls_a = 0, g_calls_b = 0, g_logged = 0, g_suppressed = 0;
static uint64_t g_ours_a = 0, g_ours_b = 0;

typedef struct {
    int used;
    int ctor;
    uint64_t caller;
    uint32_t hint_hash;
    ULONGLONG last_ms;
    uint64_t calls;
} throttle_key;

static throttle_key g_keys[KEY_CAP];

static void log_host(vise_log_level_t level, const char* text)
{
    if (g_host && g_host->log) {
        vise_str_view_t v;
        v.data = text;
        v.len = strlen(text);
        g_host->log(g_host->ctx, level, v);
    }
}

static void append_line(const char* line)
{
    FILE* f;
    if (!g_log_path[0]) return;
    f = _wfopen(g_log_path, L"ab");
    if (f) {
        fputs(line, f);
        fclose(f);
    }
}

static int readable(const void* p, size_t n)
{
    MEMORY_BASIC_INFORMATION mbi;
    uintptr_t start, end, region_end;
    if (!p || n == 0) return 0;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    start = (uintptr_t)p;
    end = start + n;
    if (end < start) return 0;
    region_end = (uintptr_t)mbi.BaseAddress + mbi.RegionSize;
    if (end > region_end) {
        MEMORY_BASIC_INFORMATION m2;
        if (!VirtualQuery((const void*)(end - 1), &m2, sizeof(m2))) return 0;
        if (m2.State != MEM_COMMIT) return 0;
        if (m2.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    }
    return 1;
}

static uint32_t rd32(const void* p)
{
    return *(const volatile uint32_t*)p;
}

/* Build a short hint for one raw argument: if it points at readable memory whose
 * first byte is 16 (class-16 station descriptor) report the hash at +0x08. */
static void hint_arg(char* out, size_t cap, const char* name, uint64_t value)
{
    const uint8_t* p;
    size_t used;
    if (!value) return;
    p = (const uint8_t*)(uintptr_t)value;
    if (!readable(p, 0x10)) return;
    if (p[0] != 16) return;
    used = strlen(out);
    if (used + 1 < cap) {
        _snprintf(out + used, (int)(cap - used) - 1, " %s=class16:0x%08x", name, rd32(p + 8));
        out[cap - 1] = 0;
    }
}

static void record_call(int ctor, uint64_t caller, uint64_t rcx, uint64_t rdx,
                        uint64_t r8, uint64_t r9)
{
    char hints[256];
    char line[768];
    uint32_t hint_hash = 0;
    ULONGLONG now;
    throttle_key* slot = NULL;
    throttle_key* empty = NULL;
    unsigned i;

    if (!g_cs_init) return;
    hints[0] = 0;
    hint_arg(hints, sizeof(hints), "rcx", rcx);
    hint_arg(hints, sizeof(hints), "rdx", rdx);
    hint_arg(hints, sizeof(hints), "r8", r8);
    hint_arg(hints, sizeof(hints), "r9", r9);
    if (strstr(hints, "0xec536d31")) hint_hash = 0xEC536D31u;

    EnterCriticalSection(&g_cs);
    now = GetTickCount64() - g_t0;
    if (ctor == 0) { ++g_calls_a; if (hint_hash) ++g_ours_a; }
    else { ++g_calls_b; if (hint_hash) ++g_ours_b; }
    for (i = 0; i < KEY_CAP; ++i) {
        if (!g_keys[i].used) { if (!empty) empty = &g_keys[i]; continue; }
        if (g_keys[i].ctor == ctor && g_keys[i].caller == caller && g_keys[i].hint_hash == hint_hash) {
            slot = &g_keys[i];
            break;
        }
    }
    if (!slot) {
        slot = empty;
        if (slot) {
            slot->used = 1; slot->ctor = ctor; slot->caller = caller;
            slot->hint_hash = hint_hash; slot->last_ms = 0; slot->calls = 0;
        }
    }
    if (slot) {
        ++slot->calls;
        if (slot->last_ms != 0 && now - slot->last_ms < THROTTLE_MS) {
            ++g_suppressed;
            LeaveCriticalSection(&g_cs);
            return;
        }
        slot->last_ms = now;
    }
    ++g_logged;
    _snprintf(line, sizeof(line) - 1,
              "%llu\t%lu\t%s\t0x%llx\t0x%llx\t0x%llx\t0x%llx\t0x%llx\t%s\n",
              (unsigned long long)now, (unsigned long)GetCurrentThreadId(),
              ctor == 0 ? "A" : "B", (unsigned long long)caller,
              (unsigned long long)rcx, (unsigned long long)rdx,
              (unsigned long long)r8, (unsigned long long)r9, hints);
    line[sizeof(line) - 1] = 0;
    append_line(line);
    LeaveCriticalSection(&g_cs);
}

static void* VISE_CALL detour_a(void* self, uint64_t a2, uint64_t a3, uint64_t a4)
{
    ctor_fn orig = (ctor_fn)g_orig_a;
    uint64_t caller = (uint64_t)(uintptr_t)_ReturnAddress();
    if (g_base && caller >= g_base && caller < g_base + g_image_size)
        caller -= g_base;
    record_call(0, caller, (uint64_t)(uintptr_t)self, a2, a3, a4);
    return orig(self, a2, a3, a4);
}

static void* VISE_CALL detour_b(void* self, uint64_t a2, uint64_t a3, uint64_t a4)
{
    ctor_fn orig = (ctor_fn)g_orig_b;
    uint64_t caller = (uint64_t)(uintptr_t)_ReturnAddress();
    if (g_base && caller >= g_base && caller < g_base + g_image_size)
        caller -= g_base;
    record_call(1, caller, (uint64_t)(uintptr_t)self, a2, a3, a4);
    return orig(self, a2, a3, a4);
}

static void write_header(const char* text)
{
    if (g_cs_init) EnterCriticalSection(&g_cs);
    append_line(text);
    if (g_cs_init) LeaveCriticalSection(&g_cs);
}

VISE_PLUGIN_ENTRY(const vise_host_api_v1* host, vise_plugin_info_v1* info)
{
    static const char kName[] = "Konchelga c208 hook observer";
    static const char kVer[] = "0.1.0";
    static const char kAuthor[] = "SIX MOD MASTER";
    wchar_t exe[MAX_PATH];
    wchar_t* slash;
    char line[512];
    vise_status_t st;
    int32_t caps = 0;
    vise_target_image_info_v1 ti;
    vise_hook_desc_v1 d;

    if (!vise_host_compatible(host) || !info || !host->log)
        return VISE_ERR_INVALID_ARG;
    *info = (vise_plugin_info_v1){
        sizeof(*info), VISE_ABI_MAJOR, VISE_ABI_MINOR,
        {kName, sizeof(kName) - 1}, {kVer, sizeof(kVer) - 1}, {kAuthor, sizeof(kAuthor) - 1}
    };
    g_host = host;

    InitializeCriticalSection(&g_cs);
    g_cs_init = 1;
    g_t0 = GetTickCount64();
    memset(g_keys, 0, sizeof(g_keys));

    if (GetModuleFileNameW(NULL, exe, MAX_PATH) > 0) {
        slash = wcsrchr(exe, L'\\');
        if (slash) *(slash + 1) = 0; else exe[0] = 0;
        _snwprintf(g_log_path, MAX_PATH - 1, L"%s%s", exe, LOG_NAME);
        g_log_path[MAX_PATH - 1] = 0;
    }

    memset(&ti, 0, sizeof(ti));
    ti.size = (uint32_t)sizeof(ti);
    if (host->target_image && host->target_image(host->ctx, &ti) == VISE_OK) {
        g_base = ti.base_address;
        g_image_size = ti.image_size;
    }

    write_header("# konchelga c208 hook v0.1.0 session 32 (read-only observation)\n");
    _snprintf(line, sizeof(line) - 1, "# image_base=0x%llx image_size=0x%llx\n",
              (unsigned long long)g_base, (unsigned long long)g_image_size);
    line[sizeof(line) - 1] = 0;
    write_header(line);

    if (host->query_capability) {
        vise_str_view_t cap;
        cap.data = "hooks";
        cap.len = 5;
        host->query_capability(host->ctx, cap, &caps);
    }
    _snprintf(line, sizeof(line) - 1, "# capability hooks=%d\n", (int)caps);
    line[sizeof(line) - 1] = 0;
    write_header(line);
    if (!caps || !host->register_hook) {
        log_host(VISE_LOG_WARN, "konchelga c208 hook: hooks capability unavailable; plugin idle");
        write_header("# idle: hooks capability unavailable\n");
        return VISE_OK;
    }

    memset(&d, 0, sizeof(d));
    d.size = (uint32_t)sizeof(d);
    d.target_rva = RVA_CTOR_A;
    d.detour = (void*)&detour_a;
    d.original = &g_orig_a;
    d.expected = kExpectedA;
    d.expected_len = EXPECTED_LEN;
    st = host->register_hook(host->ctx, &d, &g_hook_a);
    _snprintf(line, sizeof(line) - 1, "# hook A rva=0x%llx expected=%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x status=%s(%d)\n",
              (unsigned long long)RVA_CTOR_A,
              kExpectedA[0], kExpectedA[1], kExpectedA[2], kExpectedA[3], kExpectedA[4], kExpectedA[5], kExpectedA[6], kExpectedA[7],
              kExpectedA[8], kExpectedA[9], kExpectedA[10], kExpectedA[11], kExpectedA[12], kExpectedA[13], kExpectedA[14], kExpectedA[15],
              vise_status_name(st), (int)st);
    line[sizeof(line) - 1] = 0;
    write_header(line);

    memset(&d, 0, sizeof(d));
    d.size = (uint32_t)sizeof(d);
    d.target_rva = RVA_CTOR_B;
    d.detour = (void*)&detour_b;
    d.original = &g_orig_b;
    d.expected = kExpectedB;
    d.expected_len = EXPECTED_LEN;
    st = host->register_hook(host->ctx, &d, &g_hook_b);
    _snprintf(line, sizeof(line) - 1, "# hook B rva=0x%llx expected=%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x status=%s(%d)\n",
              (unsigned long long)RVA_CTOR_B,
              kExpectedB[0], kExpectedB[1], kExpectedB[2], kExpectedB[3], kExpectedB[4], kExpectedB[5], kExpectedB[6], kExpectedB[7],
              kExpectedB[8], kExpectedB[9], kExpectedB[10], kExpectedB[11], kExpectedB[12], kExpectedB[13], kExpectedB[14], kExpectedB[15],
              vise_status_name(st), (int)st);
    line[sizeof(line) - 1] = 0;
    write_header(line);

    write_header("# columns: time_ms\ttid\tctor\tcaller_rva\trcx\trdx\tr8\tr9\thints\n");
    log_host(VISE_LOG_INFO, "konchelga c208 hook: attached, see konchelga_c208_hook.log");
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1* host)
{
    char line[512];
    (void)host;
    if (!g_host) return;
    if (g_hook_a.id && g_host->unregister_hook)
        g_host->unregister_hook(g_host->ctx, g_hook_a);
    if (g_hook_b.id && g_host->unregister_hook)
        g_host->unregister_hook(g_host->ctx, g_hook_b);
    g_hook_a.id = 0;
    g_hook_b.id = 0;
    if (g_cs_init) {
        EnterCriticalSection(&g_cs);
        _snprintf(line, sizeof(line) - 1,
                  "# summary calls_A=%llu calls_B=%llu ours_A=%llu ours_B=%llu logged=%llu throttled=%llu\n",
                  (unsigned long long)g_calls_a, (unsigned long long)g_calls_b,
                  (unsigned long long)g_ours_a, (unsigned long long)g_ours_b,
                  (unsigned long long)g_logged, (unsigned long long)g_suppressed);
        line[sizeof(line) - 1] = 0;
        append_line(line);
        LeaveCriticalSection(&g_cs);
        DeleteCriticalSection(&g_cs);
        g_cs_init = 0;
    }
    g_host = NULL;
}
