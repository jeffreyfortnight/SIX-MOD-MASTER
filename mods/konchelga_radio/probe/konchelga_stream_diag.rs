//! Session 30 read-only playback diagnostics (no WASAPI, no external player).
//!
//! This is a diagnostic dump layer. Session 43 registers our station natively through the
//! class-14 station list in music_common, so the copy-on-write `RegisterRadioList` patch is
//! DISABLED (`PATCH_LIST = false`): keeping it would append our ID a second time and create
//! a duplicate runtime station. The legacy patch builder and exact 141-ID guard are retained
//! (dry-run only) so the log still reports whether the native list is the stock one.
//!
//! New in session 28: after InitStations, a read-only thread dumps the full 0x660-byte
//! audRadioStation of our station (NameHash 0xEC536D31) and of Flash FM (0x89290E4E,
//! owner-confirmed playback) every ~2 s for ~480 s. Pointer fields are validated with
//! VirtualQuery and their targets are read with ReadProcessMemory only. No game file, archive,
//! station resource, schedule or stock object is written. There is NO speculative hook: the
//! session 28 Capstone pass found no stored vtable in the station constructor, so no method
//! signature is confirmed for a track-selection / stream-open hook.
//!
//! Loaded by VODKA as `mods\konchelga_probe.dll` (DllMain only; no bbc_mod_init needed).
//! VODKA loads mods before mapping the title image, so DllMain either finds the already
//! mapped image or registers `LdrRegisterDllNotification` (same mechanism as vicerpf).
//! Once the title image is mapped it installs one detour on the game's `InitStations`
//! (RVA 0x01DFF060), calls the original, and appends the manager state after the call to
//! `<vodka>\logs\konchelga-probe.log`.
//! It does not modify game files, archives, station data or audio; only the in-memory
//! detour and its log file are written.

use std::ffi::c_void;
use std::fs::{File, OpenOptions};
use std::io::Write;
use std::path::PathBuf;
use std::sync::{Mutex, OnceLock};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

const INIT_STATIONS_RVA: usize = 0x01DF_F060;
// audRadioStationManager::RegisterRadioList: rcx = manager, rdx = station list.
const REGISTER_LIST_RVA: usize = 0x0198_4310;
const REGISTER_BYTES: [u8; 16] = [
    0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83,
    0xEC, 0x58,
];
const RVA_GAME_NEW: usize = 0x04F9_7130;
const RVA_STATION_CTOR: usize = 0x0198_4410;
const MUSIC_MAGIC: [u8; 8] = [0xEA, 0x88, 0x5A, 0x04, 56, 0, 0, 0]; // magic + schema 86
const STATION_SIZE: usize = 0x660;
// The radio list stores 0x00200000 | external-reference row index (0-based),
// NOT (bank<<24)|row. Proof (decode_registry.py, evidence/registry-decode.json):
//  - raw list header at +8 is 3d 26 20 00 -> ID 0x0020263d; row 0x263d=9789
//    resolves to Flash FM's class-16 hash 0x89290E4E in music_v05;
//  - all 141 dumped IDs resolve 141/141 at row = id & 0xFFFF with the common
//    prefix 0x00200000 (0-based). 1-based resolves only 136/141, (bank<<24)|row
//    resolves 0/141. Our station owns ext row 98222 = 0x17FAE.
// Row 0x17FAE is 17 bits; 0x00200000 | 0x17FAE = 0x00217FAE (no bit overlap).
// Round 13 B (v0.12.0, sound-set) adds one external row: our station row is 98223
// (0x17FAF), so the registry id is 0x00200000 | 98223 = 0x00217FAF.
const STATION_LIST_ID: u32 = 0x0021_7FAE; // session 41 row 98222; session 43: diagnostic only, patch disabled
// Exact 141 IDs dumped from RegisterRadioList #1 (work/backup/konchelga-probe-register-list.log).
// decode_registry.py proved offline that every one resolves 0-based into a class-16 station
// of the installed music_v05 resource. The guard below refuses to touch any other list
// (e.g. RADIO_STATIONS_02 or a future game update) instead of guessing.
const EXPECTED_PREFIX: u32 = 0x0020_0000;
const EXPECTED_IDS: [u32; 141] = [
    0x0020263d, 0x00202644, 0x00202659, 0x0020279e, 0x0020267e, 0x0020279f,
    0x0020266a, 0x002027a0, 0x002027a1, 0x00202632, 0x002027a2, 0x002027a3,
    0x00202636, 0x00202683, 0x002027a4, 0x002027a5, 0x0020266c, 0x002027a6,
    0x002027a7, 0x002027a8, 0x002027a9, 0x0020266f, 0x00202670, 0x0020266e,
    0x002027aa, 0x002027ab, 0x00202637, 0x002027ac, 0x00202633, 0x002027ad,
    0x002027ae, 0x0020264e, 0x002027af, 0x002027b0, 0x002027b1, 0x0020265a,
    0x002027b2, 0x002027b3, 0x0020266d, 0x002027b4, 0x002027b5, 0x00202677,
    0x002027b6, 0x002027b7, 0x002027b8, 0x00202639, 0x00202654, 0x00202658,
    0x002027b9, 0x002027ba, 0x002027bb, 0x002027bc, 0x002027bd, 0x002027be,
    0x002027bf, 0x002027c0, 0x002027c1, 0x00202647, 0x00202641, 0x00202638,
    0x0020263c, 0x00202649, 0x00202646, 0x0020263a, 0x00202634, 0x00202652,
    0x0020264c, 0x0020265b, 0x0020265c, 0x00202640, 0x00202651, 0x0020265d,
    0x00202662, 0x00202684, 0x0020265f, 0x0020264b, 0x002000a9, 0x0020263f,
    0x0020264d, 0x0020265e, 0x002027c2, 0x00202665, 0x002027c3, 0x002027c4,
    0x0020267f, 0x00202680, 0x00202681, 0x00202682, 0x002027c5, 0x002027c6,
    0x002027c7, 0x002027c8, 0x002027c9, 0x00202648, 0x00202657, 0x00202672,
    0x00202660, 0x00202655, 0x00202664, 0x00202666, 0x002027ca, 0x0020263b,
    0x0020266b, 0x00202671, 0x00202645, 0x00202663, 0x00202675, 0x00202676,
    0x002027cb, 0x002027cc, 0x0020263e, 0x00202673, 0x002027cd, 0x002027ce,
    0x002027cf, 0x00202667, 0x002027d0, 0x002027d1, 0x002027d2, 0x00202678,
    0x002027d3, 0x00202674, 0x00202679, 0x0020267a, 0x0020267b, 0x00202669,
    0x00202668, 0x00202635, 0x00202661, 0x00202656, 0x00202650, 0x0020264f,
    0x002027d4, 0x002027d5, 0x00202653, 0x002027d6, 0x002027d7, 0x0020267c,
    0x002027d8, 0x0020267d, 0x00202685,
];
// Append our ID to a COPY of the in-memory list before the game iterates it; no memory scan,
// no in-place write past the original resource's unknown capacity.
// no manual constructor call. The game creates the station through its own path.
const PATCH_LIST: bool = false; // session 43: class-14 registers our station natively
// Legacy scanner is intentionally disabled; kept only so the old diagnostic function compiles.
const DO_REGISTER: bool = false;
// Never scan more than this much committed memory, and never walk a huge heap region:
// the first build scanned ~25 GB from DllMain and stalled the title on a black screen.
const MAX_REGION: usize = 0x0400_0000;      // 64 MiB per region
const MAX_SCAN_TOTAL: usize = 0x1000_0000;  // 256 MiB overall
const GET_UI_DATA_RVA: usize = 0x04C0_7E20;
// `mov rax, [rip+0x05F54FD1]` at GET_UI_DATA_RVA: global audRadioAudioEntity pointer.
const GET_UI_GLOBAL_RVA: usize = 0x0AB5_CDF8;
const INIT_BYTES: [u8; 14] = [
    0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53, 0x48, 0x81, 0xEC, 0xE0, 0x00, 0x00, 0x00,
];
const GET_UI_BYTES: [u8; 7] = [0x48, 0x8B, 0x05, 0xD1, 0x4F, 0xF5, 0x05];
const STATION_HASH: u32 = 0xEC53_6D31;
// Flash FM: the owner confirmed stock stations play normally; this is our control object.
const CONTROL_HASH: u32 = 0x8929_0E4E;
// v0.42.0 (session 121, run 62): MOBLAND = second owner station (class-16 clone of ours,
// wheel pos 25000, music-only 3-track program). Run 61 showed it in the wheel (UI[25]
// 0x657c50d8) but v0.41.0 watched only ours + control, so its deck life was invisible.
const MOBLAND_HASH: u32 = 0x657C_50D8;
const MOB_TL_HASH: u32 = 0x45E3_F4FD;
const MOB_TRACK1_HASH: u32 = 0x034A_3480; // Starburster 264.824 s
const MOB_TRACK2_HASH: u32 = 0x61C2_5322; // The Foggy Dew 191.913 s
const MOB_TRACK3_HASH: u32 = 0x727B_C545; // Lust for Life 300.141 s
const STATION_OBJECT_SIZE: usize = 0x660;
const DIAG_INTERVAL_MS: u32 = 2000;
const DIAG_TICKS: usize = 600; // ~1200 s: two rotations and re-entry

const MGR_UI_TABLE_PTR: usize = 0x08;
const MGR_UI_TABLE_COUNT: usize = 0x10;
const MGR_STATIONS_ARRAY: usize = 0x40;
const MGR_NUM_STATIONS: usize = 0x840;
const MGR_NUM_WHEEL_STATIONS: usize = 0x964;
const MGR_DIRTY_SORT: usize = 0x978;
const STATION_META_OFF: usize = 0x360;
const UI_ENTRY_STRIDE: usize = 0x18;
const MAX_STATIONS: usize = 256;

const MEM_COMMIT: u32 = 0x1000;
const MEM_RESERVE: u32 = 0x2000;
const MEM_IMAGE: u32 = 0x100_0000;
const PAGE_READWRITE: u32 = 0x04;
const PAGE_EXECUTE_READWRITE: u32 = 0x40;

// ---- Session 68 (probe v0.20.0): read-only deck provider dump + id-store probe ----
// 0x4DDB100(idx) -> qword[base + 0x764E3A0 + idx*8]: 10 runtime stores.
//   store 1 = sounds objects by data offset (group +0x18 count, +0x10 base, +0xF1 flag; 0x4DD3390)
//   store 2 = music ext ids (group +0x94 count, +0x98 array of 10-byte records {u32 hash; u32 off; u16 flags})
// 0x4DA31B0(handle at deck+0x340) decodes {u32 id; u16 slot&0x7FF; u8 pool&0xF} -> pool slot pointer.
const STORES_RVA: usize = 0x0764_E3A0;
const POOLS_RVA: usize = 0x0AB7_3AA0;
const POOL_STRIDE_RVA: usize = 0x0AB7_3A88;
const POOL_BYTES: usize = 0x8AD0;
// ---- Session 97 (probe v0.31.0): music provider bundle internals (read-only) ----
// RE: evidence/run46/RE/BUNDLE_ANATOMY.md. The deck handle at deck+0x340 resolves to the CONTAINER
// provider (factory type 8, vtable RVA 0x65F9580, ctor 0x20D8050): +0x184 u32 child count (<=16),
// +0xB4 u16[16] child pool-5 slot handles, +0x7C u16 wave handle -> *(u64*)(base+0xA9246E8) +
// (i16)handle*0x868 (resolver 0x5181E40/0x5181DF0). Children are type 0x11 leaves (vtable 0x65F7E20,
// ctor 0x50C1630, 0x240 B; wave-slot handle at +0x21C -> static 16-byte table at base+0x9AED9D8,
// resolver 0x4DCC4D0) and type 0x0C containers (vtable 0x65F9010, ctor 0x520FFD0, 0x138 B).
// The seek/remain/status fields of 0x4F1E610 live in the LEAVES, not in the container that the
// v0.30.0 prov_tick read (that is why they looked constant: the container only holds the start
// offset at +0x20/+0x30).
const WAVE_TABLE_RVA: usize = 0x0A92_46E8;
const WAVE_STRIDE: usize = 0x868;
const WAVE_DUMP: usize = 0x100;
const WAVE_SLOT_TABLE_RVA: usize = 0x09AE_D9D8;
const PARENT_DUMP: usize = 0x1D0;
const CHILD_DUMP: usize = 0x240;
const BUNDLE_CHUNK: usize = 0x60;
const PARENT_VT: u32 = 0x065F_9580;
const LEAF_VT: u32 = 0x065F_7E20;
const CONT_VT: u32 = 0x065F_9010;
// ---- Session 100 (probe v0.33.0): lightweight leaf watch + wave line (read-only) ----
// A dedicated thread polls every 220 ms with absolute GetTickCount64 timestamps so the heavy
// PERIODIC dumps (full bundle hex, container-table scans) cannot starve leaf dynamics in the
// 1-2 s window after f94=2. Full bundle dumps in diag_thread are gated to new provider /
// state or +0xFE change / at most once per 30 s.
// v0.33.0 adds one `wave` row per deck sample (fields from evidence/run49/RE/WAVE_FIELDS.md)
// and decodes each `slot16` raw hex into s0..s3 dwords next to the raw value.
// v0.34.0 (session 101): the stop bit is [provider+0xF8] & 0x10 (not +0x1F: the decompiler
// prints `*(byte*)(param_1 + 0x1f)` on a longlong* = +0xF8). Adds a `bitflip` row whenever
// f7/f8/f9/f1f of a watched provider changes (old -> new, s1, u120, wait timestamp +0x48 and
// the timer-table value from DAT_14aa31a7c), plus `t48`/`nowtbl` on parent/cont/leaf rows and
// a one-time `wavevt` dump of the wave object's vtable qwords.
// v0.35.0 (session 102): ungated `pf8`/`p7f` (+0xF8/+0x7F) and `prov_ptr` (parent pointer) on
// every leafwatch row so state_set <-> leafwatch joins bind by (pointer, vtbl), not reused slot;
// plus A2 R1 fields `st20`/`st28` (station deck pointers) and `deck+0x60..0x62` on parent rows.
// `ring` (3b) is NOT added: VOICE_CHAIN.md proved the deck -> voice -> decoder+0x100 chain is
// not derivable read-only from static RE.
// v0.36.0 (session 104, A1_CACHE.md / A2_BRANCH.md): hooks v0.11.0 (detour20 on voice_start
// 0x7FC70) publish captured voices into the named shared section Local\KonchelgaVoiceBridge.v1;
// the probe reads it read-only and adds one `voice` row per capture plus a periodic `ring` row
// (every leafwatch tick, up to 4 decoders) with decoder+0x100 ring cap/fill/write, voice pos/
// total/flags, song = u32[[slot+0xC0]+4] and the header samples; wave rows add w+0xc0 / c0+4 /
// c0+0xc; parent rows add A2 discriminators d9c/d318/d330/d2f0/d2f8/d328/d350/d358/d80/d88;
// s4_gate rows add handle refcounts r1/r2 and epoch.
// v0.40.0 (session 108, A1_TRANSFER.md / A2_VINIT.md): D63 fix — voice mgr/limit are read
// through the pointer DAT_14a924088 (dev = *(u64*)(base+0xA924088); mgr = dev+0x1660;
// limit = u32[dev+0x1548]), both in `handle` and `s4_gate`/`state_trace`. `decseek` adds
// ring cap/fill/free (dec+0x100), blkq q0/q1 + free XApu slots, len_ok (seek0 in 1..=640)
// and the derived `stop_branch` (which return-0 branch of the pump FUN_144e641f0 would fire).
// New `v_writer` rows + `vw_*` fields on `handle` come from Local\KonchelgaVWriterBridge.v1
// (hooks v0.12.0 detour21 on FUN_140035c50, read-only).
// v0.41.0 (session 111, run 57): BANKMAP_KEYS adds our rayskiye container key 0x5AD782C9
// ("ray") after moving rayskiye AWC into core.radiostation.flash_fm.rpf and re-keying
// table1[4991] / leaf 0x70AF47E1 / BankSizes from 0x7CA79C8F to 0x5AD782C9.  Read-only map
// lookup and all observer offsets unchanged.
// v0.42.0 (session 121, run 62): MOBLAND 0x657C50D8 added as third watch target ("mob") in
// leafwatch (deck/parent/wave/leaf/handle rows), INITIAL/PERIODIC full-object snapshots and
// known_hash_label; BANKMAP_KEYS adds the three MOBLAND container/BankSizes keys
// 0xBA0E6C42/0xFEA5F498/0x4A1B5BC6 ("mob1"/"mob2"/"mob3").  No new observer offsets.
const PROBE_VERSION: &str = "0.42.0";
const SLOT16_TABLE_RVA: usize = 0x09AE_D9D8; // same table as WAVE_SLOT_TABLE_RVA
const LEAFWATCH_INTERVAL_MS: u32 = 220;
const LEAFWATCH_MAX_HANDLE: u16 = 0x2000;
// ---- Session 101 (probe v0.34.0): stop-bit / wait-timer constants (read-only RE) ----
// FUN_144de2a30: p+0x48 = DAT_14aa31a7c[(p[+0x7f] & 0x1f) << 5]; p[+0xF8] |= 0x10.
// FUN_144ddab50 keeps ticking while (now_table - p[+0x48]) < 0xEA61 (60001 ms).
const WAIT_TIMER_TABLE_RVA: usize = 0x0AA3_1A7C;
const WAIT_TIMEOUT_MS: u32 = 0xEA61;
const BITF_STOP: u8 = 0x10; // stop/wait bit inside provider byte +0xF8
const BUNDLE_DUMP_MIN_MS: u64 = 30_000;
// ---- Session 95 (probe v0.29.0): state-4 gate inputs (RE A2) + provider slot data (RE A3) ----
// v0.40.0 (D63, A2_VINIT §1): DAT_14a924088 is a POINTER to the heap audio device (0x3DD90 B).
// FUN_144da4590() returns mgr = *(u64*)(base+0xA924088) + 0x1660; FUN_144da4540 reads
// limit = u32[*(u64*)(base+0xA924088) + 0x1548]. v0.37.0..v0.39.0 read static BSS (no deref).
// state 4 -> 5 gate (FUN_140127220): h = u16[deck+0x50];
//   FUN_1451cca70(h) -> FUN_144da4540(v, w): (w & 0x7fff) != 0x7fff && v <= u32[DAT_14a924088 + 0x1548]
//   FUN_140279ff0(h) = ((h >> 8) << 8 | u8[mgr + 0x60e + h*8]) & 0xff01  (non-zero -> kill(3) when g1 == 0)
// Provider voice data block D = *(usize*)(pools + pool*0x8AD0 + 0x8AC0) + slot*stride.
const VOICE_MGR_RVA: usize = 0x0A92_4088;
const VOICE_MGR_BASE_OFF: usize = 0x1660;
const VOICE_MGR_LIMIT_OFF: usize = 0x1548;

// ---- Session 106 (probe v0.38.0, A1_LOAD.md / A2_ISSUER.md): read-only cache / decseek / handle ----
// Cache (per-wave): cache = *(u64*)(wave + 0xC8) [from FUN_141488d00/1443b23b0/1443b2580 ->
// FUN_1411ca840]; count = u16[cache+8], base = u64[cache+0], entry stride 0xB0:
//   +4 u64 key = block<<32|song, +0xC i32 state (0 empty / 1 requested / 4 loaded / 5 evictable),
//   +0x8C i32 refcount, +0xA0 u64 data_ptr.
// Pump gate table: DAT_149ae8c90 (RVA 0x9AE8C90) + [dec+0x5b58]*0xC; queue counts
// DAT_149ae8c74 / 0x9AE8C84; load-trigger queue DAT_149ab8170..0x9AB8188.
// v writer: FUN_140035c50 (0x35C50) sets v = param_4 iff refcount#1 (+0x1e08+h*2) -> 0 and
// param_4 >= limit; alloc_h FUN_140c40d40 (0xC40D40) sets refcount#2 (+0x2408+h*2) = 1 if -1;
// free_h FUN_14006ff90 (0x6FF90) sets w |= 0x7fff, v = 0, refcount#2 = -1, epoch = 0.
const CACHE_PTR_WAVE_OFF: usize = 0xC8;
const CACHE_ENTRY_BYTES: usize = 0xB0;
const CACHE_KEY_OFF: usize = 0x4;
const CACHE_STATE_OFF: usize = 0xC;
const CACHE_REF_OFF: usize = 0x8C;
const CACHE_DATA_OFF: usize = 0xA0;
const GATE_TABLE_RVA: usize = 0x09AE_8C90;
const BLOCK_QUEUE_A_RVA: usize = 0x09AE_8C74;
const BLOCK_QUEUE_B_RVA: usize = 0x09AE_8C84;
const FREE_XAPU_SLOTS_RVA: usize = 0x09AE_8C6C;
const LOAD_QUEUE_BASE_RVA: usize = 0x09AB_8170;
// A1_TRANSFER §5/§6: FUN_144e64710 rejects packets with len >= 0x281 (XApu slot 0x280 B).
const A1_PKT_LEN_MAX: u16 = 0x0280;
const OUR_SONG: u32 = 4990;
const OUR_CLASS8_OFF: u32 = 0x0092_2E6F;    // our class-8 0x852BF263 offset in v0.30.0 sounds_common data
const STOCK_GOOD4U_OFF: u32 = 0x0088_2C8F;  // stock good_4_u class-8 0x124EE6F9 offset in base
const STOCK_2PHONES_OFF: u32 = 0x0089_3F59; // stock 2_PHONES class-8 0x9FDF8718 offset in base
const OUR_ID: u32 = 0x0021_7FA6;            // runtime id of our class-15 (0x200000 | 98214)
const STOCK_2PHONES_ID: u32 = 0x0021_7B3A;  // runtime id of 2_PHONES class-15 (0x200000 | 97082)

// ---- Session 78 (probe v0.22): read-only BankSizes map probe + extra stock leaf windows ----
// 0x1D28790 builds a SwissTable-like map (buckets of 16 x 24-byte slots + 16 control bytes = 0x190)
// keyed by BankSizes row key (container hash), value = {size, loaded, header, group, flag}.
// Globals: dword[RVA 0x09AB7D80] = bucket count (power of two), qword[RVA 0x09AB7D88] = buckets.
// The probe only reads this map; it never calls game code and never writes memory.
const BANKSIZES_MAP_COUNT_RVA: usize = 0x09AB_7D80;
const BANKSIZES_MAP_PTR_RVA: usize = 0x09AB_7D88;
const BANKMAP_BUCKET_BYTES: usize = 0x190;
const STOCK_WINDOWS: &[(&str, u32)] = &[
    ("ours", OUR_CLASS8_OFF),
    ("good4u", STOCK_GOOD4U_OFF),
    ("2phones", STOCK_2PHONES_OFF),
    ("f1901", 0x0088_2787),
    ("candy", 0x0088_28F7),
    ("dvno", 0x0088_2A67),
    ("friends", 0x0088_2BD7),
    ("heat", 0x0088_2D47),
    ("lemon", 0x0088_2EB7),
    ("wild", 0x0088_3449),
];
const BANKMAP_KEYS: &[(&str, u32)] = &[
    ("ours", 0xCD34_0973),
    ("new", 0x4309_E344),
    ("ray", 0x5AD7_82C9),
    ("good4u", 0x819E_CF49),
    ("2phones", 0xB28A_65E1),
    ("f1901", 0xA388_35ED),
    ("candy", 0xF0AF_6AEB),
    ("dvno", 0x7FBC_BD7C),
    ("friends", 0xA55B_962D),
    ("heat", 0x9AB4_0C44),
    ("wild", 0xADD3_3AAE),
    // v0.42.0 (session 121): MOBLAND container / BankSizes keys (build-v0.47.0.json).
    ("mob1", 0xBA0E_6C42),
    ("mob2", 0xFEA5_F498),
    ("mob3", 0x4A1B_5BC6),
];
static LAST_BANKMAP_NB: AtomicUsize = AtomicUsize::new(usize::MAX);

static GAME_BASE: AtomicUsize = AtomicUsize::new(0);
static ORIG_TRAMP: AtomicUsize = AtomicUsize::new(0);
static REG_TRAMP: AtomicUsize = AtomicUsize::new(0);
static HOOK_CALLS: AtomicUsize = AtomicUsize::new(0);
static REG_CALLS: AtomicUsize = AtomicUsize::new(0);
static NATIVE_REGISTERED: AtomicBool = AtomicBool::new(false);
static SCAN_BYTES: AtomicUsize = AtomicUsize::new(0);
static LOG_PATH: OnceLock<PathBuf> = OnceLock::new();
static DIAG_MGR: AtomicUsize = AtomicUsize::new(0);
static DIAG_STARTED: AtomicBool = AtomicBool::new(false);

#[repr(C)]
struct MemoryBasicInformation {
    base_address: *mut c_void,
    allocation_base: *mut c_void,
    allocation_protect: u32,
    partition_id: u16,
    _pad: u16,
    region_size: usize,
    state: u32,
    protect: u32,
    region_type: u32,
}

#[repr(C)]
struct LdrDllNotificationData {
    flags: u32,
    _pad: u32,
    _full_dll_name: *const c_void,
    _base_dll_name: *const c_void,
    dll_base: *mut c_void,
    size_of_image: u32,
}

type LdrDllNotificationFn =
    unsafe extern "system" fn(u32, *const LdrDllNotificationData, *mut c_void);
type LdrRegisterDllNotificationFn =
    unsafe extern "system" fn(u32, LdrDllNotificationFn, *mut c_void, *mut *mut c_void) -> i32;

unsafe extern "system" {
    fn GetModuleHandleW(lp_module_name: *const u16) -> *mut c_void;
    fn GetProcAddress(h_module: *mut c_void, lp_proc_name: *const u8) -> *mut c_void;
    fn GetModuleFileNameW(h_module: *mut c_void, lp_filename: *mut u16, n_size: u32) -> u32;
    fn VirtualProtect(
        lp_address: *mut c_void,
        dw_size: usize,
        fl_new_protect: u32,
        lpfl_old_protect: *mut u32,
    ) -> i32;
    fn VirtualAlloc(
        lp_address: *mut c_void,
        dw_size: usize,
        fl_allocation_type: u32,
        fl_protect: u32,
    ) -> *mut c_void;
    fn VirtualQuery(
        lp_address: *const c_void,
        lp_buffer: *mut MemoryBasicInformation,
        dw_length: usize,
    ) -> usize;
    fn FlushInstructionCache(
        h_process: *mut c_void,
        lp_base_address: *const c_void,
        dw_size: usize,
    ) -> i32;
    fn GetCurrentProcess() -> *mut c_void;
    fn GetCurrentProcessId() -> u32;
    fn GetCurrentThreadId() -> u32;
    fn ReadProcessMemory(
        h_process: *mut c_void,
        lp_base_address: *const c_void,
        lp_buffer: *mut c_void,
        n_size: usize,
        lp_number_of_bytes_read: *mut usize,
    ) -> i32;
    fn CreateThread(
        lp_thread_attributes: *mut c_void,
        dw_stack_size: usize,
        lp_start_address: unsafe extern "system" fn(*mut c_void) -> u32,
        lp_parameter: *mut c_void,
        dw_creation_flags: u32,
        lp_thread_id: *mut u32,
    ) -> *mut c_void;
    fn Sleep(dw_milliseconds: u32);
    fn GetTickCount64() -> u64;
}

fn visible_wheel_flags(flags: u32) -> bool {
    (flags & 0x0C) != 4 && (flags & 0x30) != 0x10
}

fn jump_stub(dest: usize) -> [u8; 14] {
    let mut stub = [0u8; 14];
    stub[..6].copy_from_slice(&[0xFF, 0x25, 0x00, 0x00, 0x00, 0x00]);
    stub[6..].copy_from_slice(&(dest as u64).to_le_bytes());
    stub
}

/// `mov rax, imm64; jmp rax` plus NOPs, for a 16-byte function prologue.
fn jump_stub16(dest: usize) -> [u8; 16] {
    let mut stub = [0x90u8; 16];
    stub[0] = 0x48;
    stub[1] = 0xB8;
    stub[2..10].copy_from_slice(&(dest as u64).to_le_bytes());
    stub[10] = 0xFF;
    stub[11] = 0xE0;
    stub
}

fn hex(bytes: &[u8]) -> String {
    let mut out = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        out.push_str(&format!("{b:02x}"));
    }
    out
}

/// Pure inverse of `hex`; returns None on odd length or non-hex digits.
fn hex_to_bytes(s: &str) -> Option<Vec<u8>> {
    if s.len() % 2 != 0 {
        return None;
    }
    let b = s.as_bytes();
    let mut out = Vec::with_capacity(s.len() / 2);
    for pair in b.chunks_exact(2) {
        let hi = (pair[0] as char).to_digit(16)?;
        let lo = (pair[1] as char).to_digit(16)?;
        out.push(((hi << 4) | lo) as u8);
    }
    Some(out)
}

/// Refuse to patch anything except the exact list whose 141 IDs were decoded offline
/// to class-16 stations with the expected 0x00200000 bank prefix.
fn list_guard(ids: &[u32]) -> Result<(), &'static str> {
    if ids.len() != EXPECTED_IDS.len() {
        return Err("count is not the verified 141");
    }
    for (i, &id) in ids.iter().enumerate() {
        if id & 0xFFF0_0000 != EXPECTED_PREFIX {
            return Err("unexpected bank prefix");
        }
        if id != EXPECTED_IDS[i] {
            return Err("IDs differ from the offline-verified RADIO_STATIONS_01 dump");
        }
    }
    Ok(())
}

/// Copy-on-write: header + count entries + one new ID. Never writes into `original`.
fn build_patched_list(original: &[u8], count: usize, new_id: u32) -> Option<Vec<u8>> {
    if count == 0 || count > u8::MAX as usize - 1 {
        return None;
    }
    let needed = 8usize.checked_add(count.checked_mul(4)?)?;
    if original.len() < needed {
        return None;
    }
    let mut out = Vec::with_capacity(needed + 4);
    out.extend_from_slice(&original[..needed]);
    out[5] = (count + 1) as u8;
    out.extend_from_slice(&new_id.to_le_bytes());
    Some(out)
}

fn pe_image_size(base: usize) -> Option<usize> {
    let pe = read_u32(base + 0x3C)? as usize;
    if pe == 0 || pe > 0x1000 || read_u32(base + pe)? != 0x0000_4550 {
        return None;
    }
    read_u32(base + pe + 24 + 56).map(|v| v as usize)
}

unsafe fn query_region(addr: usize) -> Option<MemoryBasicInformation> {
    let mut mbi = MemoryBasicInformation {
        base_address: std::ptr::null_mut(),
        allocation_base: std::ptr::null_mut(),
        allocation_protect: 0,
        partition_id: 0,
        _pad: 0,
        region_size: 0,
        state: 0,
        protect: 0,
        region_type: 0,
    };
    let n = unsafe {
        VirtualQuery(
            addr as *const c_void,
            &mut mbi,
            std::mem::size_of::<MemoryBasicInformation>(),
        )
    };
    (n != 0).then_some(mbi)
}

// Session 53: keep the log file open. Runs 15-16 showed frame hitches growing with the probe
// line rate (10k lines in run 14 -> 26k in run 15 -> 43k in run 16, ~145 lines/s), because every
// line reopened and closed the file. One persistent handle with a per-line flush keeps the log
// durable without the open/close syscalls.
static LOG_FILE: Mutex<Option<File>> = Mutex::new(None);

fn log_line(msg: &str) {
    let Some(path) = LOG_PATH.get() else { return };
    let mut guard = match LOG_FILE.lock() {
        Ok(g) => g,
        Err(_) => return,
    };
    if guard.is_none() {
        if let Ok(f) = OpenOptions::new().create(true).append(true).open(path) {
            *guard = Some(f);
        }
    }
    if let Some(f) = guard.as_mut() {
        let _ = writeln!(f, "{msg}");
        let _ = f.flush();
    }
}

unsafe fn read_bytes(addr: usize, out: &mut [u8]) -> bool {
    if addr < 0x10000 {
        return false;
    }
    let mut got = 0usize;
    unsafe {
        ReadProcessMemory(
            GetCurrentProcess(),
            addr as *const c_void,
            out.as_mut_ptr().cast(),
            out.len(),
            &mut got,
        ) != 0
            && got == out.len()
    }
}

fn read_u8(addr: usize) -> Option<u8> {
    let mut b = [0u8; 1];
    unsafe { read_bytes(addr, &mut b) }.then(|| b[0])
}

fn read_u16(addr: usize) -> Option<u16> {
    let mut b = [0u8; 2];
    unsafe { read_bytes(addr, &mut b) }.then(|| u16::from_le_bytes(b))
}

fn read_u32(addr: usize) -> Option<u32> {
    let mut b = [0u8; 4];
    unsafe { read_bytes(addr, &mut b) }.then(|| u32::from_le_bytes(b))
}

fn read_u64(addr: usize) -> Option<u64> {
    let mut b = [0u8; 8];
    unsafe { read_bytes(addr, &mut b) }.then(|| u64::from_le_bytes(b))
}

fn read_usize(addr: usize) -> Option<usize> {
    read_u64(addr).map(|v| v as usize)
}

