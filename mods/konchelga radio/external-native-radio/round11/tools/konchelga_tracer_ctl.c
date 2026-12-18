/*
 * konchelga_tracer_ctl.c - read-only VISE plugin that controls VISE's own
 * native call tracer for the session-31 station-selection experiment.
 *
 * What it does (no game hooks of its own, no game-memory writes):
 *   - resolves vise_core_get_native_tracer_bridge() from vise_core.dll (VISE 0.8.0 ABI v1;
 *     the export returns 1 on success, 0 when the size is too small);
 *   - phase 0 (OFF_SEC seconds of game ticks, tracer OFF): measures the game frame time with
 *     VISE core loaded but the tracer idle -> phase0_off_stats.txt;
 *   - phase 1 (tracer ON, unnamed_only=0, game=1, mods=0, dedupe=0): every WINDOW_SEC seconds
 *     a worker thread writes the per-hash summary (hit counts, last args, last result), dumps
 *     the retained event ring as JSONL, then calls clear_records();
 *   - on shutdown: writes the last partial window and disables the tracer.
 *
 * The tick callback only accumulates dt and signals the worker, so the file I/O never
 * runs on the game's script thread. With game_tick=frame in vise.ini, tick dt is the game
 * frame time, so the per-window frame statistics are measured fps.
 *
 * Output: <runner dir>\konchelga_trace\phase0_off_stats.txt,
 *         win_NNN_{stats.txt,summary.tsv,jsonl}, windows.tsv
 *
 * The tracer API structs below mirror VISE 0.8.0 core/include/vise/native_tracer.hpp
 * (vise_native_tracer_api_v1, ABI version 1). The plugin ABI header is native/vise/sdk/vise.h.
 */

#define _CRT_SECURE_NO_WARNINGS
#include <vise.h>
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define VISE_NATIVE_TRACER_API_VERSION 1u
#define VISE_NATIVE_TRACE_JSONL 1u

typedef struct vise_native_trace_summary_v1 {
    uint64_t hash, hit_count;
    uint32_t arg_count, is_unnamed;
    uint64_t last_args[4], last_result;
    char name[96];
} vise_native_trace_summary_v1;

typedef struct vise_native_trace_stats_v1 {
    uint64_t total_hits, unique_hashes, recorded_events, retained_events;
    uint32_t enabled, game_hook_active;
} vise_native_trace_stats_v1;

typedef struct vise_native_tracer_api_v1 {
    uint32_t size, version;
    void* ctx;
    uint32_t (VISE_CALL* is_enabled)(void*);
    void (VISE_CALL* set_enabled)(void*, uint32_t);
    void (VISE_CALL* set_flags)(void*, uint32_t unnamed_only, uint32_t trace_game,
                                uint32_t trace_mods, uint32_t deduplicate_ms);
    vise_status_t (VISE_CALL* add_allow)(void*, uint64_t);
    vise_status_t (VISE_CALL* add_block)(void*, uint64_t);
    void (VISE_CALL* clear_filters)(void*);
    void (VISE_CALL* clear_records)(void*);
    void (VISE_CALL* stats)(void*, vise_native_trace_stats_v1*);
    uint32_t (VISE_CALL* snapshot_recent)(void*, void*, uint32_t);
    uint32_t (VISE_CALL* snapshot_summary)(void*, vise_native_trace_summary_v1*, uint32_t);
    vise_status_t (VISE_CALL* dump_to_file)(void*, const char* utf8_path, uint32_t format);
    void (VISE_CALL* record_event)(void*, const void*);
} vise_native_tracer_api_v1;

typedef int (VISE_CALL* vise_core_get_native_tracer_bridge_fn)(void* out, uint32_t size);

#define OFF_SEC 30.0
#define WINDOW_SEC 10.0
#define SUMMARY_CAP 8192u
#define OUT_SUBDIR L"konchelga_trace"

