export type Confidence = "file" | "source" | "test";

export type Finding = {
  id: string;
  area: "Registration" | "Graph" | "Pack" | "Wheel";
  title: string;
  verdict: string;
  detail: string;
  confidence: Confidence;
  evidence: string;
  action?: string;
};

export const findings: Finding[] = [
  {
    id: "manager",
    area: "Registration",
    title: "The wheel is a join of two native arrays",
    verdict: "A class-16 object and a PSIN row serve different jobs.",
    detail:
      "audRadioAudioEntity owns the runtime audRadioStation pointer array and a separate 24-byte UI metadata array. The first supplies tuning and playback; the second supplies station hash, CText label and TiledTextureId. Pack mounting never populates either array by itself.",
    confidence: "source",
    evidence: "bbc-mods native_stations.rs; VODKA-Radio-Mod custom_radio_station.cpp / game_offsets.hpp",
    action: "Keep both the schema-86 station and radiostationmetadata.zmt item. Verify runtime counts with a read-only probe if run E still fails.",
  },
  {
    id: "position",
    area: "Registration",
    title: "Run D leaves WheelPosition at zero",
    verdict: "Concrete new-station defect; corrected by the supplied patch.",
    detail:
      "RadioStationSettings +0x0C is the wheel sort position. One reference adds a station at 500 immediately before AfroBank FM at 1000; the other assigns positions after the visible stock maximum. The run-D writer never writes this field, so it remains zero. The patch computes max visible stock position and adds a configurable 1000-step gap.",
    confidence: "file",
    evidence: "round3/tools/native_author.py build_music_objects; class-16 +0x0C; native_stations.rs wheel_pos",
    action: "Apply only to radio_konchelga_fm in the rebuilt music_common; never retune stock positions.",
  },
  {
    id: "visibility",
    area: "Registration",
    title: "Visibility is controlled by station flags",
    verdict: "Locked iff (flags & 0x0C) == 0x04; hidden iff (flags & 0x30) == 0x10.",
    detail:
      "The run-D byte pattern already evaluates as visible under this predicate. The patch nevertheless normalizes only its own 0x3C lock/visibility bits and verifies the predicate on read-back. No stock station flag is touched.",
    confidence: "source",
    evidence: "is_station_settings_visible_on_wheel and is_visible_wheel_flags in the two native implementations",
  },
  {
    id: "ui-psin",
    area: "Wheel",
    title: "The 25th PSIN item has the right shape",
    verdict: "Keep station 0xEC536D31, label 0xEC536D31, icon 0x0F1BD6BE66F3A428, flags 0.",
    detail:
      "The runtime UI record is 0x18 bytes: u32 station, u32 label, u64 tiled texture id, u32 extra, u32 reserved. The existing patch appends one Item to /_0x3370F46B/_0x161DDBB0 and leaves all 24 stock items untouched.",
    confidence: "file",
    evidence: "radiostationmetadata.zmt.xml; run-D .patch.json; RadioStationUIMetadata in custom_radio_station.hpp",
  },
  {
    id: "reads",
    area: "Wheel",
    title: "The run-D ‘never read’ inference is incomplete",
    verdict: "Ordinary loader reads do not cover every DirectStorage request.",
    detail:
      "vicerpf documents a separate --dstorage path for VIctory request logs. Without it, absence from vicerpf_mods.log cannot prove that PSIN, language, texture or streamed AWC requests never occurred. Treat the run-D observation as a lead, not proof that the UI mechanism is wrong.",
    confidence: "source",
    evidence: "vicerpf REFERENCE.md, ‘What the game read’; logs/runs_summary.md",
    action: "Run E must collect both vicerpf mod reads and the DirectStorage request log before changing UI stores.",
  },
  {
    id: "icon",
    area: "Wheel",
    title: "Use a TiledTextureId, not a HUD texture dictionary",
    verdict: "The existing ttdb_ui.ttpf / radio_konchelga_fm choice is consistent with the native lookup.",
    detail:
      "GetRadioStationUiData returns a u64 TiledTextureId at +0x08. FindTiledTexture validates that id and LoadTiledTextureImage draws it. The PSIN stores the u64 little-endian, hence 28a4f366bed61b0f for name64 0x0F1BD6BE66F3A428. Do not borrow a stock station tile.",
    confidence: "source",
    evidence: "bbc-mods icons.rs / tile_store.rs; run-D icon hash and PSIN little-endian comparison",
  },
  {
    id: "labels",
    area: "Wheel",
    title: "Station text exists; track text is incomplete",
    verdict: "Add title and artist CText keys alongside the station label.",
    detail:
      "The graph references title keys BUDU TVOIM PESIKOM and RAYSKIYE TSVETY plus artist POSHLAYA MOLLY, but run D adds only 0xEC536D31 to global.zldbmt. The result generator emits all four labels from the same manifest used to audit the graph.",
    confidence: "file",
    evidence: "native_author.py song/artist object construction; mod/global.zldbmt.json (one entry)",
  },
  {
    id: "minimal",
    area: "Graph",
    title: "A music-only station is structurally sufficient",
    verdict: "No DJ, ident, transition or radioschedule object is required by the decoded layout.",
    detail:
      "Class 16 permits one or more 12-byte tracklist slots followed by zero category rules and zero trailing rules. Class 17 permits a music category and direct class-15 tracks. Song metadata is optional. Those rules extend station behavior; they are not wheel registration surfaces.",
    confidence: "source",
    evidence: "SixNG radio.rs: 143/143 class-16 and 493/493 class-17 exact size validation",
    action: "Native playback and default sequencing still require an in-game test; structural validity is not a playback claim.",
  },
  {
    id: "linkage",
    area: "Graph",
    title: "The two-track sound linkage is internally coherent",
    verdict: "The read-back checks full wave hashes, low-29-bit stream ids, durations and containers.",
    detail:
      "Each class-15 track resolves to a schema-166 class-8 StreamingSound and data-order class-12 SimpleSound leaf. The workbench independently walks that chain when sounds_common is supplied. It does not infer a successful bank read from object presence.",
    confidence: "file",
    evidence: "round3 native_author.py verify_graph; run-D graph hashes and durations",
  },
  {
    id: "pack",
    area: "Pack",
    title: "Packlist and nested name are correct",
    verdict: "Keep Core.RadioStation.konchelga_fm and outer name64 0x854B3F0CD21C8679.",
    detail:
      "The packlist is a mount list, not a wheel list. The outer typed RPF name excludes .rpf; inner untyped AWC names include .awc. Run C proves that the game opens the new pack header only after name64 TOC ordering is repaired.",
    confidence: "file",
    evidence: "config_packlist_rel.txt.bin; audio-toc-rebuilt-mod.jsonl; runs C/D logs",
  },
  {
    id: "banksizes",
    area: "Pack",
    title: "Run-D BankSizes values match the streamed-radio template",
    verdict: "Do not replace tail 2 with the unrelated resident-bank tail 4 candidate.",
    detail:
      "The installed records use actual file sizes, loaded=size for unlisted-size AWCs, aligned header 0x800, group joaat(radio.stream)=0x2DF83B87 and flag 2, matching the stock radio records identified in the supplied schema-26 resource. The workbench verifies both records and preservation of every stock record.",
    confidence: "file",
    evidence: "STATUS_AND_FINDINGS.md §2.4; bank_sizes.patched.bin; make_awc.py header flags",
    action: "Acceptance by the runtime allocator remains an in-game gate; a matching record layout cannot prove a bank was loaded.",
  },
  {
    id: "schedule",
    area: "Graph",
    title: "Do not add a speculative radioschedule item",
    verdict: "No supplied evidence maps a new schedule id to native station registration.",
    detail:
      "The earlier analysis explicitly says schedule ids generally do not match station hashes and that radioschedule.zmt is not shown to be authoritative for the station graph. A new class-16/class-17 graph already describes the two tracks. Leave every stock schedule untouched.",
    confidence: "file",
    evidence: "docs/RADIO_RESEARCH.md §1.3; native_radio.py analysis limits",
  },
];