fn is_title_image(base: usize) -> bool {
    let mut dos = [0u8; 2];
    if !unsafe { read_bytes(base, &mut dos) } || u16::from_le_bytes(dos) != 0x5A4D {
        return false;
    }
    let Some(pe_off) = read_u32(base + 0x3C) else {
        return false;
    };
    let pe_off = pe_off as usize;
    if pe_off == 0 || pe_off > 0x1000 || read_u32(base + pe_off) != Some(0x0000_4550) {
        return false;
    }
    if read_u16(base + pe_off + 24) != Some(0x020B) {
        return false;
    }
    read_u32(base + pe_off + 24 + 56).is_some_and(|size| size >= 0x0A00_0000)
}

unsafe fn find_game_base() -> usize {
    let main = unsafe { GetModuleHandleW(std::ptr::null()) } as usize;
    if is_title_image(main) {
        return main;
    }
    let module_name: Vec<u16> = "game_scarlett_master.exe\0".encode_utf16().collect();
    let by_name = unsafe { GetModuleHandleW(module_name.as_ptr()) } as usize;
    if is_title_image(by_name) {
        return by_name;
    }
    let mut addr = 0x10000usize;
    let mut mbi = MemoryBasicInformation {
        base_address: std::ptr::null_mut(),
        allocation_base: std::ptr::null_mut(),
        allocation_protect: 0,
        partition_id: 0,
        _pad: 0,
        region_size: 0,
        state: 0,
        protect: 0,
        region_type: 0,
    };
    while addr < 0x7FFF_FFFF_0000 {
        let n = unsafe {
            VirtualQuery(
                addr as *const c_void,
                &mut mbi,
                std::mem::size_of::<MemoryBasicInformation>(),
            )
        };
        if n == 0 {
            break;
        }
        let region_base = mbi.base_address as usize;
        if mbi.state == MEM_COMMIT
            && mbi.region_type == MEM_IMAGE
            && region_base >= 0x10000
            && is_title_image(region_base)
        {
            return region_base;
        }
        let next = region_base.saturating_add(mbi.region_size);
        if next <= addr {
            break;
        }
        addr = next;
    }
    0
}

unsafe fn attach_to_title(base: usize) {
    if GAME_BASE
        .compare_exchange(0, base, Ordering::SeqCst, Ordering::SeqCst)
        .is_err()
    {
        return;
    }
    log_line(&format!(
        "title image mapped at {base:#x} (is_title={})",
        is_title_image(base)
    ));
    match unsafe { install_hook(base) } {
        Ok(()) => log_line(&format!(
            "InitStations hook armed at {:#x}, trampoline={:#x}",
            base + INIT_STATIONS_RVA,
            ORIG_TRAMP.load(Ordering::SeqCst)
        )),
        Err(e) => log_line(&format!("InitStations hook FAILED: {e}")),
    }
    match unsafe { install_hook16(base) } {
        Ok(()) => log_line(&format!(
            "RegisterRadioList hook armed at {:#x}, trampoline={:#x}",
            base + REGISTER_LIST_RVA,
            REG_TRAMP.load(Ordering::SeqCst)
        )),
        Err(e) => log_line(&format!("RegisterRadioList hook FAILED: {e}")),
    }
}

unsafe extern "system" fn ldr_notification(
    reason: u32,
    data: *const LdrDllNotificationData,
    _context: *mut c_void,
) {
    if reason != 1 || data.is_null() {
        return;
    }
    let data = unsafe { &*data };
    let base = data.dll_base as usize;
    if data.size_of_image >= 0x0A00_0000 && is_title_image(base) {
        unsafe { attach_to_title(base) };
    }
}

unsafe fn register_title_notification() {
    let ntdll_name: Vec<u16> = "ntdll.dll\0".encode_utf16().collect();
    let ntdll = unsafe { GetModuleHandleW(ntdll_name.as_ptr()) };
    if ntdll.is_null() {
        log_line("loader notification FAILED: ntdll.dll not found");
        return;
    }
    let proc = unsafe {
        GetProcAddress(ntdll, b"LdrRegisterDllNotification\0".as_ptr() as *const u8)
    };
    if proc.is_null() {
        log_line("loader notification FAILED: LdrRegisterDllNotification not found");
        return;
    }
    let register: LdrRegisterDllNotificationFn = unsafe { std::mem::transmute(proc) };
    let mut cookie: *mut c_void = std::ptr::null_mut();
    let status =
        unsafe { register(0, ldr_notification, std::ptr::null_mut(), &mut cookie) };
    if status >= 0 {
        log_line("loader notification: registered; waiting for title image");
    } else {
        log_line(&format!("loader notification FAILED: status={status:#x}"));
    }
}

unsafe fn install_hook(base: usize) -> Result<(), String> {
    let target = base + INIT_STATIONS_RVA;
    let mut current = [0u8; 14];
    if !unsafe { read_bytes(target, &mut current) } {
        return Err(format!("InitStations unreadable at {target:#x}"));
    }
    if current != INIT_BYTES {
        return Err(format!(
            "InitStations bytes differ at {target:#x}: {}",
            hex(&current)
        ));
    }

    let tramp = unsafe {
        VirtualAlloc(
            std::ptr::null_mut(),
            64,
            MEM_COMMIT | 0x2000,
            PAGE_EXECUTE_READWRITE,
        )
    } as usize;
    if tramp == 0 {
        return Err("VirtualAlloc trampoline failed".into());
    }
    unsafe {
        std::ptr::copy_nonoverlapping(INIT_BYTES.as_ptr(), tramp as *mut u8, 14);
        let back = jump_stub(base + INIT_STATIONS_RVA + 14);
        std::ptr::copy_nonoverlapping(back.as_ptr(), (tramp + 14) as *mut u8, 14);
    }
    ORIG_TRAMP.store(tramp, Ordering::SeqCst);

    let mut old = 0u32;
    if unsafe { VirtualProtect(target as *mut c_void, 14, PAGE_EXECUTE_READWRITE, &mut old) } == 0
    {
        return Err("VirtualProtect(InitStations) failed".into());
    }
    let stub = jump_stub(hook_init_stations as *const () as usize);
    unsafe {
        std::ptr::copy_nonoverlapping(stub.as_ptr(), target as *mut u8, 14);
        let mut ign = 0u32;
        VirtualProtect(target as *mut c_void, 14, old, &mut ign);
        FlushInstructionCache(GetCurrentProcess(), target as *const c_void, 14);
    }
    Ok(())
}

unsafe fn install_hook16(base: usize) -> Result<(), String> {
    let target = base + REGISTER_LIST_RVA;
    let mut current = [0u8; 16];
    if !unsafe { read_bytes(target, &mut current) } {
        return Err(format!("RegisterRadioList unreadable at {target:#x}"));
    }
    if current != REGISTER_BYTES {
        return Err(format!(
            "RegisterRadioList bytes differ at {target:#x}: {}",
            hex(&current)
        ));
    }

    let tramp = unsafe {
        VirtualAlloc(
            std::ptr::null_mut(),
            64,
            MEM_COMMIT | 0x2000,
            PAGE_EXECUTE_READWRITE,
        )
    } as usize;
    if tramp == 0 {
        return Err("VirtualAlloc RegisterRadioList trampoline failed".into());
    }
    unsafe {
        std::ptr::copy_nonoverlapping(REGISTER_BYTES.as_ptr(), tramp as *mut u8, 16);
        let back = jump_stub16(target + 16);
        std::ptr::copy_nonoverlapping(back.as_ptr(), (tramp + 16) as *mut u8, 16);
    }
    REG_TRAMP.store(tramp, Ordering::SeqCst);

    let mut old = 0u32;
    if unsafe { VirtualProtect(target as *mut c_void, 16, PAGE_EXECUTE_READWRITE, &mut old) } == 0 {
        return Err("VirtualProtect(RegisterRadioList) failed".into());
    }
    let stub = jump_stub16(hook_register_list as *const () as usize);
    unsafe {
        std::ptr::copy_nonoverlapping(stub.as_ptr(), target as *mut u8, 16);
        let mut ign = 0u32;
        VirtualProtect(target as *mut c_void, 16, old, &mut ign);
        FlushInstructionCache(GetCurrentProcess(), target as *const c_void, 16);
    }
    Ok(())
}

unsafe fn find_music_meta() -> Option<usize> {
    log_line(&format!(
        "native registration: bounded metadata scan start (budget {} MiB)",
        MAX_SCAN_TOTAL / (1024 * 1024)
    ));
    let mut mbi = MemoryBasicInformation {
        base_address: std::ptr::null_mut(),
        allocation_base: std::ptr::null_mut(),
        allocation_protect: 0,
        partition_id: 0,
        _pad: 0,
        region_size: 0,
        state: 0,
        protect: 0,
        region_type: 0,
    };
    let mut addr = 0x10000usize;
    const WINDOW: usize = 0x4_0000;
    while addr < 0x7FFF_FFFF_0000 {
        let n = unsafe {
            VirtualQuery(
                addr as *const c_void,
                &mut mbi,
                std::mem::size_of::<MemoryBasicInformation>(),
            )
        };
        if n == 0 {
            break;
        }
        let base = mbi.base_address as usize;
        let size = mbi.region_size;
        // The decoded audio-config lives in a private read/write heap block, not in
        // executable code, mapped archive pages or the multi-gigabyte layer heaps.
        let allowed = matches!(mbi.protect, 0x02 | 0x04) && mbi.region_type == 0x2_0000;
        if mbi.state == MEM_COMMIT && allowed && size >= 16 && size <= MAX_REGION {
            if SCAN_BYTES.load(Ordering::Relaxed) >= MAX_SCAN_TOTAL {
                log_line("native registration: scan budget exhausted; stopping search");
                break;
            }
            let end = base.saturating_add(size);
            let mut cursor = base;
            while cursor < end {
                let take = WINDOW.min(end - cursor);
                let scanned = SCAN_BYTES.fetch_add(take, Ordering::Relaxed) + take;
                if scanned > MAX_SCAN_TOTAL {
                    log_line("native registration: scan budget exhausted mid-region");
                    return None;
                }
                let mut chunk = vec![0u8; take];
                if unsafe { read_bytes(cursor, &mut chunk) } {
                    if let Some(pos) = chunk.windows(8).position(|w| w == MUSIC_MAGIC) {
                        let raw = cursor + pos - 8;
                        if let Some(meta) = parse_music_index(raw) {
                            return Some(meta);
                        }
                    }
                }
                cursor = cursor.saturating_add(take.saturating_sub(7));
            }
        }
        let next = base.saturating_add(size);
        if next <= addr {
            break;
        }
        addr = next;
    }
    log_line(&format!(
        "native registration: scan end, {} MiB searched",
        SCAN_BYTES.load(Ordering::Relaxed) / (1024 * 1024)
    ));
    None
}

unsafe fn parse_music_index(raw: usize) -> Option<usize> {
    let data_len = read_u32(raw + 4)? as usize;
    if data_len < 32 || data_len > 0x1000_0000 {
        return None;
    }
    let mut p = raw + 8 + data_len;
    let len0 = read_u32(p)? as usize;
    if len0 > 0x1000_0000 {
        return None;
    }
    p += 4 + len0;
    let len1 = read_u32(p)? as usize;
    if len1 > 0x1000_0000 {
        return None;
    }
    p += 4 + len1;
    let count = read_u32(p)? as usize;
    if count == 0 || count > 1_500_000 || p + 4 + count * 8 > 0x7FFF_FFFF_0000 {
        return None;
    }
    let mut index = vec![0u8; count * 8];
    if !unsafe { read_bytes(p + 4, &mut index) } {
        return None;
    }
    for i in 0..count {
        let h = u32::from_le_bytes(index[i * 8..i * 8 + 4].try_into().ok()?);
        if h != STATION_HASH {
            continue;
        }
        let off = u32::from_le_bytes(index[i * 8 + 4..i * 8 + 8].try_into().ok()?) as usize;
        let meta = raw + 8 + off;
        let mut head = [0u8; 16];
        if !unsafe { read_bytes(meta, &mut head) } || head[0] != 16 {
            continue;
        }
        if u32::from_le_bytes(head[8..12].try_into().ok()?) != STATION_HASH {
            continue;
        }
        if u32::from_le_bytes(head[12..16].try_into().ok()?) != 24000 {
            continue;
        }
        log_line(&format!(
            "native registration: found schema-86 music resource at {raw:#x}, station meta={meta:#x}"
        ));
        return Some(meta);
    }
    None
}

unsafe fn register_native_station(mgr: usize) {
    if NATIVE_REGISTERED.swap(true, Ordering::SeqCst) {
        return;
    }
    let count = read_u32(mgr + MGR_NUM_STATIONS).unwrap_or(0) as usize;
    for i in 0..count.min(MAX_STATIONS) {
        let st = read_usize(mgr + MGR_STATIONS_ARRAY + i * 8).unwrap_or(0);
        if st < 0x10000 {
            continue;
        }
        let meta = read_usize(st + STATION_META_OFF).unwrap_or(0);
        if meta >= 0x10000 && read_u32(meta + 0x08) == Some(STATION_HASH) {
            log_line("native registration: station already present; skipping");
            return;
        }
    }
    let Some(meta) = (unsafe { find_music_meta() }) else {
        log_line("native registration: FAILED to find our class-16 object in loaded music resource");
        return;
    };
    if !DO_REGISTER {
        log_line(&format!(
            "native registration: DRY RUN found meta={meta:#x}; constructor not called"
        ));
        return;
    }
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        log_line("native registration: FAILED no game base");
        return;
    }
    type GameNew = unsafe extern "system" fn(usize) -> usize;
    type StationCtor = unsafe extern "system" fn(usize, usize);
    let game_new: GameNew = unsafe { std::mem::transmute(base + RVA_GAME_NEW) };
    let ctor: StationCtor = unsafe { std::mem::transmute(base + RVA_STATION_CTOR) };
    let st = unsafe { game_new(STATION_SIZE) };
    if st == 0 {
        log_line("native registration: FAILED game allocation");
        return;
    }
    unsafe { ctor(st, meta) };
    let idx = count.min(MAX_STATIONS - 1);
    unsafe {
        std::ptr::write_volatile((mgr + MGR_STATIONS_ARRAY + idx * 8) as *mut usize, st);
        std::ptr::write_volatile((mgr + MGR_NUM_STATIONS) as *mut u32, (idx + 1) as u32);
        std::ptr::write_volatile((mgr + MGR_DIRTY_SORT) as *mut u8, 1u8);
    }
    let flags = read_u32(meta + 1).unwrap_or(0);
    if visible_wheel_flags(flags) {
        let wheel = read_u32(mgr + MGR_NUM_WHEEL_STATIONS).unwrap_or(0);
        unsafe { std::ptr::write_volatile((mgr + MGR_NUM_WHEEL_STATIONS) as *mut u32, wheel + 1) };
    }
    log_line(&format!(
        "native registration: OK station_ptr={st:#x} meta={meta:#x} index={idx} flags={flags:#x}"
    ));
}

/// Build a private copy of the station list, append our ID there, and give the
/// copy to the original RegisterRadioList. The original resource is never written,
/// so an unknown capacity can no longer be overrun.
unsafe fn patch_station_list(list: usize) -> usize {
    let base = GAME_BASE.load(Ordering::SeqCst);
    let image_size = if base != 0 { pe_image_size(base) } else { None };
    let inside_image = match (base != 0, image_size) {
        (true, Some(size)) => list >= base && list < base.saturating_add(size),
        _ => false,
    };
    let region = unsafe { query_region(list) };
    let region_text = match region {
        Some(ref m) => format!(
            "region_base={:#x} region_size={:#x} state={:#x} protect={:#x} type={:#x}",
            m.base_address as usize, m.region_size, m.state, m.protect, m.region_type
        ),
        None => "region=unknown".to_string(),
    };
    let mut head = [0u8; 16];
    let head_ok = unsafe { read_bytes(list, &mut head) };
    log_line(&format!(
        "list info: list_ptr={list:#x} game_base={base:#x} inside_image={inside_image} \
         image_size={} header={} count_at_+5={} {region_text} capacity=unknown",
        image_size.map_or("unknown".to_string(), |v| format!("{v:#x}")),
        if head_ok { hex(&head) } else { "unreadable".to_string() },
        head.get(5).copied().unwrap_or(0),
    ));

    if list < 0x10000 || !head_ok {
        log_line(&format!("list patch: SKIP invalid list={list:#x}"));
        return list;
    }
    let count = head[5] as usize;
    if count == 0 || count >= 200 {
        log_line(&format!("list patch: SKIP invalid count={count}"));
        return list;
    }
    let needed = 8usize.saturating_add(count.saturating_mul(4));
    let mut original = vec![0u8; needed];
    if !unsafe { read_bytes(list, &mut original) } {
        log_line("list patch: SKIP original list unreadable");
        return list;
    }
    let ids: Vec<u32> = original[8..]
        .chunks_exact(4)
        .map(|c| u32::from_le_bytes(c.try_into().unwrap()))
        .collect();
    // Session 43: report native registration BEFORE the legacy 141-ID guard. When
    // class-14 works the list already has 142 entries, so the old guard would fail
    // and hide the evidence that our station is present.
    if let Some(index) = ids.iter().position(|&id| id == STATION_LIST_ID) {
        log_line(&format!("list patch: station ID already present at index {index}"));
    } else {
        log_line("list patch: station ID NOT present in the observed list");
    }
    if !PATCH_LIST {
        log_line(&format!("list patch: disabled (dry run); observed_count={count}"));
        return list;
    }
    if let Err(reason) = list_guard(&ids) {
        log_line(&format!("list patch: SKIP guard failed: {reason}"));
        return list;
    }
    let Some(patched) = build_patched_list(&original, count, STATION_LIST_ID) else {
        log_line("list patch: SKIP copy builder rejected the list");
        return list;
    };
    let buffer = unsafe {
        VirtualAlloc(
            std::ptr::null_mut(),
            patched.len(),
            MEM_COMMIT | MEM_RESERVE,
            PAGE_READWRITE,
        )
    };
    if buffer.is_null() {
        log_line("list patch: FAILED VirtualAlloc for copy");
        return list;
    }
    unsafe {
        std::ptr::copy_nonoverlapping(patched.as_ptr(), buffer.cast::<u8>(), patched.len());
    }
    let copy = buffer as usize;
    log_line(&format!(
        "list patch: OK appended ID={STATION_LIST_ID:#010x} at index {count}; count {count} -> {}; \
         buffer={copy:#x} copied={} bytes; original list at {list:#x} untouched",
        count + 1,
        patched.len()
    ));
    copy
}

/// The game calls RegisterRadioList(manager, list) with `list[5] = count` and
/// `list[8 + 4*i] = station hash`. Log the full list read-only so the missing
/// entry can be added to the actual resource instead of guessing.
unsafe extern "system" fn hook_register_list(mgr: usize, list: usize) {
    let seq = REG_CALLS.fetch_add(1, Ordering::SeqCst) + 1;
    if list < 0x10000 {
        log_line(&format!("RegisterRadioList #{seq}: invalid list={list:#x}"));
    } else {
        let count = read_u8(list + 5).unwrap_or(0) as usize;
        let mut raw = [0u8; 16];
        unsafe { read_bytes(list, &mut raw) };
        let mut found = false;
        let mut hashes = String::with_capacity(count * 11);
        for i in 0..count.min(512) {
            let h = read_u32(list + 8 + i * 4).unwrap_or(0);
            if h == STATION_HASH {
                found = true;
            }
            if i > 0 {
                hashes.push(',');
            }
            hashes.push_str(&format!("{h:#010x}"));
        }
        log_line(&format!(
            "RegisterRadioList #{seq}: mgr={mgr:#x} list={list:#x} count={count} \
             konchelga_present={found} raw={} hashes={hashes}",
            hex(&raw)
        ));
    }
    let effective_list = unsafe { patch_station_list(list) };
    let tramp = REG_TRAMP.load(Ordering::SeqCst);
    if tramp == 0 {
        log_line("RegisterRadioList: no trampoline; original not called");
        return;
    }
    let orig: unsafe extern "system" fn(usize, usize) = unsafe { std::mem::transmute(tramp) };
    unsafe { orig(mgr, effective_list) };
    log_line(&format!(
        "RegisterRadioList #{seq}: original returned; list_used={effective_list:#x} \
         (original={list:#x}, replaced={})",
        effective_list != list
    ));
}

unsafe fn log_state(tag: &str, mgr: usize, base: usize, call_ui: bool) {
    if mgr < 0x10000 {
        log_line(&format!("{tag}: invalid mgr={mgr:#x}"));
        return;
    }
    let num_stations = read_u32(mgr + MGR_NUM_STATIONS).unwrap_or(0);
    let num_wheel = read_u32(mgr + MGR_NUM_WHEEL_STATIONS).unwrap_or(0);
    let dirty = read_u8(mgr + MGR_DIRTY_SORT).unwrap_or(0);
    let ui_ptr = read_usize(mgr + MGR_UI_TABLE_PTR).unwrap_or(0);
    let ui_count = read_u16(mgr + MGR_UI_TABLE_COUNT).unwrap_or(0);
    let ui_cap = read_u16(mgr + MGR_UI_TABLE_COUNT + 2).unwrap_or(0);
    log_line(&format!(
        "{tag}: m_TotalStations={num_stations} m_NumWheelStations={num_wheel} dirty={dirty} \
         ui_table={ui_ptr:#x} m_UIStations.m_Count={ui_count} ui_cap={ui_cap}"
    ));

    let mut valid = 0usize;
    let mut visible_count = 0usize;
    let mut max_pos = 0u32;
    let mut max_idx = usize::MAX;
    let mut station_found = false;
    for i in 0..(num_stations as usize).min(MAX_STATIONS) {
        let Some(st_ptr) = read_usize(mgr + MGR_STATIONS_ARRAY + i * 8) else {
            continue;
        };
        if st_ptr < 0x10000 {
            continue;
        }
        valid += 1;
        let Some(meta) = read_usize(st_ptr + STATION_META_OFF) else {
            continue;
        };
        if meta < 0x10000 {
            continue;
        }
        let name_hash = read_u32(meta + 0x08).unwrap_or(0);
        let wheel_pos = read_u32(meta + 0x0C).unwrap_or(0);
        let flags = read_u32(meta + 1).unwrap_or(0);
        let visible = visible_wheel_flags(flags);
        if visible {
            visible_count += 1;
            if wheel_pos < 100_000 && wheel_pos > max_pos {
                max_pos = wheel_pos;
                max_idx = i;
            }
        }
        if name_hash == STATION_HASH {
            station_found = true;
            let mut raw = [0u8; 16];
            unsafe { read_bytes(meta, &mut raw) };
            log_line(&format!(
                "  STATION MATCH index={i} station_ptr={st_ptr:#x} settings={meta:#x} \
                 NameHash={name_hash:#010x} WheelPosition={wheel_pos} flags={flags:#x} \
                 visible={visible} settings[0..16]={}",
                hex(&raw)
            ));
        }
    }
    log_line(&format!(
        "{tag}: station_slots_valid={valid}/{num_stations} konchelga_station={station_found} \
         visible_stations={visible_count} max_visible_wheel_pos={max_pos} max_index={max_idx}"
    ));

    let mut ui_found = usize::MAX;
    if ui_ptr >= 0x10000 && ui_count <= 512 {
        for i in 0..ui_count as usize {
            let entry = ui_ptr + i * UI_ENTRY_STRIDE;
            let station_hash = read_u32(entry).unwrap_or(0);
            let label_hash = read_u32(entry + 4).unwrap_or(0);
            let icon = read_u64(entry + 8).unwrap_or(0);
            let extra = read_u32(entry + 0x10).unwrap_or(0);
            let reserved = read_u32(entry + 0x14).unwrap_or(0);
            let matched = station_hash == STATION_HASH;
            if matched {
                ui_found = i;
            }
            log_line(&format!(
                "  UI[{i}] station_hash={station_hash:#010x} label_hash={label_hash:#010x} \
                 icon={icon:#018x} extra={extra:#x} reserved={reserved:#x} match={matched}"
            ));
        }
    } else {
        log_line(&format!(
            "{tag}: UI table not readable (ptr={ui_ptr:#x} count={ui_count})"
        ));
    }
    if ui_found == usize::MAX {
        log_line(&format!(
            "{tag}: ui_item_konchelga=absent (searched {ui_count} entries)"
        ));
    } else {
        log_line(&format!("{tag}: ui_item_konchelga=present index={ui_found}"));
    }

    if call_ui && base != 0 {
        let mut entry = [0u8; 7];
        let entry_ok = unsafe { read_bytes(base + GET_UI_DATA_RVA, &mut entry) }
            && entry == GET_UI_BYTES;
        let global_mgr = read_usize(base + GET_UI_GLOBAL_RVA).unwrap_or(0);
        log_line(&format!(
            "{tag}: GetRadioStationUiData global_mgr={global_mgr:#x} mgr={mgr:#x} \
             entry_bytes_match={entry_ok}"
        ));
        if entry_ok && global_mgr >= 0x10000 {
            let get_ui: unsafe extern "system" fn(u32, *mut u8) =
                unsafe { std::mem::transmute(base + GET_UI_DATA_RVA) };
            let mut out = [0xA5u8; 24];
            unsafe { get_ui(STATION_HASH, out.as_mut_ptr()) };
            let returned_hash = u32::from_le_bytes(out[..4].try_into().unwrap());
            log_line(&format!(
                "{tag}: GetRadioStationUiData({STATION_HASH:#010X}) returned_hash={returned_hash:#010x} \
                 out={}",
                hex(&out)
            ));
        } else {
            log_line(&format!(
                "{tag}: GetRadioStationUiData skipped (entry_bytes_match={entry_ok}, \
                 global_mgr={global_mgr:#x})"
            ));
        }
    }
}

unsafe extern "system" fn hook_init_stations(mgr: usize) {
    let seq = HOOK_CALLS.fetch_add(1, Ordering::SeqCst) + 1;
    let base = GAME_BASE.load(Ordering::SeqCst);
    log_line(&format!(
        "--- InitStations call #{seq} enter mgr={mgr:#x} base={base:#x}"
    ));
    unsafe { log_state(&format!("pre#{seq}"), mgr, base, false) };
    let tramp = ORIG_TRAMP.load(Ordering::SeqCst);
    if tramp == 0 {
        log_line("no trampoline; original not called");
        return;
    }
    let orig: unsafe extern "system" fn(usize) = unsafe { std::mem::transmute(tramp) };
    unsafe { orig(mgr) };
    log_line(&format!("--- InitStations call #{seq} original returned"));
    unsafe { log_state(&format!("post#{seq}"), mgr, base, true) };
    unsafe { dump_initial(mgr) };
    start_diag(mgr);
}

// ---------------- session 28: read-only runtime object diagnostics ----------------

fn known_hash_label(h: u32) -> Option<&'static str> {
    Some(match h {
        0xEC53_6D31 => "our station 0xEC536D31",
        0xF1BF_FD1D => "our tracklist 0xF1BFFD1",
        0x29C9_079D => "our track 1 0x29C9079D",
        0x8F40_5242 => "our track 2 0x8F405242",
        0x1DA1_805C => "our wave 1 0x1DA1805C",
        0x177C_8C51 => "our wave 2 0x177C8C51",
        0xCD34_0973 => "our container 1 0xCD340973",
        0x7CA7_9C8F => "our container 2 0x7CA79C8F",
        0x8929_0E4E => "Flash FM 0x89290E4E (control)",
        0x819E_CF49 => "Flash FM good_4_u container 0x819ECF49",
        0x4FA3_6BB9 => "Flash FM good_4_u wave 0x4FA36BB9",
        // v0.42.0 (session 121): MOBLAND station, tracklist, tracks, containers, waves, leaves.
        0x657C_50D8 => "MOBLAND station 0x657C50D8",
        MOB_TL_HASH => "MOBLAND tracklist 0x45E3F4FD",
        MOB_TRACK1_HASH => "MOBLAND track 1 Starburster 0x034A3480",
        MOB_TRACK2_HASH => "MOBLAND track 2 The Foggy Dew 0x61C25322",
        MOB_TRACK3_HASH => "MOBLAND track 3 Lust for Life 0x727BC545",
        0xBA0E_6C42 => "MOBLAND container 1 0xBA0E6C42",
        0xFEA5_F498 => "MOBLAND container 2 0xFEA5F498",
        0x4A1B_5BC6 => "MOBLAND container 3 0x4A1B5BC6",
        0xF324_B741 => "MOBLAND wave 1 0xF324B741",
        0x81CC_3168 => "MOBLAND wave 2 0x81CC3168",
        0x2917_F141 => "MOBLAND wave 3 0x2917F141",
        0xE700_3B03 => "MOBLAND leaf 1 0xE7003B03",
        0x188E_F379 => "MOBLAND leaf 2 0x188EF379",
        0xCFBF_D04D => "MOBLAND leaf 3 0xCFBFD04D",
        0x5228_6504 => "shared class-21 0x52286504",
        0x3A27_3640 => "shared class-30 0x3A273640",
        0xC76F_5BDA => "shared kind-32 0xC76F5BDA",
        0x2BE4_2A81 => "radio_track_category_music 0x2BE42A81",
        0x852B_F263 => "our sound 1 0x852BF263",
        0xD144_9318 => "our sound 2 0xD1449318",
        0x3A80_D69F => "our sound leaf 1 0x3A80D69F",
        0x70AF_47E1 => "our sound leaf 2 0x70AF47E1",
        0xB301_223E => "shared class-17 container def 0xB301223E",
        0x20E0_7DFF => "shared class-17 wave def 0x20E07DFF",
        _ => return None,
    })
}

fn region_text(addr: usize) -> String {
    match unsafe { query_region(addr) } {
        Some(m) => format!(
            "base={:#x} size={:#x} state={:#x} protect={:#x} type={:#x}",
            m.base_address as usize, m.region_size, m.state, m.protect, m.region_type
        ),
        None => "region=unknown".to_string(),
    }
}

fn is_readable_region(addr: usize) -> bool {
    if addr < 0x10000 {
        return false;
    }
    unsafe { query_region(addr) }.is_some_and(|m| {
        m.state == MEM_COMMIT && matches!(m.protect, 0x02 | 0x04 | 0x20 | 0x40 | 0x80)
    })
}

/// Session 108 (step 3, anti-INVALID gate): memory abstraction shared by every `*_fields` parse
/// function. In the DLL `ProcessMem` reads the live process via ReadProcessMemory; in unit tests
/// `FakeMem` serves known bytes from an isolated buffer, so every read field is verified offline
/// (catches ×8 pointer arithmetic, deref-vs-static, RVA/ASLR and wave-handle class errors D59–D63).
trait Mem {
    fn u8(&self, addr: usize) -> Option<u8>;
    fn u16(&self, addr: usize) -> Option<u16>;
    fn u32(&self, addr: usize) -> Option<u32>;
    fn u64(&self, addr: usize) -> Option<u64>;
    fn usize(&self, addr: usize) -> Option<usize>;
    fn readable(&self, addr: usize) -> bool;
}

struct ProcessMem;

impl Mem for ProcessMem {
    fn u8(&self, addr: usize) -> Option<u8> { read_u8(addr) }
    fn u16(&self, addr: usize) -> Option<u16> { read_u16(addr) }
    fn u32(&self, addr: usize) -> Option<u32> { read_u32(addr) }
    fn u64(&self, addr: usize) -> Option<u64> { read_u64(addr) }
    fn usize(&self, addr: usize) -> Option<usize> { read_usize(addr) }
    fn readable(&self, addr: usize) -> bool { is_readable_region(addr) }
}

fn u64_at(bytes: &[u8], off: usize) -> u64 {
    u64::from_le_bytes(bytes[off..off + 8].try_into().unwrap())
}

fn u32_at(bytes: &[u8], off: usize) -> u32 {
    u32::from_le_bytes(bytes[off..off + 4].try_into().unwrap())
}

fn snapshot_hash(bytes: &[u8]) -> u64 {
    let mut h = 0xcbf2_9ce4_8422_2325u64;
    for b in bytes {
        h ^= *b as u64;
        h = h.wrapping_mul(0x100_0000_01b3);
    }
    h
}

fn log_hex(tag: &str, label: &str, bytes: &[u8]) {
    for (i, chunk) in bytes.chunks(64).enumerate() {
        log_line(&format!("{tag} {label} +0x{:04X}: {}", i * 64, hex(chunk)));
    }
}

fn log_pointer_trace(tag: &str, label: &str, bytes: &[u8]) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    let image_size = if base != 0 { pe_image_size(base) } else { None };
    let mut traced = 0usize;
    for off in (0..STATION_OBJECT_SIZE).step_by(8) {
        let v = u64_at(bytes, off) as usize;
        if !is_readable_region(v) {
            continue;
        }
        let mut target = [0u8; 24];
        let readable = unsafe { read_bytes(v, &mut target) };
        if !readable {
            continue;
        }
        let in_image = match image_size {
            Some(sz) => v >= base && v < base.saturating_add(sz),
            None => false,
        };
        let class = target[0];
        let h = u32::from_le_bytes(target[8..12].try_into().unwrap());
        log_line(&format!(
            "{tag} {label} ptr +0x{off:03X} -> {v:#x} in_image={in_image} \
             class={class} hash={h:#010x} label={} {} target={}",
            known_hash_label(h).unwrap_or("-"),
            region_text(v),
            hex(&target)
        ));
        traced += 1;
        if traced >= 80 {
            log_line(&format!("{tag} {label} ptr trace truncated at 80 entries"));
            break;
        }
    }
    for off in (0..STATION_OBJECT_SIZE).step_by(4) {
        let h = u32_at(bytes, off);
        if let Some(label_hash) = known_hash_label(h) {
            log_line(&format!("{tag} {label} hash +0x{off:03X} = {h:#010x} ({label_hash})"));
        }
    }
}