static const vise_host_api_v1* g_host = NULL;
static vise_native_tracer_api_v1 g_api;
static int g_have_api = 0;
static vise_handle_t g_tick = {0, 0};
static volatile LONG g_phase = 0; /* 0 = off-phase measuring, 1 = tracer on, 2 = stopping */
static volatile LONG g_off_ms = 0, g_off_ticks = 0, g_off_sum_ms = 0, g_off_max_ms = 0;
static volatile LONG g_win_ms = 0, g_win_ticks = 0, g_win_sum_ms = 0, g_win_max_ms = 0;
static volatile LONG g_pend_ticks = 0, g_pend_sum_ms = 0, g_pend_max_ms = 0;
static volatile LONG g_stop = 0;
static volatile LONG g_worker_ready = 0;
static HANDLE g_event = NULL;
static HANDLE g_thread = NULL;
static unsigned g_window = 0;
static wchar_t g_out_dir[MAX_PATH];
static char g_out_dir_utf8[MAX_PATH * 3];
static vise_native_trace_summary_v1* g_summary = NULL;

static void log_msg(vise_log_level_t level, const char* text)
{
    if (g_host && g_host->log) {
        vise_str_view_t v;
        v.data = text;
        v.len = strlen(text);
        g_host->log(g_host->ctx, level, v);
    }
}

static int wide_to_utf8(const wchar_t* src, char* dst, int dst_cap)
{
    int n = WideCharToMultiByte(CP_UTF8, 0, src, -1, dst, dst_cap, NULL, NULL);
    if (n <= 0 && dst_cap > 0) dst[0] = 0;
    return n;
}

static void write_windows_index(const char* line)
{
    wchar_t path[MAX_PATH];
    FILE* f;
    _snwprintf(path, MAX_PATH - 1, L"%s\\windows.tsv", g_out_dir);
    path[MAX_PATH - 1] = 0;
    f = _wfopen(path, L"ab");
    if (f) {
        fputs(line, f);
        fclose(f);
    }
}

static void write_phase0_off_stats(void)
{
    wchar_t wpath[MAX_PATH];
    SYSTEMTIME lt;
    FILE* f;
    LONG ticks = InterlockedCompareExchange(&g_off_ticks, 0, 0);
    LONG sum = InterlockedCompareExchange(&g_off_sum_ms, 0, 0);
    LONG maxms = InterlockedCompareExchange(&g_off_max_ms, 0, 0);
    _snwprintf(wpath, MAX_PATH - 1, L"%s\\phase0_off_stats.txt", g_out_dir);
    wpath[MAX_PATH - 1] = 0;
    f = _wfopen(wpath, L"wb");
    if (f) {
        GetLocalTime(&lt);
        fprintf(f, "phase=0 (tracer OFF, VISE core loaded) local=%04u-%02u-%02uT%02u:%02u:%02u.%03u\n",
                lt.wYear, lt.wMonth, lt.wDay, lt.wHour, lt.wMinute, lt.wSecond, lt.wMilliseconds);
        fprintf(f, "ticks=%ld elapsed_ms=%ld avg_frame_ms=%.2f avg_fps=%.2f max_frame_ms=%ld\n",
                ticks, (long)InterlockedCompareExchange(&g_off_ms, 0, 0),
                ticks > 0 ? (double)sum / (double)ticks : 0.0,
                ticks > 0 ? 1000.0 * (double)ticks / (double)sum : 0.0,
                (long)maxms);
        fclose(f);
    }
}