export const runMatrix = [
  { run: "A", change: "Graph + pack", mount: "No pack open", ui: "Not present", result: "No wheel", tone: "bad" },
  { run: "B", change: "+ packlist", mount: "Unsorted TOC missed", ui: "Not present", result: "No wheel", tone: "bad" },
  { run: "C", change: "+ sorted TOC", mount: "Header opened", ui: "Not present", result: "No wheel", tone: "warn" },
  { run: "D", change: "+ UI + BankSizes", mount: "Header opened", ui: "25th PSIN item; position 0", result: "No wheel", tone: "warn" },
  { run: "E", change: "+ WheelPosition + labels", mount: "Require header + DS log", ui: "Require 25 UI records", result: "Test gate", tone: "next" },
  { run: "F", change: "Tune / emitter test", mount: "Require AWC payload reads", ui: "Title + artist", result: "Playback gate", tone: "next" },
] as const;

export const testGates = [
  {
    id: "E0",
    title: "Offline identity and preservation",
    owner: "Build machine",
    pass: "Base SHA-256 matches; every stock object and BankSizes record is preserved; only our station fields change; two graph tracks read back.",
    fail: "Stop. Do not rebuild or install an archive.",
  },
  {
    id: "E1",
    title: "Registration isolation",
    owner: "In-game",
    pass: "Install run E with Custom Radio disabled. Stock wheel is unchanged plus exactly one KONCHELGA FM entry at the computed final position.",
    fail: "Capture m_TotalStations, m_NumWheelStations and m_UIStations count with a read-only native probe. Do not add schedule entries or borrow a stock icon.",
  },
  {
    id: "E2",
    title: "UI resource proof",
    owner: "Loader + DirectStorage logs",
    pass: "PSIN item 25 resolves to station/label/icon; CText returns KONCHELGA FM; FindTiledTexture accepts 0x0F1BD6BE66F3A428 and the new tile is requested.",
    fail: "Check patched entry read-back and DS requests before considering another store. Never reuse a stock tile as a permanent fix.",
  },
  {
    id: "F1",
    title: "Native tuning and bank streaming",
    owner: "In-game",
    pass: "Tune KONCHELGA FM. Both owner AWCs can be selected over time; payload requests occur inside our nested pack and audible playback continues without any external player.",
    fail: "Inspect class-8/class-12 linkage and bank memory sizing. A pack-header read alone is not playback.",
  },
  {
    id: "F2",
    title: "World emitter regression",
    owner: "In-game",
    pass: "Vehicle and supported world-speaker tuning show native distance falloff, occlusion and engine-owned retuning; track title/artist resolve; both tracks finish and sequence.",
    fail: "Do not compensate with WASAPI, DSP, panning or external fades. Keep the failure native and capture the last successful gate.",
  },
  {
    id: "F3",
    title: "Stock preservation",
    owner: "In-game + file diff",
    pass: "Sample every stock station and confirm unchanged station order, labels, icons, tracks and tuning. Uninstall restores the original archives.",
    fail: "Roll back the mod and inspect the preservation report before another launch.",
  },
];

