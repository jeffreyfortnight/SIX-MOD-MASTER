/*
 * konchelga_runtime_hooks.c - session 44..51 read-only VISE observer for the radio
 * registration/wrapper/category/playlist/stream path.
 *
 * Session 94 (v0.6.0) added a write hook (f88=0 for OUR_STATION in detour8). Session 95 (v0.7.0)
 * REVERTED it completely: the f88 hypothesis was withdrawn (D46) and the plugin is 100% read-only
 * again (only logs and own buffers). Session 95 (v0.7.0) instrumentation, all read-only:
 *   - detour13 (state5_eval) now takes a before/after snapshot (state5_delta line) and logs the
 *     provider head of the resolved pool slot (read-only port of FUN_144da31b0);
 *   - detour16 (release_eval) observes FUN_144dde700 (provider pool-slot free, 2 args): logs every
 *     free whose table id was seen in our/Flash deck slots (watch list) plus throttled others.
 *
 * Session 96 (v0.8.0), all still read-only:
 *   - detour16 v2: watch by {id, pool, slot, prov_ptr}, filled from ALL handle observations
 *     (detour8 stream_setup, detour12 kill_fields, detour13 before/after); every pool=5 release
 *     is logged unthrottled; provider status bytes are read BEFORE the original call only;
 *   - detour17 (state_wr) observes FUN_1411b0bc0 (9-byte monotonic state writer, 2 args):
 *     hook window checked on the exe copy: body 9 bytes + 7 x int3 padding before 0x11B0BD0;
 *   - detour18/seek_desc is NOT installed: FUN_144ead250 is a generic setter with many callers
 *     (B3 rule: generic -> no hook). The start offset is read in detour8/probe instead.
 * Session 97 (v0.9.0), still 100% read-only:
 *   - detour18 (bundle_dtor) observes FUN_140018350 (0x18350, the deleting destructor of the
 *     music "bundle" parent provider, type 8, vtable 0x65F9580, 2 args: rcx=provider,
 *     edx=delete_flag). It logs the caller RVA and up to 12 code-pointer candidates from the
 *     caller's stack, so the release initiator (whoever calls (*vtable+0x50)(parent,1) and
 *     ends up in FUN_144dde700 via 0x18370) can be identified offline. First 6 bytes
 *     56 57 48 83 EC 28 are plain push/push/sub (no RIP-relative, no call) for the VISE
 *     trampoline; the rel32 call at +0x0B is outside the moved prologue.
 *   - detour16/17/13 unchanged from v0.8.0. detour18/seek_desc still NOT installed.
 * Session 98 (v0.10.0), still 100% read-only:
 *   - detour19 (state_set) observes FUN_144de1600(provider, state) (0x4de1600, 2 args: rcx=provider,
 *     edx=state): sets the low 2 bits of [provider+0xFE] (0/1/2/3); when new state == 3 it also
 *     clears the pool id table +0x7608+slot*4. It is a cold path (called on state changes only) and
 *     is invoked by FUN_144ddab50 (voice tick: vtable+0x70 returned 0 / steal check / +0x1F & 0x10)
 *     and FUN_144de2690. Prologue 10 bytes 0F B6 81 FE 00 00 00 41 89 C0 (movzx eax,[rcx+0xFE];
 *     mov r8d,eax) - no RIP-relative, no call. Logs old/new state, caller RVA, provider pool/slot,
 *     vtable and the fields that identify leaf/container/parent.
 * Session 104 (v0.11.0), still 100% read-only:
 *   - detour20 (voice_start) observes FUN_14007fc70(voice) (0x7FC70, 1 arg rcx=voice, virtual
 *     vtable 0x65F4F10[0]). After the original: [voice+0x60]=decoder, [voice+0x68]=u16 slot id,
 *     [voice+0x114]=flags (bit 27 streamed), [voice+0xAC]=pos, [voice+0xDC]=total; ring head at
 *     decoder+0x100 (cap u32[+0xC], sections u32[+0x34], arr u64[+0x38], fill i32[*(arr)+8]).
 *     Prologue 16 bytes: 56 57 55 53 48 83 EC 68 8B 81 14 01 00 00 0F BA E0 19 (push rsi/rdi/
 *     rbp/rbx; sub rsp,0x68; mov eax,[rcx+0x114]; bt eax,0x19) - no RIP-relative, no call.
 *     Also publishes {voice, dec, sid, flags, pos, total, cap, fill, arr, caller} into the named
 *     shared section Local\KonchelgaVoiceBridge.v1 (4096 B) that probe v0.36.0 reads for the
 *     periodic `ring` rows (A1_CACHE.md). No game state is written.
 * Session 108 (v0.12.0), still 100% read-only:
 *   - detour21 (v_writer) observes FUN_140035c50(mgr, h, param_3, param_4) (0x35C50, 4 args:
 *     rcx=mgr, dx=h, r8d=param_3 (tail), r9d=param_4 (deadline)). Called only when refcount#1
 *     (mgr+0x1e08+h*2) drops to 0 — cold path, NOT per-tick. Prologue 21 bytes:
 *     66 81 fa ff 02 77 21 0f b7 c2 66 f0 ff 8c 41 08 1e 00 00 75 13 (cmp dx,0x2ff; ja;
 *     movzx eax,dx; lock dec word [rcx+rax*2+0x1e08]; jne) — no RIP-relative, no call, ends on
 *     an instruction boundary. Logs h, param_3, param_4, r1 before/after, v/w after, caller RVA,
 *     and publishes the same record into Local\KonchelgaVWriterBridge.v1 for probe v0.40.0.
 * Session 121 (v0.13.0), still 100% read-only:
 *   - MOBLAND station 0x657C50D8 added to every station filter (ours + Flash FM + MOBLAND), to
 *     scan_targets/mark_ours together with its TL 0x45E3F4FD and track hashes 0x034A3480 /
 *     0x61C25322 / 0x727BC545 (run 61 showed MOBLAND internals were outside the v0.12.0 filters);
 *   - detour22 (resched) observes FUN_140808300(station, stream, xmm2, xmm3) (0x808300, 4 args):
 *     the reschedule path that builds a new request from stream+0x2f0/+0x2f8 and calls stream_pick;
 *     logs stream fields, station list count before/after and history ring heads (T map and *T map);
 *   - detour23 (sched_fire) observes FUN_140807870(station, xmm1) (0x807870, 2 args): the station
 *     schedule fire that drains station+0x14/+0x18 and calls 0x808300 per pending stream;
 *   - detour24 (commit) observes FUN_141733e70(stream) (0x1733E70, 1 arg): the history commit
 *     wrapper (0x1733f00 -> 0x1733f70 -> 0x245b0f0 -> 0x1733fb0 ring head move). Logs pending node
 *     pointers +0x308/+0x310, category/track hashes and ring head before/after on both history maps
 *     (T = [stream+0x78] and S = *T, see RE_O1_SESSION116_CHECKPOINT 4.3);
 *   - detour25 (seq_pick) observes FUN_14245e880(station, out_pair, cat_ptr_ptr) (0x245E880, 3 args):
 *     the sequential (flags_byte=3) track pick that reads the history ring head (0x1cc3e0 port here);
 *     logs ring head before/after on both maps, requested cat, chosen track hash and out pair.
 *     Prologues: 0x808300 14 B (pushes + sub rsp,0x1a0); 0x807870 16 B (pushes + sub rsp,0x158);
 *     0x1733E70 19 B (push rsi; sub rsp,0x20; mov rax,[rcx+0x310]; or rax,[rcx+0x308]);
 *     0x245E880 16 B (pushes + sub rsp,0x78) - no RIP-relative, no call in any moved prefix.
 * Session 123 (v0.14.0), first deliberate non-observer path (FIX, opt-out with env KONCHELGA_NO_FIX=1):
 *   Run 62 logs proved the duplicate-track bug is an engine-side history-commit gating, not data:
 *   0x126f60 (state5_eval) commits stream+0x308/+0x310 to the history ring only when
 *   stream+0x3ab==1 (0x245b170 whitelist of 15 TALK category hashes; our music category 0x2be42a81
 *   is not in it) or when the deck is audible (f94==2 && station+0x61c==stream+0x9c && live
 *   provider). A deck that goes 4->5 while the station is inaudible (radio startup, background
 *   station) therefore never commits before the next-slot pre-pick 16-265 ms later; the pre-pick
 *   (0x245e880 seq) reads the stale ring head and picks the SAME track again (run 62: MOBLAND
 *   Foggy Dew x2 at startup, PM beamer boy x2 at tune-in after a background loop).
 *   FIX: in detour13, BEFORE calling the original 0x126f60, for OUR_STATION / MOBLAND_STATION
 *   type-1 music streams (stream+0x90==1, cat hash 0x2be42a81) with state==5, +0x3ab==0 and a
 *   pending node (+0x308|+0x310 != 0), call the engine's own commit FUN_141733e70(stream) under
 *   the stream guard (FUN_140004b40(stream+0x2d0) / FUN_144d9dab0(stream+0x2d0)) - exactly what
 *   the +0x3ab==1 path of 0x126f60 does (state setter FUN_140127220 writes state=5 and calls the
 *   virtual state5 handler 0x126f60 synchronously, so the commit lands before the pre-pick).
 *   Stock stations, Flash FM and type-3 companion streams are never touched. Logs one
 *   `fix_commit` row per commit. With KONCHELGA_NO_FIX=1 the plugin stays 100% read-only.
 * Session 129/130 (v0.15.0), scope made data-driven for editor builds on the clean stock base:
 *   - KONCHELGA_STATION 0x14F52D80u (first editor-built station on the clean stock layer) is a
 *     built-in default of the fix/watch scope;
 *   - any further custom station hash is read once at attach from
 *     <runner dir>\konchelga_runtime_hooks.scope.txt (hex hashes, one per line, '#' comments),
 *     written by SIX Radio Editor install_layer for the stations of the installed layer;
 *   - the fix branch checks is_ours_station(sh) = OUR | MOBLAND | KONCHELGA | scope file, so an
 *     editor build on any clean stock base gets the same early commit without a rebuild;
 *   - a missing scope file leaves the built-in defaults only (never widens to stock stations).
 * Output:
 *   <runner dir>\konchelga_runtime_hooks.log
 *   <runner dir>\konchelga_runtime_hooks.scope.txt (optional input, read at attach)
 *
 * Hooked RVAs:
 *   0x242ea80  class-14 station-list walk (count, our ext row 0x17FAE)
 *   0x14d88e0  register TL into runtime wrapper (station, TL, flags)
 *   0x14d8ab0  add wrapper item (pointer + activity bit inputs)
 *   0x1cb250   category selection entry (flags, active stream category, result)
 *   0x1cb460   weighted program selection (program hash, chosen category)
 *   0x245f090  wrapper enumeration -> playlist entries
 *   0x1d29560  class-17 tracklist enumeration -> track entries
 *   0x245e150  stream_pick (station, out) -> stream object or 0
 *   0x11b0a90  stream_setup (obj, station, out) -> al
 *   0x1cb9c0   category availability (station, entry) -> al (session 51; ours + Flash FM only)
 *   0x1cb630   weighted category list builder (station, program, out) (session 51; ours + Flash FM)
 *
 * Session 48 removed the hot per-station hooks 0x2199c0/0x4f22990 (run 13: ~1 fps).
 * Session 51 adds only cold hooks (category_select path, a few calls per second).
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
#include <intrin.h>

#define LOG_NAME L"konchelga_runtime_hooks.log"
#define HOOK_COUNT 26u
#define THROTTLE_MS 250ull
#define MAX_LOG_LINE 1200u

#define OUR_STATION 0xEC536D31u
#define OUR_TL      0x0F1BFFD1u
#define OUR_TRACK1  0x29C9079Du
#define OUR_TRACK2  0x8F405242u
#define MUSIC_CAT   0x2BE42A81u
#define OUR_EXT_ROW 0x00017FAEu
#define FLASH_STATION 0x89290E4Eu
#define MOBLAND_STATION 0x657C50D8u
#define MOB_TL      0x45E3F4FDu
#define MOB_TRACK1  0x034A3480u
#define MOB_TRACK2  0x61C25322u
#define MOB_TRACK3  0x727BC545u
/* v0.15.0: KONCHELGA FM (editor build on the clean stock base) + data-driven scope file. */
#define KONCHELGA_STATION 0x14F52D80u
#define SCOPE_FILE_NAME   L"konchelga_runtime_hooks.scope.txt"
#define MAX_SCOPE_STATIONS 64u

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
/* Session 51: category availability 0x1cb9c0 + weighted list builder 0x1cb630. */
static const uint8_t kExp9[16]  = {0x56,0x57,0x53,0x48,0x83,0xEC,0x30,0x48,0x89,0xCF,0x48,0x89,0xD3,0x48,0x8B,0x0A};
static const uint8_t kExp10[16] = {0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x56,0x57,0x55,0x53,0x48,0x81,0xEC,0xF8};
/* Session 52: weighted track selection 0x1140970 (cold: once per category_select at most). */
static const uint8_t kExp11[16] = {0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x48};
/* Session 57: class-32 rejection path (low-frequency, read-only): kill 0x127320,
 * state-5 evaluator 0x126f60, duration 0x4fc4550, position 0x51d3b90. */
static const uint8_t kExp12[16] = {0x56,0x57,0x48,0x83,0xEC,0x28,0x83,0x79,0x58,0x00,0x75,0x65,0x89,0xD6,0xBA,0x06};
static const uint8_t kExp13[16] = {0x41,0x57,0x41,0x56,0x56,0x57,0x53,0x48,0x83,0xEC,0x30,0xC5,0xF9,0x29,0x74,0x24};
static const uint8_t kExp14[16] = {0x48,0x83,0xEC,0x38,0xC5,0xF8,0x29,0x74,0x24,0x20,0xC5,0xFB,0x10,0xB1,0x50,0x03};
static const uint8_t kExp15[16] = {0x56,0x57,0x48,0x83,0xEC,0x38,0xC5,0xF8,0x29,0x74,0x24,0x20,0xC5,0xFB,0x10,0xB1};
/* Session 95: provider pool-slot free FUN_144dde700(provider, pool) - cold, read-only observer. */
static const uint8_t kExp16[16] = {0x41,0x57,0x41,0x56,0x56,0x57,0x53,0x48,0x83,0xEC,0x30,0x89,0xD0,0x48,0x8B,0x3D};
/* Session 96: state writer FUN_1411b0bc0(obj, state) = 9 bytes + 7 int3 padding; verified on the
 * RE copy of the exe (0x11B0BC0..0x11B0BCF); the next function starts at 0x11B0BD0. */
static const uint8_t kExp17[16] = {0x39,0x51,0x54,0x7F,0x03,0x89,0x51,0x54,0xC3,0xCC,0xCC,0xCC,0xCC,0xCC,0xCC,0xCC};
/* Session 97: music bundle parent provider deleting destructor FUN_140018350(provider, flag)
 * (0x18350, 42 bytes; moved prologue = 56 57 48 83 EC 28 = push rsi; push rdi; sub rsp,0x28). */