static void flush_window(const char* tag)
{
    vise_native_trace_stats_v1 st;
    SYSTEMTIME lt;
    wchar_t wpath[MAX_PATH];
    char upath[MAX_PATH * 3];
    char line[1024];
    uint32_t n = 0, i;
    FILE* f;
    LONG ticks, sum, maxms;

    if (!g_have_api || !g_summary) return;

    ticks = InterlockedExchange(&g_pend_ticks, 0);
    sum = InterlockedExchange(&g_pend_sum_ms, 0);
    maxms = InterlockedExchange(&g_pend_max_ms, 0);

    memset(&st, 0, sizeof(st));
    g_api.stats(g_api.ctx, &st);

    /* stats */
    _snwprintf(wpath, MAX_PATH - 1, L"%s\\win_%03u_%hs_stats.txt", g_out_dir, g_window, tag);
    wpath[MAX_PATH - 1] = 0;
    f = _wfopen(wpath, L"wb");
    if (f) {
        GetLocalTime(&lt);
        fprintf(f, "window=%u tag=%s local=%04u-%02u-%02uT%02u:%02u:%02u.%03u\n",
                g_window, tag, lt.wYear, lt.wMonth, lt.wDay, lt.wHour, lt.wMinute, lt.wSecond, lt.wMilliseconds);
        fprintf(f, "total_hits=%llu unique_hashes=%llu recorded_events=%llu retained_events=%llu enabled=%u game_hook_active=%u\n",
                (unsigned long long)st.total_hits, (unsigned long long)st.unique_hashes,
                (unsigned long long)st.recorded_events, (unsigned long long)st.retained_events,
                st.enabled, st.game_hook_active);
        fprintf(f, "ticks=%ld elapsed_ms=%ld avg_frame_ms=%.2f avg_fps=%.2f max_frame_ms=%ld\n",
                (long)ticks, (long)sum,
                ticks > 0 ? (double)sum / (double)ticks : 0.0,
                ticks > 0 ? 1000.0 * (double)ticks / (double)sum : 0.0,
                (long)maxms);
        fclose(f);
    }

    /* summary (per-hash hit counts since the last clear) */
    n = g_api.snapshot_summary(g_api.ctx, g_summary, SUMMARY_CAP);
    _snwprintf(wpath, MAX_PATH - 1, L"%s\\win_%03u_%hs_summary.tsv", g_out_dir, g_window, tag);
    wpath[MAX_PATH - 1] = 0;
    f = _wfopen(wpath, L"wb");
    if (f) {
        fprintf(f, "hash\thits\tunnamed\targc\targ0\targ1\targ2\targ3\tresult\tname\n");
        for (i = 0; i < n; ++i) {
            const vise_native_trace_summary_v1* s = &g_summary[i];
            fprintf(f, "0x%016llx\t%llu\t%u\t%u\t0x%016llx\t0x%016llx\t0x%016llx\t0x%016llx\t0x%016llx\t%s\n",
                    (unsigned long long)s->hash, (unsigned long long)s->hit_count,
                    s->is_unnamed, s->arg_count,
                    (unsigned long long)s->last_args[0], (unsigned long long)s->last_args[1],
                    (unsigned long long)s->last_args[2], (unsigned long long)s->last_args[3],
                    (unsigned long long)s->last_result, s->name);
        }
        fclose(f);
    }

    /* retained events as JSONL (VISE's own writer) */
    _snwprintf(wpath, MAX_PATH - 1, L"%s\\win_%03u_%hs.jsonl", g_out_dir, g_window, tag);
    wpath[MAX_PATH - 1] = 0;
    wide_to_utf8(wpath, upath, (int)sizeof(upath));
    g_api.dump_to_file(g_api.ctx, upath, VISE_NATIVE_TRACE_JSONL);

    /* index line */
    GetLocalTime(&lt);
    _snprintf(line, sizeof(line) - 1,
              "%u\t%s\t%04u-%02u-%02uT%02u:%02u:%02u\t%llu\t%llu\t%llu\t%u\t%u\t%u\t%ld\t%ld\t%.2f\t%ld\n",
              g_window, tag, lt.wYear, lt.wMonth, lt.wDay, lt.wHour, lt.wMinute, lt.wSecond,
              (unsigned long long)st.total_hits, (unsigned long long)st.unique_hashes,
              (unsigned long long)st.recorded_events, n, st.enabled, st.game_hook_active,
              (long)ticks, (long)sum,
              ticks > 0 ? 1000.0 * (double)ticks / (double)sum : 0.0, (long)maxms);
    line[sizeof(line) - 1] = 0;
    write_windows_index(line);

    g_api.clear_records(g_api.ctx);
    ++g_window;
}

static DWORD WINAPI worker_main(LPVOID param)
{
    (void)param;
    InterlockedExchange(&g_worker_ready, 1);
    for (;;) {
        WaitForSingleObject(g_event, INFINITE);
        if (InterlockedCompareExchange(&g_stop, 0, 0) != 0) {
            flush_window("final");
            break;
        }
        flush_window("w");
    }
    return 0;
}

