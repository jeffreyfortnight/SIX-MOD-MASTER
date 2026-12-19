/*
 * konchelga_runtime_hooks.c - session 44 read-only VISE observer for the radio
 * registration/wrapper/category/playlist path.
 *
 * It registers hooks on seven game functions through host->register_hook with
 * exact prologue bytes. Each detour logs raw arguments/results and calls the
 * original immediately with unchanged arguments. No game memory, file, resource
 * or audio is written; no value is changed. Output:
 *   <runner dir>\konchelga_runtime_hooks.log
 *
 * Hooked RVAs:
 *   0x242ea80  class-14 station-list walk (count, our ext row 0x17FAE)
 *   0x14d88e0  register TL into runtime wrapper (station, TL, flags)
 *   0x14d8ab0  add wrapper item (pointer + activity bit inputs)
 *   0x1cb250   category selection entry (result category hash)
 *   0x1cb460   weighted program selection (program hash, chosen category)
 *   0x245f090  wrapper enumeration -> playlist entries
 *   0x1d29560  class-17 tracklist enumeration -> track entries
*
* Session 47 (run 12) adds four more read-only observers for the stream start path:/n*   0x245e150  stream_pick (station, out) -> stream object or 0
*   0x11b0a90  stream_setup (obj, station, out) -> al
*   0x2199c0   station tick (station)
*   0x4f22990  wrapper gate (station) -> al
 *
 * Session 45 audit notes: 0x242ea80 is statically the class-14 walker (only caller
 * 0x1dff140, ids 2..16), but run10 had zero calls -> its runtime firing is a gate
 * requirement, not a proven fact. 0x1d29560's rcx is a container whose first qword
 * holds the class-17 TL; detour6 dereferences it instead of treating rcx as the TL.
 */
#define _CRT_SECURE_NO_WARNINGS
#include <vise.h>
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>

#define LOG_NAME L"konchelga_runtime_hooks.log"
#define HOOK_COUNT 11u
#define THROTTLE_MS 250ull
#define MAX_LOG_LINE 1200u

#define OUR_STATION 0xEC536D31u
#define OUR_TL      0x0F1BFFD1u
#define OUR_TRACK1  0x29C9079Du
#define OUR_TRACK2  0x8F405242u
#define MUSIC_CAT   0x2BE42A81u
#define OUR_EXT_ROW 0x00017FAEu

static const uint8_t kExp0[16] = {0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x56,0x57,0x55,0x53,0x48,0x81,0xEC,0x88};
static const uint8_t kExp1[16] = {0x41,0x57,0x41,0x56,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x38,0x48,0x85,0xD2,0x0F};
static const uint8_t kExp2[16] = {0x41,0x57,0x41,0x56,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x38,0x8B,0x41,0x04,0x44};
static const uint8_t kExp3[16] = {0x41,0x57,0x41,0x56,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x48,0x48,0x8B,0x81,0x68};
static const uint8_t kExp4[16] = {0x41,0x56,0x56,0x57,0x53,0x48,0x83,0xEC,0x48,0xC5,0xF8,0x29,0x74,0x24,0x30,0x48};
static const uint8_t kExp5[16] = {0x41,0x56,0x56,0x57,0x53,0x48,0x83,0xEC,0x28,0x8B,0x41,0x04,0x85,0xC0,0x74,0x42};
static const uint8_t kExp6[16] = {0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x48};
/* Session 47 (run 12): stream pick/setup path after the playlist build. */
static const uint8_t kExp7[16] = {0x41,0x56,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x20,0x48,0x89,0xD7,0x48,0x89,0xCE};
static const uint8_t kExp8[16] = {0x56,0x57,0x53,0x48,0x83,0xEC,0x20,0x48,0x89,0xD7,0xBA,0x02,0x00,0x00,0x00,0x4C};
static const uint8_t kExp9[16] = {0x56,0x57,0x48,0x81,0xEC,0x68,0x01,0x00,0x00,0x48,0x89,0xCE,0xE8,0xBF,0x8F,0xD0};
static const uint8_t kExp10[16] = {0x41,0x56,0x56,0x57,0x53,0x48,0x83,0xEC,0x28,0x48,0x63,0x81,0xC0,0x03,0x00,0x00};