/// Session 30 fallback: the stream-open hook had no confirmed byte signature, so inspect the
/// runtime class-32 playlist objects (station +0x020/+0x028) read-only. Logs the chosen hashes
/// and the first readable targets, without writing to the game or arming any new hook.
fn log_playlist_dumps(tag: &str, label: &str, station: &[u8]) {
    for off in [0x020usize, 0x028usize] {
        let p = u64_at(station, off) as usize;
        if !is_readable_region(p) {
            log_line(&format!("{tag} {label} playlist +0x{off:03X} -> {p:#x} unreadable"));
            continue;
        }
        let mut buf = vec![0u8; 0x180];
        if !unsafe { read_bytes(p, &mut buf) } {
            log_line(&format!("{tag} {label} playlist +0x{off:03X} -> {p:#x} read failed"));
            continue;
        }
        log_hex(&format!("{tag} {label} playlist +0x{off:03X} ptr={p:#x}"), "obj", &buf);
        let mut named = Vec::new();
        for i in (0..buf.len() - 3).step_by(4) {
            let h = u32_at(&buf, i);
            if let Some(name) = known_hash_label(h) {
                named.push(format!("+0x{i:03X}:{h:#010x}({name})"));
            }
        }
        log_line(&format!(
            "{tag} {label} playlist +0x{off:03X} named_hashes={} {}",
            named.len(),
            if named.is_empty() { "-".to_string() } else { named.join(" ") }
        ));
        let mut traced = 0usize;
        for i in (0..buf.len() - 7).step_by(8) {
            let v = u64_at(&buf, i) as usize;
            if !is_readable_region(v) {
                continue;
            }
            let mut target = [0u8; 24];
            if !unsafe { read_bytes(v, &mut target) } {
                continue;
            }
            let h = u32::from_le_bytes(target[8..12].try_into().unwrap());
            log_line(&format!(
                "{tag} {label} playlist +0x{off:03X} ptr +0x{i:03X} -> {v:#x} \
                 class={} hash={h:#010x} label={} target={}",
                target[0],
                known_hash_label(h).unwrap_or("-"),
                hex(&target)
            ));
            traced += 1;
            if traced >= 12 {
                break;
            }
        }
    }
}

fn log_object_summary(tag: &str, label: &str, bytes: &[u8]) {
    let nonzero = (0..STATION_OBJECT_SIZE)
        .step_by(8)
        .filter(|&o| u64_at(bytes, o) != 0)
        .count();
    let settings = u64_at(bytes, 0x360);
    log_line(&format!(
        "{tag} {label} nonzero_qwords={nonzero}/{} settings(+0x360)={settings:#x} \
         +0x338={:#x} +0x340={:#x} +0x348={:#x} +0x3A0f32={:?} \
         +0x3E8={:#x} +0x408={:#x} +0x600={:#x} +0x60C={:#x} \
         +0x61C={:#x} +0x628={:#x} +0x640f64={:?} +0x648={:#x} \
         +0x64C={:#x} +0x652={:#x} flag64F={} flag658={} snapshot={:016x}",
        STATION_OBJECT_SIZE / 8,
        u32_at(bytes, 0x338),
        u64_at(bytes, 0x340),
        u64_at(bytes, 0x348),
        f32::from_le_bytes(bytes[0x3A0..0x3A4].try_into().unwrap()),
        u64_at(bytes, 0x3E8),
        u64_at(bytes, 0x408),
        u64_at(bytes, 0x600),
        u64_at(bytes, 0x60C),
        u64_at(bytes, 0x61C),
        u32_at(bytes, 0x628),
        f64::from_le_bytes(bytes[0x640..0x648].try_into().unwrap()),
        u32_at(bytes, 0x648),
        u64_at(bytes, 0x64C),
        u64_at(bytes, 0x652),
        bytes[0x64F],
        bytes[0x658],
        snapshot_hash(bytes),
    ));
}

fn find_station(mgr: usize, wanted: u32) -> Option<usize> {
    if mgr < 0x10000 {
        return None;
    }
    let count = read_u32(mgr + MGR_NUM_STATIONS).unwrap_or(0) as usize;
    for i in 0..count.min(MAX_STATIONS) {
        let st = read_usize(mgr + MGR_STATIONS_ARRAY + i * 8).unwrap_or(0);
        if st < 0x10000 {
            continue;
        }
        let meta = read_usize(st + STATION_META_OFF).unwrap_or(0);
        if meta >= 0x10000 && read_u32(meta + 0x08) == Some(wanted) {
            return Some(st);
        }
    }
    None
}

unsafe fn snapshot_object(st: usize) -> Option<Vec<u8>> {
    if st < 0x10000 {
        return None;
    }
    let mut bytes = vec![0u8; STATION_OBJECT_SIZE];
    unsafe { read_bytes(st, &mut bytes) }.then_some(bytes)
}

fn log_changed_offsets(tag: &str, label: &str, before: &[u8], after: &[u8]) {
    let mut changed = Vec::new();
    for off in (0..STATION_OBJECT_SIZE).step_by(4) {
        if u32_at(before, off) != u32_at(after, off) {
            changed.push(format!(
                "+0x{off:03X}:{:#010x}->{:#010x}",
                u32_at(before, off),
                u32_at(after, off)
            ));
            if changed.len() >= 40 {
                break;
            }
        }
    }
    log_line(&format!(
        "{tag} {label} CHANGED fields {} {}",
        changed.len(),
        changed.join(" ")
    ));
}

/// Decode the packed provider handle at deck+0x340: {u32 id; u16 slot (bits 0..10); u8 pool (low nibble); pad}.
/// 0x4DA31B0 returns NULL when id == 0, pool == 0xF or slot == 0x7FF (empty sentinel 000F07FF00000000).
fn decode_provider_handle(h: u64) -> Option<(u32, u32, u32)> {
    let id = (h & 0xFFFF_FFFF) as u32;
    let slot = ((h >> 32) & 0x7FF) as u32;
    let pool = ((h >> 48) & 0xF) as u32;
    if id == 0 || pool == 0xF || slot == 0x7FF {
        None
    } else {
        Some((id, slot, pool))
    }
}

/// Resolve the provider pointer the same way 0x4DA31B0 does (read-only): pool table + slot*stride.
/// Returns (ptr, id, slot, pool); ptr == 0 when the slot table id does not match (getter would return NULL).
unsafe fn provider_ptr(base: usize, h: u64) -> Option<(usize, u32, u32, u32)> {
    let (id, slot, pool) = decode_provider_handle(h)?;
    let pools = read_usize(base + POOLS_RVA)?;
    if pools == 0 {
        return None;
    }
    let stride = read_u32(base + POOL_STRIDE_RVA)? as usize;
    let pool_off = (pool as usize) * POOL_BYTES;
    let pbase = read_usize(pools + pool_off + 0x8AB8)?;
    let alt = ((h >> 48) & 0x10) != 0;
    let tbl = if alt { 0x7608 } else { 0x6208 };
    let table_id = read_u32(pools + pool_off + tbl + (slot as usize) * 4)?;
    if pbase == 0 || stride == 0 || table_id != id {
        return Some((0, id, slot, pool));
    }
    Some((pbase + (slot as usize) * stride, id, slot, pool))
}

/// Session 89 (probe v0.27.0): read-only AWC read-path/section-table dump for one deck.
/// No writes, no calls into the game. Fields and layout are taken from the static RE of
/// 0x18718e0 (AWC marker parser) and 0x126f60 (state5_eval), see work/session89/readpath_re.md.
unsafe fn log_deck_readpath(tag: &str, label: &str, deck: usize) {
    let f80 = read_u64(deck + 0x80).map(f64::from_bits).unwrap_or(f64::NAN);
    let f88 = read_u64(deck + 0x88).map(f64::from_bits).unwrap_or(f64::NAN);
    let d350 = read_u64(deck + 0x350).map(f64::from_bits).unwrap_or(f64::NAN);
    let flag3a0 = read_u32(deck + 0x3A0).unwrap_or(0);
    let sect_cap = read_u32(deck + 0xA8).unwrap_or(0);
    let sect_count = read_u32(deck + 0xAC).unwrap_or(0);
    let sect_ptr = read_usize(deck + 0xB0).unwrap_or(0);
    let p358 = read_u32(deck + 0x358).unwrap_or(0);
    let p368 = read_u32(deck + 0x368).unwrap_or(0);
    log_line(&format!(
        "{tag} {label} readpath deck={deck:#x} f80={f80:.4} f88={f88:.4} d350={d350:.4} \
         flag3a0={flag3a0} sect_cap={sect_cap} sect_count={sect_count} sect_ptr={sect_ptr:#x} \
         p358={p358:#010x} p368={p368:#010x}"
    ));
    if sect_ptr != 0 && sect_count <= 64 && is_readable_region(sect_ptr) {
        for i in 0..sect_count as usize {
            let a = sect_ptr + i * 12;
            let start = read_u32(a).unwrap_or(0);
            let end = read_u32(a + 4).unwrap_or(0);
            let kind = read_u32(a + 8).unwrap_or(0);
            log_line(&format!(
                "{tag} {label} readpath_sect[{i}] start={start} end={end:#010x} kind={kind:#010x}"
            ));
        }
    }
}

// ---- Session 95 (probe v0.29.0): state-4 gate inputs and state transitions (read-only) ----
static DECK_LAST_STATE: Mutex<Vec<(usize, u32)>> = Mutex::new(Vec::new());

fn gate_voice_ok(v: u32, w: u16, limit: u32) -> bool {
    (w & 0x7fff) != 0x7fff && v <= limit
}

fn gate_kill3_value(handle: u16, b: u8) -> u32 {
    ((((handle as u32) >> 8) << 8) | b as u32) & 0xff01
}

unsafe fn log_deck_gate_line(
    kind: &str, tag: &str, label: &str, deck: usize, slot_off: usize,
    state_from: u32, state_to: u32, st61c: i32, st650: u8, st655: u8,
) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    let handle = read_u16(deck + 0x50).unwrap_or(0);
    let f94 = read_u32(deck + 0x94).unwrap_or(0);
    let f80 = read_u64(deck + 0x80).map(f64::from_bits).unwrap_or(f64::NAN);
    let f88 = read_u64(deck + 0x88).map(f64::from_bits).unwrap_or(f64::NAN);
    let d350 = read_u64(deck + 0x350).map(f64::from_bits).unwrap_or(f64::NAN);
    let d388 = read_u32(deck + 0x388).unwrap_or(0);
    let flag3a0 = read_u32(deck + 0x3A0).unwrap_or(0);
    let sect = read_u32(deck + 0xAC).unwrap_or(0);
    let p328 = read_usize(deck + 0x328).unwrap_or(0);
    let f328_18 = if p328 != 0 {
        read_u32(p328 + 0x18).map(f32::from_bits).unwrap_or(f32::NAN)
    } else { 0.0 };
    let p340 = read_u64(deck + 0x340).unwrap_or(0);
    let p348 = read_u64(deck + 0x348).unwrap_or(0);

    // provider {id,slot,pool} via the same read-only resolve as FUN_144da31b0
    let mut prov_txt = "prov={none}".to_string();
    let mut prov_ptr = 0usize;
    let mut prov_status = String::from("prov_st=none");
    if let Some((pp, id, slot, pool)) = unsafe { provider_ptr(base, p340) } {
        if pp != 0 {
            prov_ptr = pp;
            prov_txt = format!("prov={{id=0x{id:x},slot=0x{slot:x},pool={pool}}}");
            let pools = read_usize(base + POOLS_RVA).unwrap_or(0);
            let stride = read_u32(base + POOL_STRIDE_RVA).unwrap_or(0) as usize;
            let pool_off = (pool as usize) * POOL_BYTES;
            if pools != 0 && stride != 0 {
                let dbase = read_usize(pools + pool_off + 0x8AC0).unwrap_or(0);
                let d = dbase + (slot as usize) * stride;
                if dbase != 0 {
                    prov_status = format!(
                        "prov_d=0x{d:x} p618=0x{:08x} p626={} p630={} p633=0x{:02x} p639=0x{:02x} p63a=0x{:02x} p63b=0x{:02x}",
                        read_u32(d + 0x618).unwrap_or(0),
                        read_u16(d + 0x626).unwrap_or(0),
                        read_u16(d + 0x630).unwrap_or(0),
                        read_u8(d + 0x633).unwrap_or(0),
                        read_u8(d + 0x639).unwrap_or(0),
                        read_u8(d + 0x63A).unwrap_or(0),
                        read_u8(d + 0x63B).unwrap_or(0),
                    );
                }
            }
        } else {
            let pools = read_usize(base + POOLS_RVA).unwrap_or(0);
            let pool_off = (pool as usize) * POOL_BYTES;
            let tbl = if pools != 0 {
                read_u32(pools + pool_off + 0x6208 + (slot as usize) * 4).unwrap_or(0)
            } else { 0 };
            prov_txt = format!(
                "prov={{stale,id=0x{id:x},slot=0x{slot:x},pool={pool},tbl=0x{tbl:08x}}}"
            );
        }
    }

    // gate inputs from the voice manager (read-only; no calls into the game)
    // v0.40.0 (D63, A2_VINIT §1): DAT_14a924088 is a POINTER to the heap audio device
    // (0x3DD90 B): mgr = *(u64*)(base+0xA924088) + 0x1660, limit = u32[dev+0x1548].
    // v0.37.0..v0.39.0 read base + 0xA924088 + ... (static BSS -> garbage in run52/53).
    let (_dev, mgr, limit) = voice_mgr(&ProcessMem, base);
    let (gv, gw, gb, g1, g2) = if mgr != 0 && (handle as usize) < 0x300 {
        let off = (handle as usize) * 8;
        let v = read_u32(mgr + 0x608 + off).unwrap_or(0);
        let w = read_u16(mgr + 0x60C + off).unwrap_or(0);
        let b = read_u8(mgr + 0x60E + off).unwrap_or(0);
        let g1 = handle != 0xffff && gate_voice_ok(v, w, limit);
        (v, w, b, g1, gate_kill3_value(handle, b))
    } else {
        (0, 0, 0, false, 0)
    };
    // Session 104 (v0.36.0, A2_BRANCH.md): handle refcounts +0x1e08/+0x2408 and epoch +0x2a08.
    let (gr1, gr2, gep) = if mgr != 0 && (handle as usize) < 0x300 {
        let h2 = (handle as usize) * 2;
        (
            read_u16(mgr + 0x1E08 + h2).unwrap_or(0),
            read_u16(mgr + 0x2408 + h2).map(|v| v as i16).unwrap_or(-1),
            read_u16(mgr + 0x2A08 + h2).unwrap_or(0),
        )
    } else {
        (0, -1, 0)
    };

    log_line(&format!(
        "{tag} {label} {kind} deck={deck:#x} slot=0x{slot_off:03X} state={state_from}->{state_to} \
         handle=0x{handle:04x} f94={f94} st61c={st61c} st650={st650} st655={st655} {prov_txt} \
         p340=0x{p340:016x} p348=0x{p348:016x} sect={sect} flag3a0=0x{flag3a0:08x} d388=0x{d388:08x} \
         f80={f80:.4} f88={f88:.4} d350={d350:.4} p328={p328:#x} f328_18={f328_18:.4} \
         gate_mgr=0x{mgr:x} gate_limit={limit} gate_v=0x{gv:08x} gate_w=0x{gw:04x} gate_b=0x{gb:02x} \
         gate_r1={gr1} gate_r2={gr2} gate_ep={gep} \
         g1={} g2=0x{g2:04x} prov_ptr=0x{prov_ptr:x} {prov_status}",
        if g1 { 1 } else { 0 }
    ));
}

unsafe fn log_deck_state_watch(
    tag: &str, label: &str, deck: usize, slot_off: usize, state: u32,
    st61c: i32, st650: u8, st655: u8,
) {
    let prev = {
        let mut v = match DECK_LAST_STATE.lock() {
            Ok(g) => g,
            Err(p) => p.into_inner(),
        };
        let mut found = None;
        for e in v.iter_mut() {
            if e.0 == deck { found = Some(e.1); e.1 = state; break; }
        }
        if found.is_none() { v.push((deck, state)); }
        found
    };
    if let Some(old) = prev {
        if old != state {
            unsafe { log_deck_gate_line("state_trace", tag, label, deck, slot_off, old, state, st61c, st650, st655) };
        }
    }
    if state == 4 {
        unsafe { log_deck_gate_line("s4_gate", tag, label, deck, slot_off, state, state, st61c, st650, st655) };
    }
}

/// Session 97: child provider pointer from a u16 pool-slot handle (0xffff = empty slot).
fn bundle_slot_ptr(pbase: usize, stride: usize, slot: u16) -> Option<usize> {
    if pbase == 0 || stride == 0 || slot == 0xffff {
        return None;
    }
    Some(pbase + (slot as usize) * stride)
}

/// Session 97: wave object pointer from a u16 wave handle (table base + (i16)handle*0x868).
/// 0xffff / negative handles resolve to NULL in FUN_145181e40.
fn wave_obj_ptr(wave_table: usize, handle: u16) -> Option<usize> {
    let idx = handle as i16;
    if wave_table == 0 || idx < 0 {
        return None;
    }
    Some(wave_table + (idx as usize) * WAVE_STRIDE)
}

fn bundle_vt_name(vt: u32) -> &'static str {
    if vt == LEAF_VT {
        "leaf"
    } else if vt == CONT_VT {
        "cont"
    } else if vt == PARENT_VT {
        "parent"
    } else {
        "?"
    }
}

/// Session 99 (probe v0.32.0): 16-byte wave-slot record for handle `h21c` / `h12e` in the static
/// table base+0x9AED9D8. 0xffff and out-of-range handles never resolve (RE FUN_144DCC4D0).
fn slot16_ptr(base: usize, handle: u16) -> Option<usize> {
    if base == 0 || handle == 0xffff || handle >= LEAFWATCH_MAX_HANDLE {
        return None;
    }
    Some(base + SLOT16_TABLE_RVA + (handle as usize) * 16)
}

/// Read slot16 through the safe helpers; explicit `none` / `unreadable` on failure, never panic.
fn slot16_hex(base: usize, handle: u16) -> String {
    if handle == 0xffff {
        return "none".to_string();
    }
    let Some(addr) = slot16_ptr(base, handle) else {
        return "unreadable".to_string();
    };
    if !is_readable_region(addr) {
        return "unreadable".to_string();
    }
    let mut sb = [0u8; 16];
    if unsafe { read_bytes(addr, &mut sb) } {
        hex(&sb)
    } else {
        "unreadable".to_string()
    }
}

/// Session 100 (v0.33.0): pure decode of the raw slot16 hex into four little-endian dwords.
/// `s1` is the position counter (samples), `s2.hi` the loop counter, `s3` carries
/// sample rate (low u16), channels (bits 16..18) and the position-valid bit 19.
/// Unknown / malformed values become `?`, never a fabricated number.
fn decode_slot16_hex(raw: &str) -> [Option<u32>; 4] {
    let mut out = [None; 4];
    let bytes = match hex_to_bytes(raw) {
        Some(b) if b.len() == 16 => b,
        _ => return out,
    };
    for (i, d) in out.iter_mut().enumerate() {
        let mut v = [0u8; 4];
        v.copy_from_slice(&bytes[i * 4..i * 4 + 4]);
        *d = Some(u32::from_le_bytes(v));
    }
    out
}

/// Pure formatter: `slot16` raw hex plus decoded `s0..s3` fields for a leafwatch row.
fn slot16_fields(raw: String) -> Vec<(String, String)> {
    let mut out = vec![("slot16".to_string(), raw.clone())];
    for (i, d) in decode_slot16_hex(&raw).iter().enumerate() {
        out.push((format!("s{i}"), d.map(|v| format!("{v:#010x}")).unwrap_or_else(|| "?".to_string())));
    }
    out
}

// ---- Session 101 (probe v0.34.0): bitflip watch + wait timer (pure helpers + tiny state) ----

/// Four provider flag bytes that the voice tick reads. `f8 & 0x10` is the stop/wait bit
/// (test byte [rsi+0xf8],0x10 at 0x4ddac6e / 0x4ddaf4f); `f7 & 0x40` is the release flag
/// that leads to FUN_144de2a30 setting the bit; `f9 & 8` is the immediate-stop flag.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct FlagSnap {
    f7: u8,
    f8: u8,
    f9: u8,
    f1f: u8,
}

impl FlagSnap {
    fn bit10(&self) -> bool {
        self.f8 & BITF_STOP != 0
    }
}

fn flags_changed(old: FlagSnap, new: FlagSnap) -> bool {
    old != new
}

/// FUN_144ddab50: with f8 & 0x10 set the tick continues only while a child slot is in state 2
/// and (p[+0x48] == 0 || (now_table - p[+0x48]) < 0xEA61). Returns None when p[+0x48] == 0
/// (no timer), otherwise the unsigned 32-bit elapsed value the game compares.
fn wait_elapsed_ms(now_table: Option<u32>, t48: u32) -> Option<u32> {
    if t48 == 0 {
        return None;
    }
    now_table.map(|n| n.wrapping_sub(t48))
}

/// True when the game's timeout test `elapsed < 0xEA61` fails (elapsed >= 60001 ms).
fn wait_timed_out(now_table: Option<u32>, t48: u32) -> bool {
    match wait_elapsed_ms(now_table, t48) {
        Some(d) => d >= WAIT_TIMEOUT_MS,
        None => false,
    }
}

/// Pure formatter for one `bitflip` row. Unknown values are printed as `?`, never guessed.
fn format_bitflip_line(
    t_abs: u64, label: &str, deck: usize, role: &str, ptr: usize, prov: u32, slot: u32, pool: u32,
    old: FlagSnap, new: FlagSnap, s1: Option<u32>, u120: Option<u32>, t48: u32, now_table: Option<u32>,
) -> String {
    let opt = |v: Option<u32>| v.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string());
    let elapsed = wait_elapsed_ms(now_table, t48).map(|d| d.to_string()).unwrap_or_else(|| "?".to_string());
    format!(
        "{t_abs}\tbitflip\t{label}\tdeck={deck:#x}\tprov=0x{prov:x}\tslot={slot}\tpool={pool}\trole={role}\tptr={ptr:#x}\
         \tf8=0x{:02x}->0x{:02x}\tf7=0x{:02x}->0x{:02x}\tf9=0x{:02x}->0x{:02x}\tf1f=0x{:02x}->0x{:02x}\
         \tbit10={}->{}\ts1={}\tu120={}\tt48=0x{t48:08x}\tnowtbl={}\twait_elapsed={}\texpired={}",
        old.f8, new.f8, old.f7, new.f7, old.f9, new.f9, old.f1f, new.f1f,
        if old.bit10() { 1 } else { 0 }, if new.bit10() { 1 } else { 0 },
        opt(s1), opt(u120), opt(now_table), elapsed, if wait_timed_out(now_table, t48) { 1 } else { 0 },
    )
}

/// Last flag snapshot per (deck, role, ptr). Emits a bitflip only when the snapshot changes;
/// the first sighting of a provider just seeds the table.
static LAST_FLAGS: Mutex<Vec<(usize, u8, usize, FlagSnap)>> = Mutex::new(Vec::new());

fn note_flags(deck: usize, role: u8, ptr: usize, snap: FlagSnap) -> Option<(FlagSnap, FlagSnap)> {
    let mut g = match LAST_FLAGS.lock() {
        Ok(g) => g,
        Err(p) => p.into_inner(),
    };
    if let Some(e) = g.iter_mut().find(|e| e.0 == deck && e.1 == role && e.2 == ptr) {
        if e.3 == snap {
            return None;
        }
        let old = e.3;
        e.3 = snap;
        return Some((old, snap));
    }
    if g.len() >= 512 {
        g.remove(0);
    }
    g.push((deck, role, ptr, snap));
    None
}

/// One-time dump of the wave object's vtable qwords (first 8). Returns None if already logged.
static WAVE_VT_SEEN: Mutex<Vec<usize>> = Mutex::new(Vec::new());

fn note_wave_vt(wvtbl: usize) -> bool {
    let mut g = match WAVE_VT_SEEN.lock() {
        Ok(g) => g,
        Err(p) => p.into_inner(),
    };
    if wvtbl == 0 || g.contains(&wvtbl) {
        return false;
    }
    if g.len() >= 64 {
        g.remove(0);
    }
    g.push(wvtbl);
    true
}

/// Session 101: `s1` (dword 1) of the slot16 record for a handle, through the safe helpers.
fn slot16_s1(base: usize, handle: u16) -> Option<u32> {
    let raw = slot16_hex(base, handle);
    decode_slot16_hex(&raw)[1]
}

/// Session 100 (v0.33.0): pure formatter of wave fields for a leafwatch `wave` row.
/// Field names are offsets; `?` means the safe read failed (no guessed values).
fn wave_fields_txt(
    wave: usize, wvtbl: Option<u64>, st840: Option<u8>, d0: Option<u64>,
    dcnt: Option<u32>, dsmp: Option<u32>, dsr: Option<u16>, dch: Option<u8>, w120: Option<u32>,
    hb: Option<u64>, song: Option<u32>, hbstate: Option<u32>,
) -> Vec<(String, String)> {
    let hx = |v: Option<u64>| v.map(|x| format!("{x:#x}")).unwrap_or_else(|| "?".to_string());
    let dec = |v: Option<u32>| v.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string());
    vec![
        ("wave".to_string(), hx(Some(wave as u64))),
        ("w+0x00".to_string(), hx(wvtbl)),
        ("w+0x840".to_string(), st840.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string())),
        ("w+0xd0".to_string(), hx(d0)),
        ("d0+0x08".to_string(), dec(dcnt)),
        ("d0+0x10".to_string(), dec(dsmp)),
        ("d0+0x16".to_string(), dsr.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string())),
        ("d0+0x19".to_string(), dch.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string())),
        ("w+0x120".to_string(), dec(w120)),
        ("w+0xc0".to_string(), hx(hb)),
        ("c0+4".to_string(), dec(song)),
        ("c0+0xc".to_string(), dec(hbstate)),
    ]
}

// ---- Session 104 (probe v0.36.0): voice_start bridge + ring rows (read-only) ----
// Hooks v0.11.0 (detour20 on voice_start 0x7FC70) publish captured voices into the named shared
// section Local\KonchelgaVoiceBridge.v1 (4096 B): magic u32, version u32, count u32, pad u32,
// then 16 entries x 64 B {seq u32, sid u32, flags u32, pos u32, total u32, cap u32, fill i32,
// t_ms u32, voice u64, dec u64, arr u64, caller u64}. The probe only reads it and adds `voice`
// (one-shot per capture) and `ring` (every leafwatch tick per watched decoder) rows to the log.
// Ring: decoder+0x100; cap = u32[ring+0xC]; sections = u32[ring+0x34]; arr = u64[ring+0x38];
// fill = i32[arr+8]; write = i32[arr+4]; voice pos = u32[voice+0xAC]; total = u32[voice+0xDC].
const VOICE_BRIDGE_NAME: &[u8] = b"Local\\KonchelgaVoiceBridge.v1\0";
const VOICE_BRIDGE_MAGIC: u32 = 0x4B56_4231;
const VOICE_BRIDGE_SLOTS: usize = 16;
const VOICE_BRIDGE_ENTRY: usize = 64;
const VOICE_BRIDGE_HEADER: usize = 16;
const RING_OFF: usize = 0x100;
// v0.37.0 (D59): decoder vtable RVA 0x65F4730 (DAT_14a924088-style VA with image base
// 0x140000000). Check by RVA (vt - image_base), NOT by abs low 24 bits: with ASLR base
// 0x7ffd73eb0000 the abs low24 is 0x4a4730, so the old low24 check rejected every decoder.
const DECODER_VT_RVA: u64 = 0x65F_4730;
// v0.37.0: raise from 4 to 16 so the first 4 slots (stock during the 2-min Flash FM smoke)
// cannot crowd out our decoder once we switch to POSHLAYA MOLLY.
const RING_MAX_WATCH: usize = 16;

#[link(name = "kernel32")]
extern "system" {
    fn OpenFileMappingA(dwDesiredAccess: u32, bInheritHandle: i32, lpName: *const u8) -> *mut c_void;
    fn MapViewOfFile(
        hFileMappingObject: *mut c_void, dwDesiredAccess: u32, dwFileOffsetHigh: u32,
        dwFileOffsetLow: u32, dwNumberOfBytesToMap: usize,
    ) -> *mut c_void;
}

static BRIDGE_BASE: AtomicUsize = AtomicUsize::new(0);
static BRIDGE_TRIED: AtomicBool = AtomicBool::new(false);
static BRIDGE_SEEN: Mutex<[u32; VOICE_BRIDGE_SLOTS]> = Mutex::new([0; VOICE_BRIDGE_SLOTS]);
static VOICE_WATCH: Mutex<Vec<VoiceWatch>> = Mutex::new(Vec::new());

#[derive(Clone, Copy)]
struct VoiceWatch {
    voice: usize,
    dec: usize,
    sid: u16,
}

/// Pure: slot index for the n-th (1-based) capture published by the hooks.
fn bridge_slot(n: u32) -> usize {
    ((n.wrapping_sub(1)) as usize) & (VOICE_BRIDGE_SLOTS - 1)
}

/// Pure: decoder vtable check by RVA (vt - image_base == 0x65F4730), ASLR-safe (D59).
fn dec_vt_ok(vt: u64, image_base: usize) -> bool {
    vt.checked_sub(image_base as u64) == Some(DECODER_VT_RVA)
}

/// Pure: free bytes in the ring section (cap - fill); -1 when fill is unknown/negative.
fn ring_space(cap: u32, fill: i32) -> i64 {
    if fill < 0 {
        -1
    } else {
        cap as i64 - fill as i64
    }
}

/// Pure formatter for the `ring` row fields. `?` = the safe read failed (no guessed values).
#[allow(clippy::too_many_arguments)]
fn ring_fields_txt(
    sid: u16, dec: usize, dec_ok: bool, cap: Option<u32>, fill: Option<i32>, wr: Option<i32>,
    sections: Option<u32>, pos: Option<u32>, total: Option<u32>, vflags: Option<u32>,
    song: Option<u32>, hb: Option<u64>, dsmp: Option<u32>, arr: Option<u64>,
) -> Vec<(String, String)> {
    let hx = |v: Option<u64>| v.map(|x| format!("{x:#x}")).unwrap_or_else(|| "?".to_string());
    let dec_txt = |v: Option<u32>| v.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string());
    let space = match (cap, fill) {
        (Some(c), Some(f)) => ring_space(c, f).to_string(),
        _ => "?".to_string(),
    };
    vec![
        ("sid".to_string(), format!("0x{sid:04x}")),
        ("dec".to_string(), format!("{dec:#x}")),
        ("dec_ok".to_string(), if dec_ok { "1".to_string() } else { "0".to_string() }),
        ("cap".to_string(), dec_txt(cap)),
        ("fill".to_string(), fill.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string())),
        ("write".to_string(), wr.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string())),
        ("free".to_string(), space),
        ("sections".to_string(), dec_txt(sections)),
        ("pos".to_string(), dec_txt(pos)),
        ("total".to_string(), dec_txt(total)),
        ("vflags".to_string(), vflags.map(|x| format!("0x{x:08x}")).unwrap_or_else(|| "?".to_string())),
        ("song".to_string(), song.map(|x| format!("0x{x:08x}")).unwrap_or_else(|| "?".to_string())),
        ("hb".to_string(), hx(hb)),
        ("dsmp".to_string(), dec_txt(dsmp)),
        ("arr".to_string(), hx(arr)),
    ]
}

#[derive(Debug, Default, PartialEq)]
struct VoiceEntryFields {
    seq: u32,
    sid: u16,
    flags: u32,
    pos: u32,
    total: u32,
    cap: u32,
    fill: i32,
    voice: usize,
    dec: usize,
    arr: u64,
    caller: u64,
    vt: u64,
    dec_ok: bool,
}

/// Parse one 64-byte voice-bridge entry (hooks v0.11.0 detour20, VOICE_BRIDGE_DESIGN.md):
/// +0 seq, +4 sid, +8 flags, +12 pos, +16 total, +20 cap, +24 fill, +32 voice, +40 dec,
/// +48 arr, +56 caller; vt = u64[dec]; dec_ok = dec_vt_ok(vt, base) (ASLR-safe RVA check, D59).
fn voice_entry_fields<M: Mem>(m: &M, e: usize, base: usize) -> VoiceEntryFields {
    let mut f = VoiceEntryFields::default();
    f.seq = m.u32(e).unwrap_or(0);
    f.sid = m.u32(e + 4).unwrap_or(0) as u16;
    f.flags = m.u32(e + 8).unwrap_or(0);
    f.pos = m.u32(e + 12).unwrap_or(0);
    f.total = m.u32(e + 16).unwrap_or(0);
    f.cap = m.u32(e + 20).unwrap_or(0);
    f.fill = m.u32(e + 24).map(|v| v as i32).unwrap_or(-1);
    f.voice = m.u64(e + 32).unwrap_or(0) as usize;
    f.dec = m.u64(e + 40).unwrap_or(0) as usize;
    f.arr = m.u64(e + 48).unwrap_or(0);
    f.caller = m.u64(e + 56).unwrap_or(0);
    f.vt = if f.dec != 0 { m.u64(f.dec).unwrap_or(0) } else { 0 };
    f.dec_ok = f.dec != 0 && dec_vt_ok(f.vt, base);
    f
}