static void VISE_CALL on_tick(void* user, double dt_seconds)
{
    LONG ms, phase;
    (void)user;
    if (!g_have_api) return;
    phase = InterlockedCompareExchange(&g_phase, 0, 0);
    if (phase >= 2) return;
    if (dt_seconds > 0.0 && dt_seconds < 5.0)
        ms = (LONG)(dt_seconds * 1000.0 + 0.5);
    else
        ms = 16;

    if (phase == 0) {
        LONG total = InterlockedExchangeAdd(&g_off_ms, ms) + ms;
        LONG prev = InterlockedCompareExchange(&g_off_max_ms, 0, 0);
        LONG ticks;
        InterlockedIncrement(&g_off_ticks);
        InterlockedExchangeAdd(&g_off_sum_ms, ms);
        if (ms > prev) InterlockedCompareExchange(&g_off_max_ms, ms, prev);
        if (total >= (LONG)(OFF_SEC * 1000.0)) {
            write_phase0_off_stats();
            g_api.set_flags(g_api.ctx, 0u, 1u, 0u, 0u); /* unnamed_only=0, game=1, mods=0, dedupe=0 */
            g_api.clear_records(g_api.ctx);
            g_api.set_enabled(g_api.ctx, 1u);
            InterlockedExchange(&g_win_ms, 0);
            InterlockedExchange(&g_win_ticks, 0);
            InterlockedExchange(&g_win_sum_ms, 0);
            InterlockedExchange(&g_win_max_ms, 0);
            InterlockedExchange(&g_phase, 1);
            ticks = InterlockedCompareExchange(&g_off_ticks, 0, 0);
            {
                char msg[256];
                _snprintf(msg, sizeof(msg) - 1, "konchelga tracer: phase 0 done (ticks=%ld), tracer ON", (long)ticks);
                msg[sizeof(msg) - 1] = 0;
                log_msg(VISE_LOG_INFO, msg);
            }
        }
        return;
    }

    /* phase 1: tracer on, windowed capture */
    {
        LONG total = InterlockedExchangeAdd(&g_win_ms, ms) + ms;
        LONG prev = InterlockedCompareExchange(&g_win_max_ms, 0, 0);
        InterlockedIncrement(&g_win_ticks);
        InterlockedExchangeAdd(&g_win_sum_ms, ms);
        if (ms > prev) InterlockedCompareExchange(&g_win_max_ms, ms, prev);
        if (total >= (LONG)(WINDOW_SEC * 1000.0)) {
            InterlockedExchange(&g_win_ms, 0);
            InterlockedExchange(&g_pend_ticks, InterlockedExchange(&g_win_ticks, 0));
            InterlockedExchange(&g_pend_sum_ms, InterlockedExchange(&g_win_sum_ms, 0));
            InterlockedExchange(&g_pend_max_ms, InterlockedExchange(&g_win_max_ms, 0));
            SetEvent(g_event);
        }
    }
}