static const uint8_t kExp18[16] = {0x56,0x57,0x48,0x83,0xEC,0x28,0x89,0xD7,0x48,0x89,0xCE,0xE8,0x20,0x00,0x00,0x00};
/* Session 98: provider state setter FUN_144de1600(provider, state) (0x4de1600, 128 bytes; first
 * 16 bytes = movzx eax,byte [rcx+0xFE]; mov r8d,eax; and r8d,3; cmp r8d,edx ...). */
static const uint8_t kExp19[16] = {0x0F,0xB6,0x81,0xFE,0x00,0x00,0x00,0x41,0x89,0xC0,0x41,0x83,0xE0,0x03,0x41,0x39};
/* Session 104: voice start FUN_14007fc70(voice) (0x7FC70, 1 arg, virtual vtable 0x65F4F10[0]).
 * First 16 bytes = push rsi/rdi/rbp/rbx; sub rsp,0x68; mov eax,[rcx+0x114]; bt eax,0x19. */
static const uint8_t kExp20[16] = {0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x68,0x8B,0x81,0x14,0x01,0x00,0x00,0x0F,0xBA};
/* Session 108: v writer FUN_140035c50(mgr,h,param_3,param_4) (0x35C50, 4 args, cold).
 * Moved prologue = 21 bytes (ends on instruction boundary after `jne`; no RIP-relative, no call). */
static const uint8_t kExp21[21] = {0x66,0x81,0xFA,0xFF,0x02,0x77,0x21,0x0F,0xB7,0xC2,0x66,
                                   0xF0,0xFF,0x8C,0x41,0x08,0x1E,0x00,0x00,0x75,0x13};
/* Session 121 (v0.13.0): race-chain observers (all read-only, cold paths).
 * 0x808300 resched: push r15/r14/rsi/rdi/rbx; sub rsp,0x1a0 (14 B). */
static const uint8_t kExp22[14] = {0x41,0x57,0x41,0x56,0x56,0x57,0x53,0x48,0x81,0xEC,0xA0,0x01,0x00,0x00};
/* 0x807870 sched_fire: push r15/r14/r12/rsi/rdi/rbx; sub rsp,0x158 (16 B). */
static const uint8_t kExp23[16] = {0x41,0x57,0x41,0x56,0x41,0x54,0x56,0x57,0x53,0x48,0x81,0xEC,0x58,0x01,0x00,0x00};
/* 0x1733E70 commit: push rsi; sub rsp,0x20; mov rax,[rcx+0x310]; or rax,[rcx+0x308] (19 B). */
static const uint8_t kExp24[19] = {0x56,0x48,0x83,0xEC,0x20,0x48,0x8B,0x81,0x10,0x03,0x00,0x00,0x48,0x0B,0x81,0x08,0x03,0x00,0x00};
/* 0x245E880 seq_pick: push r15/r14/r13/r12/rsi/rdi/rbp/rbx; sub rsp,0x78 (16 B). */
static const uint8_t kExp25[16] = {0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x56,0x57,0x55,0x53,0x48,0x83,0xEC,0x78};