#[derive(Debug, Default, PartialEq)]
struct RingFields {
    dec_ok: bool,
    cap: Option<u32>,
    fill: Option<i32>,
    wr: Option<i32>,
    sections: Option<u32>,
    arr: Option<u64>,
    pos: Option<u32>,
    total: Option<u32>,
    vflags: Option<u32>,
    song: Option<u32>,
    hb: Option<u64>,
    dsmp: Option<u32>,
    hb_state: Option<u32>,
}

/// Parse one watched decoder's ring (voice_start RE): ring = dec+0x100, cap=u32[ring+0xc],
/// sections=u32[ring+0x34], arr=u64[ring+0x38]; fill=i32[arr+8], write=i32[arr+4];
/// voice pos=u32[voice+0xac], total=u32[voice+0xdc], flags=u32[voice+0x114];
/// slot=wave_obj_ptr(table, sid); hb=u64[slot+0xc0]; song=u32[hb+4]; hb_state=u32[hb+0xc];
/// hdr=u64[slot+0xd0]; dsmp=u32[hdr+0x10].
fn ring_fields<M: Mem>(m: &M, base: usize, dec: usize, voice: usize, sid: u16, table: usize) -> RingFields {
    let mut f = RingFields::default();
    let ring = dec + RING_OFF;
    f.cap = m.u32(ring + 0xC);
    f.sections = m.u32(ring + 0x34);
    let arr = m.u64(ring + 0x38).unwrap_or(0);
    f.arr = if arr != 0 { Some(arr) } else { None };
    let arr_us = arr as usize;
    if arr_us != 0 && m.readable(arr_us) {
        f.fill = m.u32(arr_us + 8).map(|v| v as i32);
        f.wr = m.u32(arr_us + 4).map(|v| v as i32);
    }
    f.pos = m.u32(voice + 0xAC);
    f.total = m.u32(voice + 0xDC);
    f.vflags = m.u32(voice + 0x114);
    let vt = m.u64(dec).unwrap_or(0);
    f.dec_ok = dec != 0 && dec_vt_ok(vt, base);
    let slot = wave_obj_ptr(table, sid).unwrap_or(0);
    if slot != 0 && m.readable(slot) {
        let hb = m.usize(slot + 0xC0).unwrap_or(0);
        if hb != 0 && m.readable(hb) {
            f.hb = Some(hb as u64);
            f.song = m.u32(hb + 4);
            f.hb_state = m.u32(hb + 0xC);
        }
        let hdr = m.usize(slot + 0xD0).unwrap_or(0);
        if hdr != 0 && m.readable(hdr) {
            f.dsmp = m.u32(hdr + 0x10);
        }
    }
    f
}

unsafe fn bridge_ptr() -> usize {
    let p = BRIDGE_BASE.load(Ordering::SeqCst);
    if p != 0 {
        return p;
    }
    if BRIDGE_TRIED.swap(true, Ordering::SeqCst) {
        return 0;
    }
    let h = OpenFileMappingA(0x0004, 0, VOICE_BRIDGE_NAME.as_ptr());
    if h.is_null() {
        return 0;
    }
    let v = MapViewOfFile(h, 0x0004, 0, 0, 4096);
    if v.is_null() {
        return 0;
    }
    BRIDGE_BASE.store(v as usize, Ordering::SeqCst);
    v as usize
}

/// One-shot `voice` rows for new bridge entries; adds valid decoders to the ring watch list.
unsafe fn poll_voice_bridge(base: usize) {
    let b = bridge_ptr();
    if b == 0 || read_u32(b).unwrap_or(0) != VOICE_BRIDGE_MAGIC {
        return;
    }
    let t_abs = GetTickCount64();
    let mut seen = match BRIDGE_SEEN.lock() {
        Ok(g) => g,
        Err(p) => p.into_inner(),
    };
    for i in 0..VOICE_BRIDGE_SLOTS {
        let e = b + VOICE_BRIDGE_HEADER + i * VOICE_BRIDGE_ENTRY;
        let f = voice_entry_fields(&ProcessMem, e, base);
        if f.seq == 0 || seen[i] == f.seq {
            continue;
        }
        seen[i] = f.seq;
        let VoiceEntryFields { seq, sid, flags, pos, total, cap, fill, voice, dec, arr, caller, vt, dec_ok } = f;
        log_line(&format!(
            "{t_abs}\tvoice\tseq={seq}\tvoice=0x{voice:x}\tdec=0x{dec:x}\tdec_ok={}\tdec_vt=0x{vt:x}\tsid=0x{sid:04x}\tflags=0x{flags:08x}\tpos={pos}\ttotal={total}\tcap={cap}\tfill={fill}\tarr=0x{arr:x}\tcaller=0x{:x}",
            if dec_ok { 1 } else { 0 },
            caller.wrapping_sub(base as u64)
        ));
        if dec != 0 && dec_vt_ok(vt, base) {
            // v0.37.0: our container has song ordinal 4990 (u32[[wave+0xC0]+4]); prioritize
            // our decoder over stock during the 2-min Flash FM smoke so RING_MAX_WATCH never
            // crowds it out. Evict a non-ours entry if needed.
            let table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
            let song = wave_obj_ptr(table, sid)
                .and_then(|slot| read_usize(slot + 0xC0).unwrap_or(0).checked_add(4))
                .and_then(|p| read_u32(p));
            let is_ours = song == Some(4990);
            let mut w = match VOICE_WATCH.lock() {
                Ok(g) => g,
                Err(p) => p.into_inner(),
            };
            if let Some(x) = w.iter_mut().find(|x| x.dec == dec) {
                *x = VoiceWatch { voice, dec, sid };
            } else if w.len() < RING_MAX_WATCH {
                w.push(VoiceWatch { voice, dec, sid });
            } else if is_ours {
                if let Some(i) = w.iter().position(|x| {
                    wave_obj_ptr(table, x.sid)
                        .and_then(|slot| read_usize(slot + 0xC0).unwrap_or(0).checked_add(4))
                        .and_then(|p| read_u32(p))
                        != Some(4990)
                }) {
                    w[i] = VoiceWatch { voice, dec, sid };
                }
            }
        }
    }
}

/// Periodic `ring` rows (every leafwatch tick) for the watched decoders (ours + control alike).
unsafe fn poll_ring_rows(base: usize) {
    let list: Vec<VoiceWatch> = match VOICE_WATCH.lock() {
        Ok(g) => g.clone(),
        Err(p) => p.into_inner().clone(),
    };
    if list.is_empty() {
        return;
    }
    let t_abs = GetTickCount64();
    let table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
    for w in list.iter().take(RING_MAX_WATCH) {
        let rf = ring_fields(&ProcessMem, base, w.dec, w.voice, w.sid, table);
        let fields = ring_fields_txt(
            w.sid, w.dec, rf.dec_ok, rf.cap, rf.fill, rf.wr, rf.sections, rf.pos, rf.total, rf.vflags,
            rf.song, rf.hb, rf.dsmp, rf.arr,
        );
        let mut line = format!(
            "{t_abs}\tring\tvoice=0x{:x}\tdec=0x{:x}\thb_state={}",
            w.voice,
            w.dec,
            rf.hb_state.map(|v| v.to_string()).unwrap_or_else(|| "?".to_string())
        );
        for (k, v) in fields {
            line.push('\t');
            line.push_str(&k);
            line.push('=');
            line.push_str(&v);
        }
        log_line(&line);
    }
}

// ---- Session 108 (probe v0.40.0): v-writer bridge (hooks v0.12.0 detour21, read-only) ----
// Local\KonchelgaVWriterBridge.v1 (4096 B): magic u32 (0x4B565731), version u32 (1), count u32,
// pad u32, then 16 entries x 64 B {seq u32, h u32, r1_before u32, param_3 u32, param_4 u32,
// r1_after u32, v_after u32, w_after u32, caller u32 (RVA), pad u32, mgr u64, t_ms u64}.
// Hooks detour21 observes FUN_140035c50 (0x35C50), the only non-zero writer of v
// (mgr+0x608+h*8) — cold path: called only when refcount#1 (mgr+0x1e08+h*2) drops to 0.
const VWRITER_BRIDGE_NAME: &[u8] = b"Local\\KonchelgaVWriterBridge.v1\0";
const VWRITER_BRIDGE_MAGIC: u32 = 0x4B56_5731;
const VWRITER_BRIDGE_SLOTS: usize = 16;
const VWRITER_BRIDGE_ENTRY: usize = 64;
const VWRITER_BRIDGE_HEADER: usize = 16;
const VWRITER_LOG_MAX: usize = 512;

static VWRITER_BASE: AtomicUsize = AtomicUsize::new(0);
static VWRITER_TRIED: AtomicBool = AtomicBool::new(false);
static VWRITER_SEEN: Mutex<[u32; VWRITER_BRIDGE_SLOTS]> = Mutex::new([0; VWRITER_BRIDGE_SLOTS]);
static VWRITER_LOG: Mutex<Vec<VWriterEntryFields>> = Mutex::new(Vec::new());

#[derive(Debug, Default, PartialEq, Clone, Copy)]
struct VWriterEntryFields {
    seq: u32,
    h: u32,
    r1_before: u32,
    p3: u32,
    p4: u32,
    r1_after: u32,
    v_after: u32,
    w_after: u32,
    caller: u32,
    mgr: u64,
    t_ms: u64,
}

/// Parse one 64-byte v-writer bridge entry (hooks v0.12.0 detour21): +0 seq, +4 h,
/// +8 r1_before, +12 param_3, +16 param_4, +20 r1_after, +24 v_after, +28 w_after,
/// +32 caller RVA, +40 mgr, +48 t_ms.
fn vwriter_entry_fields<M: Mem>(m: &M, e: usize) -> VWriterEntryFields {
    let mut f = VWriterEntryFields::default();
    f.seq = m.u32(e).unwrap_or(0);
    f.h = m.u32(e + 4).unwrap_or(0);
    f.r1_before = m.u32(e + 8).unwrap_or(0);
    f.p3 = m.u32(e + 12).unwrap_or(0);
    f.p4 = m.u32(e + 16).unwrap_or(0);
    f.r1_after = m.u32(e + 20).unwrap_or(0);
    f.v_after = m.u32(e + 24).unwrap_or(0);
    f.w_after = m.u32(e + 28).unwrap_or(0);
    f.caller = m.u32(e + 32).unwrap_or(0);
    f.mgr = m.u64(e + 40).unwrap_or(0);
    f.t_ms = m.u64(e + 48).unwrap_or(0);
    f
}

/// Pure formatter for one `v_writer` row (one-shot per new bridge record, all handles).
fn format_vwriter_row(t_abs: u64, f: &VWriterEntryFields) -> String {
    format!(
        "{t_abs}\tv_writer\tseq={}\th=0x{:04x}\tparam_3={}\tparam_4={}\tr1_before={}\tr1_after={}\tv=0x{:08x}\tw=0x{:04x}\tcaller=0x{:x}\tmgr=0x{:x}\tt_ms={}",
        f.seq, f.h, f.p3, f.p4, f.r1_before, f.r1_after, f.v_after, f.w_after, f.caller,
        f.mgr, f.t_ms
    )
}

/// Pure: summary of observed v-writer records for voice handle `h`.
#[derive(Debug, Default, PartialEq)]
struct VWriterSummary {
    total: usize,
    hits_h: usize,
    last: Option<VWriterEntryFields>,
}

fn vwriter_summary(entries: &[VWriterEntryFields], h: u16) -> VWriterSummary {
    let mut s = VWriterSummary::default();
    s.total = entries.len();
    for e in entries {
        if e.h == h as u32 {
            s.hits_h += 1;
            s.last = Some(*e);
        }
    }
    s
}

/// Pure: `vw_*` fields appended to the `handle` row of our deck: total records seen, how many
/// hit our `h`, and the last record's params / refcounts / v / w / caller / age (t_abs - t_ms).
fn vwriter_handle_fields(s: &VWriterSummary, t_abs: u64) -> Vec<(String, String)> {
    let mut out = vec![
        ("vw_total".to_string(), s.total.to_string()),
        ("vw_hits".to_string(), s.hits_h.to_string()),
    ];
    match s.last {
        Some(e) => {
            out.push(("vw_p3".to_string(), e.p3.to_string()));
            out.push(("vw_p4".to_string(), e.p4.to_string()));
            out.push(("vw_r1b".to_string(), e.r1_before.to_string()));
            out.push(("vw_r1a".to_string(), e.r1_after.to_string()));
            out.push(("vw_v".to_string(), format!("0x{:08x}", e.v_after)));
            out.push(("vw_w".to_string(), format!("0x{:04x}", e.w_after)));
            out.push(("vw_caller".to_string(), format!("0x{:x}", e.caller)));
            out.push(("vw_age_ms".to_string(), t_abs.saturating_sub(e.t_ms).to_string()));
        }
        None => {
            for k in ["vw_p3", "vw_p4", "vw_r1b", "vw_r1a", "vw_v", "vw_w", "vw_caller", "vw_age_ms"] {
                out.push((k.to_string(), "?".to_string()));
            }
        }
    }
    out
}

unsafe fn vwriter_bridge_ptr() -> usize {
    let p = VWRITER_BASE.load(Ordering::SeqCst);
    if p != 0 {
        return p;
    }
    if VWRITER_TRIED.swap(true, Ordering::SeqCst) {
        return 0;
    }
    let h = OpenFileMappingA(0x0004, 0, VWRITER_BRIDGE_NAME.as_ptr());
    if h.is_null() {
        return 0;
    }
    let v = MapViewOfFile(h, 0x0004, 0, 0, 4096);
    if v.is_null() {
        return 0;
    }
    VWRITER_BASE.store(v as usize, Ordering::SeqCst);
    v as usize
}

/// One-shot `v_writer` rows for new bridge records + bounded history for the `handle` row.
unsafe fn poll_vwriter_bridge() {
    let b = unsafe { vwriter_bridge_ptr() };
    if b == 0 || read_u32(b).unwrap_or(0) != VWRITER_BRIDGE_MAGIC {
        return;
    }
    let t_abs = unsafe { GetTickCount64() };
    let mut seen = match VWRITER_SEEN.lock() {
        Ok(g) => g,
        Err(p) => p.into_inner(),
    };
    for i in 0..VWRITER_BRIDGE_SLOTS {
        let e = b + VWRITER_BRIDGE_HEADER + i * VWRITER_BRIDGE_ENTRY;
        let f = vwriter_entry_fields(&ProcessMem, e);
        if f.seq == 0 || seen[i] == f.seq {
            continue;
        }
        seen[i] = f.seq;
        {
            let mut log = match VWRITER_LOG.lock() {
                Ok(g) => g,
                Err(p) => p.into_inner(),
            };
            if log.len() >= VWRITER_LOG_MAX {
                log.remove(0);
            }
            log.push(f);
        }
        log_line(&format_vwriter_row(t_abs, &f));
    }
}

// ---- Session 106 (probe v0.38.0): cache / decseek / handle discriminators (read-only) ----
/// Pure: cache entry state summary for our song key (block<<32 | song).
/// Returns (total_entries, free_slots, our_entries, our_loaded, our_evicted, our_sample).
fn cache_summary(entries: &[(u64, i32, i32, u64)], song: u32) -> (usize, usize, usize, usize, usize, String) {
    let mut free = 0usize;
    let mut ours = 0usize;
    let mut loaded = 0usize;
    let mut evicted = 0usize;
    let mut sample = String::new();
    for &(key, state, _refcnt, data) in entries {
        let st = key as u32;
        let blk = (key >> 32) as u32;
        // free slot (FUN_1411ca900): state > 3 && (empty key 0xfffffffe/ffffffff || (state==5 && refcount==0))
        if state > 3 && (st == 0xffff_fffe || st == 0xffff_ffff || (state == 5 && _refcnt == 0)) {
            free += 1;
        }
        if (key & 0xffff_ffff) == song as u64 {
            ours += 1;
            if state == 4 {
                loaded += 1;
            }
            if state == 5 || (state > 3 && _refcnt == 0) {
                evicted += 1;
            }
            if sample.len() < 160 {
                if !sample.is_empty() {
                    sample.push(';');
                }
                sample.push_str(&format!("{blk}:{state}:{}:{data:#x}", _refcnt));
            }
        }
    }
    (entries.len(), free, ours, loaded, evicted, sample)
}

// Session 108 (step 3, anti-INVALID gate): every row below is split into a pure *parse* function
// (`*_fields`) that reads ONLY via read_u* (ReadProcessMemory on the current process) and a thin
// formatter. Unit tests build a fake buffer with known values and assert each field (see mod tests),
// so an offset/pointer-arithmetic/deref mistake (D59..D63) fails in `cargo`/rustc tests, not in a run.

#[derive(Debug, Default, PartialEq)]
struct CacheFields {
    cache: usize,
    count: usize,
    total: usize,
    free: usize,
    ours: usize,
    loaded: usize,
    evicted: usize,
    sample: String,
    blkq_a: u32,
    blkq_b: u32,
    loadq_tail: u32,
    loadq_head: u32,
    unreadable: bool,
}

/// Parse: per-wave cache table `*(u64*)(wave + 0xC8)` (A1_LOAD: count u16[+8], base u64[+0],
/// entry stride 0xB0, key +4, state +0xC, refcount +0x8C, data +0xA0) + blkq/loadq counters.
fn cache_fields<M: Mem>(m: &M, base: usize, wave: usize, song: u32) -> CacheFields {
    let mut f = CacheFields::default();
    let cache = m.usize(wave + CACHE_PTR_WAVE_OFF).unwrap_or(0);
    if cache == 0 || !m.readable(cache) {
        f.unreadable = true;
        return f;
    }
    f.cache = cache;
    f.count = m.u16(cache + 8).unwrap_or(0) as usize;
    let cbase = m.usize(cache).unwrap_or(0);
    let mut entries: Vec<(u64, i32, i32, u64)> = Vec::new();
    if cbase != 0 && f.count <= 0x4000 && m.readable(cbase) {
        for i in 0..f.count {
            let e = cbase + i * CACHE_ENTRY_BYTES;
            if !m.readable(e) {
                break;
            }
            entries.push((
                m.u64(e + CACHE_KEY_OFF).unwrap_or(0),
                m.u32(e + CACHE_STATE_OFF).map(|v| v as i32).unwrap_or(-1),
                m.u32(e + CACHE_REF_OFF).map(|v| v as i32).unwrap_or(-1),
                m.u64(e + CACHE_DATA_OFF).unwrap_or(0),
            ));
        }
    }
    let (total, free, ours, loaded, evicted, sample) = cache_summary(&entries, song);
    f.total = total;
    f.free = free;
    f.ours = ours;
    f.loaded = loaded;
    f.evicted = evicted;
    f.sample = sample;
    f.blkq_a = m.u32(base + BLOCK_QUEUE_A_RVA).unwrap_or(0);
    f.blkq_b = m.u32(base + BLOCK_QUEUE_B_RVA).unwrap_or(0);
    f.loadq_tail = m.u32(base + LOAD_QUEUE_BASE_RVA + 8).unwrap_or(0);
    f.loadq_head = m.u32(base + LOAD_QUEUE_BASE_RVA + 4).unwrap_or(0);
    f
}

/// One `cache` row per leafwatch tick for our wave (`song == 4990`): per-wave cache table snapshot.
unsafe fn emit_cache_row(base: usize, t_abs: u64, wave: usize, song: u32) {
    let f = cache_fields(&ProcessMem, base, wave, song);
    if f.unreadable {
        log_line(&format!(
            "{t_abs}\tcache\twave={wave:#x}\tsong={song}\tcache=0\tnote=none_or_unreadable"
        ));
        return;
    }
    log_line(&format!(
        "{t_abs}\tcache\twave={wave:#x}\tsong={song}\tcache={:#x}\tcount={}\tread={}\tfree={}\towns={}\tloaded={}\tevicted={}\tblkq={}/{}\tloadq={}/{}\tours={}",
        f.cache, f.count, f.total, f.free, f.ours, f.loaded, f.evicted,
        f.blkq_a, f.blkq_b, f.loadq_tail, f.loadq_head, f.sample
    ));
}

/// Pure: byte offset of active block base from decoder (FUN_144e641f0 `longlong*` arithmetic).
fn decseek_block_off(act: usize) -> usize {
    act * 0x60 + 0x10
}

#[derive(Debug, Default, PartialEq)]
struct DecseekFields {
    act: u32,
    blk_st: u32,
    blk_cnt: u32,
    blk_lim: u32,
    seek_ptr: usize,
    seek0: Option<u16>,
    gate_idx: u32,
    gate: u32,
    gate_b8: u32,
    gate_c0: u32,
    vta8: u64,
    vta8_ok: u32,
    d0: u32,
    d10: u32,
    d18: u32,
    d4: u32,
    dc: u32,
    f9: u8,
    ring_cap: Option<u32>,
    ring_fill: Option<i32>,
    ring_free: Option<i32>,
    blkq_a: u32,
    blkq_b: u32,
    free_xapu: u32,
    len_ok: bool,
    stop_branch: &'static str,
}

/// Pure: which `return 0` branch of the pump (`FUN_144e641f0`) would fire from the read-only
/// fields (A1_TRANSFER §5/§8). Order matches the disassembly:
/// gate_b8 -> blk_st==1 (gate_c0 / consume) -> blk_st not in {0,1} -> len==0 (eof / skip_page)
/// -> space (cap-fill <= 2*d4) -> vta8 custom -> vta8_len (seek0 > 640) -> pass.
/// `seek_unknown` is reported (never `pass`) when the packet pointer is unreadable.
fn decseek_stop_branch(f: &DecseekFields) -> &'static str {
    if f.gate_b8 == 0 {
        "gate_b8"
    } else if f.blk_st == 1 {
        if f.gate_c0 == 0 { "gate_c0" } else { "consume" }
    } else if f.blk_st != 0 {
        "blk_st"
    } else if f.seek0 == Some(0) {
        if f.blk_cnt + 1 >= f.blk_lim { "eof" } else { "skip_page" }
    } else if f.seek0.is_none() {
        "seek_unknown"
    } else if f.ring_free.is_some_and(|fr| fr <= 2 * f.d4 as i32) {
        "space"
    } else if f.vta8_ok == 0 {
        "vta8_custom"
    } else if f.seek0.is_some_and(|s| s > A1_PKT_LEN_MAX) {
        "vta8_len"
    } else {
        "pass"
    }
}

/// Parse one decoder for the `decseek` row. Layout (A1_TRANSFER): act=u32[dec+0xf4];
/// blk = dec + act*0x60 + 0x10; blk_st=+0x20, blk_cnt=+0x4c, blk_lim=+0x50, seek ptr=+0x10
/// (u16 len at *ptr); gate idx = u32[dec+0x5b58], gate table base+0x9AE8C90 stride 0xC;
/// vtable +0xa8 = FUN_144e64710 (RVA 0x4E64710); d0=u32[dec+0xd0], d10=u32[dec+0x10],
/// d18=u32[dec+0x18], d4=u32[dec+0xd4], dc=u32[dec+0xdc], f9=u8[dec+0xf9].
/// v0.40.0 adds ring cap/fill/free (dec+0x100: cap +0xc, arr +0x38, fill=arr+8), blkq q0/q1
/// + free XApu slots (RVA 0x9AE8C74/84/6C), len_ok (seek0 in 1..=640), derived stop_branch.
fn decseek_fields<M: Mem>(m: &M, base: usize, dec: usize) -> DecseekFields {
    let mut f = DecseekFields::default();
    f.act = m.u32(dec + 0xF4).unwrap_or(0);
    let blk = dec + decseek_block_off(f.act as usize);
    f.blk_st = m.u32(blk + 0x20).unwrap_or(0);
    f.blk_cnt = m.u32(blk + 0x4C).unwrap_or(0);
    f.blk_lim = m.u32(blk + 0x50).unwrap_or(0);
    f.seek_ptr = m.usize(blk + 0x10).unwrap_or(0);
    f.seek0 = if f.seek_ptr != 0 && m.readable(f.seek_ptr) {
        m.u16(f.seek_ptr)
    } else {
        None
    };
    f.gate_idx = m.u32(dec + 0x5B58).unwrap_or(0);
    f.gate = m.u32(base + GATE_TABLE_RVA + (f.gate_idx as usize) * 0xC).unwrap_or(0);
    f.gate_b8 = if f.gate < 7 && ((0x46u32 >> (f.gate & 0x1f)) & 1) != 0 {
        0
    } else {
        f.d0 = m.u32(dec + 0xD0).unwrap_or(0);
        ((2u32 >> (f.d0 & 0xf)) | u32::from(3u32 < f.d0)) & 0xffff_ff01
    };
    f.gate_c0 = if f.gate_idx < 0x1000 && f.gate == 5 { 1 } else { 0 };
    let vt = m.u64(dec).unwrap_or(0);
    f.vta8 = if vt != 0 && m.readable(vt as usize) {
        m.u64(vt as usize + 0xA8).map(|v| v.wrapping_sub(base as u64)).unwrap_or(0)
    } else {
        0
    };
    f.vta8_ok = if f.vta8 == 0x4E_64710 { 1 } else { 0 };
    f.d10 = m.u32(dec + 0x10).unwrap_or(0);
    f.d18 = m.u32(dec + 0x18).unwrap_or(0);
    f.d4 = m.u32(dec + 0xD4).unwrap_or(0);
    f.dc = m.u32(dec + 0xDC).unwrap_or(0);
    f.f9 = m.u8(dec + 0xF9).unwrap_or(0);
    // v0.40.0: ring for the space gate (dec+0x100: cap=+0x10c, arr=+0x138, fill=i32[arr+8]).
    let ring = dec + RING_OFF;
    f.ring_cap = m.u32(ring + 0xC);
    let arr = m.u64(ring + 0x38).unwrap_or(0);
    if arr != 0 && m.readable(arr as usize) {
        f.ring_fill = m.u32(arr as usize + 0x8).map(|v| v as i32);
    }
    f.ring_free = match (f.ring_cap, f.ring_fill) {
        (Some(c), Some(fl)) if fl >= 0 => Some(c as i32 - fl),
        _ => None,
    };
    f.blkq_a = m.u32(base + BLOCK_QUEUE_A_RVA).unwrap_or(0);
    f.blkq_b = m.u32(base + BLOCK_QUEUE_B_RVA).unwrap_or(0);
    f.free_xapu = m.u32(base + FREE_XAPU_SLOTS_RVA).unwrap_or(0);
    f.len_ok = matches!(f.seek0, Some(s) if s != 0 && s <= A1_PKT_LEN_MAX);
    f.stop_branch = decseek_stop_branch(&f);
    f
}

/// One `decseek` row per watched decoder: pump gate / active block / seek counters.
unsafe fn emit_decseek_row(base: usize, t_abs: u64, dec: usize, sid: u16, song: Option<u32>) {
    let f = decseek_fields(&ProcessMem, base, dec);
    let seek0 = f.seek0.map(|v| v.to_string()).unwrap_or_else(|| "?".to_string());
    let opt_u = |v: Option<u32>| v.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string());
    let opt_i = |v: Option<i32>| v.map(|x| x.to_string()).unwrap_or_else(|| "?".to_string());
    log_line(&format!(
        "{t_abs}\tdecseek\tdec={dec:#x}\tsid=0x{sid:04x}\tsong={}\tact={}\tblk_st={}\tblk_cnt={}\tblk_lim={}\tseek0={seek0}\tgate={}\tgate_b8={}\tgate_c0={}\tvta8={:#x}\tvta8_ok={}\td10={}\td18={}\td4={}\tdc={}\tf9={:#04x}\tring_cap={}\tring_fill={}\tring_free={}\tblkq={}/{}\tfree_xapu={}\tlen_ok={}\tstop_branch={}",
        song.map(|v| v.to_string()).unwrap_or_else(|| "?".to_string()),
        f.act, f.blk_st, f.blk_cnt, f.blk_lim, f.gate, f.gate_b8, f.gate_c0,
        f.vta8, f.vta8_ok, f.d10, f.d18, f.d4, f.dc, f.f9,
        opt_u(f.ring_cap), opt_i(f.ring_fill), opt_i(f.ring_free),
        f.blkq_a, f.blkq_b, f.free_xapu, if f.len_ok { 1 } else { 0 }, f.stop_branch
    ));
}

/// Session 108 (D63): `DAT_14a924088` is a POINTER to the heap audio device (0x3DD90 bytes,
/// FUN_141e73fb0); `mgr = dev + 0x1660` (FUN_144da4590), `limit = u32[dev + 0x1548]`
/// (frame counter, FUN_144da4540). v0.37.0..v0.39.0 read `base + 0xA924088 + ...` (static BSS).
fn voice_mgr<M: Mem>(m: &M, base: usize) -> (usize, usize, u32) {
    let dev = m.usize(base + VOICE_MGR_RVA).unwrap_or(0);
    if dev == 0 {
        return (0, 0, 0);
    }
    let mgr = dev + VOICE_MGR_BASE_OFF;
    let limit = m.u32(dev + VOICE_MGR_LIMIT_OFF).unwrap_or(0);
    (dev, mgr, limit)
}

#[derive(Debug, Default, PartialEq)]
struct HandleFields {
    dev: usize,
    mgr: usize,
    limit: u32,
    h: u16,
    v: u32,
    w: u16,
    b: u8,
    r1: u16,
    r2: i16,
    ep: u16,
    free_head: u32,
    d94: u32,
    d9c: u32,
    d340: usize,
    d348: usize,
    p62a: usize,
    p62b: usize,
    state: u32,
    st61c: i32,
    gate_ok: bool,
    g2: u32,
}

/// Parse the A2 handle row (A2_VINIT): h=u16[deck+0x50]; table {v u32,w u16,b u8} at mgr+0x608+h*8;
/// r1=mgr+0x1e08+h*2, r2=mgr+0x2408+h*2, ep=mgr+0x2a08+h*2, free head u32[mgr]; gate = FUN_144da4540
/// ((w&0x7fff)!=0x7fff && v<=limit); g2 = FUN_140279ff0 = ((h>>8)<<8)|(b&1).
fn handle_fields<M: Mem>(m: &M, base: usize, deck: usize) -> HandleFields {
    let mut f = HandleFields::default();
    f.h = m.u16(deck + 0x50).unwrap_or(0xffff);
    let (dev, mgr, limit) = voice_mgr(m, base);
    f.dev = dev;
    f.mgr = mgr;
    f.limit = limit;
    if mgr != 0 && (f.h as usize) < 0x300 && m.readable(mgr) {
        let off = (f.h as usize) * 8;
        let h2 = (f.h as usize) * 2;
        f.v = m.u32(mgr + 0x608 + off).unwrap_or(0);
        f.w = m.u16(mgr + 0x60C + off).unwrap_or(0);
        f.b = m.u8(mgr + 0x60E + off).unwrap_or(0);
        f.r1 = m.u16(mgr + 0x1E08 + h2).unwrap_or(0);
        f.r2 = m.u16(mgr + 0x2408 + h2).map(|x| x as i16).unwrap_or(-1);
        f.ep = m.u16(mgr + 0x2A08 + h2).unwrap_or(0);
        f.free_head = m.u32(mgr).unwrap_or(0);
    } else {
        f.r2 = -1;
    }
    f.gate_ok = f.h != 0xffff && f.mgr != 0 && gate_voice_ok(f.v, f.w, f.limit);
    f.g2 = gate_kill3_value(f.h, f.b);
    f.d94 = m.u32(deck + 0x94).unwrap_or(0);
    f.d9c = m.u32(deck + 0x9C).unwrap_or(0);
    f.d340 = m.usize(deck + 0x340).unwrap_or(0);
    f.d348 = m.usize(deck + 0x348).unwrap_or(0);
    f.p62a = if f.d340 != 0 { m.usize(f.d340 + 0x62A).unwrap_or(0) } else { 0 };
    f.p62b = if f.d348 != 0 { m.usize(f.d348 + 0x62A).unwrap_or(0) } else { 0 };
    f.state = m.u32(deck + 0x54).unwrap_or(0);
    let st = m.usize(deck + 0x78).unwrap_or(0);
    f.st61c = if st != 0 { m.u32(st + 0x61C).unwrap_or(0) as i32 } else { -1 };
    f
}