VISE_PLUGIN_ENTRY(const vise_host_api_v1* host, vise_plugin_info_v1* info)
{
    HMODULE core = NULL;
    vise_core_get_native_tracer_bridge_fn get_bridge = NULL;
    vise_status_t status;
    wchar_t exe[MAX_PATH];
    wchar_t* slash;
    static const char kName[] = "Konchelga tracer control";
    static const char kVer[] = "0.1.1";
    static const char kAuthor[] = "SIX MOD MASTER";

    if (!vise_host_compatible(host) || !info || !host->log || !host->register_tick)
        return VISE_ERR_INVALID_ARG;

    *info = (vise_plugin_info_v1){
        sizeof(*info), VISE_ABI_MAJOR, VISE_ABI_MINOR,
        {kName, sizeof(kName) - 1}, {kVer, sizeof(kVer) - 1}, {kAuthor, sizeof(kAuthor) - 1}
    };
    g_host = host;

    core = GetModuleHandleW(L"vise_core.dll");
    if (!core) core = LoadLibraryW(L"vise_core.dll");
    if (!core) {
        log_msg(VISE_LOG_WARN, "konchelga tracer: vise_core.dll not found; plugin idle");
        return VISE_OK;
    }
    get_bridge = (vise_core_get_native_tracer_bridge_fn)(void*)GetProcAddress(core, "vise_core_get_native_tracer_bridge");
    if (!get_bridge) {
        log_msg(VISE_LOG_WARN, "konchelga tracer: tracer bridge export not found; plugin idle");
        return VISE_OK;
    }
    memset(&g_api, 0, sizeof(g_api));
    /* the export returns 1 on success, 0 when the caller's size is too small */
    if (get_bridge(&g_api, (uint32_t)sizeof(g_api)) != 1 ||
        g_api.version != VISE_NATIVE_TRACER_API_VERSION ||
        g_api.size < sizeof(g_api) || !g_api.ctx) {
        log_msg(VISE_LOG_WARN, "konchelga tracer: tracer bridge version/size mismatch; plugin idle");
        return VISE_OK;
    }
    g_have_api = 1;

    if (GetModuleFileNameW(NULL, exe, MAX_PATH) > 0) {
        slash = wcsrchr(exe, L'\\');
        if (slash) *slash = 0;
        _snwprintf(g_out_dir, MAX_PATH - 1, L"%s\\%s", exe, OUT_SUBDIR);
        g_out_dir[MAX_PATH - 1] = 0;
        CreateDirectoryW(g_out_dir, NULL);
        wide_to_utf8(g_out_dir, g_out_dir_utf8, (int)sizeof(g_out_dir_utf8));
    } else {
        g_out_dir[0] = 0;
    }
    g_summary = (vise_native_trace_summary_v1*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY,
                                                         (SIZE_T)SUMMARY_CAP * sizeof(vise_native_trace_summary_v1));
    if (!g_summary) {
        g_have_api = 0;
        log_msg(VISE_LOG_WARN, "konchelga tracer: summary buffer allocation failed; plugin idle");
        return VISE_OK;
    }
    g_event = CreateEventW(NULL, FALSE, FALSE, NULL);
    if (!g_event) {
        HeapFree(GetProcessHeap(), 0, g_summary);
        g_summary = NULL;
        g_have_api = 0;
        log_msg(VISE_LOG_WARN, "konchelga tracer: event creation failed; plugin idle");
        return VISE_OK;
    }
    g_thread = CreateThread(NULL, 0, worker_main, NULL, 0, NULL);
    if (!g_thread) {
        CloseHandle(g_event);
        g_event = NULL;
        HeapFree(GetProcessHeap(), 0, g_summary);
        g_summary = NULL;
        g_have_api = 0;
        log_msg(VISE_LOG_WARN, "konchelga tracer: worker thread creation failed; plugin idle");
        return VISE_OK;
    }
    while (InterlockedCompareExchange(&g_worker_ready, 0, 0) == 0)
        Sleep(1);

    /* start with the tracer OFF: phase 0 measures frame time without tracer overhead */
    g_api.set_enabled(g_api.ctx, 0);
    g_api.clear_filters(g_api.ctx);
    g_api.clear_records(g_api.ctx);
    InterlockedExchange(&g_phase, 0);
    InterlockedExchange(&g_off_ms, 0);
    InterlockedExchange(&g_off_ticks, 0);
    InterlockedExchange(&g_off_sum_ms, 0);
    InterlockedExchange(&g_off_max_ms, 0);
    g_window = 0;

    {
        char msg[512];
        _snprintf(msg, sizeof(msg) - 1, "konchelga tracer: attached, off-phase=%.0fs, window=%.0fs, out=%s",
                  OFF_SEC, WINDOW_SEC, g_out_dir_utf8);
        msg[sizeof(msg) - 1] = 0;
        log_msg(VISE_LOG_INFO, msg);
    }
    status = host->register_tick(host->ctx, on_tick, NULL, &g_tick);
    if (status != VISE_OK) {
        log_msg(VISE_LOG_WARN, "konchelga tracer: register_tick failed");
        g_api.set_enabled(g_api.ctx, 0);
        InterlockedExchange(&g_phase, 2);
        InterlockedExchange(&g_stop, 1);
        SetEvent(g_event);
        WaitForSingleObject(g_thread, 2000);
        CloseHandle(g_thread);
        CloseHandle(g_event);
        g_thread = NULL;
        g_event = NULL;
        g_have_api = 0;
        return VISE_OK;
    }
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1* host)
{
    (void)host;
    if (!g_have_api) return;
    if (g_host && g_host->unregister_tick && g_tick.id)
        g_host->unregister_tick(g_host->ctx, g_tick);
    g_tick.id = 0;
    if (InterlockedExchange(&g_phase, 2) == 0)
        write_phase0_off_stats();
    InterlockedExchange(&g_stop, 1);
    if (g_event) SetEvent(g_event);
    if (g_thread) {
        WaitForSingleObject(g_thread, 5000);
        CloseHandle(g_thread);
        g_thread = NULL;
    }
    if (g_event) {
        CloseHandle(g_event);
        g_event = NULL;
    }
    g_api.set_enabled(g_api.ctx, 0);
    if (g_summary) {
        HeapFree(GetProcessHeap(), 0, g_summary);
        g_summary = NULL;
    }
    g_have_api = 0;
}