static const uint64_t kRva[HOOK_COUNT] = {
    0x242EA80ull, 0x14D88E0ull, 0x14D8AB0ull, 0x1CB250ull,
    0x1CB460ull, 0x245F090ull, 0x1D29560ull,
    0x245E150ull, 0x11B0A90ull, 0x2199C0ull, 0x4F22990ull
};
static const char* kName[HOOK_COUNT] = {
    "class14_walk", "wrapper_register_tl", "wrapper_add_item", "category_select",
    "program_select", "wrapper_enum", "tracklist_enum",
    "stream_pick", "stream_setup", "station_tick", "wrapper_gate"
};
static const uint8_t* kExpected[HOOK_COUNT] = {
    kExp0, kExp1, kExp2, kExp3, kExp4, kExp5, kExp6,
    kExp7, kExp8, kExp9, kExp10
};

static const vise_host_api_v1* g_host = NULL;
static uint64_t g_base = 0, g_image_size = 0;
static void* g_orig[HOOK_COUNT];
static vise_handle_t g_hook[HOOK_COUNT];
static wchar_t g_log_path[MAX_PATH];
static CRITICAL_SECTION g_cs;
static int g_cs_init = 0;
static ULONGLONG g_t0 = 0;
static ULONGLONG g_last[HOOK_COUNT];
static uint64_t g_calls[HOOK_COUNT];
static uint64_t g_logged[HOOK_COUNT];
static uint64_t g_ours[HOOK_COUNT];

typedef uint64_t (VISE_CALL *fn1_t)(void*);
typedef uint64_t (VISE_CALL *fn2_t)(void*, void*);
typedef uint64_t (VISE_CALL *fn3_t)(void*, void*, void*);
typedef uint64_t (VISE_CALL *fn6_t)(void*, void*, uint32_t, uint32_t, uint32_t, uint32_t);

static void append_line(const char* line)
{
    FILE* f;
    if (!g_log_path[0]) return;
    f = _wfopen(g_log_path, L"ab");
    if (f) { fputs(line, f); fclose(f); }
}

static void log_linef(const char* fmt, ...)
{
    char line[MAX_LOG_LINE];
    va_list ap;
    va_start(ap, fmt);
    _vsnprintf(line, sizeof(line) - 1, fmt, ap);
    va_end(ap);
    line[sizeof(line) - 1] = 0;
    append_line(line);
}