/// One `handle` row per leafwatch tick for our deck: mgr+0x608+h*8 + refcounts + epoch + A2-c fields.
/// v0.40.0: appends `vw_*` from the v-writer bridge (detour21): total records, hits for our `h`,
/// last record params (p3/p4/r1/v/w/caller/age).
unsafe fn emit_handle_row(base: usize, t_abs: u64, label: &'static str, deck: usize) {
    let f = handle_fields(&ProcessMem, base, deck);
    let mut line = format!(
        "{t_abs}\thandle\t{label}\tdeck={deck:#x}\tstate={}\th=0x{:04x}\tdev={:#x}\tmgr={:#x}\tlimit={}\tv=0x{:08x}\tw=0x{:04x}\tb={:#04x}\tr1={}\tr2={}\tep={}\tfree_head={}\tgate_ok={}\tg2=0x{:04x}\td94={}\td9c={}\td340={:#x}\td348={:#x}\tp62a={:#x}/{:#x}\tst61c={}",
        f.state, f.h, f.dev, f.mgr, f.limit, f.v, f.w, f.b, f.r1, f.r2, f.ep,
        f.free_head, if f.gate_ok { 1 } else { 0 }, f.g2, f.d94, f.d9c, f.d340, f.d348,
        f.p62a, f.p62b, f.st61c
    );
    let entries: Vec<VWriterEntryFields> = match VWRITER_LOG.lock() {
        Ok(g) => g.clone(),
        Err(p) => p.into_inner().clone(),
    };
    let s = vwriter_summary(&entries, f.h);
    for (k, v) in vwriter_handle_fields(&s, t_abs) {
        line.push('\t');
        line.push_str(&k);
        line.push('=');
        line.push_str(&v);
    }
    log_line(&line);
}

/// D61 class helper: wave handle of a deck's provider is `u16[parent + 0x7C]` where
/// `parent = provider_ptr(base, *(u64*)(deck + 0x340))`; `deck + 0x7C` is a decoy (never the
/// wave handle). Returns (parent, wave handle) or None.
unsafe fn parent_wave_handle(base: usize, deck: usize) -> Option<(usize, u16)> {
    let p340 = read_u64(deck + 0x340)?;
    let (pp, _, _, _) = unsafe { provider_ptr(base, p340) }?;
    if pp == 0 || !is_readable_region(pp) {
        return None;
    }
    Some((pp, read_u16(pp + 0x7C)?))
}

/// Session 99 (probe v0.32.0): context shared by all leafwatch rows of one deck sample.
/// v0.35.0 adds `prov_ptr` (parent pointer) and A2 R1 station/deck fields for join-by-pointer.
struct LeafWatchCtx {
    t_abs: u64,
    label: &'static str,
    deck: usize,
    state: u32,
    f94: u32,
    id_sound: u32,
    prov: u32,
    slot: u32,
    pool: u32,
    prov_ptr: usize,
    st20: usize,
    st28: usize,
    d60: u8,
    d61: u8,
    d62: u8,
}

/// Pure tab-separated formatter for one leafwatch row. No game reads, no global state.
fn format_leafwatch_line(ctx: &LeafWatchCtx, role: &str, ptr: usize, fields: &[(String, String)]) -> String {
    let mut s = format!(
        "{}\tleafwatch\t{}\tdeck={:#x}\tstate={}\tf94={}\tid_sound={:#010x}\tprov=0x{:x}\tslot={}\tpool={}\trole={}\tptr={:#x}\tprov_ptr={:#x}\tst20={:#x}\tst28={:#x}\td60=0x{:02x}\td61=0x{:02x}\td62=0x{:02x}",
        ctx.t_abs, ctx.label, ctx.deck, ctx.state, ctx.f94, ctx.id_sound,
        ctx.prov, ctx.slot, ctx.pool, role, ptr, ctx.prov_ptr, ctx.st20, ctx.st28,
        ctx.d60, ctx.d61, ctx.d62
    );
    for (k, v) in fields {
        s.push('\t');
        s.push_str(k);
        s.push('=');
        s.push_str(v);
    }
    s
}

/// Format the child-slot handle list (+0xB4[]) for parent/container rows.
fn leafwatch_ch_txt(slots: &[u16]) -> String {
    if slots.is_empty() {
        return "-".to_string();
    }
    let mut out = String::new();
    for (i, s) in slots.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        if *s == 0xffff {
            out.push_str("none");
        } else {
            out.push_str(&format!("0x{s:02x}"));
        }
    }
    out
}

/// Gate the heavy full bundle dump in diag_thread: only on a new provider, a state or +0xFE
/// change, or at least 30 s since the last full dump of that (deck, provider id).
static LAST_BUNDLE_DUMP: Mutex<Vec<(usize, u32, u64, u32, u8)>> = Mutex::new(Vec::new());

fn should_full_bundle_dump(deck: usize, prov_id: u32, state: u32, fe: u8, t_abs: u64) -> bool {
    let Ok(mut guard) = LAST_BUNDLE_DUMP.lock() else { return false };
    if let Some(e) = guard.iter_mut().find(|e| e.0 == deck && e.1 == prov_id) {
        if e.3 == state && e.4 == fe && t_abs.saturating_sub(e.2) < BUNDLE_DUMP_MIN_MS {
            return false;
        }
        e.2 = t_abs;
        e.3 = state;
        e.4 = fe;
    } else {
        guard.push((deck, prov_id, t_abs, state, fe));
    }
    true
}

unsafe fn log_bundle_hex(tag: &str, label: &str, deck: usize, kind: &str, idx: usize, buf: &[u8]) {
    let mut off = 0usize;
    while off < buf.len() {
        let end = (off + BUNDLE_CHUNK).min(buf.len());
        log_line(&format!(
            "{tag} {label} bundle_raw deck={deck:#x} kind={kind} idx={idx} +0x{off:03x}: {}",
            hex(&buf[off..end])
        ));
        off = end;
    }
}

/// Session 97 (probe v0.31.0): read-only dump of one provider bundle (parent container + its child
/// providers + the wave object referenced by parent+0x7C). Every tick, for each deck that has a
/// live provider. No game calls, no writes.
unsafe fn log_provider_bundle(
    tag: &str, label: &str, deck: usize, pp: usize, id: u32, slot: u32, pool: u32, state: u32,
) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    let vt = read_u64(pp).map(|v| v.wrapping_sub(base as u64) as u32).unwrap_or(0);
    let mut pbuf = vec![0u8; PARENT_DUMP];
    if !unsafe { read_bytes(pp, &mut pbuf) } {
        log_line(&format!(
            "{tag} {label} bundle deck={deck:#x} parent={pp:#x} unreadable"
        ));
        return;
    }
    let count = (read_u32(pp + 0x184).unwrap_or(0) as usize).min(16);
    let wave_h = read_u16(pp + 0x7C).unwrap_or(0xffff);
    let pools = read_usize(base + POOLS_RVA).unwrap_or(0);
    let stride = read_u32(base + POOL_STRIDE_RVA).unwrap_or(0) as usize;
    let pbase = if pools != 0 {
        read_usize(pools + (pool as usize) * POOL_BYTES + 0x8AB8).unwrap_or(0)
    } else {
        0
    };
    let wave_table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
    let wave = wave_obj_ptr(wave_table, wave_h).unwrap_or(0);
    let mut ch_txt = String::new();
    let mut slots = [0xffffu16; 16];
    for (i, s) in slots.iter_mut().enumerate().take(count) {
        *s = read_u16(pp + 0xB4 + i * 2).unwrap_or(0xffff);
        if i > 0 {
            ch_txt.push(',');
        }
        if *s == 0xffff {
            ch_txt.push_str("none");
        } else {
            ch_txt.push_str(&format!("0x{s:02x}"));
        }
    }
    log_line(&format!(
        "{tag} {label} bundle deck={deck:#x} state={state} prov={{id=0x{id:x},slot=0x{slot:x},pool={pool}}} \
         parent={pp:#x} vtbl=0x{vt:x}({}) count={count} ch=[{ch_txt}] wave_h=0x{wave_h:04x} wave={wave:#x} \
         wave_tbl={wave_table:#x} p188={} p1c0={:#x} p1c4={:#x} p1c6={} p1c7={} p1c8={} p1c9={} p1ca={}",
        bundle_vt_name(vt),
        read_u32(pp + 0x188).unwrap_or(0),
        read_u32(pp + 0x1C0).unwrap_or(0),
        read_u16(pp + 0x1C4).unwrap_or(0),
        read_u8(pp + 0x1C6).unwrap_or(0),
        read_u8(pp + 0x1C7).unwrap_or(0),
        read_u8(pp + 0x1C8).unwrap_or(0),
        read_u8(pp + 0x1C9).unwrap_or(0),
        read_u8(pp + 0x1CA).unwrap_or(0),
    ));
    unsafe { log_bundle_hex(tag, label, deck, "parent", 0, &pbuf) };
    for (i, s) in slots.iter().enumerate().take(count) {
        let Some(cp) = bundle_slot_ptr(pbase, stride, *s) else {
            log_line(&format!(
                "{tag} {label} bundle_child deck={deck:#x} n={i} slot=0x{:02x} empty",
                *s
            ));
            continue;
        };
        let cvt = read_u64(cp).map(|v| v.wrapping_sub(base as u64) as u32).unwrap_or(0);
        let mut cbuf = vec![0u8; CHILD_DUMP];
        if !unsafe { read_bytes(cp, &mut cbuf) } {
            log_line(&format!(
                "{tag} {label} bundle_child deck={deck:#x} n={i} slot=0x{:02x} ptr={cp:#x} unreadable",
                *s
            ));
            continue;
        }
        let h21c = read_u16(cp + 0x21C).unwrap_or(0xffff);
        let mut slot16 = String::from("-");
        if h21c != 0xffff {
            let mut sb = [0u8; 16];
            let sa = base + WAVE_SLOT_TABLE_RVA + (h21c as usize) * 16;
            if unsafe { read_bytes(sa, &mut sb) } {
                slot16 = hex(&sb);
            }
        }
        let d20 = read_u64(cp + 0x20).map(f64::from_bits).unwrap_or(f64::NAN);
        let u28 = read_u32(cp + 0x28).unwrap_or(0);
        let f2c = read_u32(cp + 0x2C).map(f32::from_bits).unwrap_or(f32::NAN);
        let d30 = read_u64(cp + 0x30).map(f64::from_bits).unwrap_or(f64::NAN);
        let r40 = read_u32(cp + 0x40).unwrap_or(0);
        let f44 = read_u32(cp + 0x44).map(f32::from_bits).unwrap_or(f32::NAN);
        let r4c = read_u32(cp + 0x4C).unwrap_or(0);
        log_line(&format!(
            "{tag} {label} bundle_child deck={deck:#x} n={i} slot=0x{:02x} ptr={cp:#x} \
             vtbl=0x{cvt:x}({}) h21c=0x{h21c:04x} slot16={slot16} i1fc={} u234=0x{:04x} u236=0x{:04x} \
             b23a=0x{:02x} b23b=0x{:02x} b23c=0x{:02x} b23d=0x{:02x} b23e=0x{:02x} \
             d20={d20:.4} u28={u28} f2c={f2c:.4} d30={d30:.4} r40={r40} f44={f44:.4} r4c={r4c} \
             u84={} u8c={} u9e={} f3=0x{:02x} f7=0x{:02x} f8=0x{:02x} f9=0x{:02x} fe=0x{:02x}",
            *s,
            bundle_vt_name(cvt),
            read_u32(cp + 0x1FC).unwrap_or(0) as i32,
            read_u16(cp + 0x234).unwrap_or(0),
            read_u16(cp + 0x236).unwrap_or(0),
            read_u8(cp + 0x23A).unwrap_or(0),
            read_u8(cp + 0x23B).unwrap_or(0),
            read_u8(cp + 0x23C).unwrap_or(0),
            read_u8(cp + 0x23D).unwrap_or(0),
            read_u8(cp + 0x23E).unwrap_or(0),
            read_u32(cp + 0x84).unwrap_or(0),
            read_u16(cp + 0x8C).unwrap_or(0),
            read_u16(cp + 0x9E).unwrap_or(0),
            read_u8(cp + 0xF3).unwrap_or(0),
            read_u8(cp + 0xF7).unwrap_or(0),
            read_u8(cp + 0xF8).unwrap_or(0),
            read_u8(cp + 0xF9).unwrap_or(0),
            read_u8(cp + 0xFE).unwrap_or(0),
        ));
        unsafe { log_bundle_hex(tag, label, deck, "child", i, &cbuf) };
    }
    if wave != 0 {
        let mut wbuf = vec![0u8; WAVE_DUMP];
        if unsafe { read_bytes(wave, &mut wbuf) } {
            let d0 = read_usize(wave + 0xD0).unwrap_or(0);
            let w10 = read_u32(wave + 0x10).unwrap_or(0);
            let w18 = read_u32(wave + 0x18).unwrap_or(0);
            let w20 = read_u32(wave + 0x20).unwrap_or(0);
            let wb4 = read_u16(wave + 0xB4).unwrap_or(0);
            let w120 = read_u32(wave + 0x120).unwrap_or(0);
            let w134 = read_u16(wave + 0x134).unwrap_or(0);
            log_line(&format!(
                "{tag} {label} bundle_wave deck={deck:#x} h=0x{wave_h:04x} ptr={wave:#x} d0={d0:#x} \
                 w10={w10:#x} w18={w18:#x} w20={w20:#x} wb4=0x{wb4:04x} w120={w120:#x} w134=0x{w134:04x}"
            ));
            unsafe { log_bundle_hex(tag, label, deck, "wave", 0, &wbuf) };
            if d0 != 0 {
                let mut dbuf = [0u8; 0x40];
                if unsafe { read_bytes(d0, &mut dbuf) } {
                    log_line(&format!(
                        "{tag} {label} bundle_wave_d0 deck={deck:#x} ptr={d0:#x}: {}",
                        hex(&dbuf)
                    ));
                }
            }
        } else {
            log_line(&format!(
                "{tag} {label} bundle_wave deck={deck:#x} h=0x{wave_h:04x} ptr={wave:#x} unreadable"
            ));
        }
    }
}

/// Session 68: per-tick provider dump for the decks at station +0x020/+0x028 (read-only).
unsafe fn log_deck_providers(tag: &str, label: &str, station: &[u8]) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    let st61c = u32_at(station, 0x61C) as i32;
    for off in [0x020usize, 0x028usize] {
        let deck = u64_at(station, off) as usize;
        if !is_readable_region(deck) {
            continue;
        }
        let state = read_u32(deck + 0x54).unwrap_or(0);
        let handle = read_u16(deck + 0x50).unwrap_or(0);
        let f94 = read_u32(deck + 0x94).unwrap_or(0);
        let p340 = read_u64(deck + 0x340).unwrap_or(0);
        let p348 = read_u64(deck + 0x348).unwrap_or(0);
        let p318 = read_usize(deck + 0x318).unwrap_or(0);
        let p2f8 = read_usize(deck + 0x2F8).unwrap_or(0);
        let id_sound = if p2f8 != 0 { read_u32(p2f8 + 0x0C).unwrap_or(0) } else { 0 };
        let extra = match unsafe { provider_ptr(base, p340) } {
            Some((pp, id, slot, pool)) if pp != 0 => {
                let mut pbuf = [0u8; 0x40];
                if unsafe { read_bytes(pp, &mut pbuf) } {
                    // Session 97 (probe v0.31.0): the v0.30.0 prov_tick read the CONTAINER provider
                    // (type 8) whose +0x20/+0x30 only hold the start offset; the seek/remain/status
                    // fields of 0x4F1E610 live in the child providers. Dump the whole bundle.
                    // Session 99 (probe v0.32.0): gate the heavy full hex dump so the dedicated
                    // leafwatch thread keeps <=400 ms cadence (see should_full_bundle_dump).
                    let fe = read_u8(pp + 0xFE).unwrap_or(0);
                    let t_abs = unsafe { GetTickCount64() };
                    if should_full_bundle_dump(deck, id, state, fe, t_abs) {
                        unsafe { log_provider_bundle(tag, label, deck, pp, id, slot, pool, state) };
                    }
                    format!(
                        " prov_ok=1 prov_ptr={pp:#x} prov_id={id:#x} slot={slot} pool={pool} prov40={}",
                        hex(&pbuf)
                    )
                } else {
                    format!(" prov_ok=1 prov_ptr={pp:#x} unreadable")
                }
            }
            Some((_, id, slot, pool)) => {
                format!(" prov_ok=0 slot_mismatch handle_id={id:#x} slot={slot} pool={pool}")
            }
            None => " prov_ok=0(empty)".to_string(),
        };
        log_line(&format!(
            "{tag} {label} deck+0x{off:03X} deck={deck:#x} state={state} handle={handle:#06x} f94={f94} \
             st61c={st61c} id_sound={id_sound:#010x} p318={p318:#x} p340={p340:#018x} p348={p348:#018x}{extra}"
        ));
        // Session 93 (probe v0.28.0): read-only inputs of the proven ~1 s cutoff trigger.
        // f88 = obj+0x88 is added to the audio clock by position() at 0x51d3b90;
        // f328_1c feeds FUN_140b18a10 used in the state5_eval predicate at 0x126f60.
        let f80 = read_u64(deck + 0x80).map(f64::from_bits).unwrap_or(f64::NAN);
        let f88 = read_u64(deck + 0x88).map(f64::from_bits).unwrap_or(f64::NAN);
        let d350 = read_u64(deck + 0x350).map(f64::from_bits).unwrap_or(f64::NAN);
        let p328 = read_usize(deck + 0x328).unwrap_or(0);
        let f328_1c = if p328 != 0 {
            read_u32(p328 + 0x1C).map(f32::from_bits).unwrap_or(f32::NAN)
        } else { f32::NAN };
        log_line(&format!(
            "{tag} {label} trigger deck={deck:#x} f80={f80:.4} f88={f88:.4} f94={f94} \
             st61c={st61c} p340={p340:#018x} p348={p348:#018x} state={state} d350={d350:.4} \
             p328={p328:#x} f328_1c={f328_1c:.4}"
        ));
        unsafe { log_deck_readpath(tag, label, deck) };
        if p318 != 0 {
            let mut cbuf = [0u8; 0x60];
            if unsafe { read_bytes(p318, &mut cbuf) } {
                log_line(&format!(
                    "{tag} {label} deck+0x{off:03X} p318[0..0x60]={}",
                    hex(&cbuf)
                ));
            }
        }
        // Session 95 (probe v0.29.0): s4_gate for state==4 decks + state_trace on any state change.
        let st650 = u32_at(station, 0x650) as u8;
        let st655 = u32_at(station, 0x655) as u8;
        unsafe { log_deck_state_watch(tag, label, deck, off, state, st61c, st650, st655) };
    }
}

/// Session 68: id-store probe (store 1 = objects by data offset, store 2 = music ext ids), read-only.
/// BankSizes map hash, copied from the insert loop at RVA 0x1D28790 (read in code, not called).
fn bank_hash(key: u32) -> u32 {
    let mut x = key;
    x ^= x >> 16;
    x = x.wrapping_mul(0x85eb_ca6b);
    x ^= x >> 13;
    x = x.wrapping_mul(0xc2b2_ae35);
    x ^= x >> 16;
    x
}

/// Returns (control byte h2, start bucket) for a key and a power-of-two bucket count.
fn bank_bucket(key: u32, nbuckets: u32) -> (u8, u32) {
    let h = bank_hash(key);
    ((h & 0x7f) as u8, (h >> 7) & nbuckets.wrapping_sub(1))
}

/// Read-only lookup in the BankSizes map: logs bucket count, pointer and the slot handle
/// (bucket << 4 | slot) for known container hashes, or notfound when the probe chain ends.
unsafe fn log_bank_map_probe(tag: &str) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        return;
    }
    let nb = read_u32(base + BANKSIZES_MAP_COUNT_RVA).unwrap_or(0);
    let ptr = read_usize(base + BANKSIZES_MAP_PTR_RVA).unwrap_or(0);
    log_line(&format!("{tag} bankmap: nbuckets={nb} ptr={ptr:#x}"));
    if nb == 0 || ptr == 0 || !nb.is_power_of_two() {
        return;
    }
    for (nm, key) in BANKMAP_KEYS.iter().copied() {
        let (h2, start) = bank_bucket(key, nb);
        let mut cur = start;
        let mut probes = 0usize;
        let mut found = None;
        let mut empty_seen = false;
        while probes < 8 {
            let baddr = ptr + (cur as usize) * BANKMAP_BUCKET_BYTES;
            let mut ctrl = [0u8; 16];
            if !unsafe { read_bytes(baddr, &mut ctrl) } {
                break;
            }
            let mut match_slot = None;
            let mut empty_slot = None;
            for s in 0..16usize {
                if ctrl[s] == 0x80 {
                    if empty_slot.is_none() {
                        empty_slot = Some(s);
                    }
                } else if ctrl[s] == h2 && read_u32(baddr + 0x10 + s * 24) == Some(key) {
                    match_slot = Some(s);
                    break;
                }
            }
            if let Some(s) = match_slot {
                let e = baddr + 0x10 + s * 24;
                found = Some((
                    cur,
                    s,
                    probes,
                    read_u32(e + 4).unwrap_or(0),
                    read_u32(e + 8).unwrap_or(0),
                    read_u32(e + 12).unwrap_or(0),
                    read_u32(e + 16).unwrap_or(0),
                    read_u32(e + 20).unwrap_or(0),
                ));
                break;
            }
            if empty_slot.is_some() {
                empty_seen = true;
                break;
            }
            cur = (cur + 1) & (nb - 1);
            probes += 1;
        }
        match found {
            Some((b, s, pr, size, loaded, header, group, flag)) => log_line(&format!(
                "{tag} bankmap_key: {nm} key={key:#010x} found handle={:#06x} bucket={b} slot={s} \
                 probes={pr} size={size} loaded={loaded} header={header} group={group:#010x} flag={flag}",
                ((b as usize) << 4) | s
            )),
            None => log_line(&format!(
                "{tag} bankmap_key: {nm} key={key:#010x} notfound bucket={start} h2={h2:#04x} \
                 empty_seen={empty_seen} probes={probes}"
            )),
        }
    }
}

unsafe fn log_store_probe(tag: &str) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        return;
    }
    for (idx, label) in [(1usize, "store1_offsets"), (2usize, "store2_ids")] {
        let store = read_usize(base + STORES_RVA + idx * 8).unwrap_or(0);
        if store == 0 {
            log_line(&format!("{tag} {label}: store=0"));
            continue;
        }
        let gcount = read_u16(store + 0x60).unwrap_or(0);
        let gptr = read_usize(store + 0x58).unwrap_or(0);
        if gptr == 0 || gcount == 0 {
            log_line(&format!(
                "{tag} {label}: store={store:#x} groups={gcount} gptr={gptr:#x}"
            ));
            continue;
        }
        let g = gptr; // group 0
        let flag = read_u8(g + 0xF1).unwrap_or(0);
        if idx == 1 {
            let cnt = read_u32(g + 0x18).unwrap_or(0);
            let sbase = read_usize(g + 0x10).unwrap_or(0);
            let mut parts = Vec::new();
            for (nm, off) in STOCK_WINDOWS.iter().copied() {
                if sbase != 0 && off < cnt {
                    let remaining = cnt - off;
                    if remaining < 32 || sbase.checked_add(off as usize + 32).is_none() {
                        parts.push(format!("{nm}@{off:#x}:partial"));
                        continue;
                    }
                    let address = sbase + off as usize;
                    // Extra read-only record. Adjacency does NOT establish a reference.
                    if flag == 1 && remaining >= 46 && address.checked_add(46).is_some() {
                        let mut full = [0u8; 46];
                        if unsafe { read_bytes(address, &mut full) } {
                            log_line(&format!(
                                "{tag} store1_full: {nm}@{off:#x}:in[class={}]={}",
                                full[0], hex(&full)
                            ));
                        }
                    }
                    let mut b = [0u8; 0x20];
                    if unsafe { read_bytes(address, &mut b) } {
                        parts.push(format!("{nm}@{off:#x}:in[class={}]={}", b[0], hex(&b)));
                    } else {
                        parts.push(format!("{nm}@{off:#x}:in-unreadable"));
                    }
                } else {
                    parts.push(format!("{nm}@{off:#x}:OUT(off>=cnt)"));
                }
            }
            log_line(&format!(
                "{tag} {label}: store={store:#x} groups={gcount} g0flag={flag} g0cnt={cnt} g0base={sbase:#x} {}",
                parts.join(" ")
            ));
        } else {
            let cnt = read_u32(g + 0x94).unwrap_or(0);
            let arr = read_usize(g + 0x98).unwrap_or(0);
            let mut parts = Vec::new();
            for (nm, id) in [("ours", OUR_ID), ("2phones", STOCK_2PHONES_ID)] {
                let i = id & 0x7FFFF;
                if arr != 0 && i < cnt {
                    let mut b = [0u8; 10];
                    if unsafe { read_bytes(arr + (i as usize) * 10, &mut b) } {
                        parts.push(format!("{nm}@{i}:{}", hex(&b)));
                    } else {
                        parts.push(format!("{nm}@{i}:unreadable"));
                    }
                } else {
                    parts.push(format!("{nm}@{i}:OUT"));
                }
            }
            log_line(&format!(
                "{tag} {label}: store={store:#x} groups={gcount} g0flag={flag} g0cnt={cnt} g0arr={arr:#x} {}",
                parts.join(" ")
            ));
        }
    }
}

// ---- Session 79 (probe v0.23): registry stores 0..9 and the container store rows ----
// 0x4DDB100(idx) -> qword[base + 0x764E3A0 + idx*8]: 10 runtime stores (created by 0x58BC4A0).
// Store layout: +0x58 groups ptr, +0x60 u16 group count, group stride 0xF8; group +0xF1 flag,
// +0x94 u32 row count, +0x98 rows ptr, rows are 10-byte records {u32 hash; u32 off; u16 flags}
// (0x4E662D0 / 0x4E66290: id = (store << 20) | row). Store 0 is the container store: leaf.bank
// after relocation is 0x00000000 | row, so its rows are the runtime container table.
const STORE_COUNT: usize = 10;
const STORE_ROW_BYTES: usize = 10;
const STORE_GROUP_STRIDE: usize = 0xF8;
const STORE_SCAN_MAX: usize = 200_000;
const STORE0_KEYS: &[(&str, u32)] = &[
    ("good4u", 0x819E_CF49),
    ("2phones", 0xB28A_65E1),
    ("f1901", 0xA388_35ED),
    ("wild", 0xADD3_3AAE),
    ("first_a4", 0xFDE2_C994),
    ("new", 0x4309_E344),
    ("old", 0xCD34_0973),
];
static LAST_STORE0_CNT: AtomicUsize = AtomicUsize::new(usize::MAX);

/// Row index of the first 10-byte record whose leading u32 equals `key`.
fn find_store_row(rows: &[u8], key: u32) -> Option<usize> {
    let want = key.to_le_bytes();
    let n = rows.len() / STORE_ROW_BYTES;
    (0..n).find(|&i| rows[i * STORE_ROW_BYTES..i * STORE_ROW_BYTES + 4] == want)
}

unsafe fn log_registry_stores(tag: &str) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        return;
    }
    for idx in 0..STORE_COUNT {
        let store = read_usize(base + STORES_RVA + idx * 8).unwrap_or(0);
        if store == 0 {
            log_line(&format!("{tag} regstore: idx={idx} store=0"));
            continue;
        }
        let gcount = read_u16(store + 0x60).unwrap_or(0) as usize;
        let gptr = read_usize(store + 0x58).unwrap_or(0);
        if gptr == 0 || gcount == 0 {
            log_line(&format!(
                "{tag} regstore: idx={idx} store={store:#x} groups={gcount} gptr={gptr:#x}"
            ));
            continue;
        }
        let mut parts = Vec::new();
        for gi in 0..gcount.min(4) {
            let g = gptr + gi * STORE_GROUP_STRIDE;
            let flag = read_u8(g + 0xF1).unwrap_or(0);
            let cnt = read_u32(g + 0x94).unwrap_or(0);
            let arr = read_usize(g + 0x98).unwrap_or(0);
            parts.push(format!("g{gi}[flag={flag} cnt={cnt} arr={arr:#x}]"));
        }
        log_line(&format!(
            "{tag} regstore: idx={idx} store={store:#x} groups={gcount} {}",
            parts.join(" ")
        ));
    }
}

unsafe fn log_container_store(tag: &str, force: bool) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        return;
    }
    let store = read_usize(base + STORES_RVA).unwrap_or(0);
    if store == 0 {
        log_line(&format!("{tag} store0: store=0"));
        return;
    }
    let gcount = read_u16(store + 0x60).unwrap_or(0);
    let gptr = read_usize(store + 0x58).unwrap_or(0);
    if gptr == 0 || gcount == 0 {
        log_line(&format!(
            "{tag} store0: store={store:#x} groups={gcount} gptr={gptr:#x}"
        ));
        return;
    }
    let g = gptr;
    let flag = read_u8(g + 0xF1).unwrap_or(0);
    let cnt = read_u32(g + 0x94).unwrap_or(0) as usize;
    let arr = read_usize(g + 0x98).unwrap_or(0);
    let prev = LAST_STORE0_CNT.swap(cnt, Ordering::SeqCst);
    if !force && prev == cnt {
        return;
    }
    log_line(&format!(
        "{tag} store0: store={store:#x} groups={gcount} g0flag={flag} g0cnt={cnt} g0arr={arr:#x}"
    ));
    if arr == 0 || cnt == 0 {
        return;
    }
    let scan = cnt.min(STORE_SCAN_MAX);
    let bytes_len = scan.saturating_mul(STORE_ROW_BYTES);
    if bytes_len > 0x40_0000 || arr.checked_add(bytes_len).is_none() {
        log_line(&format!("{tag} store0: scan skipped bytes={bytes_len}"));
        return;
    }
    let mut rows = vec![0u8; bytes_len];
    if !unsafe { read_bytes(arr, &mut rows) } {
        log_line(&format!("{tag} store0: rows unreadable at {arr:#x}"));
        return;
    }
    for i in (0..scan.min(4)).chain(scan.saturating_sub(2)..scan) {
        let off = i * STORE_ROW_BYTES;
        log_line(&format!(
            "{tag} store0_row: {i} {}",
            hex(&rows[off..off + STORE_ROW_BYTES])
        ));
    }
    for (nm, key) in STORE0_KEYS.iter().copied() {
        match find_store_row(&rows, key) {
            Some(i) => {
                let off = i * STORE_ROW_BYTES;
                log_line(&format!(
                    "{tag} store0_key: {nm} key={key:#010x} row={i} {}",
                    hex(&rows[off..off + STORE_ROW_BYTES])
                ));
            }
            None => log_line(&format!(
                "{tag} store0_key: {nm} key={key:#010x} absent scanned={scan}"
            )),
        }
    }
}

// ---- Session 80 (probe v0.24): container-table memory scan ----
// leaf.bank of stock leaves equals the first-appearance ordinal of the distinct container keys in
// the sounds_common relocation list (tail array at offset 4): 9/9 in runs 31-32. If the runtime keeps
// that table in memory as raw u32 keys, its first rows are these keys in this order
// (computed offline: 0xfde2c994, 0x645c193d, 0x0dd9873d, 0xf36b5049, ...). The scan only reads memory.
const CONTAINER_SIG: [u8; 12] = [0x94, 0xc9, 0xe2, 0xfd, 0x3d, 0x19, 0x5c, 0x64, 0x3d, 0x87, 0xd9, 0x0d];
const SCAN_PATTERNS: &[(&str, &[u8])] = &[
    ("sig_first3", &CONTAINER_SIG),
    ("key_new", &[0x44, 0xe3, 0x09, 0x43]),
    ("key_good4u", &[0x49, 0xcf, 0x9e, 0x81]),
    ("key_2phones", &[0xe1, 0x65, 0x8a, 0xb2]),
];
const SCAN_CHUNK: usize = 0x40_0000;       // 4 MiB per read
const SCAN_MAX_REGION: usize = 0x1_0000_0000; // 4 GiB per region (run 33 skipped the big heap pool)
const SCAN_MAX_TOTAL: usize = 0x3_0000_0000;  // 12 GiB overall
const SCAN_MAX_HITS: usize = 24;
const SCAN_CARRY: usize = 32;
const SCAN_SKIP_LOG: usize = 6;
static SCAN_DONE: AtomicBool = AtomicBool::new(false);

fn find_sub(hay: &[u8], needle: &[u8], from: usize) -> Option<usize> {
    if needle.is_empty() || hay.len() < needle.len() {
        return None;
    }
    let last = hay.len() - needle.len();
    let mut i = from;
    while i <= last {
        if &hay[i..i + needle.len()] == needle {
            return Some(i);
        }
        i += 1;
    }
    None
}