export const sourceLinks = [
  {
    label: "Round 3 brief / findings / inventory",
    url: "https://github.com/jeffreyfortnight/SIX-MOD-MASTER/tree/main/mods/konchelga%20radio/external-native-radio/round3",
    note: "Primary file evidence and runs A–D",
  },
  {
    label: "bbc-mods native_stations.rs",
    url: "https://github.com/fxceless/bbc-mods/blob/main/mods/custom-radio/src/native_stations.rs",
    note: "Manager arrays, counts, flags, wheel position and UI lookup",
  },
  {
    label: "VODKA-Radio-Mod station registration",
    url: "https://github.com/pwndr/VODKA-Radio-Mod/blob/main/src/custom_radio_station.cpp",
    note: "Independent class-16 and 24-byte UI-record confirmation",
  },
  {
    label: "SixNG schema-86 radio parser",
    url: "https://github.com/holdmysocks/SixNG/blob/master/crates/sixng-core/src/radio.rs",
    note: "Station, tracklist, track, song and artist layouts",
  },
  {
    label: "vicerpf reference",
    url: "https://github.com/0x000NULL/vicerpf/blob/master/docs/REFERENCE.md",
    note: "Patch semantics, verification and DirectStorage read logging",
  },
];

export const graphNodes = [
  { classId: "16", name: "radio_konchelga_fm", hash: "0xEC536D31", note: "+ WheelPosition" },
  { classId: "17", name: "konchelga_fm_music_tracklist", hash: "dynamic", note: "1 category · 2 tracks" },
  { classId: "28", name: "radio_track_category_music", hash: "0x2BE42A81", note: "Existing semantic anchor" },
  { classId: "15", name: "track / budu", hash: "dynamic", note: "Song metadata + sound" },
  { classId: "15", name: "track / tsvety", hash: "dynamic", note: "Song metadata + sound" },
  { classId: "08", name: "StreamingSound ×2", hash: "schema 166", note: "196341 ms · 138513 ms" },
  { classId: "12", name: "SimpleSound ×2", hash: "schema 166", note: "Container + full wave hash" },
];