static int readable(const void* p, size_t n)
{
    MEMORY_BASIC_INFORMATION mbi;
    uintptr_t start, end, region_end;
    if (!p || n == 0) return 0;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT || (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return 0;
    start = (uintptr_t)p; end = start + n;
    if (end < start) return 0;
    region_end = (uintptr_t)mbi.BaseAddress + mbi.RegionSize;
    if (end > region_end) {
        MEMORY_BASIC_INFORMATION m2;
        if (!VirtualQuery((const void*)(end - 1), &m2, sizeof(m2))) return 0;
        if (m2.State != MEM_COMMIT || (m2.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return 0;
    }
    return 1;
}

static int rd32(const void* p, uint32_t* out)
{
    if (!readable(p, 4)) return 0;
    *out = *(const volatile uint32_t*)p;
    return 1;
}

static int rdptr(const void* p, void** out)
{
    if (!readable(p, sizeof(void*))) return 0;
    *out = *(void* const volatile*)p;
    return 1;
}

static int rd8(const void* p, uint8_t* out)
{
    if (!readable(p, 1)) return 0;
    *out = *(const volatile uint8_t*)p;
    return 1;
}

static int rd16(const void* p, uint16_t* out)
{
    if (!readable(p, 2)) return 0;
    *out = *(const volatile uint16_t*)p;
    return 1;
}

static int rd64(const void* p, uint64_t* out)
{
    if (!readable(p, 8)) return 0;
    *out = *(const volatile uint64_t*)p;
    return 1;
}

static double rdf64(const void* p)
{
    if (!readable(p, 8)) return 0.0;
    return *(const volatile double*)p;
}

/* Runtime station: +0x360 points at the class-16 station descriptor. */
static uint32_t station_hash(void* runtime)
{
    void* desc = NULL;
    uint32_t h = 0;
    uint8_t cls = 0;
    if (!runtime || !rdptr((const char*)runtime + 0x360, &desc)) return 0;
    if (!readable(desc, 0x10)) return 0;
    cls = *(const volatile uint8_t*)desc;
    if (cls != 16) return 0;
    if (!rd32((const char*)desc + 8, &h)) return 0;
    return h;
}

static void obj_info(void* p, uint32_t* hash, uint32_t* cls, uint32_t* byte1, uint32_t* count)
{
    *hash = 0; *cls = 0; *byte1 = 0; *count = 0;
    if (!p || !readable(p, 0x10)) return;
    *cls = *(const volatile uint8_t*)p;
    *byte1 = *(const volatile uint8_t*)((const char*)p + 1);
    rd32((const char*)p + 8, hash);
    if (*cls == 17 && readable(p, 0x50)) rd32((const char*)p + 0x48, count);
}

/* Scan a small output buffer for the hashes we care about. */
static uint32_t scan_targets(const void* p, size_t n)
{
    uint32_t mask = 0, v;
    size_t i;
    if (!readable(p, n)) return 0;
    for (i = 0; i + 4 <= n; i += 4) {
        v = *(const volatile uint32_t*)((const char*)p + i);
        if (v == OUR_STATION) mask |= 1u;
        if (v == OUR_TL) mask |= 2u;
        if (v == OUR_TRACK1) mask |= 4u;
        if (v == OUR_TRACK2) mask |= 8u;
        if (v == MUSIC_CAT) mask |= 16u;
    }
    return mask;
}

static int should_log(unsigned idx)
{
    ULONGLONG now;
    if (!g_cs_init) return 0;
    ++g_calls[idx];
    now = GetTickCount64() - g_t0;
    if (g_last[idx] && now - g_last[idx] < THROTTLE_MS) return 0;
    g_last[idx] = now;
    ++g_logged[idx];
    return 1;
}

static void mark_ours(unsigned idx, uint32_t hash)
{
    if (hash == OUR_STATION || hash == OUR_TL || hash == OUR_TRACK1 || hash == OUR_TRACK2)
        ++g_ours[idx];
}

static uint64_t VISE_CALL detour0(void* mgr, void* list)
{
    fn2_t orig = (fn2_t)g_orig[0];
    uint64_t r = orig(mgr, list);
    uint32_t row = 0;
    uint8_t count = 0;
    int found = -1, i;
    if (should_log(0)) {
        if (readable(list, 6)) count = *(const volatile uint8_t*)((const char*)list + 5);
        for (i = 0; i < (int)count && i < 512; ++i) {
            if (rd32((const char*)list + 8 + 4 * i, &row) && row == OUR_EXT_ROW) { found = i; break; }
        }
        log_linef("%llu\t%lu\tclass14_walk\tlist=%p\tcount=%u\tour_ext_row_index=%d\tmgr=%p\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             list, count, found, mgr, (unsigned long long)r);
        if (found >= 0) ++g_ours[0];
    }
    return r;
}

static uint64_t VISE_CALL detour1(void* a, void* b, uint32_t c, uint32_t d, uint32_t e, uint32_t f)
{
    fn6_t orig = (fn6_t)g_orig[1];
    uint64_t r = orig(a, b, c, d, e, f);
    uint32_t sh = station_hash(a), th = 0, cls = 0, b1 = 0, cnt = 0;
    obj_info(b, &th, &cls, &b1, &cnt);
    mark_ours(1, sh); mark_ours(1, th);
    if (should_log(1))
        log_linef("%llu\t%lu\twrapper_register_tl\tstation=0x%08x\ttl=0x%08x\ttl_cls=%u\ttl_byte1=0x%02x\ttl_count=%u\tflags=%u,%u,%u,%u\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh, th, cls, b1, cnt, c, d, e, f, (unsigned long long)r);
    return r;
}

static uint64_t VISE_CALL detour2(void* a, void* b, uint32_t c, uint32_t d, uint32_t e, uint32_t f)
{
    fn6_t orig = (fn6_t)g_orig[2];
    uint32_t before = 0, after = 0;
    rd32((const char*)a + 4, &before);
    uint64_t r = orig(a, b, c, d, e, f);
    rd32((const char*)a + 4, &after);
    uint32_t th = 0, cls = 0, b1 = 0, cnt = 0;
    obj_info(b, &th, &cls, &b1, &cnt);
    mark_ours(2, th);
    if (should_log(2))
        log_linef("%llu\t%lu\twrapper_add_item\twrapper=%p\tptr=0x%08x\tcls=%u\tbyte1=0x%02x\tflags=%u,%u,%u,%u\tcount=%u->%u\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, th, cls, b1, c, d, e, f, before, after, (unsigned long long)r);
    return r;
}

static uint64_t VISE_CALL detour3(void* a)
{
    fn1_t orig = (fn1_t)g_orig[3];
    uint8_t f651 = 0, f64e = 0, f652 = 0;
    if (readable((const char*)a + 0x651, 1)) f651 = *(const volatile uint8_t*)((const char*)a + 0x651);
    if (readable((const char*)a + 0x64E, 1)) f64e = *(const volatile uint8_t*)((const char*)a + 0x64E);
    if (readable((const char*)a + 0x652, 1)) f652 = *(const volatile uint8_t*)((const char*)a + 0x652);
    uint64_t r = orig(a);
    uint32_t cat = 0, cls = 0, b1 = 0, cnt = 0;
    obj_info((void*)r, &cat, &cls, &b1, &cnt);
    mark_ours(3, station_hash(a)); mark_ours(3, cat);
    if (should_log(3))
        log_linef("%llu\t%lu\tcategory_select\tstation=0x%08x\tflags=%u,%u,%u\tresult=0x%08x\tresult_cls=%u\tret=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), f651, f64e, f652, cat, cls, (void*)r);
    return r;
}

static uint64_t VISE_CALL detour4(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[4];
    uint32_t prog = 0, cls = 0, b1 = 0, cnt = 0;
    obj_info(b, &prog, &cls, &b1, &cnt);
    uint64_t r = orig(a, b, c);
    uint32_t mask = scan_targets(c, 64);
    mark_ours(4, station_hash(a)); mark_ours(4, prog);
    if (should_log(4))
        log_linef("%llu\t%lu\tprogram_select\tstation=0x%08x\tprogram=0x%08x\tprog_cls=%u\tout=%p\tout_hashes_mask=0x%x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), prog, cls, c, mask, (unsigned long long)r);
    return r;
}

static uint64_t VISE_CALL detour5(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[5];
    uint32_t count = 0;
    rd32((const char*)a + 4, &count);
    uint64_t r = orig(a, b);
    uint32_t mask = scan_targets(b, 256);
    if (should_log(5))
        log_linef("%llu\t%lu\twrapper_enum\twrapper=%p\tcount=%u\tout=%p\tout_hashes_mask=0x%x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, count, b, mask, (unsigned long long)r);
    return r;
}

static uint64_t VISE_CALL detour6(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[6];
    uint32_t th = 0, cls = 0, b1 = 0, cnt = 0;
    void* tl = NULL;
    /* RE: rcx is a container whose first qword holds the class-17 tracklist pointer. */
    if (!rdptr(a, &tl)) tl = a;
    obj_info(tl, &th, &cls, &b1, &cnt);
    mark_ours(6, th);
    uint64_t r = orig(a, b);
    uint32_t mask = scan_targets(b, 512);
    if (mask & 0xC) ++g_ours[6];
    if (should_log(6))
        log_linef("%llu\t%lu\ttracklist_enum\tcontainer=%p\ttl_ptr=%p\ttl=0x%08x\tcls=%u\tbyte1=0x%02x\tcount=%u\tout=%p\tout_hashes_mask=0x%x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, tl, th, cls, b1, cnt, b, mask, (unsigned long long)r);
    return r;
}

/* 0x245e150(station, out): pick/create stream object. out: +0x00 double, +8 type,
 * +0x10 category, +0x18 track, +0x20 provider, +0x46 flags. Returns the object or 0. */
static uint64_t VISE_CALL detour7(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[7];
    uint64_t r = orig(a, b);
    uint32_t type = 0;
    uint16_t w46 = 0, w44 = 0;
    void* cat = NULL; void* trk = NULL; void* p20 = NULL;
    rd32((const char*)b + 8, &type);
    rdptr((const char*)b + 0x10, &cat);
    rdptr((const char*)b + 0x18, &trk);
    rdptr((const char*)b + 0x20, &p20);
    rd16((const char*)b + 0x44, &w44);
    rd16((const char*)b + 0x46, &w46);
    mark_ours(7, station_hash(a));
    if (should_log(7))
        log_linef("%llu\t%lu\tstream_pick\tstation=0x%08x\ttype=%u\tcat=%p\ttrack=%p\tout20=%p\tout00=%.4f\tw44=0x%04x\tw46=0x%04x\tret=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), type, cat, trk, p20, rdf64(b), w44, w46, (void*)r);
    return r;
}

/* 0x11b0a90(obj, station, out): init + [vtbl+0xb0](obj, out). Returns al. */
static uint64_t VISE_CALL detour8(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[8];
    uint64_t r = orig(a, b, c);
    uint32_t type = 0;
    uint16_t w46 = 0;
    void* cat = NULL; void* trk = NULL; void* p20 = NULL;
    rd32((const char*)c + 8, &type);
    rdptr((const char*)c + 0x10, &cat);
    rdptr((const char*)c + 0x18, &trk);
    rdptr((const char*)c + 0x20, &p20);
    rd16((const char*)c + 0x46, &w46);
    mark_ours(8, station_hash(b));
    if (should_log(8))
        log_linef("%llu\t%lu\tstream_setup\tobj=%p\tstation=0x%08x\ttype=%u\tcat=%p\ttrack=%p\tout20=%p\tout00=%.4f\tw46=0x%04x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, station_hash(b), type, cat, trk, p20, rdf64(c), w46, (unsigned long long)r);
    return r;
}

/* 0x2199c0(station): per-station tick (runs for the tuned station every frame). */
static uint64_t VISE_CALL detour9(void* a)
{
    fn1_t orig = (fn1_t)g_orig[9];
    uint32_t cnt14 = 0, f5ec = 0;
    uint8_t f655 = 0, f657 = 0, f64f = 0, f651 = 0;
    void* p388 = NULL;
    rd32((const char*)a + 0x14, &cnt14);
    rd32((const char*)a + 0x5ec, &f5ec);
    rd8((const char*)a + 0x655, &f655);
    rd8((const char*)a + 0x657, &f657);
    rd8((const char*)a + 0x64f, &f64f);
    rd8((const char*)a + 0x651, &f651);
    rdptr((const char*)a + 0x388, &p388);
    uint64_t r = orig(a);
    mark_ours(9, station_hash(a));
    if (should_log(9))
        log_linef("%llu\t%lu\tstation_tick\tstation=0x%08x\tcount14=%u\tf5ec=%u\tf655=%u\tf657=%u\tf651=%u\tf64f=%u\tp388=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), cnt14, f5ec, f655, f657, f651, f64f, p388);
    return r;
}

/* 0x4f22990(station): wrapper gate -> 1 if some bit-clear wrapper item has tracks. */
static uint64_t VISE_CALL detour10(void* a)
{
    fn1_t orig = (fn1_t)g_orig[10];
    uint64_t r = orig(a);
    mark_ours(10, station_hash(a));
    if (should_log(10))
        log_linef("%llu\t%lu\twrapper_gate\tstation=0x%08x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), (unsigned long long)r);
    return r;
}

static void* kDetour[HOOK_COUNT] = {
    (void*)&detour0, (void*)&detour1, (void*)&detour2, (void*)&detour3,
    (void*)&detour4, (void*)&detour5, (void*)&detour6,
    (void*)&detour7, (void*)&detour8, (void*)&detour9, (void*)&detour10
};

static void log_host(vise_log_level_t level, const char* text)
{
    if (g_host && g_host->log) {
        vise_str_view_t v; v.data = text; v.len = strlen(text);
        g_host->log(g_host->ctx, level, v);
    }
}

VISE_PLUGIN_ENTRY(const vise_host_api_v1* host, vise_plugin_info_v1* info)
{
    static const char kPluginName[] = "Konchelga runtime hooks observer";
    static const char kVer[] = "0.3.0";
    static const char kAuthor[] = "SIX MOD MASTER";
    wchar_t exe[MAX_PATH];
    wchar_t* slash;
    char line[512];
    vise_status_t st;
    int32_t caps = 0;
    vise_target_image_info_v1 ti;
    vise_hook_desc_v1 d;
    unsigned i;

    if (!vise_host_compatible(host) || !info || !host->log) return VISE_ERR_INVALID_ARG;
    *info = (vise_plugin_info_v1){sizeof(*info), VISE_ABI_MAJOR, VISE_ABI_MINOR,
        {kPluginName, sizeof(kPluginName) - 1}, {kVer, sizeof(kVer) - 1}, {kAuthor, sizeof(kAuthor) - 1}};
    g_host = host;

    InitializeCriticalSection(&g_cs);
    g_cs_init = 1;
    g_t0 = GetTickCount64();
    memset(g_orig, 0, sizeof(g_orig));
    memset(g_hook, 0, sizeof(g_hook));
    memset(g_last, 0, sizeof(g_last));
    memset(g_calls, 0, sizeof(g_calls));
    memset(g_logged, 0, sizeof(g_logged));
    memset(g_ours, 0, sizeof(g_ours));

    if (GetModuleFileNameW(NULL, exe, MAX_PATH) > 0) {
        slash = wcsrchr(exe, L'\\');
        if (slash) *(slash + 1) = 0; else exe[0] = 0;
        _snwprintf(g_log_path, MAX_PATH - 1, L"%s%s", exe, LOG_NAME);
        g_log_path[MAX_PATH - 1] = 0;
    }
    memset(&ti, 0, sizeof(ti));
    ti.size = (uint32_t)sizeof(ti);
    if (host->target_image && host->target_image(host->ctx, &ti) == VISE_OK) {
        g_base = ti.base_address; g_image_size = ti.image_size;
    }

    log_linef("# konchelga runtime hooks v0.3.0 session 47 (read-only; +4 stream path observers: 0x245e150/0x11b0a90/0x2199c0/0x4f22990)\n");
    _snprintf(line, sizeof(line) - 1, "# image_base=0x%llx image_size=0x%llx\n",
              (unsigned long long)g_base, (unsigned long long)g_image_size);
    append_line(line);
    if (host->query_capability) {
        vise_str_view_t cap; cap.data = "hooks"; cap.len = 5;
        host->query_capability(host->ctx, cap, &caps);
    }
    _snprintf(line, sizeof(line) - 1, "# capability hooks=%d\n", (int)caps); append_line(line);
    if (!caps || !host->register_hook) {
        log_host(VISE_LOG_WARN, "konchelga runtime hooks: hooks capability unavailable; plugin idle");
        append_line("# idle: hooks capability unavailable\n");
        return VISE_OK;
    }

    for (i = 0; i < HOOK_COUNT; ++i) {
        memset(&d, 0, sizeof(d));
        d.size = (uint32_t)sizeof(d);
        d.target_rva = kRva[i];
        d.detour = kDetour[i];
        d.original = &g_orig[i];
        d.expected = kExpected[i];
        d.expected_len = 16u;
        st = host->register_hook(host->ctx, &d, &g_hook[i]);
        _snprintf(line, sizeof(line) - 1, "# hook %u %s rva=0x%llx status=%s(%d)\n",
                  i, kName[i], (unsigned long long)kRva[i], vise_status_name(st), (int)st);
        append_line(line);
    }
    append_line("# columns: time_ms\ttid\thook\tdetails\n");
    log_host(VISE_LOG_INFO, "konchelga runtime hooks: attached, see konchelga_runtime_hooks.log");
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1* host)
{
    unsigned i;
    char line[1024];
    (void)host;
    if (!g_host) return;
    for (i = 0; i < HOOK_COUNT; ++i) {
        if (g_hook[i].id && g_host->unregister_hook)
            g_host->unregister_hook(g_host->ctx, g_hook[i]);
        g_hook[i].id = 0;
    }
    if (g_cs_init) {
        EnterCriticalSection(&g_cs);
        for (i = 0; i < HOOK_COUNT; ++i) {
            _snprintf(line, sizeof(line) - 1,
                      "# summary %s calls=%llu logged=%llu ours=%llu\n",
                      kName[i], (unsigned long long)g_calls[i],
                      (unsigned long long)g_logged[i], (unsigned long long)g_ours[i]);
            append_line(line);
        }
        LeaveCriticalSection(&g_cs);
        DeleteCriticalSection(&g_cs);
        g_cs_init = 0;
    }
    g_host = NULL;
}