unsafe fn scan_container_table(tag: &str) {
    if SCAN_DONE.swap(true, Ordering::SeqCst) {
        return;
    }
    log_line(&format!("{tag} scan: start"));
    let mut counts = vec![0usize; SCAN_PATTERNS.len()];
    let mut hits: Vec<(usize, usize, usize, usize, usize)> = Vec::new();
    let mut skipped: Vec<(usize, usize, usize, usize, usize)> = Vec::new(); // base, size, state, protect, type
    let mut skip_bytes: usize = 0;
    let mut addr: usize = 0x10000;
    let mut total: usize = 0;
    let mut regions: usize = 0;
    while addr < 0x7FFF_FFFF_0000 && total < SCAN_MAX_TOTAL {
        let Some(mbi) = (unsafe { query_region(addr) }) else {
            break;
        };
        let base = mbi.base_address as usize;
        let size = mbi.region_size;
        let next = base.saturating_add(size);
        let committed = mbi.state == MEM_COMMIT;
        let readable = committed
            && mbi.region_type != MEM_IMAGE
            && matches!(mbi.protect, 0x02 | 0x04 | 0x20 | 0x40 | 0x80)
            && size >= 0x1000
            && size <= SCAN_MAX_REGION;
        if committed && !readable {
            skip_bytes = skip_bytes.saturating_add(size);
            if skipped.len() < SCAN_SKIP_LOG {
                skipped.push((base, size, mbi.state as usize, mbi.protect as usize, mbi.region_type as usize));
            }
        }
        if readable {
            regions += 1;
            let mut off = 0usize;
            let mut carry_len = 0usize;
            let mut prev_tail = [0u8; SCAN_CARRY];
            while off < size && total < SCAN_MAX_TOTAL {
                let n = SCAN_CHUNK.min(size - off);
                let mut buf = vec![0u8; carry_len + n];
                buf[..carry_len].copy_from_slice(&prev_tail[..carry_len]);
                if unsafe { read_bytes(base + off, &mut buf[carry_len..]) } {
                    for (pi, (_, pat)) in SCAN_PATTERNS.iter().enumerate() {
                        let mut from = 0usize;
                        while counts[pi] < SCAN_MAX_HITS {
                            let Some(pos) = find_sub(&buf, pat, from) else {
                                break;
                            };
                            let abs = (base + off) as isize + pos as isize - carry_len as isize;
                            if abs >= 0 {
                                counts[pi] += 1;
                                hits.push((pi, abs as usize, base, size, mbi.protect as usize));
                            }
                            from = pos + 1;
                        }
                    }
                    let keep = SCAN_CARRY.min(n);
                    prev_tail[..keep].copy_from_slice(&buf[carry_len + n - keep..carry_len + n]);
                    carry_len = keep;
                } else {
                    carry_len = 0;
                }
                off += n;
                total += n;
            }
        }
        if next <= addr {
            break;
        }
        addr = next;
    }
    log_line(&format!(
        "{tag} scan: scanned_bytes={total} regions={regions} skipped_committed_bytes={skip_bytes} skipped_committed_regions={} hits_sig={} hits_new={} hits_good4u={} hits_2phones={}",
        skipped.len(), counts[0], counts[1], counts[2], counts[3]
    ));
    for (base, size, state, protect, rtype) in skipped {
        log_line(&format!(
            "{tag} scan_skip: base={base:#x} size={size:#x} state={state:#x} protect={protect:#x} type={rtype:#x}"
        ));
    }
    for (pi, abs, rbase, rsize, prot) in hits {
        let (name, _) = SCAN_PATTERNS[pi];
        let start = abs.saturating_sub(32);
        let mut ctx = vec![0u8; 96];
        let ctx_hex = if unsafe { read_bytes(start, &mut ctx) } {
            hex(&ctx)
        } else {
            "unreadable".to_string()
        };
        log_line(&format!(
            "{tag} scan_hit: {name} at={abs:#x} region={rbase:#x}+{rsize:#x} protect={prot:#x} ctx[{start:#x}]=[{ctx_hex}]"
        ));
        if pi == 0 {
            // If the contiguous container-key list starts here, rows 4988..4995 sit at +4990*4.
            let at = abs.saturating_add(4990 * 4);
            let tail_start = at.saturating_sub(16);
            let mut tail = vec![0u8; 64];
            let tail_hex = if unsafe { read_bytes(tail_start, &mut tail) } {
                hex(&tail)
            } else {
                "unreadable".to_string()
            };
            log_line(&format!(
                "{tag} scan_sig_tail: at={at:#x} ctx[{tail_start:#x}]=[{tail_hex}]"
            ));
        }
    }
}

// ---- Session 84 (probe v0.26.1): dump the decoded container-name block ----
// The v0.36.0 startup crash (run 35 attempt, D45) showed that the runtime container table
// keys[i] = joaat(name_i) is built from the pre-index table 1 of sounds_common:
//   [u32 len][u32 count][u32 offsets[count]][strings], offsets relative to the strings start.
// On disk the block is encoded (entropy 7.999, same length); in memory the loader reads it
// decoded. The first name is "core.script/cooking": joaat = 0xfde2c994 = first distinct key
// of tail+4 (model). This one-shot read-only dump finds that string, validates the preceding
// 4990-entry offset array and the NUL-terminated printable names, and writes
// [offsets 4990*4][strings 230784] = 250744 bytes to <log dir>\konchelga_names.bin, so the
// on-disk <-> in-memory pair can be compared offline.
const NAMES_PATTERN: &[u8] = b"core.script/cooking";
const NAMES_COUNT: usize = 4990;
const NAMES_STRINGS: usize = 250744 - NAMES_COUNT * 4; // 230784
const NAMES_DUMP_BYTES: usize = 250744; // 4990*4 offsets + 230784 strings
const NAMES_SCAN_BUDGET: usize = 0x2_0000_0000; // 8 GiB per attempt
const NAMES_ATTEMPT_TICKS: [usize; 3] = [3, 4, 5];
static NAMES_FOUND: AtomicBool = AtomicBool::new(false);

fn names_block_ok_with(dump: &[u8], count: usize, strings_len: usize) -> bool {
    let offs_len = count * 4;
    if count == 0 || strings_len == 0 || dump.len() != offs_len + strings_len {
        return false;
    }
    let strings = &dump[offs_len..];
    let mut pos = 0usize;
    let mut prev = 0u32;
    for i in 0..count {
        let v = u32::from_le_bytes([dump[i * 4], dump[i * 4 + 1], dump[i * 4 + 2], dump[i * 4 + 3]]);
        if i == 0 && v != 0 {
            return false;
        }
        if i > 0 && v <= prev {
            return false;
        }
        prev = v;
        let off = v as usize;
        if off < pos || off >= strings.len() {
            return false;
        }
        while pos < off {
            if strings[pos] != 0 {
                return false;
            }
            pos += 1;
        }
        let start = pos;
        while pos < strings.len() && strings[pos] != 0 {
            if !(0x20..=0x7e).contains(&strings[pos]) {
                return false;
            }
            pos += 1;
        }
        if pos >= strings.len() || pos == start {
            return false;
        }
        pos += 1;
    }
    while pos < strings.len() {
        if strings[pos] != 0 {
            return false;
        }
        pos += 1;
    }
    true
}

fn names_block_ok(dump: &[u8]) -> bool {
    names_block_ok_with(dump, NAMES_COUNT, NAMES_STRINGS)
}

unsafe fn dump_container_names(tag: &str) {
    log_line(&format!("{tag} names: start"));
    let mut addr: usize = 0x10000;
    let mut total: usize = 0;
    let mut regions: usize = 0;
    while addr < 0x7FFF_FFFF_0000 && total < NAMES_SCAN_BUDGET {
        let Some(mbi) = (unsafe { query_region(addr) }) else {
            break;
        };
        let base = mbi.base_address as usize;
        let size = mbi.region_size;
        let next = base.saturating_add(size);
        let readable = mbi.state == MEM_COMMIT
            && mbi.region_type != MEM_IMAGE
            && matches!(mbi.protect, 0x02 | 0x04 | 0x20 | 0x40 | 0x80)
            && size >= 0x1000
            && size <= SCAN_MAX_REGION;
        if readable {
            regions += 1;
            let mut off = 0usize;
            let mut carry_len = 0usize;
            let mut prev_tail = [0u8; SCAN_CARRY];
            while off < size && total < NAMES_SCAN_BUDGET {
                let n = SCAN_CHUNK.min(size - off);
                let mut buf = vec![0u8; carry_len + n];
                buf[..carry_len].copy_from_slice(&prev_tail[..carry_len]);
                if unsafe { read_bytes(base + off, &mut buf[carry_len..]) } {
                    let mut from = 0usize;
                    while let Some(pos) = find_sub(&buf, NAMES_PATTERN, from) {
                        from = pos + 1;
                        let abs = (base + off) as isize + pos as isize - carry_len as isize;
                        if abs < 0 {
                            continue;
                        }
                        let hit = abs as usize;
                        if hit < NAMES_COUNT * 4 {
                            continue;
                        }
                        let start = hit - NAMES_COUNT * 4;
                        let mut dump = vec![0u8; NAMES_DUMP_BYTES];
                        if !unsafe { read_bytes(start, &mut dump) } || !names_block_ok(&dump) {
                            continue;
                        }
                        let path = LOG_PATH
                            .get()
                            .and_then(|p| p.parent().map(|d| d.join("konchelga_names.bin")));
                        let mut wrote = 0usize;
                        if let Some(p) = &path {
                            if let Ok(mut f) = File::create(p) {
                                if f.write_all(&dump).is_ok() {
                                    wrote = dump.len();
                                }
                            }
                        }
                        let mut offs: Vec<u32> = Vec::new();
                        for i in 0..NAMES_COUNT {
                            let v = u32::from_le_bytes([
                                dump[i * 4],
                                dump[i * 4 + 1],
                                dump[i * 4 + 2],
                                dump[i * 4 + 3],
                            ]);
                            if i < 8 || i + 4 >= NAMES_COUNT {
                                offs.push(v);
                            }
                        }
                        let mut head = [0u8; 48];
                        let head_ok = unsafe { read_bytes(hit, &mut head) };
                        let head_ascii: String = head
                            .iter()
                            .map(|&b| if (0x20..0x7f).contains(&b) { b as char } else { '.' })
                            .collect();
                        log_line(&format!(
                            "{tag} names_hit: at={hit:#x} region={base:#x}+{size:#x} start={start:#x} read_ok=true wrote={wrote} file={}",
                            path.as_ref().map(|p| p.display().to_string()).unwrap_or_default()
                        ));
                        log_line(&format!(
                            "{tag} names_head: offsets_first8={:?} offsets_last4={:?} offsets_monotonic=true strings_ok={head_ok} ascii={head_ascii:?}",
                            &offs[..8],
                            &offs[8..]
                        ));
                        NAMES_FOUND.store(true, Ordering::SeqCst);
                        return;
                    }
                    let keep = SCAN_CARRY.min(n);
                    prev_tail[..keep].copy_from_slice(&buf[carry_len + n - keep..carry_len + n]);
                    carry_len = keep;
                } else {
                    carry_len = 0;
                }
                off += n;
                total += n;
            }
        }
        if next <= addr {
            break;
        }
        addr = next;
    }
    log_line(&format!(
        "{tag} names: not_found scanned_bytes={total} regions={regions}"
    ));
}

unsafe extern "system" fn diag_thread(_param: *mut c_void) -> u32 {
    let mgr = DIAG_MGR.load(Ordering::SeqCst);
    log_line(&format!(
        "diag thread started mgr={mgr:#x} interval={}ms ticks={}",
        DIAG_INTERVAL_MS, DIAG_TICKS
    ));
    let mut prev_ours: Vec<u8> = Vec::new();
    let mut prev_ctrl: Vec<u8> = Vec::new();
    let mut prev_mob: Vec<u8> = Vec::new();
    for tick in 1..=DIAG_TICKS {
        unsafe { Sleep(DIAG_INTERVAL_MS) };
        let ours = find_station(mgr, STATION_HASH).unwrap_or(0);
        let ctrl = find_station(mgr, CONTROL_HASH).unwrap_or(0);
        let mob = find_station(mgr, MOBLAND_HASH).unwrap_or(0);
        let tag = format!("PERIODIC t={}s tick={}", tick * 2, tick);
        let bbase = GAME_BASE.load(Ordering::SeqCst);
        if bbase != 0 {
            let nb = read_u32(bbase + BANKSIZES_MAP_COUNT_RVA).unwrap_or(0) as usize;
            if nb != 0 && LAST_BANKMAP_NB.swap(nb, Ordering::SeqCst) != nb {
                unsafe { log_bank_map_probe(&tag) };
            }
            unsafe { log_container_store(&tag, false) };
            if tick == 2 {
                unsafe { scan_container_table(&tag) };
            }
            if NAMES_ATTEMPT_TICKS.contains(&tick) && !NAMES_FOUND.load(Ordering::SeqCst) {
                unsafe { dump_container_names(&tag) };
            }
        }
        log_line(&format!(
            "{tag} ours_ptr={ours:#x} control_ptr={ctrl:#x} mob_ptr={mob:#x} \
             station_count={}",
            read_u32(mgr + MGR_NUM_STATIONS).unwrap_or(0)
        ));
        for (label, ptr, prev) in [
            ("ours", ours, &mut prev_ours),
            ("control", ctrl, &mut prev_ctrl),
            ("mob", mob, &mut prev_mob),
        ] {
            let Some(bytes) = (unsafe { snapshot_object(ptr) }) else {
                log_line(&format!("{tag} {label}: object unreadable at {ptr:#x}"));
                continue;
            };
            log_line(&format!(
                "{tag} {label} full_object_begin size={:#x} snapshot={:016x}",
                STATION_OBJECT_SIZE,
                snapshot_hash(&bytes)
            ));
            log_hex(&tag, label, &bytes);
            log_object_summary(&tag, label, &bytes);
            log_playlist_dumps(&tag, label, &bytes);
            unsafe { log_deck_providers(&tag, label, &bytes) };
            if label == "ours" {
                unsafe { log_store_probe(&tag) };
            }
            if !prev.is_empty() && prev.as_slice() != bytes.as_slice() {
                log_changed_offsets(&tag, label, prev, &bytes);
                log_pointer_trace(&tag, label, &bytes);
            }
            *prev = bytes;
        }
    }
    log_line("diag thread finished (480 s window)");
    0
}

/// Session 102 (v0.35.0): ungated per-tick `pf8` (+0xF8, stop/wait byte) and `p7f` (+0x7F,
/// timer-table index) for one provider object — logged every tick, not only on change.
unsafe fn ungated_pf8_p7f(cp: usize) -> Vec<(String, String)> {
    vec![
        ("pf8".to_string(), format!("0x{:02x}", read_u8(cp + 0xF8).unwrap_or(0))),
        ("p7f".to_string(), format!("0x{:02x}", read_u8(cp + 0x7F).unwrap_or(0))),
    ]
}

/// Session 101: flag snapshot of a provider object (f7/f8/f9/f1f).
unsafe fn flag_snap(cp: usize) -> FlagSnap {
    FlagSnap {
        f7: read_u8(cp + 0xF7).unwrap_or(0),
        f8: read_u8(cp + 0xF8).unwrap_or(0),
        f9: read_u8(cp + 0xF9).unwrap_or(0),
        f1f: read_u8(cp + 0x1F).unwrap_or(0),
    }
}

/// Session 101: p+0x48 (wait start timestamp) and the timer-table "now" value indexed by
/// (p[+0x7f] & 0x1f) << 5 from DAT_14aa31a7c (same index as FUN_144de2a30 / FUN_144ddab50).
unsafe fn wait_timer_fields(base: usize, cp: usize) -> (u32, Option<u32>) {
    let t48 = read_u32(cp + 0x48).unwrap_or(0);
    let idx = (read_u8(cp + 0x7F).unwrap_or(0) & 0x1f) as usize;
    let now = read_u32(base + WAIT_TIMER_TABLE_RVA + idx * 0x20);
    (t48, now)
}

/// Session 101: emit a `bitflip` row when f7/f8/f9/f1f of (deck, role, ptr) changed.
unsafe fn emit_bitflip(
    base: usize, ctx: &LeafWatchCtx, role: &str, ptr: usize,
    old: FlagSnap, new: FlagSnap, s1: Option<u32>, u120: Option<u32>,
) {
    let (t48, now) = unsafe { wait_timer_fields(base, ptr) };
    log_line(&format_bitflip_line(
        ctx.t_abs, ctx.label, ctx.deck, role, ptr, ctx.prov, ctx.slot, ctx.pool,
        old, new, s1, u120, t48, now,
    ));
}