static const uint64_t kRva[HOOK_COUNT] = {
    0x242EA80ull, 0x14D88E0ull, 0x14D8AB0ull, 0x1CB250ull,
    0x1CB460ull, 0x245F090ull, 0x1D29560ull,
    0x245E150ull, 0x11B0A90ull,
    0x1CB9C0ull, 0x1CB630ull,
    0x1140970ull,
    0x127320ull, 0x126F60ull, 0x4FC4550ull, 0x51D3B90ull,
    0x4DDE700ull, 0x11B0BC0ull, 0x018350ull, 0x4DE1600ull, 0x7FC70ull, 0x35C50ull,
    0x808300ull, 0x807870ull, 0x1733E70ull, 0x245E880ull
};
static const char* kName[HOOK_COUNT] = {
    "class14_walk", "wrapper_register_tl", "wrapper_add_item", "category_select",
    "program_select", "wrapper_enum", "tracklist_enum",
    "stream_pick", "stream_setup",
    "category_avail", "weighted_list",
    "track_select",
    "kill", "state5_eval", "duration", "position",
    "release_eval", "state_wr", "bundle_dtor", "state_set", "voice_start", "v_writer",
    "resched", "sched_fire", "commit", "seq_pick"
};
static const uint8_t* kExpected[HOOK_COUNT] = {
    kExp0, kExp1, kExp2, kExp3, kExp4, kExp5, kExp6,
    kExp7, kExp8, kExp9, kExp10, kExp11,
    kExp12, kExp13, kExp14, kExp15,
    kExp16, kExp17, kExp18, kExp19, kExp20, kExp21,
    kExp22, kExp23, kExp24, kExp25
};
static const uint32_t kExpectedLen[HOOK_COUNT] = {
    16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16, 21,
    14,16,19,16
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
typedef uint64_t (VISE_CALL *fn4_t)(void*, void*, void*, void*);
typedef double (VISE_CALL *fnd_t)(void*);
typedef uint64_t (VISE_CALL *fn6_t)(void*, void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (VISE_CALL *fn1v_t)(void*);

/* v0.14.0 (session 123) early-commit fix: engine functions called via g_base + RVA.
 *   0x1733E70 FUN_141733e70(stream)  - history commit (same call 0x126f60 makes for +0x3ab==1)
 *   0x4B40   FUN_140004b40(guard)    - stream guard lock (0x126f60 entry: stream+0x2d0)
 *   0x4D9DAB0 FUN_144d9dab0(guard)   - stream guard unlock (0x126f60 exit) */
static fn1v_t g_fix_commit_fn = NULL;
static fn1v_t g_fix_lock_fn = NULL;
static fn1v_t g_fix_unlock_fn = NULL;
static int g_fix_enabled = 1;
static uint64_t g_fix_commits = 0;
/* v0.15.0: station hashes from <runner dir>\konchelga_runtime_hooks.scope.txt (read once at attach). */
static uint32_t g_scope_stations[MAX_SCOPE_STATIONS];
static uint32_t g_scope_count = 0;
static int g_scope_file_present = 0;
static wchar_t g_scope_path[MAX_PATH];
/* Defined lower in this file (history ring readers); forward declarations for detour13. */
static void* hist_lookup(void* station, uint32_t cat_hash);
static void* hist_ring_track(void* hist);
static uint32_t track_hash(void* trk);

static FILE* g_log = NULL;
static CRITICAL_SECTION g_log_cs;
static int g_log_cs_init = 0;
static ULONGLONG g_log_last_flush = 0;

static void append_line(const char* line)
{
    if (!g_log_path[0]) return;
    if (!g_log_cs_init) {
        FILE* f = _wfopen(g_log_path, L"ab");
        if (f) { fputs(line, f); fclose(f); }
        return;
    }
    EnterCriticalSection(&g_log_cs);
    if (!g_log) {
        g_log = _wfopen(g_log_path, L"ab");
        if (g_log) setvbuf(g_log, NULL, _IOFBF, 65536);
    }
    if (g_log) {
        ULONGLONG now;
        fputs(line, g_log);
        now = GetTickCount64();
        if (now - g_log_last_flush >= 500ull) { fflush(g_log); g_log_last_flush = now; }
    }
    LeaveCriticalSection(&g_log_cs);
}

static void close_log(void)
{
    if (g_log_cs_init) {
        EnterCriticalSection(&g_log_cs);
        if (g_log) { fflush(g_log); fclose(g_log); g_log = NULL; }
        LeaveCriticalSection(&g_log_cs);
    }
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

/* --- v0.5.1: SEH safe reads (no VirtualQuery on the hot path) --- */
static int safe_read(void* dst, const void* src, size_t n)
{
    __try {
        memcpy(dst, src, n);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

/* readable() is kept for large blocks only (record arrays, wrappers), not for scalars. */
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

static int rd32(const void* p, uint32_t* out) { uint32_t v = 0; if (!p || !safe_read(&v, p, 4)) return 0; *out = v; return 1; }
static int rdptr(const void* p, void** out) { void* v = NULL; if (!p || !safe_read(&v, p, sizeof(void*))) return 0; *out = v; return 1; }
static int rd16(const void* p, uint16_t* out) { uint16_t v = 0; if (!p || !safe_read(&v, p, 2)) return 0; *out = v; return 1; }
static double rdf64(const void* p) { double v = 0.0; if (p) safe_read(&v, p, 8); return v; }

/* Runtime station: +0x360 points at the class-16 station descriptor. */
static uint32_t station_hash(void* runtime)
{
    void* desc = NULL;
    uint32_t h = 0;
    uint8_t cls = 0;
    if (!runtime || !rdptr((const char*)runtime + 0x360, &desc)) return 0;
    if (!desc || !safe_read(&cls, desc, 1)) return 0;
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
        if (v == MOBLAND_STATION) mask |= 0x20u;
        if (v == MOB_TL) mask |= 0x40u;
        if (v == MOB_TRACK1) mask |= 0x80u;
        if (v == MOB_TRACK2) mask |= 0x100u;
        if (v == MOB_TRACK3) mask |= 0x200u;
        if (v == KONCHELGA_STATION) mask |= 0x400u;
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

/* v0.15.0: scope file parser. Accepts 1..8 hex digits with an optional 0x prefix. */
static int parse_scope_hash(const char* s, size_t n, uint32_t* out)
{
    uint64_t v = 0;
    size_t i = 0;
    if (n == 0) return 0;
    if (n > 2 && s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) i = 2;
    if (i >= n || n - i > 8) return 0;
    for (; i < n; ++i) {
        char c = s[i];
        uint32_t d;
        if (c >= '0' && c <= '9') d = (uint32_t)(c - '0');
        else if (c >= 'a' && c <= 'f') d = (uint32_t)(c - 'a' + 10);
        else if (c >= 'A' && c <= 'F') d = (uint32_t)(c - 'A' + 10);
        else return 0;
        v = (v << 4) | d;
    }
    *out = (uint32_t)v;
    return 1;
}

/* Reads <runner dir>\konchelga_runtime_hooks.scope.txt once at attach. Missing/unreadable file
 * leaves the built-in station hashes only (the fix scope is never widened to stock stations). */
static void load_scope_file(void)
{
    HANDLE h;
    char buf[4096];
    DWORD n = 0, i;
    wchar_t dir[MAX_PATH];
    wchar_t* slash;
    g_scope_path[0] = 0;
    g_scope_count = 0;
    g_scope_file_present = 0;
    if (!g_log_path[0]) return;
    wcscpy(dir, g_log_path);
    slash = wcsrchr(dir, L'\\');
    if (!slash) return;
    *(slash + 1) = 0;
    _snwprintf(g_scope_path, MAX_PATH - 1, L"%s%s", dir, SCOPE_FILE_NAME);
    g_scope_path[MAX_PATH - 1] = 0;
    h = CreateFileW(g_scope_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                    NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { g_scope_path[0] = 0; return; }
    g_scope_file_present = 1;
    if (ReadFile(h, buf, (DWORD)sizeof(buf) - 1, &n, NULL) && n > 0) {
        buf[n] = 0;
        i = 0;
        while (i < n && g_scope_count < MAX_SCOPE_STATIONS) {
            size_t start, tok_len;
            uint32_t hsh = 0;
            char c = buf[i];
            if (c == '#') { while (i < n && buf[i] != '\n') ++i; continue; }
            if (c == ' ' || c == '\t' || c == '\r' || c == '\n' || c == ',' || c == ';') { ++i; continue; }
            start = (size_t)i;
            while (i < n) {
                char d = buf[i];
                if (d == ' ' || d == '\t' || d == '\r' || d == '\n' || d == ',' || d == ';' || d == '#') break;
                ++i;
            }
            tok_len = (size_t)i - start;
            if (parse_scope_hash(buf + start, tok_len, &hsh) && hsh != 0) {
                uint32_t k;
                int dup = 0;
                for (k = 0; k < g_scope_count; ++k) {
                    if (g_scope_stations[k] == hsh) { dup = 1; break; }
                }
                if (!dup) g_scope_stations[g_scope_count++] = hsh;
            }
        }
    }
    CloseHandle(h);
}

/* v0.15.0: ours = built-in (POSHLAYA MOLLY, MOBLAND, KONCHELGA) + scope-file station hashes. */
static int is_ours_station(uint32_t sh)
{
    uint32_t i;
    if (sh == OUR_STATION || sh == MOBLAND_STATION || sh == KONCHELGA_STATION) return 1;
    for (i = 0; i < g_scope_count; ++i) {
        if (g_scope_stations[i] == sh) return 1;
    }
    return 0;
}

static void mark_ours(unsigned idx, uint32_t hash)
{
    if (hash == OUR_TL || hash == OUR_TRACK1 || hash == OUR_TRACK2 ||
        hash == MOB_TL || hash == MOB_TRACK1 || hash == MOB_TRACK2 || hash == MOB_TRACK3 ||
        is_ours_station(hash))
        ++g_ours[idx];
}

/* v0.15.0: watched stations = ours (built-in + scope file) + Flash FM. */
static int is_watched_station(uint32_t sh)
{
    return is_ours_station(sh) || sh == FLASH_STATION;
}

/* --- v0.5.2: small hex dump + RNG snapshot (cold fields) --- */
static int hexdump_small(char* dst, size_t cap, const void* p, size_t n)
{
    static const char hx[] = "0123456789abcdef";
    unsigned char buf[0x140];
    size_t i;
    if (n > sizeof(buf)) n = sizeof(buf);
    if (cap < n * 2 + 2) return 0;
    if (!p || !safe_read(buf, p, n)) { dst[0] = '?'; dst[1] = 0; return 1; }
    for (i = 0; i < n; ++i) { dst[2*i] = hx[buf[i] >> 4]; dst[2*i+1] = hx[buf[i] & 15]; }
    dst[2*n] = 0;
    return (int)(2 * n);
}

static void rng_snapshot(void* st, uint16_t* a618, uint16_t* a61a)
{
    *a618 = 0; *a61a = 0;
    if (!st) return;
    rd16((const char*)st + 0x618, a618);
    rd16((const char*)st + 0x61a, a61a);
}

static uint64_t VISE_CALL detour0(void* mgr, void* list)
{
    fn2_t orig = (fn2_t)g_orig[0];
    ++g_calls[0];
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
    ++g_calls[1];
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
    ++g_calls[2];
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

/* Session 51: replicate 0x5103030(st) acceptance for the "active" type-1 stream object
 * (scans the station stream vector backwards: [obj+0x90]==1, state==5 or state 2..5 with
 * byte[obj+0x62]==1) and return its category object [obj+0x2f0] + hash + state. */
static void active_stream_cat(void* st, void** out_cat, uint32_t* out_hash, uint32_t* out_state)
{
    void* vec = NULL;
    uint32_t n = 0;
    int i;
    *out_cat = NULL; *out_hash = 0; *out_state = 0;
    if (!st) return;
    if (!rd32((const char*)st + 0x14, &n) || !n || n > 64) return;
    if (!rdptr((const char*)st + 0x18, &vec) || !vec || !readable(vec, (size_t)n * 8)) return;
    for (i = (int)n - 1; i >= 0; --i) {
        void* o = NULL;
        uint32_t t = 0, state = 0;
        uint8_t f62 = 0;
        if (!rdptr((const char*)vec + (size_t)i * 8, &o) || !o) continue;
        if (!rd32((const char*)o + 0x90, &t) || t != 1) continue;
        if (!rd32((const char*)o + 0x54, &state)) continue;
        if (readable((const char*)o + 0x62, 1)) f62 = *(const volatile uint8_t*)((const char*)o + 0x62);
        *out_state = state;
        if (state == 5 || (state >= 2 && state <= 5 && f62 == 1)) {
            void* c = NULL;
            if (rdptr((const char*)o + 0x2f0, &c) && c) {
                *out_cat = c;
                rd32((const char*)c + 8, out_hash);
            }
            return;
        }
    }
}

static uint64_t VISE_CALL detour3(void* a)
{
    fn1_t orig = (fn1_t)g_orig[3];
    ++g_calls[3];
    uint8_t f651 = 0, f64e = 0, f652 = 0;
    if (readable((const char*)a + 0x651, 1)) f651 = *(const volatile uint8_t*)((const char*)a + 0x651);
    if (readable((const char*)a + 0x64E, 1)) f64e = *(const volatile uint8_t*)((const char*)a + 0x64E);
    if (readable((const char*)a + 0x652, 1)) f652 = *(const volatile uint8_t*)((const char*)a + 0x652);
    void* r14 = NULL; uint32_t r14h = 0, r14st = 0;
    uint16_t rb618 = 0, rb61a = 0, ra618 = 0, ra61a = 0;
    active_stream_cat(a, &r14, &r14h, &r14st);
    rng_snapshot(a, &rb618, &rb61a);
    uint64_t r = orig(a);
    rng_snapshot(a, &ra618, &ra61a);
    uint32_t cat = 0, cls = 0, b1 = 0, cnt = 0;
    obj_info((void*)r, &cat, &cls, &b1, &cnt);
    mark_ours(3, station_hash(a)); mark_ours(3, cat);
    if (should_log(3))
        log_linef("%llu\t%lu\tcategory_select\tstation=0x%08x\tflags=%u,%u,%u\tactive_cat=%p\tactive_cat_hash=0x%08x\tactive_state=%u\tresult=0x%08x\tresult_cls=%u\trng_before=0x%04x/0x%04x\trng_after=0x%04x/0x%04x\tret=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), f651, f64e, f652, r14, r14h, r14st, cat, cls, (unsigned)rb618, (unsigned)rb61a, (unsigned)ra618, (unsigned)ra61a, (void*)r);
    return r;
}

static uint64_t VISE_CALL detour4(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[4];
    ++g_calls[4];
    uint32_t prog = 0, cls = 0, b1 = 0, cnt = 0;
    uint16_t rb618 = 0, rb61a = 0, ra618 = 0, ra61a = 0;
    obj_info(b, &prog, &cls, &b1, &cnt);
    rng_snapshot(a, &rb618, &rb61a);
    uint64_t r = orig(a, b, c);
    rng_snapshot(a, &ra618, &ra61a);
    uint32_t mask = scan_targets(c, 64);
    void* outcat = NULL; uint32_t outcat_h = 0, outcat_cls = 0;
    if (rdptr(c, &outcat) && outcat && readable(outcat, 0x10)) {
        rd32((const char*)outcat + 8, &outcat_h);
        outcat_cls = *(const volatile uint8_t*)outcat;
    }
    mark_ours(4, station_hash(a)); mark_ours(4, prog);
    if (should_log(4))
        log_linef("%llu\t%lu\tprogram_select\tstation=0x%08x\tprogram=0x%08x\tprog_cls=%u\tout=%p\tout_cat=0x%08x\tout_cat_cls=%u\tout_hashes_mask=0x%x\trng_before=0x%04x/0x%04x\trng_after=0x%04x/0x%04x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             station_hash(a), prog, cls, c, outcat_h, outcat_cls, mask, (unsigned)rb618, (unsigned)rb61a, (unsigned)ra618, (unsigned)ra61a, (unsigned long long)r);
    return r;
}

static uint64_t VISE_CALL detour5(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[5];
    ++g_calls[5];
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
    ++g_calls[6];
    uint32_t th = 0, cls = 0, b1 = 0, cnt = 0;
    void* tl = NULL;
    /* RE: rcx is a container whose first qword holds the class-17 tracklist pointer. */
    if (!rdptr(a, &tl)) tl = a;
    obj_info(tl, &th, &cls, &b1, &cnt);
    mark_ours(6, th);
    uint64_t r = orig(a, b);
    uint32_t mask = scan_targets(b, 512);
    if (mask & 0x3C4) ++g_ours[6];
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
    ++g_calls[7];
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
    {
        uint32_t sh7 = station_hash(a);
        int want7 = should_log(7);
        mark_ours(7, sh7);
        /* v0.4.2: our station and Flash FM are logged unthrottled (run 16 missed our
         * type=2/type=3 picks because other stations consumed the 250 ms throttle). */
        if (is_watched_station(sh7)) { if (!want7) ++g_logged[7]; want7 = 1; }
        if (want7)
        log_linef("%llu\t%lu\tstream_pick\tstation=0x%08x\ttype=%u\tcat=%p\ttrack=%p\tout20=%p\tout00=%.4f\tw44=0x%04x\tw46=0x%04x\tret=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh7, type, cat, trk, p20, rdf64(b), w44, w46, (void*)r);
    }
    if (type == 2u) {
        uint32_t sht = station_hash(a);
        if (is_watched_station(sht)) {
            char ehex[2 * 0x140 + 2];
            uint16_t r618 = 0, r61a = 0; uint32_t r61c = 0; uint8_t b650 = 0, b655 = 0;
            uint8_t b122 = 0, b123 = 0; uint32_t d128 = 0, d12c = 0, d130 = 0;
            ehex[0] = 0;
            hexdump_small(ehex, sizeof(ehex), b, 0x140);
            rd16((const char*)a + 0x618, &r618);
            rd16((const char*)a + 0x61a, &r61a);
            rd32((const char*)a + 0x61c, &r61c);
            safe_read(&b650, (const char*)a + 0x650, 1);
            safe_read(&b655, (const char*)a + 0x655, 1);
            safe_read(&b122, (const char*)b + 0x122, 1);
            safe_read(&b123, (const char*)b + 0x123, 1);
            rd32((const char*)b + 0x128, &d128);
            rd32((const char*)b + 0x12c, &d12c);
            rd32((const char*)b + 0x130, &d130);
            log_linef("%llu\t%lu\ttype2_entry\tstation=0x%08x\tentry=%p\thex=%s\tret=%p\tb122=%u\tb123=%u\td128=0x%x\td12c=0x%x\td130=0x%x\trng618=0x%04x\trng61a=0x%04x\tst61c=%d\tst650=%u\tst655=%u\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 sht, b, ehex, (void*)r, (unsigned)b122, (unsigned)b123, (unsigned)d128, (unsigned)d12c, (unsigned)d130,
                 (unsigned)r618, (unsigned)r61a, (int)r61c, (unsigned)b650, (unsigned)b655);
        }
    }
    return r;
}

/* ---- v0.8.0 (session 96): watch set for release_eval, filled from every handle sighting ---- */
#define WATCH_SLOTS 128u
typedef struct {
    volatile LONG used;              /* 0 free, 1 writing, 2 ready */
    uint32_t id, pool, slot;
    const void* prov_ptr;
    void* deck;
    ULONGLONG t;
} watch_t;
static watch_t g_watch[WATCH_SLOTS];
/* Implemented below with the v0.7.0 provider-port helpers. */
static int prov_decode(uint64_t h, uint32_t* id, uint32_t* slot, uint32_t* pool);
static void* prov_ptr_from(uint32_t pool, uint32_t slot);

static void watch_add_handle(uint64_t h, void* deck)
{
    uint32_t id = 0, slot = 0, pool = 0;
    ULONGLONG now = GetTickCount64() - g_t0;
    unsigned i, free_i = WATCH_SLOTS;
    if (!prov_decode(h, &id, &slot, &pool)) return;
    for (i = 0; i < WATCH_SLOTS; ++i) {
        if (InterlockedCompareExchange(&g_watch[i].used, 2, 2) != 2) {
            if (free_i == WATCH_SLOTS && InterlockedCompareExchange(&g_watch[i].used, 1, 0) == 0)
                free_i = i;
            continue;
        }
        if (g_watch[i].id == id && g_watch[i].pool == pool && g_watch[i].slot == slot) {
            g_watch[i].t = now;
            if (deck) g_watch[i].deck = deck;
            return;
        }
    }
    if (free_i == WATCH_SLOTS) return;
    g_watch[free_i].id = id;
    g_watch[free_i].pool = pool;
    g_watch[free_i].slot = slot;
    g_watch[free_i].prov_ptr = prov_ptr_from(pool, slot);
    g_watch[free_i].deck = deck;
    g_watch[free_i].t = now;
    InterlockedExchange(&g_watch[free_i].used, 2);
}

static int watch_match(uint32_t id0, uint32_t id1, uint32_t pool, uint32_t slot,
                       const void* a0, void** out_pp, void** out_deck)
{
    unsigned i;
    for (i = 0; i < WATCH_SLOTS; ++i) {
        if (InterlockedCompareExchange(&g_watch[i].used, 2, 2) != 2) continue;
        if ((id0 && id0 == g_watch[i].id) || (id1 && id1 == g_watch[i].id) ||
            (pool == g_watch[i].pool && slot == g_watch[i].slot) ||
            (a0 && a0 == g_watch[i].prov_ptr)) {
            if (out_pp) *out_pp = (void*)g_watch[i].prov_ptr;
            if (out_deck) *out_deck = g_watch[i].deck;
            return 1;
        }
    }
    return 0;
}

/* 0x11b0a90(obj, station, out): init + [vtbl+0xb0](obj, out). Returns al. */
static uint64_t VISE_CALL detour8(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[8];
    ++g_calls[8];
    uint64_t r = orig(a, b, c);
    uint32_t type = 0;
    uint16_t w46 = 0;
    void* cat = NULL; void* trk = NULL; void* p20 = NULL;
    uint64_t h340 = 0, h348 = 0;
    /* v0.8.0: every stream_setup is a provider handle sighting (B1 watch source). */
    safe_read(&h340, (const char*)a + 0x340, 8);
    safe_read(&h348, (const char*)a + 0x348, 8);
    watch_add_handle(h340, a);
    watch_add_handle(h348, a);
    rd32((const char*)c + 8, &type);
    rdptr((const char*)c + 0x10, &cat);
    rdptr((const char*)c + 0x18, &trk);
    rdptr((const char*)c + 0x20, &p20);
    rd16((const char*)c + 0x46, &w46);
    {
        uint32_t sh8 = station_hash(b);
        int want8 = should_log(8);
        mark_ours(8, sh8);
        /* v0.7.0 (session 95): the v0.6.0 f88 write (obj+0x88 = 0) is REVERTED. D46: the f88
         * predicate branch of state5_eval is dead (slot+0x348 is always the empty sentinel);
         * the plugin is 100% read-only again. */
        if (is_watched_station(sh8)) { if (!want8) ++g_logged[8]; want8 = 1; }
        if (want8)
        log_linef("%llu\t%lu\tstream_setup\tobj=%p\tstation=0x%08x\ttype=%u\tcat=%p\ttrack=%p\tout20=%p\tout00=%.4f\tw46=0x%04x\tret=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, sh8, type, cat, trk, p20, rdf64(c), w46, (unsigned long long)r);
    }
    return r;
}

/* 0x1cb9c0(station, entry): category availability (class check -> wrapper lookup by category
 * hash -> 0x93560). entry = {category object ptr, store ptr}. Logged for our station and
 * Flash FM only (no throttle: cold path, ~6 entries per category_select). */
/* v0.4.1: category_avail is called ~6 times per category_select (4-8 times per second for
 * our station), so log a (station, category) answer only when it changes or every 3 s.
 * Run 15 showed that logging every call made the game hitch (797 hitches vs 160 in run 14). */
static uint32_t g_avail_calls = 0;
static struct { uint32_t station; void* cat; uint32_t ret; ULONGLONG t; } g_avail_cache[48];

static int avail_should_log(uint32_t sh, void* cat, uint32_t ret)
{
    ULONGLONG now = GetTickCount64();
    int i, free_i = -1;
    ++g_avail_calls;
    for (i = 0; i < 48; ++i) {
        if (g_avail_cache[i].station == 0) { if (free_i < 0) free_i = i; continue; }
        if (g_avail_cache[i].station == sh && g_avail_cache[i].cat == cat) {
            if (g_avail_cache[i].ret != ret || now - g_avail_cache[i].t >= 3000ull) {
                g_avail_cache[i].ret = ret; g_avail_cache[i].t = now;
                return 1;
            }
            return 0;
        }
    }
    if (free_i >= 0) {
        g_avail_cache[free_i].station = sh; g_avail_cache[free_i].cat = cat;
        g_avail_cache[free_i].ret = ret; g_avail_cache[free_i].t = now;
        return 1;
    }
    return 0;
}

static uint64_t VISE_CALL detour9(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[9];
    ++g_calls[9];
    uint32_t sh = station_hash(a);
    uint64_t r = orig(a, b);
    if (is_watched_station(sh)) {
        void* cat = NULL; uint32_t ch = 0; uint8_t cls = 0;
        if (rdptr(b, &cat) && cat && readable(cat, 0x10)) {
            cls = *(const volatile uint8_t*)cat;
            rd32((const char*)cat + 8, &ch);
        }
        if (avail_should_log(sh, cat, (uint32_t)(r & 0xFF))) {
            log_linef("%llu\t%lu\tcategory_avail\tstation=0x%08x\tcat=%p\tcat_hash=0x%08x\tcat_cls=%u\tret=%u\tcalls=%u\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 sh, cat, ch, (unsigned)cls, (unsigned)(r & 0xFF), (unsigned)g_avail_calls);
        }
    }
    return r;
}

/* 0x1cb630(station, program, out_list): builds the weighted category list of a class-31 program.
 * program: byte +5 = entry count, +8 = program id (0x00200000|row). out_list: +0 capacity,
 * +4 count, +8 array; entry stride 0x18: [0]=category ptr, [8]=store, +0x10/+0x14 weights. */
static uint64_t VISE_CALL detour10(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[10];
    ++g_calls[10];
    uint32_t sh = station_hash(a);
    uint32_t ph = 0, pcls = 0, pb1 = 0, pcnt = 0, ecnt = 0;
    uint8_t nent = 0;
    obj_info(b, &ph, &pcls, &pb1, &pcnt);
    if (readable((const char*)b + 5, 1)) nent = *(const volatile uint8_t*)((const char*)b + 5);
    uint64_t r = orig(a, b, c);
    if (is_watched_station(sh) && should_log(10)) {
        char buf[900];
        int n = 0, i;
        void* arr = NULL;
        rd32((const char*)c + 4, &ecnt);
        n += _snprintf(buf + n, sizeof(buf) - (size_t)n,
             "%llu\t%lu\tweighted_list\tstation=0x%08x\tprog=0x%08x\tprog_entries=%u\tlist_count=%u\tentries=",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh, ph, (unsigned)nent, ecnt);
        {
            uint16_t r618 = 0, r61a = 0; rng_snapshot(a, &r618, &r61a);
            n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "\trng=0x%04x/0x%04x", (unsigned)r618, (unsigned)r61a);
        }
        if (rdptr((const char*)c + 8, &arr) && arr && ecnt && ecnt <= 64 && readable(arr, (size_t)ecnt * 0x18)) {
            for (i = 0; i < (int)ecnt && i < 10; i++) {
                const char* e = (const char*)arr + (size_t)i * 0x18;
                void* cat = NULL; uint32_t ch = 0; float w10 = 0.0f, w14 = 0.0f;
                if (rdptr(e, &cat) && cat) rd32((const char*)cat + 8, &ch);
                if (readable(e + 0x10, 8)) {
                    w10 = *(const volatile float*)(e + 0x10);
                    w14 = *(const volatile float*)(e + 0x14);
                }
                n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "%s[%d cat=0x%08x w=%.4f/%.4f]",
                               i ? ";" : "", i, ch, (double)w10, (double)w14);
                if (n > (int)sizeof(buf) - 120) break;
            }
        }
        n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "\n");
        if (n > 0) append_line(buf);
    }
    return r;
}

/* 0x1140970(station, out, category, entries): weighted track selection inside a wrapper.
 * out = {track ptr, category ptr, dword flags}; entries: +4 count, +8 array (0x18 bytes each).
 * Logged for our station and Flash FM only, throttled by should_log. */
static uint64_t VISE_CALL detour11(void* a, void* b, void* c, void* d)
{
    fn4_t orig = (fn4_t)g_orig[11];
    ++g_calls[11];
    uint64_t r = orig(a, b, c, d);
    uint32_t sh = station_hash(a);
    if (is_watched_station(sh)) {
        void* trk = NULL; void* cat2 = NULL; uint32_t ecnt = 0, rcnt = 0;
        static uint32_t last_entries = 0xFFFFFFFFu;
        static ULONGLONG last_t11 = 0;
        ULONGLONG now11 = GetTickCount64();
        rdptr(b, &trk); rdptr((const char*)b + 8, &cat2);
        rd32((const char*)d + 4, &ecnt);
        if (c && readable(c, 0x10)) rd32((const char*)c + 8, &rcnt);
        /* v0.5.3: hot idle loop (entries=0 x38/s) logged only on change or every 2 s */
        if (ecnt != last_entries || now11 - last_t11 >= 2000ull) {
            last_entries = ecnt; last_t11 = now11;
            ++g_logged[11];
            log_linef("%llu\t%lu\ttrack_select\tstation=0x%08x\tcat=0x%08x\tentries=%u\ttrack=%p\tout_cat=%p\tret=0x%llx\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 sh, rcnt, ecnt, trk, cat2, (unsigned long long)r);
        }
    }
    return r;
}


/* --- v0.5.1: obj -> station-hash cache (cheap revalidation, one read per call) --- */
#define OBJHASH_SLOTS 512u
typedef struct { const void* obj; void* st; uint32_t hash; } objhash_t;
static objhash_t g_objhash[OBJHASH_SLOTS];

static uint32_t st_hash_cached(const void* obj)
{
    unsigned idx;
    void* st = NULL;
    uint32_t h = 0;
    if (!obj) return 0;
    idx = (unsigned)(((uintptr_t)obj >> 5) & (OBJHASH_SLOTS - 1u));
    if (!rdptr((const char*)obj + 0x78, &st) || !st) return 0;
    if (g_objhash[idx].obj == obj && g_objhash[idx].st == st) return g_objhash[idx].hash;
    h = station_hash(st);
    g_objhash[idx].obj = obj; g_objhash[idx].st = st; g_objhash[idx].hash = h;
    return h;
}

/* --- v0.5.1: periodic call/log counters (one line per 10 s) --- */
static ULONGLONG g_stats_last = 0;
static void maybe_stats(void)
{
    ULONGLONG now = GetTickCount64();
    unsigned i;
    char buf[1024];
    int n = 0;
    if (now - g_stats_last < 10000ull) return;
    g_stats_last = now;
    n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "%llu\t0\tstats", (unsigned long long)(now - g_t0));
    for (i = 0; i < HOOK_COUNT && n < (int)sizeof(buf) - 64; ++i)
        n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "\t%s=%llu/%llu", kName[i],
                       (unsigned long long)g_calls[i], (unsigned long long)g_logged[i]);
    n += _snprintf(buf + n, sizeof(buf) - (size_t)n, "\n");
    if (n > 0) append_line(buf);
}

static int hex16(char* out, size_t cap, const void* p)
{
    static const char hx[] = "0123456789abcdef";
    unsigned char b[16];
    size_t i;
    if (cap < 33) return 0;
    if (!p || !safe_read(b, p, 16)) { memcpy(out, "unreadable", 11); return 11; }
    for (i = 0; i < 16; ++i) { out[2*i] = hx[b[i] >> 4]; out[2*i+1] = hx[b[i] & 15]; }
    out[32] = 0;
    return 32;
}

/* ---- Session 67 (v0.5.5): read-only deck-field dump inside the EXISTING kill detour ----
 * No new hooks (16/16). Purpose: pinpoint which of the five ret-2 branches in 0x245BA80 fires
 * for our chain (entry 0). Real signature (0x80EC82): 0x245BA80(obj, edx=[[obj+0x2F8]+0xC],
 * r8=&obj+0x340, r9=[obj+0x318], double, u32, u32, &obj+0x9C).
 * NOTE (correction to the TZ): r9 = [obj+0x318] (NOT obj+0x340), so branch 2 tests
 * [[obj+0x318]+0x48], not [obj+0x388]. Both are logged (r9_48 and d388).
 * Registry probe (pure reads, no calls): 0x4E66270(id) -> store[bits 20..23] = qword[0x764E3A0+idx*8];
 * store+0x60 word = group count, store+0x58 = groups (0xF8 each); group = id>>24; byte[g+0xF1] = flag;
 * dword[g+0x94] = count; qword[g+0x98] = 10-byte records; index = id & 0x7FFFF.
 * Also probes stock id 97082 (2_PHONES, works in run 24) as an in-run reference. */
#define ID_REG_STORES_RVA 0x764E3A0ull
static void registry_probe_id(uint32_t id, char* out, size_t cap)
{
    void* store = NULL;
    void* groups = NULL;
    void* arr = NULL;
    uint32_t sidx = (id >> 20) & 0xFu;
    uint32_t group = id >> 24;
    uint32_t idx = id & 0x7FFFFu;
    uint16_t gcount = 0;
    uint32_t cnt = 0;
    uint8_t flag = 0;
    char rec[32];
    rec[0] = 0;
    if (sidx <= 9u && g_base) {
        const char* slot = (const char*)(uintptr_t)(g_base + ID_REG_STORES_RVA) + (size_t)sidx * 8u;
        if (rdptr(slot, &store) && store) {
            rd16((const char*)store + 0x60, &gcount);
            rdptr((const char*)store + 0x58, &groups);
            if (groups && group < (uint32_t)gcount) {
                const char* g = (const char*)groups + (size_t)group * 0xF8u;
                safe_read(&flag, g + 0xF1, 1);
                rd32(g + 0x94, &cnt);
                rdptr(g + 0x98, &arr);
                if (arr && idx < cnt)
                    hexdump_small(rec, sizeof(rec), (const char*)arr + (size_t)idx * 10u, 10);
            }
        }
    }
    _snprintf(out, cap, "store%u=%p groups=%u gptr=%p flag=%u cnt=%u arr=%p rec=%s",
              (unsigned)sidx, store, (unsigned)gcount, groups, (unsigned)flag, (unsigned)cnt, arr,
              rec[0] ? rec : "-");
    out[cap - 1] = 0;
}

static void dump_deck_fields(void* obj, uint32_t sh, uint32_t reason)
{
    char hex[2 * 0xB0 + 1];
    char reg_ours[320];
    char reg_ref[320];
    void* p2f0 = NULL;
    void* p2f8 = NULL;
    void* p318 = NULL;
    void* p330 = NULL;
    void* p340 = NULL;
    void* p348 = NULL;
    void* r9_48 = NULL;
    uint32_t id = 0, d9c = 0, d388 = 0, d94 = 0, d318_48 = 0, d2f8_0 = 0, d2f8_8 = 0, state = 0;
    uint16_t h = 0;
    uint64_t caller = (uint64_t)(uintptr_t)_ReturnAddress() - g_base;
    reg_ours[0] = 0;
    reg_ref[0] = 0;
    hex[0] = 0;
    hexdump_small(hex, sizeof(hex), (const char*)obj + 0x2F0, 0xB0);
    rdptr((const char*)obj + 0x2F0, &p2f0);
    rdptr((const char*)obj + 0x2F8, &p2f8);
    if (p2f8) {
        rd32((const char*)p2f8 + 0xC, &id);
        rd32((const char*)p2f8 + 0x0, &d2f8_0);
        rd32((const char*)p2f8 + 0x8, &d2f8_8);
    }
    rdptr((const char*)obj + 0x318, &p318);
    if (p318) {
        rdptr((const char*)p318 + 0x48, &r9_48);
        rd32((const char*)p318 + 0x48, &d318_48);
    }
    rdptr((const char*)obj + 0x330, &p330);
    rdptr((const char*)obj + 0x340, &p340);
    rdptr((const char*)obj + 0x348, &p348);
    rd32((const char*)obj + 0x388, &d388);
    rd32((const char*)obj + 0x9C, &d9c);
    rd32((const char*)obj + 0x94, &d94);
    rd16((const char*)obj + 0x50, &h);
    rd32((const char*)obj + 0x54, &state);
    if (id) {
        registry_probe_id(id, reg_ours, sizeof(reg_ours));
        registry_probe_id(97082u, reg_ref, sizeof(reg_ref));
    }
    log_linef("%llu\t%lu\tkill_fields\tobj=%p\tstation=0x%08x\treason=%u\tcaller=0x%llx\thandle=0x%04x\tstate=%u"
              "\tp2f0=%p\tp2f8=%p\tid_2f8_0c=%u(0x%08x)\td2f8_0=0x%08x\td2f8_8=0x%08x\tp318=%p\tr9_48=%p\td318_48=0x%08x"
              "\tp330=%p\tp340=%p\tp348=%p\td388=0x%08x\td9c=0x%08x\td94=%u\n",
              (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
              obj, sh, reason, (unsigned long long)caller, (unsigned)h, state,
              p2f0, p2f8, (unsigned)id, id, d2f8_0, d2f8_8, p318, r9_48, d318_48,
              p330, p340, p348, d388, d9c, (unsigned)d94);
    log_linef("%llu\t%lu\tkill_hex\tobj=%p\tstation=0x%08x\treason=%u\thex2f0=%s\tidreg_ours=[%s]\tidreg_ref97082=[%s]\n",
              (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
              obj, sh, reason, hex, reg_ours, reg_ref);
}

/* ---- Session 57/59: class-32 rejection path (read-only, low frequency, v0.5.1 fast path) ---- */
/* 0x127320(obj, reason): kill - state=6, reason stored at +0x58. */
static uint64_t VISE_CALL detour12(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[12];
    uint64_t r = orig(a, b);
    uint32_t reason = (uint32_t)(uintptr_t)b;
    uint32_t sh, state = 0, r58 = 0;
    uint16_t h = 0;
    uint64_t h340 = 0, h348 = 0;
    ++g_calls[12];
    sh = st_hash_cached(a);
    /* v0.8.0: kill_fields is another watch source (the handle may die before release). */
    safe_read(&h340, (const char*)a + 0x340, 8);
    safe_read(&h348, (const char*)a + 0x348, 8);
    watch_add_handle(h340, a);
    watch_add_handle(h348, a);
    if (is_watched_station(sh) || (reason != 7u && should_log(12))) {
        uint64_t caller = (uint64_t)(uintptr_t)_ReturnAddress() - g_base;
        rd16((const char*)a + 0x50, &h);
        rd32((const char*)a + 0x54, &state);
        rd32((const char*)a + 0x58, &r58);
        ++g_logged[12];
        log_linef("%llu\t%lu\tkill\tobj=%p\tstation=0x%08x\treason=%u\tcaller=0x%llx\thandle=0x%04x\tstate=%u\tr58=0x%08x\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, sh, reason, (unsigned long long)caller, (unsigned)h, (unsigned)state, (unsigned)r58);
    }
    /* v0.5.5: deck fields for our station and Flash FM, reason 2 (fail) and 7 (normal end). */
    if (is_watched_station(sh) && (reason == 2u || reason == 7u)) {
        static ULONGLONG last_df = 0;
        static unsigned n_df = 0;
        ULONGLONG now = GetTickCount64();
        if (n_df < 24u || now - last_df >= 1000ull) {
            ++n_df; last_df = now;
            dump_deck_fields(a, sh, reason);
        }
    }
    maybe_stats();
    return r;
}

/* ---- v0.7.0 (session 95): read-only before/after snapshot in detour13 (state5_eval) ---- */
#define PROV_WATCH_MAX 64u
static uint32_t g_prov_watch[PROV_WATCH_MAX];
static volatile LONG g_prov_watch_n = 0;

static void prov_watch_add(uint32_t id)
{
    LONG n, i;
    if (!id) return;
    n = g_prov_watch_n;
    if (n < 0) n = 0;
    if (n > (LONG)PROV_WATCH_MAX) n = (LONG)PROV_WATCH_MAX;
    for (i = 0; i < n; ++i) if (g_prov_watch[i] == id) return;
    if (n >= (LONG)PROV_WATCH_MAX) return;
    g_prov_watch[n] = id;
    InterlockedCompareExchange(&g_prov_watch_n, n + 1, n);
}

static int prov_watch_has(uint32_t id)
{
    LONG n = g_prov_watch_n, i;
    if (!id) return 0;
    if (n > (LONG)PROV_WATCH_MAX) n = (LONG)PROV_WATCH_MAX;
    for (i = 0; i < n; ++i) if (g_prov_watch[i] == id) return 1;
    return 0;
}

/* Packed handle: {u32 id; u16 slot (0..10); u8 pool (low nibble) | alt<<4}. 0 = empty/invalid. */
static int prov_decode(uint64_t h, uint32_t* id, uint32_t* slot, uint32_t* pool)
{
    uint32_t i0 = (uint32_t)(h & 0xFFFFFFFFu);
    uint32_t sl = (uint32_t)((h >> 32) & 0x7FFu);
    uint32_t pl = (uint32_t)((h >> 48) & 0xFu);
    if (id) *id = i0;
    if (slot) *slot = sl;
    if (pool) *pool = pl;
    if (i0 == 0 || pl == 0xFu || sl == 0x7FFu) return 0;
    return 1;
}

/* Read-only port of FUN_144da31b0: resolve handle -> provider ptr via the pool id table.
 * status: 0 = empty/invalid handle, 1 = resolved, 2 = handle decodes but table id != handle id (stale). */
static int prov_resolve(uint64_t h, void** out_ptr, uint32_t* out_tbl, uint32_t* out_slot, uint32_t* out_pool)
{
    uint32_t id = 0, slot = 0, pool = 0, stride = 0, tbl = 0;
    void* pools = NULL; void* base = NULL;
    if (out_ptr) *out_ptr = NULL;
    if (out_tbl) *out_tbl = 0;
    if (!prov_decode(h, &id, &slot, &pool)) return 0;
    if (slot >= 0x300u) return 0;
    if (out_slot) *out_slot = slot;
    if (out_pool) *out_pool = pool;
    if (!rdptr((const void*)(g_base + 0xAB73AA0ull), &pools) || !pools) return 0;
    rd32((const void*)(g_base + 0xAB73A88ull), &stride);
    if (!stride) return 0;
    {
        const char* pb = (const char*)pools + (size_t)pool * 0x8AD0u;
        uint32_t alt = (uint32_t)((h >> 48) & 0x10u);
        rd32(pb + (alt ? 0x7608u : 0x6208u) + (size_t)slot * 4u, &tbl);
        rdptr(pb + 0x8AB8u, &base);
    }
    if (out_tbl) *out_tbl = tbl;
    if (!base) return 2;
    if (tbl != id) return 2;
    if (out_ptr) *out_ptr = (void*)((const char*)base + (size_t)slot * (size_t)stride);
    return 1;
}

/* Address of a provider object by pool/slot, without touching the game's id table. */
static void* prov_ptr_from(uint32_t pool, uint32_t slot)
{
    void* pools = NULL; void* base = NULL; uint32_t stride = 0;
    if (slot >= 0x300u) return NULL;
    if (!rdptr((const void*)(g_base + 0xAB73AA0ull), &pools) || !pools) return NULL;
    rd32((const void*)(g_base + 0xAB73A88ull), &stride);
    if (!stride) return NULL;
    if (!rdptr((const char*)pools + (size_t)(pool & 0xFu) * 0x8AD0u + 0x8AB8u, &base) || !base) return NULL;
    return (void*)((const char*)base + (size_t)slot * (size_t)stride);
}

typedef struct {
    uint32_t f94, state, sect_count, flag3a0, d388;
    int32_t  st61c;
    uint64_t h340, h348;
    void*    p328;
    float    f328_18;
    double   d350, out00, f88;
    uint16_t handle;
    uint8_t  st650, st655;
    uint8_t  prov[0x40];   /* head of provider pool slot; read-only */
    int      prov_read;
    uint32_t prov_st, prov_id, prov_tbl;
} deck_snap_t;

static void snap_deck(void* obj, deck_snap_t* s)
{
    void* st = NULL; void* p328 = NULL; uint32_t v = 0;
    memset(s, 0, sizeof(*s));
    if (!obj) return;
    rd32((const char*)obj + 0x94,  &s->f94);
    rd32((const char*)obj + 0x54,  &s->state);
    rd32((const char*)obj + 0xAC,  &s->sect_count);
    rd32((const char*)obj + 0x3A0, &s->flag3a0);
    rd32((const char*)obj + 0x388, &s->d388);
    rd16((const char*)obj + 0x50,  &s->handle);
    safe_read(&s->h340, (const char*)obj + 0x340, 8);
    safe_read(&s->h348, (const char*)obj + 0x348, 8);
    if (rdptr((const char*)obj + 0x328, &p328) && p328) {
        s->p328 = p328;
        safe_read(&s->f328_18, (const char*)p328 + 0x18, 4);
    }
    s->d350  = rdf64((const char*)obj + 0x350);
    s->out00 = rdf64((const char*)obj + 0x80);
    s->f88   = rdf64((const char*)obj + 0x88);
    if (rdptr((const char*)obj + 0x78, &st) && st) {
        rd32((const char*)st + 0x61C, &v); s->st61c = (int32_t)v;
        safe_read(&s->st650, (const char*)st + 0x650, 1);
        safe_read(&s->st655, (const char*)st + 0x655, 1);
    }
    {
        void* pp = NULL; uint32_t tbl = 0, slot = 0, pool = 0;
        int stt = prov_resolve(s->h340, &pp, &tbl, &slot, &pool);
        s->prov_st = (uint32_t)stt;
        s->prov_tbl = tbl;
        s->prov_id = (uint32_t)(s->h340 & 0xFFFFFFFFu);
        if (stt == 1 && pp) {
            if (safe_read(s->prov, pp, sizeof(s->prov))) s->prov_read = 1;
        }
    }
}

/* First 3 evals of each deck are always logged (small LRU keyed by obj). */
#define EVAL_DECK_SLOTS 16u
static struct { void* obj; uint32_t n; } g_eval_seen[EVAL_DECK_SLOTS];
static uint32_t eval_seen_bump(void* obj)
{
    uint32_t i;
    if (!obj) return 99u;
    for (i = 0; i < EVAL_DECK_SLOTS; ++i) {
        if (g_eval_seen[i].obj == obj) { if (g_eval_seen[i].n < 1000u) g_eval_seen[i].n++; return g_eval_seen[i].n; }
    }
    for (i = 0; i < EVAL_DECK_SLOTS; ++i) {
        if (g_eval_seen[i].obj == NULL) { g_eval_seen[i].obj = obj; g_eval_seen[i].n = 1u; return 1u; }
    }
    g_eval_seen[0].obj = obj; g_eval_seen[0].n = 1u; return 1u;
}

/* 0x126f60(obj): state-5 evaluator (returns 0 keep, 1 -> kill(7), 2 -> kill(5)). */
static uint64_t VISE_CALL detour13(void* a)
{
    fn1_t orig = (fn1_t)g_orig[13];
    uint32_t sh;
    deck_snap_t b = {0}, a2 = {0};
    int snap = 0;
    uint32_t nth = 99u;
    ++g_calls[13];
    sh = st_hash_cached(a);
    if (is_watched_station(sh)) {
        snap_deck(a, &b);
        nth = eval_seen_bump(a);
        snap = 1;
        /* v0.8.0: fill the watch from BOTH pre- and post-snapshot handles. */
        watch_add_handle(b.h340, a);
        watch_add_handle(b.h348, a);
    }
    /* v0.14.0 (session 123) FIX: early history commit for our stations only. Replicates the
     * engine's own stream+0x3ab==1 (talk-category whitelist) path of 0x126f60: at state-5 entry
     * with a pending history node and +0x3ab==0, commit under the stream guard before the
     * next-slot pre-pick (16-265 ms later) can read the stale ring head. KONCHELGA_NO_FIX=1
     * disables it (plugin stays a pure reader). Stock stations / Flash FM are never touched.
     * v0.15.0: scope = is_ours_station(sh): OUR | MOBLAND | KONCHELGA | scope-file hashes. */
    if (snap && g_fix_enabled && is_ours_station(sh) &&
        g_fix_commit_fn && g_fix_lock_fn && g_fix_unlock_fn) {
        uint32_t st54 = 0, stype = 0, f3ab = 0, cat_h = 0, trk_h = 0, ring_b = 0, ring_a = 0, d9c0 = 0;
        uint64_t p308 = 0, p310 = 0;
        void* cat = NULL; void* trk = NULL; void* T = NULL;
        rd32((const char*)a + 0x54, &st54);
        rd32((const char*)a + 0x90, &stype);
        safe_read(&f3ab, (const char*)a + 0x3ab, 1);
        p308 = *(const volatile uint64_t*)((const char*)a + 0x308);
        p310 = *(const volatile uint64_t*)((const char*)a + 0x310);
        if (st54 == 5u && stype == 1u && f3ab == 0u && (p308 != 0 || p310 != 0)) {
            uint64_t q308 = 0, q310 = 0;
            uint32_t f94_0 = 0;
            rdptr((const char*)a + 0x2f0, &cat);
            rdptr((const char*)a + 0x2f8, &trk);
            if (cat) rd32((const char*)cat + 8, &cat_h);
            if (trk) rd32((const char*)trk + 8, &trk_h);
            /* type-3 companion streams carry the current stream pointer as "track"; never commit them */
            if (cat_h != 0x2BE42A81u) goto fix_done;
            rd32((const char*)a + 0x94, &f94_0);
            rd32((const char*)a + 0x9c, &d9c0);
            rdptr((const char*)a + 0x78, &T);
            ring_b = track_hash(hist_ring_track(hist_lookup(T, cat_h)));
            g_fix_lock_fn((char*)a + 0x2d0);
            g_fix_commit_fn(a);
            g_fix_unlock_fn((char*)a + 0x2d0);
            ring_a = track_hash(hist_ring_track(hist_lookup(T, cat_h)));
            q308 = *(const volatile uint64_t*)((const char*)a + 0x308);
            q310 = *(const volatile uint64_t*)((const char*)a + 0x310);
            ++g_fix_commits;
            log_linef("%llu\t%lu\tfix_commit\tobj=%p\tstation=0x%08x\tstate=%u\ttype=%u\tf3ab=%u\tp308=0x%llx\tp310=0x%llx\tp308_after=0x%llx\tp310_after=0x%llx\tcat_h=0x%08x\ttrk_h=0x%08x\tringT=0x%08x->0x%08x\tf94=%u\td9c=0x%08x\tst61c=%d\tout00=%.4f\tf88=%.4f\td350=%.4f\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 a, sh, (unsigned)st54, (unsigned)stype, (unsigned)f3ab, (unsigned long long)p308, (unsigned long long)p310,
                 (unsigned long long)q308, (unsigned long long)q310, cat_h, trk_h, ring_b, ring_a,
                 (unsigned)f94_0, d9c0, (int)b.st61c, b.out00, b.f88, b.d350);
        }
        fix_done: ;
    }
    {
        uint64_t r = orig(a);
        if (!snap) {
            if (r != 0 && should_log(13)) {
                ++g_logged[13];
                log_linef("%llu\t%lu\tstate5_eval\tobj=%p\tstation=0x%08x\tret=0x%llx\tother=1\n",
                     (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                     a, sh, (unsigned long long)r);
            }
            return r;
        }
        snap_deck(a, &a2);
        {
            uint32_t id = 0;
            if (prov_decode(b.h340, &id, NULL, NULL)) prov_watch_add(id);
            if (prov_decode(b.h348, &id, NULL, NULL)) prov_watch_add(id);
            watch_add_handle(a2.h340, a);
            watch_add_handle(a2.h348, a);
        }
        if (r != 0 || b.f94 != a2.f94 || b.h340 != a2.h340 || b.h348 != a2.h348 ||
            b.st61c != a2.st61c || b.state != a2.state || nth <= 3u) {
            char hb[2 * 0x40 + 4], ha[2 * 0x40 + 4];
            hb[0] = 0; ha[0] = 0;
            if (b.prov_read) hexdump_small(hb, sizeof(hb), b.prov, sizeof(b.prov));
            if (a2.prov_read) hexdump_small(ha, sizeof(ha), a2.prov, sizeof(a2.prov));
            ++g_logged[13];
            log_linef("%llu\t%lu\tstate5_delta\tobj=%p\tstation=0x%08x\tret=0x%llx\tf94=%u->%u\th340=%016llx->%016llx\th348=%016llx->%016llx\tst61c=%d->%d\tstate=%u->%u\tsect=%u\tflag3a0=0x%08x\td388=0x%08x\tp328=%p\tf328_18=%.4f\td350=%.4f\tout00=%.4f\tf88=%.4f\tprov_before=%s\tprov_after=%s\tprov_st=%u->%u\tprov_id=0x%08x\tprov_tbl=0x%08x->0x%08x\tst650=%u->%u\tst655=%u->%u\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 a, sh, (unsigned long long)r, (unsigned)b.f94, (unsigned)a2.f94,
                 (unsigned long long)b.h340, (unsigned long long)a2.h340,
                 (unsigned long long)b.h348, (unsigned long long)a2.h348,
                 (int)b.st61c, (int)a2.st61c, (unsigned)b.state, (unsigned)a2.state,
                 (unsigned)b.sect_count, (unsigned)b.flag3a0, (unsigned)b.d388,
                 b.p328, (double)b.f328_18, b.d350, b.out00, b.f88, hb, ha,
                 (unsigned)b.prov_st, (unsigned)a2.prov_st, (unsigned)b.prov_id,
                 (unsigned)b.prov_tbl, (unsigned)a2.prov_tbl,
                 (unsigned)b.st650, (unsigned)a2.st650, (unsigned)b.st655, (unsigned)a2.st655);
        }
        if (r != 0 || should_log(13)) {
            void* st = NULL; void* p340 = NULL; void* p348 = NULL;
            uint32_t f94 = 0, st61c = 0, state = 0;
            uint16_t h = 0;
            uint8_t st650 = 0;
            char raw340[40];
            raw340[0] = 0;
            rdptr((const char*)a + 0x78, &st);
            if (st) {
                rd32((const char*)st + 0x61c, &st61c);
                safe_read(&st650, (const char*)st + 0x650, 1);
            }
            rd32((const char*)a + 0x94, &f94);
            rdptr((const char*)a + 0x340, &p340);
            rdptr((const char*)a + 0x348, &p348);
            rd16((const char*)a + 0x50, &h);
            rd32((const char*)a + 0x54, &state);
            hex16(raw340, sizeof(raw340), (const char*)a + 0x340);
            ++g_logged[13];
            log_linef("%llu\t%lu\tstate5_eval\tobj=%p\tstation=0x%08x\tret=0x%llx\tf94=%u\tp340=%p\tp348=%p\traw340=%s\tst61c=%d\tst650=%u\thandle=0x%04x\tstate=%u\td350=%.4f\tout00=%.4f\tf88=%.4f\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 a, sh, (unsigned long long)r, (unsigned)f94, p340, p348, raw340, (int)st61c, (unsigned)st650,
                 (unsigned)h, (unsigned)state, rdf64((const char*)a + 0x350), rdf64((const char*)a + 0x80),
                 rdf64((const char*)a + 0x88));
        }
        maybe_stats();
        return r;
    }
}

/* 0x4dde700(provider, pool): provider pool-slot free (clears id tables 0x6208/0x7608, returns slot
 * to the free list). v0.8.0 release_eval v2:
 *  - watch by {id0, id1, pool, slot, a0==prov_ptr}; watch is filled from all handle sightings;
 *  - every pool=5 release is logged unthrottled (music pool), plus all in-watch releases;
 *  - provider/status bytes are read BEFORE orig only (after orig the object may be freed);
 *  - after orig only the two id tables are re-read. */
static uint64_t VISE_CALL detour16(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[16];
    uint32_t pool = (uint32_t)(uintptr_t)b;
    void* pools = NULL; void* base = NULL; void* db = NULL;
    uint32_t stride = 0, id0 = 0, id1 = 0, slot = 0, in_watch = 0;
    uint32_t vtbl_lo = 0, p7e = 0, pfe = 0, d618 = 0;
    uint16_t pd4 = 0, d630 = 0;
    uint8_t d63a = 0;
    void* pp = NULL; void* deck = NULL;
    int valid = 0;
    ++g_calls[16];
    rdptr((const void*)(g_base + 0xAB73AA0ull), &pools);
    rd32((const void*)(g_base + 0xAB73A88ull), &stride);
    if (pools && a && stride) {
        const char* pb = (const char*)pools + (size_t)(pool & 0xFu) * 0x8AD0u;
        rdptr(pb + 0x8AB8u, &base);
        if (base && (const char*)a >= (const char*)base) {
            uint64_t off = (uint64_t)((const char*)a - (const char*)base);
            slot = (uint32_t)(off / (uint64_t)stride);
            if (slot < 0x300u) {
                valid = 1;
                rd32(pb + 0x6208u + (size_t)slot * 4u, &id0);
                rd32(pb + 0x7608u + (size_t)slot * 4u, &id1);
                rdptr(pb + 0x8AC0u, &db);
            }
        }
    }
    /* All speculative reads happen here, before the destructor. */
    safe_read(&vtbl_lo, a, 4);
    safe_read(&p7e, (const char*)a + 0x7E, 1);
    safe_read(&pd4, (const char*)a + 0xD4, 2);
    safe_read(&pfe, (const char*)a + 0xFE, 1);
    if (db) {
        const char* d = (const char*)db + (size_t)slot * (size_t)stride;
        rd32(d + 0x618, &d618);
        rd16(d + 0x630, &d630);
        safe_read(&d63a, d + 0x63A, 1);
    }
    in_watch = watch_match(id0, id1, pool, slot, a, &pp, &deck);
    {
        uint64_t r = orig(a, b);
        if (in_watch || (pool & 0xFu) == 5u || should_log(16)) {
            uint32_t id0a = 0, id1a = 0;
            if (valid && pools) {
                const char* pb = (const char*)pools + (size_t)(pool & 0xFu) * 0x8AD0u;
                rd32(pb + 0x6208u + (size_t)slot * 4u, &id0a);
                rd32(pb + 0x7608u + (size_t)slot * 4u, &id1a);
            }
            ++g_logged[16];
            log_linef("%llu\t%lu\trelease_eval\tfn=0x4dde700\tcaller=0x%llx\ta0=%p\tpool=%u\tslot=%u\tprov_ptr=%p\tdeck=%p\tid_tbl=0x%08x\tid_alt=0x%08x\tid_tbl_after=0x%08x\tid_alt_after=0x%08x\twatch=%u\tvtbl=0x%08x\tp7e=0x%02x\tpd4=0x%04x\tpfe=0x%02x\td618=0x%08x\td63a=0x%02x\td630=0x%04x\tret=0x%llx\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base),
                 a, (unsigned)pool, (unsigned)slot, pp, deck, (unsigned)id0, (unsigned)id1,
                 (unsigned)id0a, (unsigned)id1a, (unsigned)in_watch, (unsigned)vtbl_lo,
                 (unsigned)p7e, (unsigned)pd4, (unsigned)pfe, (unsigned)d618,
                 (unsigned)d63a, (unsigned)d630, (unsigned long long)r);
        }
        maybe_stats();
        return r;
    }
}

/* 0x11b0bc0(obj, state): monotonic state writer (if state > [obj+0x54] then write). 9-byte body
 * followed by 7 int3 pad bytes, so a 16-byte detour does not touch FUN_1411b0bd0 at 0x11B0BD0. */
static uint64_t VISE_CALL detour17(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[17];
    uint32_t sh = 0, old = 0, state = (uint32_t)(uintptr_t)b;
    uint16_t h = 0;
    ++g_calls[17];
    sh = st_hash_cached(a);
    if (is_watched_station(sh)) {
        rd32((const char*)a + 0x54, &old);
        rd16((const char*)a + 0x50, &h);
        ++g_logged[17];
        log_linef("%llu\t%lu\tstate_wr\tobj=%p\tstation=0x%08x\tstate=%u->%u\tcaller=0x%llx\thandle=0x%04x\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, sh, (unsigned)old, (unsigned)state,
             (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base), (unsigned)h);
    }
    return orig(a, b);
}

/* 0x4fc4550(obj): duration (double, xmm0) = max([obj+0x350], 0x4fc4590([obj+0x328], +0x350)). */
static double VISE_CALL detour14(void* a)
{
    fnd_t orig = (fnd_t)g_orig[14];
    double r = orig(a);
    uint32_t sh;
    ++g_calls[14];
    sh = st_hash_cached(a);
    if (!is_watched_station(sh)) return r;
    if (!should_log(14)) return r;
    {
        void* p328 = NULL;
        float f18 = 0.0f;
        rdptr((const char*)a + 0x328, &p328);
        if (p328) safe_read(&f18, (const char*)p328 + 0x18, 4);
        ++g_logged[14];
        log_linef("%llu\t%lu\tduration\tobj=%p\tstation=0x%08x\tret=%.4f\td350=%.4f\tp328=%p\tf328_18=%.4f\tout00=%.4f\tf88=%.4f\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, sh, r, rdf64((const char*)a + 0x350), p328, (double)f18,
             rdf64((const char*)a + 0x80), rdf64((const char*)a + 0x88));
    }
    return r;
}

/* 0x51d3b90(obj): position (double, xmm0) = voice_time - [obj+0x80] + [obj+0x88]. */
static double VISE_CALL detour15(void* a)
{
    fnd_t orig = (fnd_t)g_orig[15];
    double r = orig(a);
    uint32_t sh;
    ++g_calls[15];
    sh = st_hash_cached(a);
    if (!is_watched_station(sh)) return r;
    if (!should_log(15)) return r;
    {
        void* p340 = NULL;
        rdptr((const char*)a + 0x340, &p340);
        ++g_logged[15];
        log_linef("%llu\t%lu\tposition\tobj=%p\tstation=0x%08x\tret=%.4f\tout00=%.4f\tf88=%.4f\tp340=%p\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             a, sh, r, rdf64((const char*)a + 0x80), rdf64((const char*)a + 0x88), p340);
    }
    return r;
}

/* 0x018350(provider, delete_flag): deleting destructor of the music bundle parent provider
 * (type 8, vtable 0x65F9580). Session 97 (v0.9.0) read-only observer: logs the direct caller
 * RVA (_ReturnAddress) and up to 12 code-pointer candidates found in the caller's stack frame
 * (sp[1..28], values inside .text) so the release initiator can be resolved offline. The
 * original runs first; the caller's stack frame is untouched by the callee. */
static uint64_t VISE_CALL detour18(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[18];
    uint64_t r = orig(a, b);
    uint64_t* sp = (uint64_t*)_AddressOfReturnAddress();
    uint32_t flag = (uint32_t)(uintptr_t)b;
    uint32_t pool = 0, slot = 0xFFFFFFFFu;
    char cand[12 * 20];
    uint32_t ncand = 0, i;
    uint64_t self = (uint64_t)(uintptr_t)a;
    ++g_calls[18];
    cand[0] = 0;
    safe_read(&pool, (const char*)a + 0x7E, 1);
    {
        void* pools = NULL; void* pbase = NULL; uint32_t stride = 0;
        if (rdptr((const void*)(g_base + 0xAB73AA0ull), &pools) && pools) {
            rd32((const void*)(g_base + 0xAB73A88ull), &stride);
            if (stride && rdptr((const char*)pools + (size_t)(pool & 0xFu) * 0x8AD0u + 0x8AB8u, &pbase) &&
                pbase && self >= (uint64_t)(uintptr_t)pbase) {
                slot = (uint32_t)((self - (uint64_t)(uintptr_t)pbase) / (uint64_t)stride);
            }
        }
    }
    for (i = 1u; i <= 28u && ncand < 12u; ++i) {
        uint64_t v = 0;
        if (!safe_read(&v, sp + i, 8)) break;
        if (v >= g_base + 0x1000ull && v < g_base + 0x5F41000ull) {
            int n = _snprintf(cand + (size_t)ncand * 20u, 20u, "%s0x%llx",
                              ncand ? "," : "", (unsigned long long)(v - g_base));
            if (n <= 0) break;
            ++ncand;
        }
    }
    ++g_logged[18];
    log_linef("%llu\t%lu\tbundle_dtor\tobj=%p\tflag=%u\tpool=%u\tslot=%u\tcaller=0x%llx\tstack=%s\n",
              (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
              a, (unsigned)flag, (unsigned)pool, (unsigned)slot,
              (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base), cand);
    maybe_stats();
    return r;
}

/* 0x4de1600(provider, state): provider state setter (low 2 bits of [provider+0xFE]); when the new
 * state is 3 it also clears the pool id table +0x7608+slot*4. Session 98 (v0.10.0) read-only
 * observer: logs old/new state, caller RVA, pool/slot, vtable and leaf/container fields. */
static uint64_t VISE_CALL detour19(void* a, void* b)
{
    fn2_t orig = (fn2_t)g_orig[19];
    uint32_t newst = (uint32_t)(uintptr_t)b;
    uint32_t vtbl = 0, pool = 0, slot = 0xFFFFFFFFu, p1f = 0, pf7 = 0, pf8 = 0, pf9 = 0, pfe = 0, pfe2 = 0;
    uint16_t pd4 = 0, p21c = 0, p22e = 0, p230 = 0;
    uint64_t r;
    void* pools = NULL; void* pbase = NULL; uint32_t stride = 0;
    ++g_calls[19];
    safe_read(&vtbl, a, 4);
    safe_read(&pfe, (const char*)a + 0xFE, 1);
    safe_read(&pool, (const char*)a + 0x7E, 1);
    safe_read(&p1f, (const char*)a + 0x1F, 1);
    safe_read(&pf7, (const char*)a + 0xF7, 1);
    safe_read(&pf8, (const char*)a + 0xF8, 1);
    safe_read(&pf9, (const char*)a + 0xF9, 1);
    safe_read(&pd4, (const char*)a + 0xD4, 2);
    safe_read(&p21c, (const char*)a + 0x21C, 2);
    safe_read(&p22e, (const char*)a + 0x22E, 2);
    safe_read(&p230, (const char*)a + 0x230, 2);
    if (rdptr((const void*)(g_base + 0xAB73AA0ull), &pools) && pools) {
        rd32((const void*)(g_base + 0xAB73A88ull), &stride);
        if (stride && rdptr((const char*)pools + (size_t)(pool & 0xFu) * 0x8AD0u + 0x8AB8u, &pbase) &&
            pbase && (const char*)a >= (const char*)pbase) {
            slot = (uint32_t)(((const char*)a - (const char*)pbase) / (uint64_t)stride);
        }
    }
    r = orig(a, b);
    safe_read(&pfe2, (const char*)a + 0xFE, 1);
    if (pool == 5u || newst == 3u || (pfe & 3u) == 3u) {
        ++g_logged[19];
        log_linef("%llu\t%lu\tstate_set\tprov=%p\tvtbl=0x%08x\tpool=%u\tslot=%u\tstate=%u->%u\tcaller=0x%llx\tp1f=0x%02x\tpd4=0x%04x\tpf7=0x%02x\tpf8=0x%02x\tpf9=0x%02x\tpfe=0x%02x->0x%02x\th21c=0x%04x\th22e=0x%04x\th230=0x%04x\n",
                 (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                 a, (unsigned)vtbl, (unsigned)pool, (unsigned)slot, (unsigned)(pfe & 3u), (unsigned)newst,
                 (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base),
                 (unsigned)p1f, (unsigned)pd4, (unsigned)pf7, (unsigned)pf8, (unsigned)pf9,
                 (unsigned)pfe, (unsigned)pfe2, (unsigned)p21c, (unsigned)p22e, (unsigned)p230);
    }
    maybe_stats();
    return r;
}

/* ---- Session 104 (v0.11.0): voice_start observer + shared bridge for probe v0.36.0 ---- */
#define VOICE_BRIDGE_NAME "Local\\KonchelgaVoiceBridge.v1"
#define VOICE_BRIDGE_MAGIC 0x4B564231L
#define VOICE_BRIDGE_SLOTS 16
static volatile LONG* g_bridge = NULL;
static int g_bridge_tried = 0;

static void bridge_publish(uint64_t voice, uint64_t dec, uint32_t flags, uint32_t sid,
                           uint32_t pos, uint32_t total, uint32_t cap, int32_t fill,
                           uint64_t arr, uint64_t caller)
{
    if (!g_bridge_tried) {
        HANDLE h;
        g_bridge_tried = 1;
        h = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, VOICE_BRIDGE_NAME);
        if (h) {
            void* p = MapViewOfFile(h, FILE_MAP_ALL_ACCESS, 0, 0, 4096);
            if (p) g_bridge = (volatile LONG*)p;
        }
    }
    if (!g_bridge) return;
    {
        LONG n;
        int slot;
        unsigned char* e;
        uint32_t t32;
        int32_t i32;
        g_bridge[0] = VOICE_BRIDGE_MAGIC;
        g_bridge[1] = 1L;
        n = InterlockedIncrement((volatile LONG*)g_bridge + 2);
        slot = (int)(((unsigned long)(n - 1)) & (VOICE_BRIDGE_SLOTS - 1));
        e = (unsigned char*)g_bridge + 16 + slot * 64;
        InterlockedExchange((volatile LONG*)e, 0);
        memcpy(e + 4, &sid, 4);
        memcpy(e + 8, &flags, 4);
        memcpy(e + 12, &pos, 4);
        memcpy(e + 16, &total, 4);
        memcpy(e + 20, &cap, 4);
        memcpy(e + 24, &fill, 4);
        t32 = (uint32_t)GetTickCount();
        memcpy(e + 28, &t32, 4);
        memcpy(e + 32, &voice, 8);
        memcpy(e + 40, &dec, 8);
        memcpy(e + 48, &arr, 8);
        memcpy(e + 56, &caller, 8);
        i32 = (int32_t)(n & 0x7fffffff);
        InterlockedExchange((volatile LONG*)e, (LONG)i32);
    }
}

/* 0x7FC70(voice): voice start (1 arg rcx=voice). Read-only observer; logs voice/decoder/sid/flags/
 * pos/total/ring head and publishes them into the shared bridge. Original runs first. */
static uint64_t VISE_CALL detour20(void* a)
{
    fn1_t orig = (fn1_t)g_orig[20]; uint64_t r = orig(a);
    uint64_t voice = (uint64_t)(uintptr_t)a, dec = 0, arr = 0;
    uint64_t caller = (uint64_t)(uintptr_t)_ReturnAddress() - g_base;
    uint32_t flags = 0, sid = 0, pos = 0, total = 0, cap = 0, sections = 0;
    int32_t fill = -1, wr = -1;
    ++g_calls[20];
    if (a) {
        void* p = NULL;
        uint16_t s16 = 0;
        if (rdptr((const char*)a + 0x60, &p)) dec = (uint64_t)(uintptr_t)p;
        rd32((const char*)a + 0x114, &flags);
        if (rd16((const char*)a + 0x68, &s16)) sid = (uint32_t)s16;
        rd32((const char*)a + 0xAC, &pos);
        rd32((const char*)a + 0xDC, &total);
    }
    if (dec) {
        const char* ring = (const char*)(uintptr_t)(dec + 0x100);
        void* pa = NULL;
        rd32(ring + 0xC, &cap);
        rd32(ring + 0x34, &sections);
        if (rdptr(ring + 0x38, &pa)) {
            arr = (uint64_t)(uintptr_t)pa;
            if (pa) {
                uint32_t v = 0;
                if (rd32((const char*)pa + 8, &v)) fill = (int32_t)v;
                if (rd32((const char*)pa + 4, &v)) wr = (int32_t)v;
            }
        }
        ++g_logged[20];
        log_linef("%llu\t%lu\tvoice_start\tvoice=%p\tdec=%p\tsid=0x%04x\tflags=0x%08x\tpos=%u\ttotal=%u\t"
                  "ring_cap=%u\tring_fill=%d\tring_write=%d\tring_sect=%u\tring_arr=%p\tcaller=0x%llx\n",
                  (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
                  a, (void*)(uintptr_t)dec, (unsigned)sid, (unsigned)flags, (unsigned)pos, (unsigned)total,
                  (unsigned)cap, (int)fill, (int)wr, (unsigned)sections, (void*)(uintptr_t)arr,
                  (unsigned long long)caller);
        bridge_publish(voice, dec, flags, sid, pos, total, cap, fill, arr, caller);
    }
    maybe_stats();
    return r;
}

/* ---- Session 108 (v0.12.0): v-writer observer + shared bridge for probe v0.40.0 ---- */
#define VWRITER_BRIDGE_NAME "Local\\KonchelgaVWriterBridge.v1"
#define VWRITER_BRIDGE_MAGIC 0x4B565731L
#define VWRITER_BRIDGE_SLOTS 16
static volatile LONG* g_vw = NULL;
static int g_vw_tried = 0;

static void vwriter_publish(uint64_t mgr, uint32_t h, uint32_t r1_before, uint32_t p3, uint32_t p4,
                            uint32_t r1_after, uint32_t v_after, uint32_t w_after, uint64_t caller)
{
    if (!g_vw_tried) {
        HANDLE hm;
        g_vw_tried = 1;
        hm = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, VWRITER_BRIDGE_NAME);
        if (hm) {
            void* p = MapViewOfFile(hm, FILE_MAP_ALL_ACCESS, 0, 0, 4096);
            if (p) g_vw = (volatile LONG*)p;
        }
    }
    if (!g_vw) return;
    {
        LONG n;
        int slot;
        unsigned char* e;
        g_vw[0] = VWRITER_BRIDGE_MAGIC;
        g_vw[1] = 1L;
        n = InterlockedIncrement((volatile LONG*)g_vw + 2);
        slot = (int)(((unsigned long)(n - 1)) & (VWRITER_BRIDGE_SLOTS - 1));
        e = (unsigned char*)g_vw + 16 + slot * 64;
        InterlockedExchange((volatile LONG*)e, 0);
        memcpy(e + 4, &h, 4);
        memcpy(e + 8, &r1_before, 4);
        memcpy(e + 12, &p3, 4);
        memcpy(e + 16, &p4, 4);
        memcpy(e + 20, &r1_after, 4);
        memcpy(e + 24, &v_after, 4);
        memcpy(e + 28, &w_after, 4);
        {
            uint32_t c32 = (uint32_t)caller;
            memcpy(e + 32, &c32, 4);
        }
        memcpy(e + 40, &mgr, 8);
        {
            uint64_t t64 = GetTickCount64();
            memcpy(e + 48, &t64, 8);
        }
        InterlockedExchange((volatile LONG*)e, (LONG)(n & 0x7fffffff));
    }
}

/* 0x35C50(mgr,h,p3,p4): v writer (4 args; cold path when refcount#1 -> 0).
 * Read-only observer: logs h, param_3, param_4, r1 before/after, v/w after, caller RVA.
 * Original runs first; r1_before is captured at entry (before the original decrements it). */
static uint64_t VISE_CALL detour21(void* a, void* b, void* c, void* d)
{
    fn4_t orig = (fn4_t)g_orig[21];
    uint64_t mgr = (uint64_t)(uintptr_t)a, caller = (uint64_t)(uintptr_t)_ReturnAddress() - g_base;
    uint32_t h = (uint32_t)(uintptr_t)b, p3 = (uint32_t)(uintptr_t)c, p4 = (uint32_t)(uintptr_t)d;
    uint32_t r1_before = 0xffff, r1_after = 0xffff, v_after = 0, w_after = 0xffff;
    uint16_t v16 = 0, w16 = 0;
    uint64_t r;
    if (a && h < 0x300) rd16((const char*)a + 0x1E08 + h * 2, &v16);
    r1_before = v16;
    r = orig(a, b, c, d);
    ++g_calls[21];
    if (a && h < 0x300) {
        rd16((const char*)a + 0x1E08 + h * 2, &v16);
        r1_after = v16;
        rd32((const char*)a + 0x608 + h * 8, &v_after);
        rd16((const char*)a + 0x60C + h * 8, &w16);
        w_after = w16;
    }
    ++g_logged[21];
    log_linef("%llu\t%lu\tv_writer\tmgr=%p\th=0x%04x\tparam_3=%u\tparam_4=%u\t"
              "r1_before=%u\tr1_after=%u\tv=0x%08x\tw=0x%04x\tcaller=0x%llx\n",
              (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
              a, (unsigned)h, (unsigned)p3, (unsigned)p4,
              (unsigned)r1_before, (unsigned)r1_after, (unsigned)v_after, (unsigned)w_after,
              (unsigned long long)caller);
    vwriter_publish(mgr, h, r1_before, p3, p4, r1_after, v_after, w_after, caller);
    maybe_stats();
    return r;
}

/* ---- Session 121 (v0.13.0): read-only race-chain observers + history ring probes ---- */
typedef uint64_t (VISE_CALL *fn4dd_t)(void*, void*, double, double);
typedef uint64_t (VISE_CALL *fn2d_t)(void*, double);

/* Pure-read port of FUN_140d6aeb0 map lookup: station map at +0x3d0 (bucket array) / +0x3d8
 * (count); node = {u32 hash; u32 pad; void* payload; void* next}. Returns the history object. */
static void* hist_lookup(void* station, uint32_t cat_hash)
{
    uint32_t cnt = 0;
    void* buckets = NULL;
    void* node = NULL;
    int i;
    if (!station || !cat_hash) return NULL;
    if (!rd32((const char*)station + 0x3d8, &cnt) || !cnt || cnt > 65536u) return NULL;
    if (!rdptr((const char*)station + 0x3d0, &buckets) || !buckets) return NULL;
    if (!rdptr((const char*)buckets + (size_t)(cat_hash % cnt) * 8u, &node) || !node) return NULL;
    for (i = 0; i < 64 && node; ++i) {
        uint32_t h = 0;
        void* payload = NULL;
        void* next = NULL;
        if (!rd32(node, &h)) return NULL;
        if (h == cat_hash) {
            if (rdptr((const char*)node + 8, &payload)) return payload;
            return NULL;
        }
        if (!rdptr((const char*)node + 0x10, &next)) return NULL;
        node = next;
    }
    return NULL;
}

/* Ring head track pointer: hist +0x14 count, +0x18 head, +0x20 node-ptr array; node+8 = track. */
static void* hist_ring_track(void* hist)
{
    uint32_t cnt = 0, head = 0;
    void* arr = NULL;
    void* node = NULL;
    void* trk = NULL;
    if (!hist) return NULL;
    if (!rd32((const char*)hist + 0x14, &cnt) || !cnt) return NULL;
    if (!rd32((const char*)hist + 0x18, &head)) return NULL;
    if (!rdptr((const char*)hist + 0x20, &arr) || !arr) return NULL;
    if (!rdptr((const char*)arr + (size_t)head * 8u, &node) || !node) return NULL;
    if (!rdptr((const char*)node + 8, &trk)) return NULL;
    return trk;
}

static uint32_t track_hash(void* trk)
{
    uint32_t h = 0;
    if (trk) rd32((const char*)trk + 8, &h);
    return h;
}

typedef struct {
    void* p;
    uint32_t sh;
    int32_t st61c;
    uint32_t st650, st655, hcnt;
    void* hist;
    void* ring;
    uint32_t ring_h;
} stinfo_t;

static void stinfo_read(void* p, uint32_t cat_hash, stinfo_t* o)
{
    uint32_t v = 0;
    uint8_t b = 0;
    memset(o, 0, sizeof(*o));
    o->p = p;
    if (!p) return;
    o->sh = station_hash(p);
    rd32((const char*)p + 0x61c, &v); o->st61c = (int32_t)v;
    if (safe_read(&b, (const char*)p + 0x650, 1)) o->st650 = b;
    b = 0;
    if (safe_read(&b, (const char*)p + 0x655, 1)) o->st655 = b;
    rd32((const char*)p + 0x3d8, &o->hcnt);
    o->hist = hist_lookup(p, cat_hash);
    o->ring = hist_ring_track(o->hist);
    o->ring_h = track_hash(o->ring);
}

/* 0x808300(station, stream, xmm2, xmm3): reschedule path; case 1 copies stream+0x2f0/+0x2f8
 * into a request and calls stream_pick 0x245e150. Called only from 0x807870. Read-only. */
static uint64_t VISE_CALL detour22(void* a, void* b, double x2, double x3)
{
    fn4dd_t orig = (fn4dd_t)g_orig[22];
    uint32_t sh = station_hash(a);
    int watch = is_watched_station(sh);
    int want = should_log(22);
    uint32_t s90 = 0, s54 = 0, cat_h = 0, trk_h = 0, f94 = 0, d9c = 0, f3ab = 0;
    void* cat = NULL; void* trk = NULL; void* sa = NULL;
    double out00 = 0.0, f88 = 0.0, d350 = 0.0;
    uint32_t lc0 = 0, lc1 = 0, rbT = 0, rbS = 0, raT = 0, raS = 0;
    void* newobj = NULL; uint32_t newtrk = 0;
    uint64_t r;
    stinfo_t tiT, tiS;
    ++g_calls[22];
    if (watch) { if (!want) ++g_logged[22]; want = 1; }
    if (want) {
        rd32((const char*)b + 0x90, &s90);
        rd32((const char*)b + 0x54, &s54);
        rdptr((const char*)b + 0x2f0, &cat);
        rdptr((const char*)b + 0x2f8, &trk);
        if (cat) rd32((const char*)cat + 8, &cat_h);
        if (trk) rd32((const char*)trk + 8, &trk_h);
        out00 = rdf64((const char*)b + 0x80);
        f88 = rdf64((const char*)b + 0x88);
        d350 = rdf64((const char*)b + 0x350);
        rd32((const char*)b + 0x94, &f94);
        rd32((const char*)b + 0x9c, &d9c);
        safe_read(&f3ab, (const char*)b + 0x3ab, 1);
        rd32((const char*)a + 0x14, &lc0);
        rdptr(a, &sa);
        stinfo_read(a, cat_h, &tiT); rbT = tiT.ring_h;
        stinfo_read(sa, cat_h, &tiS); rbS = tiS.ring_h;
    }
    r = orig(a, b, x2, x3);
    if (want) {
        void* arr = NULL;
        rd32((const char*)a + 0x14, &lc1);
        if (lc1 && lc1 <= 64 && rdptr((const char*)a + 0x18, &arr) && arr) {
            if (rdptr((const char*)arr + (size_t)(lc1 - 1) * 8u, &newobj) && newobj) {
                void* nt = NULL;
                if (rdptr((const char*)newobj + 0x2f8, &nt)) newtrk = track_hash(nt);
            }
        }
        stinfo_read(a, cat_h, &tiT); raT = tiT.ring_h;
        stinfo_read(sa, cat_h, &tiS); raS = tiS.ring_h;
        log_linef("%llu\t%lu\tresched\tstation=0x%08x\tobj=%p\tstream=%p\tx2=%.4f\tx3=%.4f\ts90=%u\ts54=%u\tcat=%p\tcat_h=0x%08x\ttrk=%p\ttrk_h=0x%08x\tout00=%.4f\tf88=%.4f\td350=%.4f\tf94=%u\td9c=0x%08x\tf3ab=%u\tst61c=%d\tst650=%u\tlist=%u->%u\tnewobj=%p\tnewtrk=0x%08x\tringT=0x%08x->0x%08x\tringS=0x%08x->0x%08x\tcaller=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh, a, b, x2, x3, (unsigned)s90, (unsigned)s54, cat, cat_h, trk, trk_h,
             out00, f88, d350, (unsigned)f94, d9c, (unsigned)f3ab, (int)tiT.st61c, (unsigned)tiT.st650,
             (unsigned)lc0, (unsigned)lc1, newobj, newtrk, rbT, raT, rbS, raS,
             (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base));
    }
    return r;
}

/* 0x807870(station, xmm1): schedule fire; drains station+0x14/+0x18 and calls 0x808300 per
 * pending stream. Read-only; logs the pending streams before and the station fields after. */
static uint64_t VISE_CALL detour23(void* a, double t)
{
    fn2d_t orig = (fn2d_t)g_orig[23];
    uint32_t sh = station_hash(a);
    int watch = is_watched_station(sh);
    int want = should_log(23);
    char sbuf[768];
    uint32_t lc0 = 0, lc1 = 0, cat_h = 0, st3ab = 0;
    void* sa = NULL;
    stinfo_t tiT, tiS;
    uint32_t rbT = 0, rbS = 0, raT = 0, raS = 0;
    uint64_t r;
    ++g_calls[23];
    sbuf[0] = 0;
    if (watch) { if (!want) ++g_logged[23]; want = 1; }
    if (want) {
        uint32_t i;
        void* arr = NULL;
        rd32((const char*)a + 0x14, &lc0);
        safe_read(&st3ab, (const char*)a + 0x3ab, 1);
        if (lc0 && lc0 <= 64 && rdptr((const char*)a + 0x18, &arr) && arr) {
            int n = 0;
            for (i = 0; i < lc0 && i < 6u; ++i) {
                void* o = NULL;
                uint32_t ty = 0, stt = 0, cth = 0, tkh = 0;
                void* cp = NULL; void* tp = NULL;
                if (!rdptr((const char*)arr + (size_t)i * 8u, &o) || !o) continue;
                rd32((const char*)o + 0x90, &ty);
                rd32((const char*)o + 0x54, &stt);
                if (rdptr((const char*)o + 0x2f0, &cp) && cp) { rd32((const char*)cp + 8, &cth); if (!cat_h) cat_h = cth; }
                if (rdptr((const char*)o + 0x2f8, &tp)) tkh = track_hash(tp);
                n += _snprintf(sbuf + n, sizeof(sbuf) - (size_t)n, "%s[%p ty=%u st=%u cat=0x%08x trk=0x%08x]",
                               i ? ";" : "", o, (unsigned)ty, (unsigned)stt, cth, tkh);
                if (n > (int)sizeof(sbuf) - 160) break;
            }
        }
        rdptr(a, &sa);
        stinfo_read(a, cat_h, &tiT); rbT = tiT.ring_h;
        stinfo_read(sa, cat_h, &tiS); rbS = tiS.ring_h;
    }
    r = orig(a, t);
    if (want) {
        rd32((const char*)a + 0x14, &lc1);
        stinfo_read(a, cat_h, &tiT); raT = tiT.ring_h;
        stinfo_read(sa, cat_h, &tiS); raS = tiS.ring_h;
        log_linef("%llu\t%lu\tsched_fire\tstation=0x%08x\tobj=%p\tt=%.4f\tst3a8=%.4f\tst3ab=%u\tst61c=%d\tst650=%u\tst655=%u\tlist=%u->%u\tcat_h=0x%08x\tstreams=%s\tringT=0x%08x->0x%08x\tringS=0x%08x->0x%08x\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh, a, t, rdf64((const char*)a + 0x3a8), (unsigned)st3ab, (int)tiT.st61c,
             (unsigned)tiT.st650, (unsigned)tiT.st655, (unsigned)lc0, (unsigned)lc1, cat_h,
             sbuf[0] ? sbuf : "-", rbT, raT, rbS, raS);
    }
    return r;
}

/* 0x1733e70(stream): history commit wrapper (0x1733f00 -> 0x1733f70 -> 0x245b0f0 -> 0x1733fb0).
 * Hot on stock stations whose category is in the 0x245b170 whitelist (+0x3ab=1), so the no-op
 * path is two direct loads (the original prologue loads the same fields) + throttle check. */
static uint64_t VISE_CALL detour24(void* a)
{
    fn1_t orig = (fn1_t)g_orig[24];
    uint64_t p308 = 0, p310 = 0;
    int pending;
    int want;
    void* T = NULL; void* S = NULL;
    uint32_t shT = 0, shS = 0, cat_h = 0, trk_h = 0, state = 0, f94 = 0, d9c = 0, f3ab = 0;
    void* cat = NULL; void* trk = NULL;
    double out00 = 0.0, f88 = 0.0, d350 = 0.0;
    stinfo_t tiT, tiS;
    uint32_t rbT = 0, rbS = 0, raT = 0, raS = 0;
    uint64_t r;
    ++g_calls[24];
    if (!a) return orig(a);
    p308 = *(const volatile uint64_t*)((const char*)a + 0x308);
    p310 = *(const volatile uint64_t*)((const char*)a + 0x310);
    pending = (p308 != 0 || p310 != 0);
    if (pending) want = 1;
    else want = should_log(24);
    if (!want) return orig(a);
    rdptr((const char*)a + 0x78, &T);
    if (T) rdptr(T, &S);
    shT = station_hash(T);
    shS = station_hash(S);
    rdptr((const char*)a + 0x2f0, &cat);
    rdptr((const char*)a + 0x2f8, &trk);
    if (cat) rd32((const char*)cat + 8, &cat_h);
    if (trk) rd32((const char*)trk + 8, &trk_h);
    rd32((const char*)a + 0x54, &state);
    rd32((const char*)a + 0x94, &f94);
    rd32((const char*)a + 0x9c, &d9c);
    safe_read(&f3ab, (const char*)a + 0x3ab, 1);
    out00 = rdf64((const char*)a + 0x80);
    f88 = rdf64((const char*)a + 0x88);
    d350 = rdf64((const char*)a + 0x350);
    stinfo_read(T, cat_h, &tiT); rbT = tiT.ring_h;
    stinfo_read(S, cat_h, &tiS); rbS = tiS.ring_h;
    r = orig(a);
    stinfo_read(T, cat_h, &tiT); raT = tiT.ring_h;
    stinfo_read(S, cat_h, &tiS); raS = tiS.ring_h;
    if (pending) ++g_logged[24];
    log_linef("%llu\t%lu\tcommit\tobj=%p\tT=%p\tS=%p\tstationT=0x%08x\tstationS=0x%08x\tp308=0x%llx\tp310=0x%llx\tp308_after=0x%llx\tp310_after=0x%llx\tcat=%p\tcat_h=0x%08x\ttrk=%p\ttrk_h=0x%08x\tstate=%u\tf94=%u\td9c=0x%08x\tout00=%.4f\tf88=%.4f\td350=%.4f\tf3ab=%u\tst61cT=%d\tst650T=%u\tst61cS=%d\tst650S=%u\thistT=%p\thistS=%p\tringT=0x%08x->0x%08x\tringS=0x%08x->0x%08x\tcaller=0x%llx\tret=0x%llx\n",
         (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
         a, T, S, shT, shS, (unsigned long long)p308, (unsigned long long)p310,
         (unsigned long long)(*(const volatile uint64_t*)((const char*)a + 0x308)),
         (unsigned long long)(*(const volatile uint64_t*)((const char*)a + 0x310)),
         cat, cat_h, trk, trk_h, (unsigned)state, (unsigned)f94, d9c, out00, f88, d350,
         (unsigned)f3ab, (int)tiT.st61c, (unsigned)tiT.st650, (int)tiS.st61c, (unsigned)tiS.st650,
         tiT.hist, tiS.hist, rbT, raT, rbS, raS,
         (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base),
         (unsigned long long)r);
    return r;
}

/* 0x245e880(station, out_pair, cat_ptr_ptr): sequential pick (flags_byte=3) reading the history
 * ring head via 0x1cc3e0. Logs cat, ring head before/after on both maps and the chosen track. */
static uint64_t VISE_CALL detour25(void* a, void* b, void* c)
{
    fn3_t orig = (fn3_t)g_orig[25];
    uint32_t sh = station_hash(a);
    int watch = is_watched_station(sh);
    int want = should_log(25);
    void* cat0 = NULL; void* cat1 = NULL;
    void* out0 = NULL; void* out1 = NULL; void* out2 = NULL;
    void* S = NULL;
    uint32_t cat_h0 = 0, cat_h1 = 0, trk_h = 0, f64f = 0, rbT = 0, rbS = 0, raT = 0, raS = 0;
    stinfo_t tiT, tiS;
    uint64_t r;
    ++g_calls[25];
    if (watch) { if (!want) ++g_logged[25]; want = 1; }
    if (want) {
        uint8_t b64 = 0;
        if (c) { rdptr(c, &cat0); if (cat0) rd32((const char*)cat0 + 8, &cat_h0); }
        rdptr(a, &S);
        stinfo_read(a, cat_h0, &tiT); rbT = tiT.ring_h;
        stinfo_read(S, cat_h0, &tiS); rbS = tiS.ring_h;
        if (safe_read(&b64, (const char*)a + 0x64f, 1)) f64f = b64;
    }
    r = orig(a, b, c);
    if (want) {
        if (c) { rdptr(c, &cat1); if (cat1) rd32((const char*)cat1 + 8, &cat_h1); }
        if (b) { rdptr(b, &out0); rdptr((const char*)b + 8, &out1); rdptr((const char*)b + 16, &out2); }
        trk_h = track_hash(out0);
        stinfo_read(a, cat_h0, &tiT); raT = tiT.ring_h;
        stinfo_read(S, cat_h0, &tiS); raS = tiS.ring_h;
        log_linef("%llu\t%lu\tseq_pick\tstation=0x%08x\tobj=%p\tcat=%p\tcat_h=0x%08x\tcat_after=%p\tcat_h_after=0x%08x\tflags64f=%u\tst61c=%d\tst650=%u\tst3a8=%.4f\tlist=%u\tringT=0x%08x->0x%08x\tringS=0x%08x->0x%08x\tout0=%p\tout1=%p\tout2=%p\ttrk_h=0x%08x\tret=0x%llx\tcaller=0x%llx\n",
             (unsigned long long)(GetTickCount64() - g_t0), (unsigned long)GetCurrentThreadId(),
             sh, a, cat0, cat_h0, cat1, cat_h1, (unsigned)f64f, (int)tiT.st61c,
             (unsigned)tiT.st650, rdf64((const char*)a + 0x3a8), (unsigned)tiT.hcnt,
             rbT, raT, rbS, raS, out0, out1, out2, trk_h,
             (unsigned long long)r,
             (unsigned long long)((uint64_t)(uintptr_t)_ReturnAddress() - g_base));
    }
    return r;
}

static void* kDetour[HOOK_COUNT] = {
    (void*)&detour0, (void*)&detour1, (void*)&detour2, (void*)&detour3,
    (void*)&detour4, (void*)&detour5, (void*)&detour6,
    (void*)&detour7, (void*)&detour8, (void*)&detour9, (void*)&detour10, (void*)&detour11,
    (void*)&detour12, (void*)&detour13, (void*)&detour14, (void*)&detour15,
    (void*)&detour16, (void*)&detour17, (void*)&detour18, (void*)&detour19, (void*)&detour20,
    (void*)&detour21, (void*)&detour22, (void*)&detour23, (void*)&detour24, (void*)&detour25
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
    static const char kVer[] = "0.15.0";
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
    InitializeCriticalSection(&g_log_cs);
    g_log_cs_init = 1;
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
    load_scope_file();
    memset(&ti, 0, sizeof(ti));
    ti.size = (uint32_t)sizeof(ti);
    if (host->target_image && host->target_image(host->ctx, &ti) == VISE_OK) {
        g_base = ti.base_address; g_image_size = ti.image_size;
    }

    log_linef("# konchelga runtime hooks v0.15.0 session 130 (26 hooks; 26 read-only observers + ONE deliberate fix path: early history commit FUN_141733e70 for our type-1 music streams (cat 0x2BE42A81) with stream+0x3ab==0 at state5_eval entry, replicating the engine's own +0x3ab==1 whitelist commit; scope=OUR_STATION|MOBLAND_STATION|KONCHELGA_STATION + konchelga_runtime_hooks.scope.txt; disable with env KONCHELGA_NO_FIX=1 -> 100%% observer; v0.13.0 observers: detour22 resched 0x808300, detour23 sched_fire 0x807870, detour24 commit 0x1733E70, detour25 seq_pick 0x245E880, MOBLAND 0x657C50D8 in watched filters and scan_targets mask 0x20/0x40/0x80/0x100/0x200/0x400; seek_desc NOT hooked)\n");
    _snprintf(line, sizeof(line) - 1, "# image_base=0x%llx image_size=0x%llx\n",
              (unsigned long long)g_base, (unsigned long long)g_image_size);
    append_line(line);
    /* v0.14.0 fix setup: env opt-out + engine function pointers (RVA from the RE copy of the exe). */
    {
        char envbuf[16];
        DWORD en = GetEnvironmentVariableA("KONCHELGA_NO_FIX", envbuf, (DWORD)sizeof(envbuf));
        if (en > 0 && en < sizeof(envbuf) && envbuf[0] != '0') g_fix_enabled = 0;
        g_fix_commits = 0;
        g_fix_commit_fn = (fn1v_t)(uintptr_t)(g_base + 0x1733E70ull);
        g_fix_lock_fn = (fn1v_t)(uintptr_t)(g_base + 0x4B40ull);
        g_fix_unlock_fn = (fn1v_t)(uintptr_t)(g_base + 0x4D9DAB0ull);
        if (!g_base) { g_fix_enabled = 0; }
        _snprintf(line, sizeof(line) - 1,
                  "# fix early_commit=%d (KONCHELGA_NO_FIX opt-out) commit=0x%llx lock=0x%llx unlock=0x%llx scope=OUR_STATION|MOBLAND_STATION|KONCHELGA_STATION+scope_file, type==1, cat==0x2BE42A81, stream+0x3ab==0, state==5, pending(+0x308|+0x310)!=0\n",
                  g_fix_enabled, (unsigned long long)(g_base + 0x1733E70ull),
                  (unsigned long long)(g_base + 0x4B40ull), (unsigned long long)(g_base + 0x4D9DAB0ull));
        append_line(line);
        {
            char sc[768];
            int pos;
            uint32_t k;
            pos = _snprintf(sc, sizeof(sc) - 4, "# fix scope builtin=0x%08x,0x%08x,0x%08x scope_file=%d loaded=%u",
                            OUR_STATION, MOBLAND_STATION, KONCHELGA_STATION,
                            g_scope_file_present, (unsigned)g_scope_count);
            if (pos < 0) pos = 0;
            for (k = 0; k < g_scope_count; ++k) {
                int add;
                if ((size_t)pos > sizeof(sc) - 16) break;
                add = _snprintf(sc + pos, sizeof(sc) - (size_t)pos, ",0x%08x", g_scope_stations[k]);
                if (add <= 0) break;
                pos += add;
            }
            if ((size_t)pos < sizeof(sc) - 2) { sc[pos++] = '\n'; sc[pos] = 0; append_line(sc); }
        }
    }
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
        d.expected_len = kExpectedLen[i];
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
        _snprintf(line, sizeof(line) - 1,
                  "# summary fix_early_commit enabled=%d commits=%llu scope_file=%d scope_extra=%u\n",
                  g_fix_enabled, (unsigned long long)g_fix_commits,
                  g_scope_file_present, (unsigned)g_scope_count);
        append_line(line);
        LeaveCriticalSection(&g_cs);
        DeleteCriticalSection(&g_cs);
        g_cs_init = 0;
    }
    close_log();
    if (g_log_cs_init) {
        DeleteCriticalSection(&g_log_cs);
        g_log_cs_init = 0;
    }
    g_host = NULL;
}