/// Session 99 (probe v0.32.0): emit one leafwatch row for a leaf provider (vtable 0x65F7E20).
unsafe fn leafwatch_leaf(base: usize, ctx: &LeafWatchCtx, cp: usize, cvt: u32, role: &str) {
    let h21c = read_u16(cp + 0x21C).unwrap_or(0xffff);
    let (t48, nowtbl) = unsafe { wait_timer_fields(base, cp) };
    let mut b23a = String::new();
    for off in 0x23A..=0x23E {
        b23a.push_str(&format!("{:02x}", read_u8(cp + off).unwrap_or(0)));
    }
    let mut fields = vec![
        ("vtbl".to_string(), format!("0x{cvt:x}({})", bundle_vt_name(cvt))),
        ("fe".to_string(), format!("0x{:02x}", read_u8(cp + 0xFE).unwrap_or(0))),
        ("d20".to_string(), format!("{:.4}", read_u64(cp + 0x20).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("d30".to_string(), format!("{:.4}", read_u64(cp + 0x30).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("r40".to_string(), read_u32(cp + 0x40).unwrap_or(0).to_string()),
        ("f44".to_string(), format!("{:.4}", read_u32(cp + 0x44).map(f32::from_bits).unwrap_or(f32::NAN))),
        ("r4c".to_string(), read_u32(cp + 0x4C).unwrap_or(0).to_string()),
        ("u84".to_string(), read_u32(cp + 0x84).unwrap_or(0).to_string()),
        ("u8c".to_string(), read_u32(cp + 0x8C).unwrap_or(0).to_string()),
        ("u9e".to_string(), read_u16(cp + 0x9E).unwrap_or(0).to_string()),
        ("f3".to_string(), format!("0x{:02x}", read_u8(cp + 0xF3).unwrap_or(0))),
        ("f7".to_string(), format!("0x{:02x}", read_u8(cp + 0xF7).unwrap_or(0))),
        ("f8".to_string(), format!("0x{:02x}", read_u8(cp + 0xF8).unwrap_or(0))),
        ("f9".to_string(), format!("0x{:02x}", read_u8(cp + 0xF9).unwrap_or(0))),
        ("f1f".to_string(), format!("0x{:02x}", read_u8(cp + 0x1F).unwrap_or(0))),
        ("t48".to_string(), format!("0x{t48:08x}")),
        ("nowtbl".to_string(), nowtbl.map(|v| format!("0x{v:08x}")).unwrap_or_else(|| "?".to_string())),
        ("i1fc".to_string(), (read_u32(cp + 0x1FC).unwrap_or(0) as i32).to_string()),
        ("h21c".to_string(), format!("0x{h21c:04x}")),
        ("h22e".to_string(), format!("0x{:04x}", read_u16(cp + 0x22E).unwrap_or(0))),
        ("h230".to_string(), format!("0x{:04x}", read_u16(cp + 0x230).unwrap_or(0))),
        ("h234".to_string(), format!("0x{:04x}", read_u16(cp + 0x234).unwrap_or(0))),
        ("h236".to_string(), format!("0x{:04x}", read_u16(cp + 0x236).unwrap_or(0))),
        ("b23a".to_string(), b23a),
        ("p118".to_string(), format!("{:#x}", read_u64(cp + 0x118).unwrap_or(0))),
    ];
    fields.extend(slot16_fields(slot16_hex(base, h21c)));
    fields.extend(unsafe { ungated_pf8_p7f(cp) });
    log_line(&format_leafwatch_line(ctx, role, cp, &fields));
    let snap = unsafe { flag_snap(cp) };
    if let Some((old, new)) = note_flags(ctx.deck, 3, cp, snap) {
        let s1 = slot16_s1(base, h21c);
        unsafe { emit_bitflip(base, ctx, role, cp, old, new, s1, None) };
    }
}

/// Session 99 (probe v0.32.0): emit one leafwatch row for the nested container (vtable 0x65F9010)
/// plus its two leaves (+0xB4[]), and the slot16 record selected by container +0x12E.
unsafe fn leafwatch_container(
    base: usize, ctx: &LeafWatchCtx, cp: usize, cvt: u32, pbase: usize, stride: usize,
) {
    let h12e = read_u16(cp + 0x12E).unwrap_or(0xffff);
    let (t48, nowtbl) = unsafe { wait_timer_fields(base, cp) };
    let cnt = (read_u32(cp + 0x128).unwrap_or(0) as usize).min(16);
    let mut b4 = [0xffffu16; 16];
    for (i, s) in b4.iter_mut().enumerate().take(cnt) {
        *s = read_u16(cp + 0xB4 + i * 2).unwrap_or(0xffff);
    }
    let u120 = read_u32(cp + 0x120).unwrap_or(0);
    let mut fields = vec![
        ("vtbl".to_string(), format!("0x{cvt:x}({})", bundle_vt_name(cvt))),
        ("fe".to_string(), format!("0x{:02x}", read_u8(cp + 0xFE).unwrap_or(0))),
        ("d20".to_string(), format!("{:.4}", read_u64(cp + 0x20).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("d30".to_string(), format!("{:.4}", read_u64(cp + 0x30).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("f7".to_string(), format!("0x{:02x}", read_u8(cp + 0xF7).unwrap_or(0))),
        ("f8".to_string(), format!("0x{:02x}", read_u8(cp + 0xF8).unwrap_or(0))),
        ("f9".to_string(), format!("0x{:02x}", read_u8(cp + 0xF9).unwrap_or(0))),
        ("f1f".to_string(), format!("0x{:02x}", read_u8(cp + 0x1F).unwrap_or(0))),
        ("t48".to_string(), format!("0x{t48:08x}")),
        ("nowtbl".to_string(), nowtbl.map(|v| format!("0x{v:08x}")).unwrap_or_else(|| "?".to_string())),
        ("u120".to_string(), u120.to_string()),
        ("u128".to_string(), read_u32(cp + 0x128).unwrap_or(0).to_string()),
        ("h12e".to_string(), format!("0x{h12e:04x}")),
        ("b4".to_string(), leafwatch_ch_txt(&b4[..cnt])),
    ];
    fields.extend(slot16_fields(slot16_hex(base, h12e)));
    fields.extend(unsafe { ungated_pf8_p7f(cp) });
    log_line(&format_leafwatch_line(ctx, "cont", cp, &fields));
    let snap = unsafe { flag_snap(cp) };
    if let Some((old, new)) = note_flags(ctx.deck, 2, cp, snap) {
        let s1 = slot16_s1(base, h12e);
        unsafe { emit_bitflip(base, ctx, "cont", cp, old, new, s1, Some(u120)) };
    }
    for s in b4.iter().take(cnt) {
        let Some(lp) = bundle_slot_ptr(pbase, stride, *s) else {
            log_line(&format_leafwatch_line(ctx, "leaf", 0, &[
                ("slot".to_string(), format!("0x{:04x}", *s)),
                ("note".to_string(), "empty".to_string()),
            ]));
            continue;
        };
        let lvt = read_u64(lp).map(|v| v.wrapping_sub(base as u64) as u32).unwrap_or(0);
        unsafe { leafwatch_leaf(base, ctx, lp, lvt, "leaf") };
    }
}

/// Session 100 (v0.33.0): one `wave` row for the parent's wave handle (+0x7C).
/// Fields are the read-only set from evidence/run49/RE/WAVE_FIELDS.md; failures are `?`.
/// Session 101: also dumps the wave vtable qwords once per distinct vtable pointer (`wavevt`).
unsafe fn leafwatch_wave(base: usize, ctx: &LeafWatchCtx, pp: usize) {
    let h = read_u16(pp + 0x7C).unwrap_or(0xffff);
    let table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
    let wave = wave_obj_ptr(table, h).unwrap_or(0);
    if wave == 0 || !is_readable_region(wave) {
        log_line(&format_leafwatch_line(ctx, "wave", 0, &[
            ("wave_h".to_string(), format!("0x{h:04x}")),
            ("note".to_string(), "none_or_unreadable".to_string()),
        ]));
        return;
    }
    let wvtbl = read_u64(wave);
    let st840 = read_u8(wave + 0x840);
    let d0 = read_usize(wave + 0xD0).unwrap_or(0);
    let (dcnt, dsmp, dsr, dch) = if d0 != 0 && is_readable_region(d0) {
        (
            read_u32(d0 + 0x08),
            read_u32(d0 + 0x10),
            read_u16(d0 + 0x16),
            read_u8(d0 + 0x19),
        )
    } else {
        (None, None, None, None)
    };
    let w120 = read_u32(wave + 0x120);
    let d0opt = if d0 != 0 { Some(d0 as u64) } else { None };
    // Session 104 (v0.36.0, A1_CACHE.md): song header block at wave+0xC0; song = u32[[+0xC0]+4].
    let hb = read_usize(wave + 0xC0).unwrap_or(0);
    let (hbopt, song, hbstate) = if hb != 0 && is_readable_region(hb) {
        (Some(hb as u64), read_u32(hb + 4), read_u32(hb + 0xC))
    } else {
        (None, None, None)
    };
    let fields = wave_fields_txt(wave, wvtbl, st840, d0opt, dcnt, dsmp, dsr, dch, w120, hbopt, song, hbstate);
    log_line(&format_leafwatch_line(ctx, "wave", wave, &fields));
    if let Some(vt) = wvtbl {
        let vt_addr = vt as usize;
        if is_readable_region(vt_addr) && note_wave_vt(vt_addr) {
            let mut vf = vec![("wave".to_string(), format!("{wave:#x}"))];
            for i in 0..8usize {
                let v = read_u64(vt_addr + i * 8);
                let txt = match v {
                    Some(q) if q >= base as u64 && q < base as u64 + 0x1000_0000 => format!("rva=0x{:x}", q - base as u64),
                    Some(q) => format!("0x{q:x}"),
                    None => "?".to_string(),
                };
                vf.push((format!("vt{i}"), txt));
            }
            log_line(&format_leafwatch_line(ctx, "wavevt", vt_addr, &vf));
        }
    }
}

/// Session 99 (probe v0.32.0): one 220 ms sample for one deck. Decks with a live provider
/// (p340 non-empty) or state in {3,4,5} are covered (the latter catches the frozen A2 deck).
unsafe fn leafwatch_deck(base: usize, label: &'static str, deck: usize, st: usize) {
    let state = read_u32(deck + 0x54).unwrap_or(0);
    let f94 = read_u32(deck + 0x94).unwrap_or(0);
    let p340 = read_u64(deck + 0x340).unwrap_or(0);
    if p340 == 0 && !matches!(state, 3 | 4 | 5) {
        return;
    }
    let p2f8 = read_usize(deck + 0x2F8).unwrap_or(0);
    let id_sound = if p2f8 != 0 { read_u32(p2f8 + 0x0C).unwrap_or(0) } else { 0 };
    let (prov_id, slot, pool, pp) = match unsafe { provider_ptr(base, p340) } {
        Some((pp, id, slot, pool)) => (id, slot, pool, pp),
        None => (0, 0, 0, 0),
    };
    // Session 102 (v0.35.0, A2_R1.md): station deck pointers +0x20/+0x28 and deck flags
    // +0x60/+0x61/+0x62 checked by the state dispatcher FUN_144fd4020.
    let st20 = read_usize(st + 0x20).unwrap_or(0);
    let st28 = read_usize(st + 0x28).unwrap_or(0);
    let d60 = read_u8(deck + 0x60).unwrap_or(0);
    let d61 = read_u8(deck + 0x61).unwrap_or(0);
    let d62 = read_u8(deck + 0x62).unwrap_or(0);
    let ctx = LeafWatchCtx {
        t_abs: unsafe { GetTickCount64() },
        label, deck, state, f94, id_sound, prov: prov_id, slot, pool,
        prov_ptr: pp, st20, st28, d60, d61, d62,
    };
    if pp == 0 || !is_readable_region(pp) {
        log_line(&format_leafwatch_line(&ctx, "none", pp, &[
            ("note".to_string(), if p340 == 0 { "no_provider" } else { "unreadable_or_mismatch" }.to_string()),
        ]));
        return;
    }
    let pvt = read_u64(pp).map(|v| v.wrapping_sub(base as u64) as u32).unwrap_or(0);
    let fe = read_u8(pp + 0xFE).unwrap_or(0);
    let count = (read_u32(pp + 0x184).unwrap_or(0) as usize).min(16);
    let mut ch = [0xffffu16; 16];
    for (i, s) in ch.iter_mut().enumerate().take(count) {
        *s = read_u16(pp + 0xB4 + i * 2).unwrap_or(0xffff);
    }
    let (t48, nowtbl) = unsafe { wait_timer_fields(base, pp) };
    let mut fields = vec![
        ("vtbl".to_string(), format!("0x{pvt:x}({})", bundle_vt_name(pvt))),
        ("fe".to_string(), format!("0x{fe:02x}")),
        ("d170".to_string(), format!("{:.4}", read_u64(pp + 0x170).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("q1c0".to_string(), format!("{:#x}", read_u64(pp + 0x1C0).unwrap_or(0))),
        ("u184".to_string(), read_u32(pp + 0x184).unwrap_or(0).to_string()),
        ("ch".to_string(), leafwatch_ch_txt(&ch[..count])),
        ("f7".to_string(), format!("0x{:02x}", read_u8(pp + 0xF7).unwrap_or(0))),
        ("f8".to_string(), format!("0x{:02x}", read_u8(pp + 0xF8).unwrap_or(0))),
        ("f9".to_string(), format!("0x{:02x}", read_u8(pp + 0xF9).unwrap_or(0))),
        ("f1f".to_string(), format!("0x{:02x}", read_u8(pp + 0x1F).unwrap_or(0))),
        ("t48".to_string(), format!("0x{t48:08x}")),
        ("nowtbl".to_string(), nowtbl.map(|v| format!("0x{v:08x}")).unwrap_or_else(|| "?".to_string())),
        // Session 104 (v0.36.0, A2_BRANCH.md): deck fields of the real 4->5 branch
        // (FUN_14080ea80 = vtbl+0x48, FUN_14080ebb0): deck+0x94 is logged above as f94.
        ("d9c".to_string(), read_u32(deck + 0x9C).map(|v| (v as i32).to_string()).unwrap_or_else(|| "?".to_string())),
        ("d318".to_string(), format!("{:#x}", read_usize(deck + 0x318).unwrap_or(0))),
        ("d330".to_string(), format!("{:#x}", read_usize(deck + 0x330).unwrap_or(0))),
        ("d2f0".to_string(), format!("{:#x}", read_usize(deck + 0x2F0).unwrap_or(0))),
        ("d2f8".to_string(), format!("{:#x}", read_usize(deck + 0x2F8).unwrap_or(0))),
        ("d328".to_string(), format!("{:#x}", read_usize(deck + 0x328).unwrap_or(0))),
        ("d350".to_string(), format!("{:.4}", read_u64(deck + 0x350).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("d358".to_string(), read_u32(deck + 0x358).unwrap_or(0).to_string()),
        ("d80".to_string(), format!("{:.4}", read_u64(deck + 0x80).map(f64::from_bits).unwrap_or(f64::NAN))),
        ("d88".to_string(), format!("{:.4}", read_u64(deck + 0x88).map(f64::from_bits).unwrap_or(f64::NAN))),
    ];
    fields.extend(unsafe { ungated_pf8_p7f(pp) });
    log_line(&format_leafwatch_line(&ctx, "parent", pp, &fields));
    let snap = unsafe { flag_snap(pp) };
    if let Some((old, new)) = note_flags(deck, 1, pp, snap) {
        unsafe { emit_bitflip(base, &ctx, "parent", pp, old, new, None, None) };
    }
    unsafe { leafwatch_wave(base, &ctx, pp) };
    let pools = read_usize(base + POOLS_RVA).unwrap_or(0);
    let stride = read_u32(base + POOL_STRIDE_RVA).unwrap_or(0) as usize;
    let pbase = if pools != 0 {
        read_usize(pools + (pool as usize) * POOL_BYTES + 0x8AB8).unwrap_or(0)
    } else {
        0
    };
    for s in ch.iter().take(count) {
        let Some(cp) = bundle_slot_ptr(pbase, stride, *s) else {
            continue;
        };
        let cvt = read_u64(cp).map(|v| v.wrapping_sub(base as u64) as u32).unwrap_or(0);
        if cvt == CONT_VT {
            unsafe { leafwatch_container(base, &ctx, cp, cvt, pbase, stride) };
        } else {
            unsafe { leafwatch_leaf(base, &ctx, cp, cvt, "child") };
        }
    }
}

unsafe fn leafwatch_tick(mgr: usize) {
    let base = GAME_BASE.load(Ordering::SeqCst);
    if base == 0 {
        return;
    }
    unsafe { poll_voice_bridge(base) };
    unsafe { poll_vwriter_bridge() };
    unsafe { poll_ring_rows(base) };
    let t_abs = unsafe { GetTickCount64() };
    // v0.38.0 (session 106): decseek for watched decoders, cache for our wave, handle for our deck.
    let watch: Vec<VoiceWatch> = match VOICE_WATCH.lock() {
        Ok(g) => g.clone(),
        Err(p) => p.into_inner().clone(),
    };
    for w in watch.iter().take(RING_MAX_WATCH) {
        let table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
        let slot = wave_obj_ptr(table, w.sid).unwrap_or(0);
        let song = if slot != 0 && is_readable_region(slot) {
            read_usize(slot + 0xC0).unwrap_or(0)
                .checked_add(4)
                .and_then(|p| read_u32(p))
        } else {
            None
        };
        unsafe { emit_decseek_row(base, t_abs, w.dec, w.sid, song) };
    }
    for (label, wanted) in [("ours", STATION_HASH), ("control", CONTROL_HASH), ("mob", MOBLAND_HASH)] {
        let st = find_station(mgr, wanted).unwrap_or(0);
        if !is_readable_region(st) {
            continue;
        }
        for off in [0x020usize, 0x028usize] {
            let deck = read_usize(st + off).unwrap_or(0);
            if is_readable_region(deck) {
                unsafe { leafwatch_deck(base, label, deck, st) };
                if label == "ours" || label == "mob" {
                    unsafe { emit_handle_row(base, t_abs, label, deck) };
                }
            }
        }
        // cache snapshot from our wave (v0.39.0 fix, D61): wave handle is at parent+0x7C,
        // where parent = provider_ptr(base, deck+0x340) -- same path as leafwatch_wave(pp).
        // v0.38.0 wrongly read deck+0x7C, so song=4990 was never found and cache rows = 0.
        if label == "ours" {
            let table = read_usize(base + WAVE_TABLE_RVA).unwrap_or(0);
            let mut emitted = false;
            for off in [0x020usize, 0x028usize] {
                let deck = read_usize(st + off).unwrap_or(0);
                if !is_readable_region(deck) {
                    continue;
                }
                // D61 class helper: wave handle = u16[parent + 0x7C] (parent via deck+0x340).
                let h = match unsafe { parent_wave_handle(base, deck) } {
                    Some((_, h)) => h,
                    None => continue,
                };
                let wave = wave_obj_ptr(table, h).unwrap_or(0);
                if wave == 0 || !is_readable_region(wave) {
                    continue;
                }
                let hb = read_usize(wave + 0xC0).unwrap_or(0);
                let song = if hb != 0 && is_readable_region(hb) {
                    read_u32(hb + 4).unwrap_or(0)
                } else {
                    0
                };
                if song == OUR_SONG {
                    unsafe { emit_cache_row(base, t_abs, wave, song) };
                    emitted = true;
                    break;
                }
            }
            if !emitted {
                log_line(&format!("{t_abs}\tcache\tsong={OUR_SONG}\tnote=wave_not_found"));
            }
        }
    }
}

unsafe extern "system" fn leafwatch_thread(_param: *mut c_void) -> u32 {
    let mgr = DIAG_MGR.load(Ordering::SeqCst);
    log_line(&format!(
        "leafwatch thread started mgr={mgr:#x} interval={}ms version={}",
        LEAFWATCH_INTERVAL_MS, PROBE_VERSION
    ));
    loop {
        unsafe { Sleep(LEAFWATCH_INTERVAL_MS) };
        unsafe { leafwatch_tick(mgr) };
    }
}

fn start_diag(mgr: usize) {
    if DIAG_STARTED.swap(true, Ordering::SeqCst) {
        return;
    }
    DIAG_MGR.store(mgr, Ordering::SeqCst);
    let handle = unsafe {
        CreateThread(
            std::ptr::null_mut(),
            0,
            diag_thread,
            std::ptr::null_mut(),
            0,
            std::ptr::null_mut(),
        )
    };
    let lw = unsafe {
        CreateThread(
            std::ptr::null_mut(),
            0,
            leafwatch_thread,
            std::ptr::null_mut(),
            0,
            std::ptr::null_mut(),
        )
    };
    log_line(&format!(
        "diag start: mgr={mgr:#x} thread={handle:p} leafwatch={lw:p} \
         targets ours={STATION_HASH:#010x} control={CONTROL_HASH:#010x} mob={MOBLAND_HASH:#010x}"
    ));
}

// Initial full dump with pointer trace, called once after InitStations when both objects exist.
unsafe fn dump_initial(mgr: usize) {
    for (label, wanted) in [
        ("ours", STATION_HASH),
        ("control", CONTROL_HASH),
        ("mob", MOBLAND_HASH),
    ] {
        let st = find_station(mgr, wanted).unwrap_or(0);
        let Some(bytes) = (unsafe { snapshot_object(st) }) else {
            log_line(&format!("INITIAL {label}: station not found in manager"));
            continue;
        };
        log_line(&format!(
            "INITIAL {label} ptr={st:#x} hash={wanted:#010x} size={:#x} snapshot={:016x}",
            STATION_OBJECT_SIZE,
            snapshot_hash(&bytes)
        ));
        log_hex("INITIAL", label, &bytes);
        log_object_summary("INITIAL", label, &bytes);
        log_playlist_dumps("INITIAL", label, &bytes);
        unsafe { log_deck_providers("INITIAL", label, &bytes) };
        if label == "ours" {
            unsafe { log_store_probe("INITIAL") };
            unsafe { log_bank_map_probe("INITIAL") };
            unsafe { log_registry_stores("INITIAL") };
            unsafe { log_container_store("INITIAL", true) };
        }
        log_pointer_trace("INITIAL", label, &bytes);
    }
}

unsafe fn module_log_path(hinst: *mut c_void) -> Option<PathBuf> {
    let mut buf = [0u16; 1024];
    let n = unsafe { GetModuleFileNameW(hinst, buf.as_mut_ptr(), buf.len() as u32) } as usize;
    if n == 0 || n >= buf.len() {
        return None;
    }
    let path = PathBuf::from(String::from_utf16_lossy(&buf[..n]));
    let root = path.parent()?.parent()?;
    let logs = root.join("logs");
    let _ = std::fs::create_dir_all(&logs);
    Some(logs.join("konchelga-probe.log"))
}

#[unsafe(no_mangle)]
pub unsafe extern "system" fn DllMain(
    hinst: *mut c_void,
    reason: u32,
    _reserved: *mut c_void,
) -> i32 {
    if reason == 1 {
        if let Some(path) = unsafe { module_log_path(hinst) } {
            let _ = LOG_PATH.set(path);
        }
        log_line(&format!(
            "=== konchelga probe attach pid={} tid={} hinst={hinst:p} v={} ===",
            PROBE_VERSION,
            unsafe { GetCurrentProcessId() },
            unsafe { GetCurrentThreadId() }
        ));
        let base = unsafe { find_game_base() };
        let main = unsafe { GetModuleHandleW(std::ptr::null()) } as usize;
        log_line(&format!(
            "module_main={main:#x} existing_game_base={base:#x} is_title={}",
            is_title_image(base)
        ));
        if base != 0 {
            unsafe { attach_to_title(base) };
        } else {
            log_line("title image not mapped yet; registering loader notification");
            unsafe { register_title_notification() };
        }
    }
    1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bankmap_hash_matches_disassembly() {
        // Values recomputed offline from the insert loop at RVA 0x1D28790.
        assert_eq!(bank_hash(0x819E_CF49), 0xA863_9446);
        assert_eq!(bank_hash(0xB28A_65E1), 0xC1F7_BFBD);
        assert_eq!(bank_hash(0xCD34_0973), 0xA37E_DA47);
        assert_eq!(bank_bucket(0x819E_CF49, 512), (70, 296));
        assert_eq!(bank_bucket(0xB28A_65E1, 512), (61, 383));
        assert_eq!(bank_bucket(0xCD34_0973, 512), (71, 436));
        assert_eq!(STOCK_WINDOWS.len(), 10);
        assert_eq!(BANKMAP_KEYS.len(), 14);
    }

    #[test]
    fn bankmap_keys_include_rayskiye_container_v0410() {
        // v0.41.0 (session 111, run 57): rayskiye container moved into flash_fm.rpf; its
        // table1[4991] / leaf 0x70AF47E1 / BankSizes key is joaat("Core.RadioStation.flash_fm/rayskiye_tsvety").
        assert_eq!(PROBE_VERSION, "0.42.0");
        assert_eq!(BANKMAP_KEYS.len(), 14);
        assert!(BANKMAP_KEYS.contains(&("ray", 0x5AD7_82C9)));
        assert!(BANKMAP_KEYS.contains(&("new", 0x4309_E344)));
        assert!(!BANKMAP_KEYS.iter().any(|&(_, k)| k == 0x7CA7_9C8F));
        for (i, &(n1, k1)) in BANKMAP_KEYS.iter().enumerate() {
            for &(n2, k2) in &BANKMAP_KEYS[i + 1..] {
                assert_ne!(k1, k2, "duplicate bankmap key {k1:#x} ({n1}/{n2})");
                assert_ne!(n1, n2, "duplicate bankmap label {n1}");
            }
        }
        // Bucket hash helper produces a well-defined bucket/h2 for the new key too.
        let (h2, bkt) = bank_bucket(0x5AD7_82C9, 16384);
        assert_eq!(h2 & 0x80, 0);
        assert!(bkt < 16384);
    }

    #[test]
    fn v0420_mobland_watch_target_and_bankmap_keys() {
        // Session 121 (run 62): MOBLAND 0x657C50D8 joins ours + Flash FM as a watch target
        // ("mob") in leafwatch/handle/INITIAL/PERIODIC; its 3 BankSizes keys join BANKMAP_KEYS.
        assert_eq!(MOBLAND_HASH, 0x657C_50D8);
        assert_eq!(MOB_TL_HASH, 0x45E3_F4FD);
        assert_eq!(MOB_TRACK1_HASH, 0x034A_3480);
        assert_eq!(MOB_TRACK2_HASH, 0x61C2_5322);
        assert_eq!(MOB_TRACK3_HASH, 0x727B_C545);
        assert_eq!(BANKMAP_KEYS.len(), 14);
        assert!(BANKMAP_KEYS.contains(&("mob1", 0xBA0E_6C42)));
        assert!(BANKMAP_KEYS.contains(&("mob2", 0xFEA5_F498)));
        assert!(BANKMAP_KEYS.contains(&("mob3", 0x4A1B_5BC6)));
        assert_eq!(known_hash_label(MOB_TL_HASH), Some("MOBLAND tracklist 0x45E3F4FD"));
        assert_eq!(known_hash_label(MOB_TRACK1_HASH), Some("MOBLAND track 1 Starburster 0x034A3480"));
        assert_eq!(known_hash_label(MOB_TRACK2_HASH), Some("MOBLAND track 2 The Foggy Dew 0x61C25322"));
        assert_eq!(known_hash_label(MOB_TRACK3_HASH), Some("MOBLAND track 3 Lust for Life 0x727BC545"));
        assert_eq!(known_hash_label(0xBA0E_6C42), Some("MOBLAND container 1 0xBA0E6C42"));
        assert_eq!(known_hash_label(0xFEA5_F498), Some("MOBLAND container 2 0xFEA5F498"));
        assert_eq!(known_hash_label(0x4A1B_5BC6), Some("MOBLAND container 3 0x4A1B5BC6"));
        assert_eq!(known_hash_label(0xF324_B741), Some("MOBLAND wave 1 0xF324B741"));
        assert_eq!(known_hash_label(0x81CC_3168), Some("MOBLAND wave 2 0x81CC3168"));
        assert_eq!(known_hash_label(0x2917_F141), Some("MOBLAND wave 3 0x2917F141"));
        assert_eq!(known_hash_label(0xE700_3B03), Some("MOBLAND leaf 1 0xE7003B03"));
        assert_eq!(known_hash_label(0x188E_F379), Some("MOBLAND leaf 2 0x188EF379"));
        assert_eq!(known_hash_label(0xCFBF_D04D), Some("MOBLAND leaf 3 0xCFBFD04D"));
    }

    #[test]
    fn provider_handle_decodes_stock_and_empty() {
        // stock 2_PHONES provider handle from run 25: id=0x1E5A1 slot=0x3A pool=5
        assert_eq!(decode_provider_handle(0x0005_003A_0001_E5A1), Some((0x0001_E5A1, 0x3A, 5)));
        // empty sentinel 000F07FF00000000 -> id 0 -> None
        assert_eq!(decode_provider_handle(0x000F_07FF_0000_0000), None);
        assert_eq!(decode_provider_handle(0), None);
        // id set but slot 0x7FF -> None; pool 0xF -> None
        assert_eq!(decode_provider_handle(0x0005_07FF_0000_0001), None);
        assert_eq!(decode_provider_handle(0x000F_0001_0000_0001), None);
    }

    #[test]
    fn bundle_helpers_decode_slots_and_wave_handles() {
        // Session 97: child slot handle -> pool base + slot*stride; 0xffff = empty slot.
        assert_eq!(bundle_slot_ptr(0x1000, 0x8AD0, 0x33), Some(0x1000 + 0x33 * 0x8AD0));
        assert_eq!(bundle_slot_ptr(0x1000, 0x8AD0, 0xffff), None);
        assert_eq!(bundle_slot_ptr(0, 0x8AD0, 1), None);
        // Wave handle: signed u16 index into the 0x868-stride table (FUN_145181e40).
        assert_eq!(wave_obj_ptr(0x2000_0000, 0), Some(0x2000_0000));
        assert_eq!(wave_obj_ptr(0x2000_0000, 3), Some(0x2000_0000 + 3 * 0x868));
        assert_eq!(wave_obj_ptr(0x2000_0000, 0xffff), None);
        assert_eq!(wave_obj_ptr(0x2000_0000, 0x8000), None);
        assert_eq!(wave_obj_ptr(0, 1), None);
        // Vtable classification (RE: parent 0x65F9580, leaf 0x65F7E20, container 0x65F9010).
        assert_eq!(bundle_vt_name(0x065F_9580), "parent");
        assert_eq!(bundle_vt_name(0x065F_7E20), "leaf");
        assert_eq!(bundle_vt_name(0x065F_9010), "cont");
        assert_eq!(bundle_vt_name(0x1234), "?");
        // Dump windows must cover the RE'd structure sizes.
        assert_eq!(WAVE_STRIDE, 0x868);
        assert!(PARENT_DUMP >= 0x1CB && CHILD_DUMP >= 0x23F);
    }

    #[test]
    fn wheel_visibility_matches_native_predicate() {
        assert!(visible_wheel_flags(0));
        assert!(!visible_wheel_flags(0x04));
        assert!(!visible_wheel_flags(0x10));
        assert!(!visible_wheel_flags(0x14));
        assert!(visible_wheel_flags(0x08));
        assert!(visible_wheel_flags(0x20));
    }

    #[test]
    fn jump_stub_is_absolute_indirect_jump() {
        let stub = jump_stub(0x1122_3344_5566_7788);
        assert_eq!(&stub[..6], &[0xFF, 0x25, 0x00, 0x00, 0x00, 0x00]);
        assert_eq!(
            u64::from_le_bytes(stub[6..].try_into().unwrap()),
            0x1122_3344_5566_7788
        );
        assert_eq!(
            &INIT_BYTES[..],
            &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53, 0x48, 0x81, 0xEC, 0xE0, 0, 0, 0]
        );
        let stub16 = jump_stub16(0x1122_3344_5566_7788);
        assert_eq!(stub16[0], 0x48);
        assert_eq!(stub16[1], 0xB8);
        assert_eq!(
            u64::from_le_bytes(stub16[2..10].try_into().unwrap()),
            0x1122_3344_5566_7788
        );
        assert_eq!(&stub16[10..12], &[0xFF, 0xE0]);
        assert_eq!(&REGISTER_BYTES[..], b"\x41\x57\x41\x56\x41\x55\x41\x54\x56\x57\x55\x53\x48\x83\xec\x58");
    }

    #[test]
    fn copy_on_write_appends_without_touching_original() {
        let mut original = vec![0u8; 8 + 2 * 4];
        original[5] = 2;
        original[8..12].copy_from_slice(&0x0020_263du32.to_le_bytes());
        original[12..16].copy_from_slice(&0x0020_2644u32.to_le_bytes());
        let snapshot = original.clone();
        let copy = build_patched_list(&original, 2, STATION_LIST_ID).expect("copy");
        assert_eq!(copy.len(), original.len() + 4);
        assert_eq!(copy[5], 3);
        assert_eq!(u32::from_le_bytes(copy[8..12].try_into().unwrap()), 0x0020_263d);
        assert_eq!(u32::from_le_bytes(copy[12..16].try_into().unwrap()), 0x0020_2644);
        assert_eq!(u32::from_le_bytes(copy[16..20].try_into().unwrap()), STATION_LIST_ID);
        assert_eq!(original, snapshot, "original buffer must stay byte-identical");
        assert_eq!(build_patched_list(&original[..15], 2, STATION_LIST_ID), None);
        assert_eq!(build_patched_list(&original, 0, STATION_LIST_ID), None);
        assert_eq!(build_patched_list(&original, 200, STATION_LIST_ID), None);
    }

    #[test]
    fn guard_accepts_only_the_verified_class16_list() {
        assert!(list_guard(&EXPECTED_IDS).is_ok());
        let mut foreign = EXPECTED_IDS;
        foreign[0] = 0x1234_5678;
        assert_eq!(list_guard(&foreign), Err("unexpected bank prefix"));
        foreign[0] = 0x0020_263e; // right prefix, wrong id
        assert_eq!(
            list_guard(&foreign),
            Err("IDs differ from the offline-verified RADIO_STATIONS_01 dump")
        );
        assert_eq!(list_guard(&EXPECTED_IDS[..140]), Err("count is not the verified 141"));
        assert_eq!(EXPECTED_IDS.len(), 141);
        assert_eq!(STATION_LIST_ID, 0x0021_7fae);
    }

    #[test]
    fn playlist_hash_labels_are_exact() {
        assert_eq!(known_hash_label(0x852B_F263), Some("our sound 1 0x852BF263"));
        assert_eq!(known_hash_label(0xD144_9318), Some("our sound 2 0xD1449318"));
        assert_eq!(known_hash_label(0x3A80_D69F), Some("our sound leaf 1 0x3A80D69F"));
        assert_eq!(known_hash_label(0x70AF_47E1), Some("our sound leaf 2 0x70AF47E1"));
        assert_eq!(known_hash_label(0xB301_223E), Some("shared class-17 container def 0xB301223E"));
        assert_eq!(known_hash_label(0x20E0_7DFF), Some("shared class-17 wave def 0x20E07DFF"));
        assert_eq!(known_hash_label(0x4FA3_6BB9), Some("Flash FM good_4_u wave 0x4FA36BB9"));
    }

    #[test]
    fn diagnostic_constants_and_hash_labels_are_exact() {
        assert_eq!(STATION_HASH, 0xEC53_6D31);
        assert_eq!(CONTROL_HASH, 0x8929_0E4E);
        assert_eq!(MOBLAND_HASH, 0x657C_50D8);
        assert_eq!(STATION_OBJECT_SIZE, 0x660);
        assert_eq!(DIAG_INTERVAL_MS, 2000);
        assert_eq!(DIAG_TICKS, 600);
        assert_eq!(PROBE_VERSION, "0.42.0");
        assert_eq!(LEAFWATCH_INTERVAL_MS, 220);
        assert_eq!(LEAFWATCH_MAX_HANDLE, 0x2000);
        assert_eq!(SLOT16_TABLE_RVA, WAVE_SLOT_TABLE_RVA);
        assert_eq!(
            known_hash_label(STATION_HASH),
            Some("our station 0xEC536D31")
        );
        assert_eq!(
            known_hash_label(CONTROL_HASH),
            Some("Flash FM 0x89290E4E (control)")
        );
        assert_eq!(
            known_hash_label(MOBLAND_HASH),
            Some("MOBLAND station 0x657C50D8")
        );
        assert_eq!(known_hash_label(0x1DA1_805C), Some("our wave 1 0x1DA1805C"));
        assert_eq!(known_hash_label(0x177C_8C51), Some("our wave 2 0x177C8C51"));
        assert_eq!(known_hash_label(0xDEAD_BEEF), None);
    }

    #[test]
    fn slot16_decode_is_little_endian_and_marks_unknown() {
        // run48 observation: b89b1f01 82664a00 58cb0000 80bb1a00
        let raw = "b89b1f0182664a0058cb000080bb1a00";
        assert_eq!(
            decode_slot16_hex(raw),
            [Some(0x011f_9bb8), Some(0x004a_6682), Some(0x0000_cb58), Some(0x001a_bb80)]
        );
        let f = slot16_fields(raw.to_string());
        assert_eq!(f.len(), 5);
        assert_eq!(f[0], ("slot16".to_string(), raw.to_string()));
        assert_eq!(f[2], ("s1".to_string(), "0x004a6682".to_string()));
        assert_eq!(f[4], ("s3".to_string(), "0x001abb80".to_string()));
        assert_eq!(decode_slot16_hex("none"), [None; 4]);
        assert_eq!(decode_slot16_hex("b89b1f01"), [None; 4]);
        assert_eq!(slot16_fields("none".to_string())[1].1, "?");
        assert_eq!(hex_to_bytes("00ff10"), Some(vec![0x00, 0xff, 0x10]));
        assert_eq!(hex_to_bytes("abc"), None);
        assert_eq!(hex_to_bytes("zz"), None);
    }

    #[test]
    fn wave_fields_txt_uses_offsets_and_question_marks() {
        let fields = wave_fields_txt(
            0x1_2345_6800, Some(0x1400_0000_65f9_5b20), Some(1), Some(0x1_2345_7000),
            Some(9), Some(18_848_640), Some(48_000), Some(2), Some(196_341),
            Some(0x1_2345_9000), Some(0x1234_5678), Some(4),
        );
        assert_eq!(fields.len(), 12);
        assert_eq!(fields[0].0, "wave");
        assert_eq!(fields[1].0, "w+0x00");
        assert_eq!(fields[2], ("w+0x840".to_string(), "1".to_string()));
        assert_eq!(fields[5], ("d0+0x10".to_string(), "18848640".to_string()));
        assert_eq!(fields[7], ("d0+0x19".to_string(), "2".to_string()));
        assert_eq!(fields[9], ("w+0xc0".to_string(), "0x123459000".to_string()));
        assert_eq!(fields[10], ("c0+4".to_string(), "305419896".to_string()));
        assert_eq!(fields[11], ("c0+0xc".to_string(), "4".to_string()));
        let missing = wave_fields_txt(0x1000, None, None, None, None, None, None, None, None, None, None, None);
        assert_eq!(missing[1].1, "?");
        assert_eq!(missing[8].1, "?");
        assert_eq!(missing[9].1, "?");
        assert_eq!(missing[10].1, "?");
    }

    #[test]
    fn v0360_bridge_ring_helpers() {
        // bridge slot for the n-th capture (1-based), 16 slots.
        assert_eq!(bridge_slot(1), 0);
        assert_eq!(bridge_slot(16), 15);
        assert_eq!(bridge_slot(17), 0);
        // decoder vtable check by RVA (vt - image_base == 0x65F4730), ASLR-safe (D59).
        // Old low24 check failed on ASLR base 0x7ffd73eb0000 (abs low24 = 0x4a4730).
        assert!(dec_vt_ok(0x1400_0000_0000_0000 + 0x65F_4730, 0x1400_0000_0000_0000));
        assert!(dec_vt_ok(0x7ffd_73eb_0000 + 0x65F_4730, 0x7ffd_73eb_0000));
        assert!(!dec_vt_ok(0x7ffd_73eb_0000 + 0x65F_4731, 0x7ffd_73eb_0000));
        assert!(!dec_vt_ok(0x1400_0000_0000_0000 + 0x65F_4730, 0x7ffd_73eb_0000));
        // voice manager RVA is inside SizeOfImage 0xb06d000 (D60).
        assert!(VOICE_MGR_RVA < 0x0B06_D000);
        assert_eq!(VOICE_MGR_RVA, 0x0A92_4088);
        // ring free space: cap - fill; unknown/negative fill -> -1.
        assert_eq!(ring_space(0x4000, 0x100), 0x3F00);
        assert_eq!(ring_space(0x4000, 0x4000), 0);
        assert_eq!(ring_space(0x4000, -1), -1);
        let f = ring_fields_txt(0x010d, 0x2000, true, Some(0x4000), Some(0x100), Some(0x80), Some(1), Some(100), Some(196341), Some(0x0020_0000), Some(0x1234_5678), Some(0x3000), Some(18848640), Some(0x3100));
        assert_eq!(f.len(), 15);
        assert_eq!(f[0], ("sid".to_string(), "0x010d".to_string()));
        assert_eq!(f[2], ("dec_ok".to_string(), "1".to_string()));
        assert_eq!(f[6], ("free".to_string(), "16128".to_string()));
        assert_eq!(f[11], ("song".to_string(), "0x12345678".to_string()));
        let m = ring_fields_txt(0xffff, 0, false, None, None, None, None, None, None, None, None, None, None, None);
        assert_eq!(m[3].1, "?");
        assert_eq!(m[5].1, "?");
        assert_eq!(m[6].1, "?");
        assert_eq!(m[11].1, "?");
    }

    #[test]
    fn state4_gate_and_provider_vectors_run43() {
        // gate_kill3_value = FUN_140279ff0: ((h>>8)<<8 | b) & 0xff01; handles 0x0144 (ours) / 0x010a (Flash)
        assert_eq!(gate_kill3_value(0x0144, 0), 0x0100);
        assert_eq!(gate_kill3_value(0x010a, 0), 0x0100);
        assert_eq!(gate_kill3_value(0x00ff, 0), 0);
        assert_eq!(gate_kill3_value(0x00ff, 1), 1);
        // gate_voice_ok = FUN_144da4540: dead when low 15 bits of w are all ones; else v <= limit
        assert!(!gate_voice_ok(0, 0x7fff, 100));
        assert!(!gate_voice_ok(101, 0x0001, 100));
        assert!(gate_voice_ok(100, 0x0001, 100));
        // provider handles seen in run 43
        assert_eq!(decode_provider_handle(0x0005_0038_0000_0484), Some((0x484, 0x38, 5)));
        assert_eq!(decode_provider_handle(0x0005_0042_0003_7260), Some((0x37260, 0x42, 5)));
        assert_eq!(decode_provider_handle(0x000F_07FF_0000_0000), None);
        assert_eq!(decode_provider_handle(0), None);
    }

    #[test]
    fn store0_row_scan_finds_leading_key_only() {
        // Two 10-byte records: {hash, off, flags}. A key in the second dword must not match.
        let mut rows = Vec::new();
        rows.extend_from_slice(&[0x49, 0xCF, 0x9E, 0x81, 0x11, 0x22, 0x33, 0x44, 0x02, 0x00]);
        rows.extend_from_slice(&[0xE1, 0x65, 0x8A, 0xB2, 0xAA, 0xBB, 0xCC, 0xDD, 0x01, 0x00]);
        assert_eq!(find_store_row(&rows, 0x819E_CF49), Some(0));
        assert_eq!(find_store_row(&rows, 0xB28A_65E1), Some(1));
        assert_eq!(find_store_row(&rows, 0x1122_3344), None);
        assert_eq!(find_store_row(&rows, 0x4309_E344), None);
        assert_eq!(STORE0_KEYS.len(), 7);
        assert_eq!(STORE_COUNT, 10);
        assert_eq!(STORE_ROW_BYTES, 10);
    }

    #[test]
    fn scan_find_sub_and_constants() {
        let hay = [1u8, 2, 3, 2, 3, 4, 5];
        assert_eq!(find_sub(&hay, &[2, 3, 4], 0), Some(3));
        assert_eq!(find_sub(&hay, &[2, 3, 4], 4), None);
        assert_eq!(find_sub(&hay, &[9], 0), None);
        assert_eq!(find_sub(&hay, &[], 0), None);
        assert_eq!(CONTAINER_SIG.len(), 12);
        assert_eq!(SCAN_PATTERNS.len(), 4);
        // little-endian keys 0xfde2c994, 0x645c193d, 0x0dd9873d
        assert_eq!(&CONTAINER_SIG[0..4], &0xfde2_c994u32.to_le_bytes());
        assert_eq!(&CONTAINER_SIG[4..8], &0x645c_193du32.to_le_bytes());
        assert_eq!(&CONTAINER_SIG[8..12], &0x0dd9_873du32.to_le_bytes());
    }

    #[test]
    fn names_block_validator_accepts_contiguous_names_only() {
        // count=2, offsets [0, 3] relative to strings, strings "aa\0bbb\0" (7 B)
        let mut block = Vec::new();
        block.extend_from_slice(&0u32.to_le_bytes());
        block.extend_from_slice(&3u32.to_le_bytes());
        block.extend_from_slice(b"aa\0bbb\0");
        assert!(names_block_ok_with(&block, 2, 7));

        assert_eq!(NAMES_COUNT * 4 + NAMES_STRINGS, NAMES_DUMP_BYTES);
        assert_eq!(NAMES_DUMP_BYTES, 250744);
        assert_eq!(NAMES_PATTERN, &b"core.script/cooking"[..]);
        assert!(NAMES_PATTERN.len() < SCAN_CARRY);

        let mut bad = block.clone();
        bad[..4].copy_from_slice(&1u32.to_le_bytes()); // first offset must be 0
        assert!(!names_block_ok_with(&bad, 2, 7));
        let mut bad = block.clone();
        bad[4..8].copy_from_slice(&0u32.to_le_bytes()); // offsets strictly increase
        assert!(!names_block_ok_with(&bad, 2, 7));
        let mut bad = block.clone();
        *bad.last_mut().unwrap() = b'x'; // last name must be NUL-terminated
        assert!(!names_block_ok_with(&bad, 2, 7));
        let mut bad = block.clone();
        bad[8] = 0x01; // names must be printable ASCII
        assert!(!names_block_ok_with(&bad, 2, 7));
        assert!(!names_block_ok_with(&block[..block.len() - 1], 2, 7));
        assert!(!names_block_ok_with(&block, 0, 7));
        assert!(!names_block_ok_with(&block, 2, 0));
    }

    #[test]
    fn snapshot_hash_detects_any_changed_field() {
        let a = vec![0u8; STATION_OBJECT_SIZE];
        let mut b = a.clone();
        assert_eq!(snapshot_hash(&a), snapshot_hash(&b));
        b[0x360] = 1;
        assert_ne!(snapshot_hash(&a), snapshot_hash(&b));
        assert_eq!(u64_at(&b, 0x360), 1);
        assert_eq!(u32_at(&b, 0x360), 1);
    }

    #[test]
    fn slot16_ptr_rejects_sentinel_and_bounds() {
        let base = 0x1400_0000usize;
        assert_eq!(slot16_ptr(0, 0x31), None);
        assert_eq!(slot16_ptr(base, 0xffff), None);
        assert_eq!(slot16_ptr(base, 0x2000), None);
        assert_eq!(slot16_ptr(base, 0x3000), None);
        assert_eq!(slot16_ptr(base, 0), Some(base + SLOT16_TABLE_RVA));
        assert_eq!(slot16_ptr(base, 0x31), Some(base + SLOT16_TABLE_RVA + 0x31 * 16));
        assert_eq!(slot16_ptr(base, 0x1fff), Some(base + SLOT16_TABLE_RVA + 0x1fff * 16));
    }

    #[test]
    fn leafwatch_line_formatter_is_tab_separated_and_pure() {
        let ctx = LeafWatchCtx {
            t_abs: 1735688123456, label: "ours", deck: 0x1166f0, state: 5, f94: 2,
            id_sound: 0x217fa6, prov: 0x1e9c, slot: 53, pool: 5,
            prov_ptr: 0x10a5c100, st20: 0x1166f0, st28: 0x1167f0,
            d60: 0x00, d61: 0x01, d62: 0x00,
        };
        let line = format_leafwatch_line(&ctx, "leaf", 0x10a5c220, &[
            ("vtbl".to_string(), "0x65f7e20(leaf)".to_string()),
            ("fe".to_string(), "0x0a".to_string()),
            ("slot16".to_string(), "00112233445566778899aabbccddeeff".to_string()),
            ("pf8".to_string(), "0x22".to_string()),
            ("p7f".to_string(), "0x0a".to_string()),
        ]);
        assert_eq!(
            line,
            "1735688123456\tleafwatch\tours\tdeck=0x1166f0\tstate=5\tf94=2\tid_sound=0x00217fa6\
             \tprov=0x1e9c\tslot=53\tpool=5\trole=leaf\tptr=0x10a5c220\tprov_ptr=0x10a5c100\
             \tst20=0x1166f0\tst28=0x1167f0\td60=0x00\td61=0x01\td62=0x00\
             \tvtbl=0x65f7e20(leaf)\tfe=0x0a\tslot16=00112233445566778899aabbccddeeff\
             \tpf8=0x22\tp7f=0x0a"
        );
        assert!(!line.contains('\n'));
        assert_eq!(line.split('\t').count(), 23);
    }

    #[test]
    fn v0350_ungated_pf8_p7f_and_version() {
        assert_eq!(PROBE_VERSION, "0.42.0");
        // pf8 = byte +0xF8 (stop/wait bit 0x10), p7f = byte +0x7F (timer index);
        // both are logged on every leafwatch row, gated only by readability.
        let snap = FlagSnap { f7: 0x02, f8: 0x32, f9: 0xea, f1f: 0x00 };
        assert!(snap.bit10()); // 0x32 & 0x10
        assert_eq!(format!("0x{:02x}", snap.f8), "0x32");
        assert_eq!(unsafe { ungated_pf8_p7f(0) }.len(), 2); // safe default 0x00 on unreadable
        assert_eq!(unsafe { ungated_pf8_p7f(0) }[0].0, "pf8");
        assert_eq!(unsafe { ungated_pf8_p7f(0) }[1].0, "p7f");
    }

    #[test]
    fn leafwatch_child_list_clamps_to_16_and_marks_empty() {
        let slots = [0xffffu16, 0x003a, 0x0039];
        assert_eq!(leafwatch_ch_txt(&slots), "none,0x3a,0x39");
        assert_eq!(leafwatch_ch_txt(&[]), "-");
        // The parent/container child count is clamped to 16 at the call site.
        let raw_count = 40u32;
        assert_eq!((raw_count as usize).min(16), 16);
        assert_eq!(bundle_slot_ptr(0x1000, 0x8AD0, 0xffff), None);
    }

    #[test]
    fn full_bundle_dump_gate_allows_new_provider_change_and_30s() {
        LAST_BUNDLE_DUMP.lock().unwrap().clear();
        assert!(should_full_bundle_dump(0x1000, 0x1e9c, 5, 0x0a, 100_000));
        assert!(!should_full_bundle_dump(0x1000, 0x1e9c, 5, 0x0a, 110_000));
        assert!(should_full_bundle_dump(0x1000, 0x1e9c, 5, 0x0b, 110_100)); // +0xFE change
        assert!(!should_full_bundle_dump(0x1000, 0x1e9c, 5, 0x0b, 120_000));
        assert!(should_full_bundle_dump(0x1000, 0x1e9c, 4, 0x0b, 120_100)); // state change
        assert!(!should_full_bundle_dump(0x1000, 0x1e9c, 4, 0x0b, 140_000));
        assert!(should_full_bundle_dump(0x1000, 0x1e9c, 4, 0x0b, 150_100)); // >=30 s
        assert!(should_full_bundle_dump(0x1000, 0x23d5, 5, 0x0a, 151_000)); // new provider
        assert!(should_full_bundle_dump(0x2000, 0x1e9c, 5, 0x0a, 151_000)); // new deck
    }

    #[test]
    fn bit10_flag_detects_only_bit_0x10() {
        let a = FlagSnap { f7: 0x02, f8: 0x22, f9: 0xea, f1f: 0x00 };
        let b = FlagSnap { f8: 0x32, ..a };
        assert!(!a.bit10());
        assert!(b.bit10());
        assert!(flags_changed(a, b));
        assert!(!flags_changed(a, a));
        // 0x3a has bit 0x10; 0x18 also has bit 0x10; 0x02 does not.
        assert!(FlagSnap { f8: 0x3a, ..a }.bit10());
        assert!(FlagSnap { f8: 0x18, ..a }.bit10());
        assert!(!FlagSnap { f8: 0x02, ..a }.bit10());
        assert_eq!(BITF_STOP, 0x10);
    }

    #[test]
    fn wait_timer_math_matches_fun_144ddab50() {
        // p[+0x48] == 0: no timer (the game's `param_1[9] == 0` short-circuit).
        assert_eq!(wait_elapsed_ms(Some(1_000), 0), None);
        assert!(!wait_timed_out(Some(1_000), 0));
        // elapsed < 0xEA61 (60001 ms) keeps the tick alive; >= stops.
        assert_eq!(wait_elapsed_ms(Some(1_000 + 0xEA60), 1_000), Some(0xEA60));
        assert!(!wait_timed_out(Some(1_000 + 0xEA60), 1_000));
        assert!(wait_timed_out(Some(1_000 + 0xEA61), 1_000));
        // unsigned 32-bit wrap is exactly what the game's `sub ecx, eax; cmp ecx, 0xea61; jb` sees.
        assert_eq!(wait_elapsed_ms(Some(0x10), 0xFFFF_FFF0), Some(0x20));
        assert!(!wait_timed_out(Some(0x10), 0xFFFF_FFF0));
        assert!(!wait_timed_out(None, 1_000));
        assert_eq!(WAIT_TIMER_TABLE_RVA, 0x0AA3_1A7C);
        assert_eq!(WAIT_TIMEOUT_MS, 60_001);
    }

    #[test]
    fn bitflip_line_formats_old_new_and_unknown() {
        let old = FlagSnap { f7: 0x02, f8: 0x22, f9: 0xea, f1f: 0x00 };
        let new = FlagSnap { f7: 0x42, f8: 0x32, f9: 0xea, f1f: 0x00 };
        let line = format_bitflip_line(
            1735688123456, "ours", 0x2930f83a0, "leaf", 0x10a488d00, 0x2c35, 27, 5,
            old, new, Some(0x6c8ae2), Some(74290), 0x0000_0100, Some(0x0000_0100 + 0xEA60),
        );
        assert!(line.starts_with("1735688123456\tbitflip\tours\tdeck=0x2930f83a0\tprov=0x2c35\tslot=27\tpool=5\trole=leaf\tptr=0x10a488d00\t"));
        assert!(line.contains("\tf8=0x22->0x32\tf7=0x02->0x42\tf9=0xea->0xea\tf1f=0x00->0x00\t"));
        assert!(line.contains("\tbit10=0->1\t"));
        assert!(line.contains("\ts1=7113442\tu120=74290\t"));
        assert!(line.contains("\tt48=0x00000100\tnowtbl=60256\twait_elapsed=60000\texpired=0"));
        assert!(!line.contains('\n'));
        // Unknown values stay `?`, never fabricated.
        let line2 = format_bitflip_line(1, "control", 0x10, "parent", 0x20, 0x1, 2, 5, old, new, None, None, 0, None);
        assert!(line2.contains("\ts1=?\tu120=?\tt48=0x00000000\tnowtbl=?\twait_elapsed=?\texpired=0"));
    }

    #[test]
    fn note_flags_emits_only_on_change() {
        LAST_FLAGS.lock().unwrap().clear();
        let a = FlagSnap { f7: 0x02, f8: 0x00, f9: 0xea, f1f: 0x00 };
        let b = FlagSnap { f8: 0x10, ..a };
        assert_eq!(note_flags(0x7777, 3, 0x8888, a), None); // first sighting seeds only
        assert_eq!(note_flags(0x7777, 3, 0x8888, a), None);
        assert_eq!(note_flags(0x7777, 3, 0x8888, b), Some((a, b)));
        assert_eq!(note_flags(0x7777, 3, 0x8888, b), None);
        // Different role or pointer is tracked separately.
        assert_eq!(note_flags(0x7777, 2, 0x8888, b), None);
        assert_eq!(note_flags(0x7777, 3, 0x9999, a), None);
        assert_eq!(note_flags(0x7777, 3, 0x9999, b), Some((a, b)));
        LAST_FLAGS.lock().unwrap().clear();
    }

    #[test]
    fn note_wave_vt_dedupes_and_rejects_zero() {
        WAVE_VT_SEEN.lock().unwrap().clear();
        assert!(!note_wave_vt(0));
        assert!(note_wave_vt(0x7ffd_7a4a_45a0));
        assert!(!note_wave_vt(0x7ffd_7a4a_45a0));
        assert!(note_wave_vt(0x7ffd_7a4a_46a0));
        WAVE_VT_SEEN.lock().unwrap().clear();
    }

    /// Session 108 (step 3, anti-INVALID gate): isolated address space for synthetic parse tests.
    /// Each `map` registers a virtual range backed by its own heap blob; no ReadProcessMemory,
    /// no Windows APIs, no live game memory. Addresses are ASLR-like (0x7ffd_... base) so that
    /// absolute-address mistakes (D59), deref-vs-static (D60/D63) and ×8 pointer arithmetic
    /// (D62) fail deterministically in `cargo test`/`rustc --test`.
    #[derive(Default)]
    struct FakeMem {
        regions: Vec<(usize, Box<[u8]>)>,
    }

    impl FakeMem {
        fn new() -> Self { Self::default() }

        fn map(&mut self, addr: usize, size: usize) -> usize {
            assert!(addr >= 0x10000, "fake address must pass the >=0x10000 guard");
            assert!(!self.regions.iter().any(|(s, b)| addr < *s + b.len() && *s < addr + size),
                    "overlapping fake region at {addr:#x}");
            self.regions.push((addr, vec![0u8; size].into_boxed_slice()));
            addr
        }

        fn region(&self, addr: usize, len: usize) -> Option<&[u8]> {
            self.regions.iter().find_map(|(start, buf)| {
                (addr >= *start && addr + len <= *start + buf.len())
                    .then(|| &buf[addr - *start..addr - *start + len])
            })
        }

        fn region_mut(&mut self, addr: usize, len: usize) -> &mut [u8] {
            for (start, buf) in self.regions.iter_mut() {
                if addr >= *start && addr + len <= *start + buf.len() {
                    let off = addr - *start;
                    return &mut buf[off..off + len];
                }
            }
            panic!("no fake region covering {addr:#x}..{:#x}", addr + len);
        }

        fn put_u8(&mut self, addr: usize, v: u8) { self.region_mut(addr, 1)[0] = v; }
        fn put_u16(&mut self, addr: usize, v: u16) { self.region_mut(addr, 2).copy_from_slice(&v.to_le_bytes()); }
        fn put_u32(&mut self, addr: usize, v: u32) { self.region_mut(addr, 4).copy_from_slice(&v.to_le_bytes()); }
        fn put_u64(&mut self, addr: usize, v: u64) { self.region_mut(addr, 8).copy_from_slice(&v.to_le_bytes()); }
        fn put_ptr(&mut self, addr: usize, v: usize) { self.put_u64(addr, v as u64); }
    }

    impl Mem for FakeMem {
        fn u8(&self, addr: usize) -> Option<u8> {
            self.region(addr, 1).map(|b| b[0])
        }
        fn u16(&self, addr: usize) -> Option<u16> {
            self.region(addr, 2).map(|b| u16::from_le_bytes(b.try_into().unwrap()))
        }
        fn u32(&self, addr: usize) -> Option<u32> {
            self.region(addr, 4).map(|b| u32::from_le_bytes(b.try_into().unwrap()))
        }
        fn u64(&self, addr: usize) -> Option<u64> {
            self.region(addr, 8).map(|b| u64::from_le_bytes(b.try_into().unwrap()))
        }
        fn usize(&self, addr: usize) -> Option<usize> {
            self.u64(addr).map(|v| v as usize)
        }
        fn readable(&self, addr: usize) -> bool {
            addr >= 0x10000 && self.region(addr, 1).is_some()
        }
    }

    #[test]
    fn synthetic_voice_entry_and_ring_fields() {
        // ASLR base (D59) — vtable check MUST be RVA-based, not low-24 absolute.
        let base = 0x7ffd_73eb_0000usize;
        let mut m = FakeMem::new();
        let e = m.map(0x0000_0001_0000_0000, 0x40);
        let dec = m.map(0x0000_0001_0000_1000, 0x400);
        let voice = m.map(0x0000_0001_0000_2000, 0x200);
        let arr = m.map(0x0000_0001_0000_3000, 0x40);
        let table = m.map(0x0000_0001_0000_4000, 0x2000);
        let slot = table + 2 * WAVE_STRIDE;
        let hb = m.map(0x0000_0001_0000_6000, 0x40);
        let hdr = m.map(0x0000_0001_0000_7000, 0x40);

        // voice-bridge entry (64 B)
        m.put_u32(e + 0, 77);
        m.put_u32(e + 4, 0x010d);
        m.put_u32(e + 8, 0x0020_0000);
        m.put_u32(e + 12, 1_522_117);
        m.put_u32(e + 16, 18_848_696);
        m.put_u32(e + 20, 23_040);
        m.put_u32(e + 24, 8_720);
        m.put_ptr(e + 32, voice);
        m.put_ptr(e + 40, dec);
        m.put_u64(e + 48, arr as u64);
        m.put_u64(e + 56, 0x1400_0000_0123_4567);
        m.put_u64(dec, (base as u64) + DECODER_VT_RVA);

        let vf = voice_entry_fields(&m, e, base);
        assert_eq!(vf.seq, 77);
        assert_eq!(vf.sid, 0x010d);
        assert_eq!(vf.flags, 0x0020_0000);
        assert_eq!(vf.pos, 1_522_117);
        assert_eq!(vf.total, 18_848_696);
        assert_eq!(vf.cap, 23_040);
        assert_eq!(vf.fill, 8_720);
        assert_eq!(vf.voice, voice);
        assert_eq!(vf.dec, dec);
        assert_eq!(vf.arr, arr as u64);
        assert_eq!(vf.caller, 0x1400_0000_0123_4567);
        assert!(vf.dec_ok, "ASLR RVA check must pass (D59)");

        // ring = dec + 0x100: cap +0xC, sections +0x34, arr +0x38; arr fill +8, wr +4
        let ring = dec + RING_OFF;
        m.put_u32(ring + 0xC, 23_040);
        m.put_u32(ring + 0x34, 3);
        m.put_ptr(ring + 0x38, arr);
        m.put_u32(arr + 4, 8_724);
        m.put_u32(arr + 8, 20_568);
        // voice pos +0xAC, total +0xDC, flags +0x114
        m.put_u32(voice + 0xAC, 5_471_204);
        m.put_u32(voice + 0xDC, 18_848_696);
        m.put_u32(voice + 0x114, 0x0020_0000);
        // slot = table + sid*0x868; hb = u64[slot+0xC0], song=u32[hb+4], hb_state=u32[hb+0xC]
        // hdr = u64[slot+0xD0], dsmp = u32[hdr+0x10]
        m.put_ptr(slot + 0xC0, hb);
        m.put_u32(hb + 4, OUR_SONG);
        m.put_u32(hb + 0xC, 4);
        m.put_ptr(slot + 0xD0, hdr);
        m.put_u32(hdr + 0x10, 196_341);

        let rf = ring_fields(&m, base, dec, voice, 2, table);
        assert!(rf.dec_ok);
        assert_eq!(rf.cap, Some(23_040));
        assert_eq!(rf.sections, Some(3));
        assert_eq!(rf.arr, Some(arr as u64));
        assert_eq!(rf.wr, Some(8_724));
        assert_eq!(rf.fill, Some(20_568));
        assert_eq!(rf.pos, Some(5_471_204));
        assert_eq!(rf.total, Some(18_848_696));
        assert_eq!(rf.vflags, Some(0x0020_0000));
        assert_eq!(rf.hb, Some(hb as u64));
        assert_eq!(rf.song, Some(OUR_SONG));
        assert_eq!(rf.hb_state, Some(4));
        assert_eq!(rf.dsmp, Some(196_341));
        // Unreadable arr -> fill/wr None, never fabricated.
        m.put_ptr(ring + 0x38, 0x0000_0001_9999_0000);
        let rf2 = ring_fields(&m, base, dec, voice, 2, table);
        assert_eq!(rf2.fill, None);
        assert_eq!(rf2.wr, None);
    }

    #[test]
    fn synthetic_cache_fields_reads_per_wave_table_and_queues() {
        let base = 0x7ffd_73eb_0000usize;
        let mut m = FakeMem::new();
        let wave = m.map(0x0000_0001_0000_0000, 0x200);
        let cache = m.map(0x0000_0001_0000_1000, 0x40);
        let cbase = m.map(0x0000_0001_0000_2000, 3 * CACHE_ENTRY_BYTES);
        m.map(base + BLOCK_QUEUE_A_RVA, 0x20);
        m.map(base + LOAD_QUEUE_BASE_RVA, 0x20);

        m.put_ptr(wave + CACHE_PTR_WAVE_OFF, cache);
        m.put_ptr(cache + 0, cbase);
        m.put_u16(cache + 8, 3);
        // entry 0: ours block 0 loaded, ref 2, data 0x7000
        m.put_u64(cbase + 0 * CACHE_ENTRY_BYTES + CACHE_KEY_OFF, OUR_SONG as u64);
        m.put_u32(cbase + 0 * CACHE_ENTRY_BYTES + CACHE_STATE_OFF, 4);
        m.put_u32(cbase + 0 * CACHE_ENTRY_BYTES + CACHE_REF_OFF, 2);
        m.put_u64(cbase + 0 * CACHE_ENTRY_BYTES + CACHE_DATA_OFF, 0x7000);
        // entry 1: ours block 1 evicted
        m.put_u64(cbase + 1 * CACHE_ENTRY_BYTES + CACHE_KEY_OFF, (1u64 << 32) | OUR_SONG as u64);
        m.put_u32(cbase + 1 * CACHE_ENTRY_BYTES + CACHE_STATE_OFF, 5);
        m.put_u32(cbase + 1 * CACHE_ENTRY_BYTES + CACHE_REF_OFF, 0);
        // entry 2: free slot
        m.put_u64(cbase + 2 * CACHE_ENTRY_BYTES + CACHE_KEY_OFF, u64::MAX);
        m.put_u32(cbase + 2 * CACHE_ENTRY_BYTES + CACHE_STATE_OFF, 0);
        m.put_u32(base + BLOCK_QUEUE_A_RVA, 2);
        m.put_u32(base + BLOCK_QUEUE_B_RVA, 3);
        m.put_u32(base + LOAD_QUEUE_BASE_RVA + 4, 119);
        m.put_u32(base + LOAD_QUEUE_BASE_RVA + 8, 123);

        let f = cache_fields(&m, base, wave, OUR_SONG);
        assert!(!f.unreadable);
        assert_eq!(f.cache, cache);
        assert_eq!(f.count, 3);
        assert_eq!(f.total, 3);
        assert_eq!(f.free, 1);
        assert_eq!(f.ours, 2);
        assert_eq!(f.loaded, 1);
        assert_eq!(f.evicted, 1);
        assert!(f.sample.contains("0:4:2:0x7000"));
        assert_eq!(f.blkq_a, 2);
        assert_eq!(f.blkq_b, 3);
        assert_eq!(f.loadq_head, 119);
        assert_eq!(f.loadq_tail, 123);
        // Missing cache pointer -> unreadable, no panic.
        m.put_ptr(wave + CACHE_PTR_WAVE_OFF, 0);
        assert!(cache_fields(&m, base, wave, OUR_SONG).unreadable);
    }

    #[test]
    fn synthetic_decseek_fields_reads_active_block_and_gate_table() {
        let base = 0x7ffd_73eb_0000usize;
        let mut m = FakeMem::new();
        let dec = m.map(0x0000_0001_0000_0000, 0x6000);
        let vt = m.map(0x0000_0001_0000_7000, 0x200);
        let seek = m.map(0x0000_0001_0000_8000, 0x20);
        let arr = m.map(0x0000_0001_0000_9000, 0x40);
        // one .data page covers free XApu slots (0x9AE8C6C), blkq q0/q1 (0xC74/0xC84) and the
        // gate table (0x9AE8C90 + idx*0xC) — same layout as the game image.
        m.map(base + 0x09AE_8C60, 0x200);

        // act=2 -> blk = dec + 2*0x60 + 0x10 = dec + 0xD0 (D62 ×8 check)
        let act = 2usize;
        let blk = dec + decseek_block_off(act);
        assert_eq!(blk, dec + 0xD0);
        m.put_u32(dec + 0xF4, act as u32);
        m.put_u32(blk + 0x20, 0);        // blk_st = 0 (pump idle -> reaches the request gate)
        m.put_u32(blk + 0x4C, 83);       // blk_cnt
        m.put_u32(blk + 0x50, 254);      // blk_lim
        m.put_ptr(blk + 0x10, seek);     // packet pointer
        m.put_u16(seek, 713);            // >640 -> vta8_len (A1_TRANSFER)
        m.put_u32(dec + 0x5B58, 4);      // gate idx
        m.put_u32(base + GATE_TABLE_RVA + 4 * 0xC, 4); // gate table stride 0xC
        m.put_u32(dec + 0xD0, 1);        // d0 feeds gate_b8: (2>>1)|(3<1)=1
        m.put_u64(dec, (base as u64) + DECODER_VT_RVA);
        m.put_u64(vt + 0xA8, (base as u64) + 0x4E_64710);
        m.put_ptr(dec, vt);
        m.put_u32(dec + 0x10, 0x10);
        m.put_u32(dec + 0x18, 0x800);
        m.put_u32(dec + 0xD4, 1920);
        m.put_u32(dec + 0xDC, 48_000);
        m.put_u8(dec + 0xF9, 0xea);
        // ring = dec + 0x100: cap +0xC, sections +0x34, arr +0x38; fill = i32[arr+8]
        let ring = dec + RING_OFF;
        m.put_u32(ring + 0xC, 23_040);
        m.put_u32(ring + 0x34, 3);
        m.put_ptr(ring + 0x38, arr);
        m.put_u32(arr + 8, 344);
        m.put_u32(arr + 4, 400);
        m.put_u32(base + FREE_XAPU_SLOTS_RVA, 7);
        m.put_u32(base + BLOCK_QUEUE_A_RVA, 0);
        m.put_u32(base + BLOCK_QUEUE_B_RVA, 1);

        let f = decseek_fields(&m, base, dec);
        assert_eq!(f.act, 2);
        assert_eq!(f.blk_st, 0);
        assert_eq!(f.blk_cnt, 83);
        assert_eq!(f.blk_lim, 254);
        assert_eq!(f.seek_ptr, seek);
        assert_eq!(f.seek0, Some(713));
        assert_eq!(f.gate_idx, 4);
        assert_eq!(f.gate, 4);
        assert_eq!(f.gate_b8, 1);   // (2>>(1&0xf)) | (3<1) = 1
        assert_eq!(f.gate_c0, 0);
        assert_eq!(f.vta8, 0x4E_64710);
        assert_eq!(f.vta8_ok, 1);
        assert_eq!(f.d10, 0x10);
        assert_eq!(f.d18, 0x800);
        assert_eq!(f.d4, 1920);
        assert_eq!(f.dc, 48_000);
        assert_eq!(f.f9, 0xea);
        assert_eq!(f.ring_cap, Some(23_040));
        assert_eq!(f.ring_fill, Some(344));
        assert_eq!(f.ring_free, Some(23_040 - 344));
        assert_eq!(f.blkq_a, 0);
        assert_eq!(f.blkq_b, 1);
        assert_eq!(f.free_xapu, 7);
        assert!(!f.len_ok);          // 713 > 640
        assert_eq!(f.stop_branch, "vta8_len");

        // packet len 320 (stock CBR) passes the request gate
        m.put_u16(seek, 320);
        let ok = decseek_fields(&m, base, dec);
        assert!(ok.len_ok);
        assert_eq!(ok.stop_branch, "pass");
        // seek0 == 0 -> padding page: blk_cnt+1 < blk_lim -> skip_page, at limit -> eof
        m.put_u16(seek, 0);
        assert!(!decseek_fields(&m, base, dec).len_ok);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "skip_page");
        m.put_u32(blk + 0x4C, 253);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "eof");
        // ring nearly full -> space gate (cap-fill <= 2*d4 = 3840)
        m.put_u32(blk + 0x4C, 83);
        m.put_u16(seek, 320);
        m.put_u32(arr + 8, 20_568);   // free 2472 <= 3840
        let sp = decseek_fields(&m, base, dec);
        assert_eq!(sp.ring_free, Some(2_472));
        assert_eq!(sp.stop_branch, "space");
        m.put_u32(arr + 8, 344);
        // blk_st == 1: gate_c0 (gate != 5) or consume (gate == 5)
        m.put_u32(blk + 0x20, 1);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "gate_c0");
        m.put_u32(base + GATE_TABLE_RVA + 4 * 0xC, 5);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "consume");
        // blk_st not in {0,1}: protective return of the pump
        m.put_u32(blk + 0x20, 2);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "blk_st");
        m.put_u32(blk + 0x20, 0);
        // gate_b8 == 0: gate idx 1 -> bit1 of 0x46 is set -> FUN_144e64420 returns 0
        m.put_u32(base + GATE_TABLE_RVA + 4 * 0xC, 4);
        m.put_u32(dec + 0x5B58, 1);
        m.put_u32(base + GATE_TABLE_RVA + 1 * 0xC, 1);
        assert_eq!(decseek_fields(&m, base, dec).gate_b8, 0);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "gate_b8");
        // custom vtable+0xa8 -> vta8_custom; unreadable packet pointer -> seek_unknown
        m.put_u32(dec + 0x5B58, 4);
        m.put_u64(vt + 0xA8, (base as u64) + 0x4E_64711);
        assert_eq!(decseek_fields(&m, base, dec).stop_branch, "vta8_custom");
        m.put_u64(vt + 0xA8, (base as u64) + 0x4E_64710);
        m.put_ptr(blk + 0x10, 0);
        let unk = decseek_fields(&m, base, dec);
        assert_eq!(unk.seek0, None);
        assert!(!unk.len_ok);
        assert_eq!(unk.stop_branch, "seek_unknown");
    }

    #[test]
    fn synthetic_vwriter_entry_and_handle_summary() {
        // Bridge entry layout written by hooks v0.12.0 detour21 (Local\KonchelgaVWriterBridge.v1):
        // +0 seq, +4 h, +8 r1_before, +12 param_3, +16 param_4, +20 r1_after, +24 v_after,
        // +28 w_after, +32 caller RVA, +40 mgr, +48 t_ms.
        let mut m = FakeMem::new();
        let b = m.map(0x0000_0001_1000_0000, 0x40);
        m.put_u32(b + 0, 5);
        m.put_u32(b + 4, 0x0114);
        m.put_u32(b + 8, 1);
        m.put_u32(b + 12, 0x100);
        m.put_u32(b + 16, 123_456);
        m.put_u32(b + 20, 0);
        m.put_u32(b + 24, 123_456);
        m.put_u32(b + 28, 0x0100);
        m.put_u32(b + 32, 0x4DA_4380);
        m.put_u64(b + 40, 0x7ffd_7e7d_56e8);
        m.put_u64(b + 48, 5_000_000);
        let e = vwriter_entry_fields(&m, b);
        assert_eq!(e.seq, 5);
        assert_eq!(e.h, 0x0114);
        assert_eq!(e.r1_before, 1);
        assert_eq!(e.p3, 0x100);
        assert_eq!(e.p4, 123_456);
        assert_eq!(e.r1_after, 0);
        assert_eq!(e.v_after, 123_456);
        assert_eq!(e.w_after, 0x0100);
        assert_eq!(e.caller, 0x4DA_4380);
        assert_eq!(e.mgr, 0x7ffd_7e7d_56e8);
        assert_eq!(e.t_ms, 5_000_000);
        let row = format_vwriter_row(5_000_200, &e);
        assert_eq!(
            row,
            "5000200\tv_writer\tseq=5\th=0x0114\tparam_3=256\tparam_4=123456\tr1_before=1\
             \tr1_after=0\tv=0x0001e240\tw=0x0100\tcaller=0x4da4380\tmgr=0x7ffd7e7d56e8\tt_ms=5000000"
        );
        // summary for our h: 2 hits, the last is the second record; another h is ignored
        let e2 = VWriterEntryFields {
            seq: 9, h: 0x0114, p3: 0, p4: 0, r1_before: 1, r1_after: 0, v_after: 123_456,
            w_after: 0x0, caller: 0x7D440, mgr: 0x7ffd_7e7d_56e8, t_ms: 5_000_100,
        };
        let other = VWriterEntryFields { seq: 7, h: 0x010a, ..e };
        let s = vwriter_summary(&[e, other, e2], 0x0114);
        assert_eq!(s.total, 3);
        assert_eq!(s.hits_h, 2);
        assert_eq!(s.last, Some(e2));
        let f = vwriter_handle_fields(&s, 5_000_500);
        assert!(f.contains(&("vw_total".to_string(), "3".to_string())));
        assert!(f.contains(&("vw_hits".to_string(), "2".to_string())));
        assert!(f.contains(&("vw_p4".to_string(), "0".to_string())));
        assert!(f.contains(&("vw_caller".to_string(), "0x7d440".to_string())));
        assert!(f.contains(&("vw_age_ms".to_string(), "400".to_string())));
        // no records for our h -> hits 0 and every last_* field is "?" (never fabricated)
        let s0 = vwriter_summary(&[other], 0x0114);
        assert_eq!(s0.hits_h, 0);
        let f0 = vwriter_handle_fields(&s0, 1);
        assert!(f0.contains(&("vw_hits".to_string(), "0".to_string())));
        assert!(f0.contains(&("vw_p4".to_string(), "?".to_string())));
        assert!(f0.contains(&("vw_v".to_string(), "?".to_string())));
        // bridge constants match the hooks v0.12.0 layout
        assert_eq!(VWRITER_BRIDGE_MAGIC, 0x4B56_5731);
        assert_eq!(VWRITER_BRIDGE_SLOTS, 16);
        assert_eq!(VWRITER_BRIDGE_ENTRY, 64);
        assert_eq!(VWRITER_BRIDGE_HEADER, 16);
        assert_eq!(VWRITER_BRIDGE_NAME.last(), Some(&0));
        // A1 packet limit constant: FUN_144e64710 rejects len >= 0x281 -> len <= 640
        assert_eq!(A1_PKT_LEN_MAX, 640);
        assert_eq!(FREE_XAPU_SLOTS_RVA, 0x09AE_8C6C);
    }

    #[test]
    fn synthetic_handle_fields_reads_dereferenced_voice_mgr() {
        // D63: DAT_14a924088 is a POINTER to the heap device; mgr = dev + 0x1660,
        // limit = u32[dev + 0x1548], NOT static BSS at base + 0xA924088 (+0x1660).
        let base = 0x7ffd_73eb_0000usize;
        let mut m = FakeMem::new();
        let dev = m.map(0x0000_0001_0000_0000, 0x5000);
        let deck = m.map(0x0000_0001_0000_6000, 0x400);
        let p340 = m.map(0x0000_0001_0000_7000, 0x700);
        let p348 = m.map(0x0000_0001_0000_8000, 0x700);
        let st = m.map(0x0000_0001_0000_9000, 0x700);
        let mgr = dev + VOICE_MGR_BASE_OFF;
        m.map(base + VOICE_MGR_RVA, 8);

        let h = 0x0114u16;
        let off = (h as usize) * 8;
        let h2 = (h as usize) * 2;
        m.put_ptr(base + VOICE_MGR_RVA, dev);
        m.put_u32(dev + VOICE_MGR_LIMIT_OFF, 123_456);
        m.put_u32(mgr + 0x608 + off, 120_000); // v <= limit
        m.put_u16(mgr + 0x60C + off, 0x0080);  // w not sentinel
        m.put_u8(mgr + 0x60E + off, 1);        // b
        m.put_u16(mgr + 0x1E08 + h2, 1);       // r1
        m.put_u16(mgr + 0x2408 + h2, 1);       // r2
        m.put_u16(mgr + 0x2A08 + h2, 0);       // ep
        m.put_u32(mgr + 0, 0x0115);            // free_head
        m.put_u16(deck + 0x50, h);
        m.put_u32(deck + 0x54, 4);
        m.put_u32(deck + 0x94, 2);
        m.put_u32(deck + 0x9C, 3);
        m.put_ptr(deck + 0x340, p340);
        m.put_ptr(deck + 0x348, p348);
        m.put_ptr(deck + 0x78, st);
        m.put_ptr(p340 + 0x62A, 0xdead_0001);
        m.put_ptr(p348 + 0x62A, 0xdead_0002);
        m.put_u32(st + 0x61C, 3);

        let f = handle_fields(&m, base, deck);
        assert_eq!(f.dev, dev);
        assert_eq!(f.mgr, mgr);
        assert_eq!(f.limit, 123_456);
        assert_eq!(f.h, h);
        assert_eq!(f.v, 120_000);
        assert_eq!(f.w, 0x0080);
        assert_eq!(f.b, 1);
        assert_eq!(f.r1, 1);
        assert_eq!(f.r2, 1);
        assert_eq!(f.ep, 0);
        assert_eq!(f.free_head, 0x0115);
        assert!(f.gate_ok);
        assert_eq!(f.g2, gate_kill3_value(h, 1));
        assert_eq!(f.d94, 2);
        assert_eq!(f.d9c, 3);
        assert_eq!(f.d340, p340);
        assert_eq!(f.d348, p348);
        assert_eq!(f.p62a, 0xdead_0001);
        assert_eq!(f.p62b, 0xdead_0002);
        assert_eq!(f.state, 4);
        assert_eq!(f.st61c, 3);
        // dev == 0 -> mgr=0, gate_ok=false, r2=-1 (never reads BSS).
        m.put_ptr(base + VOICE_MGR_RVA, 0);
        let f0 = handle_fields(&m, base, deck);
        assert_eq!((f0.dev, f0.mgr, f0.limit), (0, 0, 0));
        assert_eq!(f0.r2, -1);
        assert!(!f0.gate_ok);
    }

    #[test]
    fn v0380_cache_summary_and_constants() {
        // key = block<<32 | song; state 4=loaded, 5=evictable, 0=empty, refcount at +0x8C.
        let entries = vec![
            (0x0000_0000_0000_137e, 4, 1, 0x1000), // ours block 0 loaded
            (0x0000_0001_0000_137e, 5, 0, 0),      // ours block 1 evicted
            (0x0000_0002_0000_137e, 1, 1, 0),      // ours block 2 requested
            (0x0000_0000_0000_137b, 4, 2, 0x2000), // control song
            (0xffff_ffff_ffff_ffff, 0, 0, 0),      // free slot (empty key)
        ];
        let (total, free, ours, loaded, evicted, sample) = cache_summary(&entries, OUR_SONG);
        assert_eq!(total, 5);
        assert_eq!(free, 1);
        assert_eq!(ours, 3);
        assert_eq!(loaded, 1);
        assert_eq!(evicted, 1);
        assert!(sample.contains("0:4:1:0x1000"));
        assert!(sample.contains("1:5:0:0x0"));
        // RVA constants inside SizeOfImage 0xb06d000.
        assert!(CACHE_PTR_WAVE_OFF == 0xC8 && CACHE_ENTRY_BYTES == 0xB0);
        assert_eq!(GATE_TABLE_RVA, 0x09AE_8C90);
        assert_eq!(VOICE_MGR_RVA, 0x0A92_4088);
        // D62: decseek block base = act*0x60 + 0x10 (longlong* (act*0xc + 2) * 8).
        assert_eq!(decseek_block_off(0), 0x10);
        assert_eq!(decseek_block_off(1), 0x70);
        assert_eq!(decseek_block_off(3), 0x130);
    }
}
