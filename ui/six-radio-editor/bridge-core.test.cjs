"use strict";
const { test, describe, after } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const zlib = require("node:zlib");
const crypto = require("node:crypto");
const { spawnSync } = require("node:child_process");
const { EventEmitter } = require("node:events");
const { PassThrough } = require("node:stream");

const { createBridge, validatePins } = require("./bridge-core.cjs");
const { listZipEntries, extractZipSelected } = require("./zip-extract.cjs");

const PY_CANDIDATES = [
  process.env.SIX_PYTHON,
  "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe",
  "python",
].filter(Boolean);
function findPython() {
  for (const cmd of PY_CANDIDATES) {
    try {
      const r = spawnSync(cmd, ["-c", "import sys, PIL; sys.exit(0 if sys.version_info >= (3,10) else 1)"], {
        timeout: 8000,
        windowsHide: true,
        stdio: ["ignore", "ignore", "ignore"],
      });
      if (!r.error && r.status === 0) return cmd;
    } catch {
      // next
    }
  }
  return null;
}
const PYTHON = findPython();

// Repo root walk-up from ui/six-radio-editor
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const REAL_TOOLS_DIR = path.join(REPO_ROOT, "mods", "konchelga_radio", "tools");

// Isolated temp root for the entire test file (cleaned on exit, never touches real VODKA/state).
const TEST_ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "six-bridge-test-"));
after(() => {
  try {
    fs.rmSync(TEST_ROOT, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  } catch {
    // best-effort
  }
});

function subdir(name) {
  const p = path.join(TEST_ROOT, name);
  fs.mkdirSync(p, { recursive: true });
  return p;
}

function minimalZipBuffer() {
  // Non-empty buffer with valid local file header signature for pure payload tests
  const b = Buffer.alloc(64);
  b.writeUInt32BE(0x504b0304, 0);
  return b;
}

// ---- CRC32 + PNG + WAV helpers (pure JS) ------------------------------------
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
function crc32(buf) {
  let c = 0xffffffff;
  for (const b of buf) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function pngChunk(type, data) {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const td = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(td), 0);
  return Buffer.concat([len, td, crc]);
}
function solidRgbaPng(side = 768) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(side, 0);
  ihdr.writeUInt32BE(side, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // RGBA
  const row = Buffer.alloc(1 + side * 4);
  for (let x = 0; x < side; x++) {
    row[1 + x * 4] = 0xc8;
    row[2 + x * 4] = 0x20;
    row[3 + x * 4] = 0x60;
    row[4 + x * 4] = 0xff;
  }
  const raw = Buffer.alloc((1 + side * 4) * side);
  for (let y = 0; y < side; y++) row.copy(raw, y * (1 + side * 4));
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    pngChunk("IHDR", ihdr),
    pngChunk("IDAT", zlib.deflateSync(raw)),
    pngChunk("IEND", Buffer.alloc(0)),
  ]);
}
function sineWav(seconds = 3, freq = 440, sampleRate = 44100) {
  const n = Math.round(seconds * sampleRate);
  const data = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) {
    const s = Math.round(Math.sin((2 * Math.PI * freq * i) / sampleRate) * 0.35 * 32767);
    data.writeInt16LE(s, i * 2);
  }
  const hdr = Buffer.alloc(44);
  hdr.write("RIFF", 0, "ascii");
  hdr.writeUInt32LE(36 + data.length, 4);
  hdr.write("WAVE", 8, "ascii");
  hdr.write("fmt ", 12, "ascii");
  hdr.writeUInt32LE(16, 16);
  hdr.writeUInt16LE(1, 20);
  hdr.writeUInt16LE(1, 22);
  hdr.writeUInt32LE(sampleRate, 24);
  hdr.writeUInt32LE(sampleRate * 2, 28);
  hdr.writeUInt16LE(2, 32);
  hdr.writeUInt16LE(16, 34);
  hdr.write("data", 36, "ascii");
  hdr.writeUInt32LE(data.length, 40);
  return Buffer.concat([hdr, data]);
}

function buildBundleZipWithPython(outZip, name = "Test Station FM") {
  const iconPng = path.join(path.dirname(outZip), "icon.png");
  const wav = path.join(path.dirname(outZip), "tone.wav");
  fs.writeFileSync(iconPng, solidRgbaPng(768));
  fs.writeFileSync(wav, sineWav(3));
  const code = [
    "import sys, json, zipfile, hashlib",
    "out, name, iconp, wavp = sys.argv[1:5]",
    "data = open(iconp, 'rb').read(); wav = open(wavp, 'rb').read()",
    "st = {'schema': 'six.radio.source/1', 'mode': 'add', 'stationId': 'st-real-1', 'name': name,",
    "      'nameLocales': {'russian': 'Тест FM'}, 'icon': 'icon.png',",
    "      'tracks': [{'id': 't1', 'title': 'Bridge Tone', 'artist': 'Unit Test', 'durationMs': 3000, 'path': 'audio/001.wav'}]}",
    "proj = {'schema': 'six.radio.project/1', 'keepOriginalLoudness': False, 'stations': [{'dir': 'stations/01'}]}",
    "with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as z:",
    "    z.writestr('project.json', json.dumps(proj))",
    "    z.writestr('stations/01/station.json', json.dumps(st))",
    "    z.writestr('stations/01/icon.png', data)",
    "    z.writestr('stations/01/audio/001.wav', wav)",
    "print('ok')",
  ].join("\n");
  const r = spawnSync(PYTHON, ["-c", code, outZip, name, iconPng, wav], {
    encoding: "utf8",
    windowsHide: true,
  });
  assert.equal(r.status, 0, r.stderr);
  return outZip;
}

// ---- Fake Python-side editor_build.py for fast deterministic CLI tests ------
function makeFakeToolsDir() {
  const dir = subdir("fake_tools");
  const script = [
    "import sys, os, json, time",
    "def opt(args, name):",
    "    return args[args.index(name) + 1] if name in args else None",
    "args = sys.argv[1:]",
    "cmd = args[0]",
    "logp = os.environ.get('FAKE_ARGV_LOG')",
    "if logp:",
    "    with open(logp, 'a', encoding='utf-8') as f: f.write(json.dumps({'cmd': cmd, 'args': args, 'stdin_tty': sys.stdin.isatty()}) + '\\n')",
    "if cmd == 'targets':",
    "    prof = opt(args, '--profile') or 'vodka'",
    "    if prof == 'custom' and not opt(args, '--custom-mods-dir'):",
    "        print(json.dumps({'ok': False, 'error': 'custom needs dir'})); sys.exit(2)",
    "    print(json.dumps({'ok': True, 'target': {'profile': prof, 'mods_dir': opt(args, '--custom-mods-dir') or 'C:/real-vodka-mods'}, 'rollback_available': False, 'game_running': False, 'defaults': {'base_staging': 'C:/fake/base', 'base_staging_exists': True}}))",
    "    sys.exit(0)",
    "if cmd == 'plan':",
    "    sys.stderr.write('[plan] проверка источников\\n[plan] step 2/2\\n')",
    "    sys.stderr.flush()",
    "    pins_file = opt(args, '--pins')",
    "    pins = json.load(open(pins_file, encoding='utf-8')) if pins_file else None",
    "    if '--keep-original-loudness' in args: sys.stderr.write('original loudness requested\\n'); sys.stderr.flush()",
    "    print(json.dumps({'ok': True, 'stage': 'plan', 'station_count': 1, 'track_count': 1, 'pins': pins or {'st1': {'t1': 5001}}, 'issues': []}))",
    "    sys.exit(0)",
    "if cmd == 'build':",
    "    out = opt(args, '--out')",
    "    sys.stderr.write('step 1/6: validate\\n'); sys.stderr.flush()",
    "    if opt(args, '--version') == '0.0.0':",
    "        sys.stderr.write('simulated failure\\n'); sys.stderr.flush()",
    "        print(json.dumps({'ok': False, 'stage': 'plan', 'error': 'simulated plan failure'})); sys.exit(1)",
    "    os.makedirs(out, exist_ok=False)",
    "    json.dump({'name': 'Fake Mod', 'version': opt(args, '--version') or '0.48.1', 'build': '1.0.2.1', 'files': ['a.txt']}, open(os.path.join(out, 'vicerpf-mod.json'), 'w'))",
    "    open(os.path.join(out, 'a.txt'), 'w').write('hello')",
    "    sys.stderr.write('published\\n'); sys.stderr.flush()",
    "    print(json.dumps({'ok': True, 'published': True, 'staging_dir': os.path.abspath(out), 'version': opt(args, '--version') or '0.48.1', 'mod_name': 'Fake Mod', 'mod_check': {'ok': True}, 'pins': {'st1': {'t1': 5001}}, 'warnings': []}))",
    "    sys.exit(0)",
    "if cmd == 'install':",
    "    delay = float(os.environ.get('FAKE_INSTALL_DELAY', '0'))",
    "    if delay: time.sleep(delay)",
    "    st = opt(args, '--staging')",
    "    if '--closed' not in args:",
    "        print(json.dumps({'ok': False, 'code': 'closed_required', 'error': '--closed missing'})); sys.exit(2)",
    "    if not st or not os.path.isfile(os.path.join(st, 'vicerpf-mod.json')):",
    "        print(json.dumps({'ok': False, 'error': 'staging missing'})); sys.exit(2)",
    "    print(json.dumps({'ok': True, 'version': '0.48.1', 'verify': {'ALL_PASS': True}, 'game_folder_untouched': True, 'loader_untouched': True, 'rollback': {'kind': 'uninstall'}, 'rollback_available': True}))",
    "    sys.exit(0)",
    "if cmd == 'rollback':",
    "    if '--closed' not in args:",
    "        print(json.dumps({'ok': False, 'code': 'closed_required', 'error': '--closed missing'})); sys.exit(2)",
    "    print(json.dumps({'ok': True, 'mode': 'uninstall', 'verify': {'ok': True}, 'game_folder_untouched': True, 'loader_untouched': True}))",
    "    sys.exit(0)",
    "print(json.dumps({'ok': False, 'error': 'unknown cmd'})); sys.exit(2)",
  ].join("\n");
  fs.writeFileSync(path.join(dir, "editor_build.py"), script, "utf8");
  return dir;
}

describe("bridge-core payload validation & safety gates", () => {
  test("install rejects unconfirmed closed without spawning anything", async () => {
    const fakeSpawn = () => {
      throw new Error("spawn must not be called");
    };
    const b = createBridge({ spawn: fakeSpawn, toolsDir: REAL_TOOLS_DIR, pythonPath: PYTHON || "python" });
    for (const val of [false, undefined, "true", 1, null]) {
      const r = await b.install({ jobId: "job_x_1", profile: "vodka", closedConfirmed: val });
      assert.equal(r.ok, false);
      assert.equal(r.code, "closed_required");
      assert.equal(r.exitCode, 2);
    }
    const rb = await b.rollback({ profile: "vodka", closedConfirmed: false });
    assert.equal(rb.ok, false);
    assert.equal(rb.code, "closed_required");
  });

  test("install refuses unknown / unverified jobIds and tampered staging manifests", async () => {
    const tools = makeFakeToolsDir();
    const b = createBridge({
      toolsDir: tools,
      pythonPath: PYTHON || "python",
      tmpRoot: subdir("tmp1"),
      buildsRoot: subdir("builds1"),
    });
    const unknown = await b.install({
      jobId: "job_nonexistent_1",
      profile: "vodka",
      closedConfirmed: true,
    });
    assert.equal(unknown.code, "unknown_job");

    // Seed a job whose verifiedOk=false (as a failed build would produce)
    const sdir = subdir("seed_staging");
    fs.writeFileSync(path.join(sdir, "vicerpf-mod.json"), JSON.stringify({ name: "M", version: "1.0.0", files: [] }));
    b.jobs.set("job_unverified_1", {
      jobId: "job_unverified_1",
      stagingDir: sdir,
      manifestSha256: "deadbeef",
      verifiedOk: false,
      state: "built",
    });
    const unv = await b.install({ jobId: "job_unverified_1", profile: "vodka", closedConfirmed: true });
    assert.equal(unv.code, "job_not_verified");

    // Seed a verifiedOk=true job, then change manifest on disk
    const crypto = require("node:crypto");
    const sha = crypto.createHash("sha256").update(fs.readFileSync(path.join(sdir, "vicerpf-mod.json"))).digest("hex");
    b.jobs.set("job_tamper_1", {
      jobId: "job_tamper_1",
      stagingDir: sdir,
      manifestSha256: sha,
      verifiedOk: true,
      state: "built",
    });
    fs.writeFileSync(path.join(sdir, "vicerpf-mod.json"), JSON.stringify({ name: "EVIL", version: "9.9.9", files: [] }));
    const tam = await b.install({ jobId: "job_tamper_1", profile: "vodka", closedConfirmed: true });
    assert.equal(tam.code, "staging_modified");
  });

  test("strict target/profile/layer rules and unknown keys rejected without spawning", async () => {
    let calls = 0;
    const b = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON || "python",
      spawn: () => {
        calls++;
        throw new Error("should not spawn");
      },
    });
    const badTargets = [
      { profile: "evil" },
      { profile: "custom" },
      { profile: "custom", customModsDir: "   " },
      { profile: "vodka", customModsDir: "C:/other" },
      { profile: "vodka", layer: "larp" },
      { profile: "vodka", layer: "bogus" },
      { profile: "vodka", extraUnknown: true },
      { profile: "custom", customModsDir: "C:/x", customModsDirBad: 1 },
    ];
    for (const p of badTargets) {
      const r = await b.targets(p);
      assert.equal(r.ok, false, JSON.stringify(p));
      assert.equal(r.code, "invalid_payload", JSON.stringify(p));
    }
    assert.equal(calls, 0);

    const badInstalls = [
      { jobId: "job_unknown_99", profile: "evil", closedConfirmed: true },
      { jobId: "job_unknown_99", profile: "custom", closedConfirmed: true },
      { jobId: "bad id with spaces", profile: "vodka", closedConfirmed: true },
      { jobId: "job_unknown_99", profile: "vodka", closedConfirmed: true, customModsDir: "C:/x" },
    ];
    for (const p of badInstalls) {
      const r = await b.install(p);
      assert.equal(r.ok, false, JSON.stringify(p));
    }
    assert.equal(b.activeTargets.size, 0, "no target locks may leak after validation errors");
  });

  test("plan bundle / pins / flags validation", async () => {
    const b = createBridge({ toolsDir: REAL_TOOLS_DIR, pythonPath: PYTHON || "python", maxBundleBytes: 1000 });
    const zip = minimalZipBuffer();
    const badPayloads = [
      null,
      [],
      { bundle: Buffer.from("not a zip at all ........") },
      { bundle: Buffer.from([1, 2, 3]) },
      { bundle: Buffer.alloc(2000, 1).map((v, i) => (i < 4 ? [0x50, 0x4b, 3, 4][i] : 0)) },
      { bundleBase64: "!!!not base64!!!" },
      { bundle: zip, evil: 1 },
      { bundle: zip, baseStaging: "bad\0path" },
      { bundle: zip, keepOriginalLoudness: "yes" },
      { bundle: zip, pins: "abc" },
      { bundle: zip, pins: { st: { t: -5 } } },
      { bundle: zip, pins: { st: { t: 999999 } } },
      { bundle: zip, pins: { st: { t: 1.5 } } },
      { bundle: zip, pins: JSON.parse('{"__proto__": {"t": 5000}}') },
      { bundle: zip, pins: JSON.parse('{"st": {"__proto__": 5000}}') },
      { bundle: zip, pins: { "bad\u0000id": { t: 5000 } } },
      { bundle: zip, requestId: "has spaces!" },
    ];
    for (const p of badPayloads) {
      const r = await b.plan(p);
      assert.equal(r.ok, false, "should reject " + JSON.stringify(p)?.slice(0, 120));
      assert.equal(r.code, "invalid_payload", JSON.stringify(r));
    }
  });

  test("build version format validated; iconFromUrl SSRF and scheme checks", async () => {
    const b = createBridge({ toolsDir: REAL_TOOLS_DIR, pythonPath: PYTHON || "python" });
    const bv = await b.build({ bundle: minimalZipBuffer(), version: "../../etc" });
    assert.equal(bv.code, "invalid_payload");

    const badUrls = ["file:///C:/Windows/win.ini", "ftp://example.com/a.png", "http://127.0.0.1/a.png", "http://localhost/a.png", "http://192.168.1.10/a.png", "http://10.0.0.2/a.png"];
    for (const u of badUrls) {
      const r = await b.iconFromUrl({ url: u });
      assert.equal(r.ok, false, u);
      assert.equal(r.code, "invalid_payload", u);
    }
  });
});

describe("bridge-core library() base-layer manifest", () => {
  function makeLibraryMod(manifest, icons = {}) {
    const modDir = subdir(`libmod_${Math.random().toString(36).slice(2, 8)}`);
    const toolsDir = path.join(modDir, "tools");
    fs.mkdirSync(toolsDir, { recursive: true });
    fs.writeFileSync(path.join(toolsDir, "editor_build.py"), "# stub for library()\n", "utf8");
    if (manifest !== undefined) {
      fs.writeFileSync(
        path.join(modDir, "editor_library.json"),
        typeof manifest === "string" ? manifest : JSON.stringify(manifest),
        "utf8"
      );
    }
    for (const [rel, buf] of Object.entries(icons)) {
      const p = path.join(modDir, rel);
      fs.mkdirSync(path.dirname(p), { recursive: true });
      fs.writeFileSync(p, buf);
    }
    return { modDir, toolsDir, homeDir: subdir("libhome") };
  }

  test("reads manifest, inlines icons and drops traversal / malformed entries", async () => {
    const { toolsDir, homeDir } = makeLibraryMod(
      {
        schema: "six.radio.library/1",
        base_layer: {
          name: "Base",
          version: "1.2.3",
          staging: "work/x",
          wheel_total: 26,
          wheel_proven_total: 26,
          stations: [
            {
              id: "a",
              name: "Alpha",
              hash: "0xA",
              label: "radio_alpha",
              wheel_pos: 24000,
              icon: "assets/a.png",
              tracks: [
                { title: "T1", artist: "A1", duration_ms: 1000, trackid: 1003, stream: "t1" },
                { title: "bad", artist: "x", duration_ms: 0, trackid: 1004, stream: "t2" },
                { title: "bad2", artist: "x", duration_ms: 1000, trackid: 1.5 },
              ],
            },
            { id: "b", name: "Beta", hash: "0xB", label: "radio_beta", wheel_pos: 25000, icon: "../outside.png", tracks: [] },
            { id: "c", name: "Gamma", icon: "assets/missing.png" },
            { id: "", name: "NoId" },
            null,
          ],
        },
      },
      { "assets/a.png": solidRgbaPng(64), "../outside.png": solidRgbaPng(64) }
    );
    const b = createBridge({
      toolsDir,
      homeDir,
      spawn: () => {
        throw new Error("library() must never spawn a process");
      },
    });
    const r = await b.library();
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.base_layer.version, "1.2.3");
    assert.equal(r.base_layer.wheel_total, 26);
    assert.equal(r.base_layer.stations.length, 3);
    const [a, beta, gamma] = r.base_layer.stations;
    assert.equal(a.name, "Alpha");
    assert.equal(a.tracks.length, 1);
    assert.equal(a.tracks[0].trackid, 1003);
    assert.match(a.icon, /^data:image\/png;base64,/);
    assert.ok(a.icon.length > 50);
    assert.equal(beta.icon, null, "path traversal icon must be ignored");
    assert.equal(gamma.icon, null, "missing icon must be ignored");
    assert.equal(gamma.tracks.length, 0);
  });

  test("missing or invalid manifests fail closed without throwing", async () => {
    const missing = makeLibraryMod(undefined);
    const r1 = await createBridge({ toolsDir: missing.toolsDir, homeDir: missing.homeDir }).library();
    assert.equal(r1.ok, false);
    assert.equal(r1.code, "library_not_found");
    assert.equal(r1.base_layer, null);

    const broken = makeLibraryMod("{not json");
    const r2 = await createBridge({ toolsDir: broken.toolsDir, homeDir: broken.homeDir }).library();
    assert.equal(r2.ok, false);
    assert.equal(r2.code, "library_not_found");

    const wrong = makeLibraryMod({ schema: "other/9", base_layer: { stations: [] } });
    const r3 = await createBridge({ toolsDir: wrong.toolsDir, homeDir: wrong.homeDir }).library();
    assert.equal(r3.ok, false);
    assert.equal(r3.code, "library_invalid");

    const emptyTools = subdir("lib_empty_tools");
    const r4 = await createBridge({ toolsDir: emptyTools, homeDir: subdir("libhome2") }).library();
    assert.equal(r4.ok, false);
    assert.equal(r4.code, "tools_not_found");
  });

  test("real repo editor_library.json is accepted (24 clean stock stations, nothing custom)", async () => {
    if (!fs.existsSync(path.join(REAL_TOOLS_DIR, "..", "editor_library.json"))) return;
    const b = createBridge({ toolsDir: REAL_TOOLS_DIR, homeDir: subdir("libhome_real") });
    const r = await b.library();
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.base_layer.version, "1.0.2");
    assert.equal(r.base_layer.wheel_total, 24);
    assert.equal(r.base_layer.wheel_proven_total, 27);
    assert.equal(r.base_layer.stations.length, 24);
    assert.deepEqual(r.base_layer.stations.map((s) => s.tracks.length), new Array(24).fill(0));
    const wheels = r.base_layer.stations.map((s) => s.wheel_pos);
    assert.deepEqual(wheels, [...wheels].sort((a, b2) => a - b2));
    const names = r.base_layer.stations.map((s) => s.name);
    for (const banned of ["POSHLAYA MOLLY", "MOBLAND", "KONCHELGA"]) assert.ok(!names.includes(banned), banned);
    assert.ok(names.includes("AfroBank FM"));
    const repoRoot = path.resolve(REAL_TOOLS_DIR, "..", "..", "..");
    const iconsExtracted = fs.existsSync(path.join(repoRoot, "work", "stock-icons"));
    for (const s of r.base_layer.stations) {
      if (iconsExtracted) {
        assert.match(s.icon, /^data:image\/png;base64,/, s.name);
        assert.ok(s.icon.length > 1000, s.name);
      } else {
        assert.equal(s.icon, null, "stock icons live in work/stock-icons (gitignored) or runtime assets");
      }
    }
  });
});

describe("bridge-core import (listImportCandidates / importLayerStations / awcPreview)", () => {
  const STUB_PY = [
    "import json, os, sys",
    "argv = sys.argv[1:]",
    "cmd = argv[0]",
    "def opt(name, default=None):",
    "    return argv[argv.index(name) + 1] if name in argv else default",
    "if cmd == 'list-import-candidates':",
    "    print(json.dumps({'ok': True, 'command': cmd, 'args': argv, 'candidates': [{'layer_dir': 'C:/x/layer', 'name': 'Konchelga FM native demo', 'version': '0.48.1', 'kind': 'vodka_package', 'modified': 1.5}]}))",
    "elif cmd == 'import-layer':",
    "    layer = opt('--layer'); store = opt('--store-dir'); stock = opt('--stock-staging')",
    "    print(json.dumps({'ok': True, 'command': cmd, 'layer_dir': layer, 'store_dir': store, 'stock_staging': stock, 'stations_found': 1, 'tracks_found': 1, 'stations': [{'sourceHash': '0xEC536D31', 'name': 'X', 'tracks': [{'title': 'T', 'artist': 'A', 'durationMs': 1234, 'awcRef': 'a' * 64}]}]}))",
    "elif cmd == 'awc-preview':",
    "    ref = opt('--awc-ref'); pdir = opt('--preview-dir')",
    "    mode = os.environ.get('SIX_TEST_PREVIEW_MODE', 'ok')",
    "    if mode == 'escape':",
    "        print(json.dumps({'ok': True, 'command': cmd, 'awcRef': ref, 'path': os.path.join(os.path.dirname(pdir), 'evil.opus'), 'bytes': 204}))",
    "    elif mode == 'wrongref':",
    "        os.makedirs(pdir, exist_ok=True)",
    "        out0 = os.path.join(pdir, ref + '.opus')",
    "        open(out0, 'wb').write(b'OggS' + bytes(200))",
    "        print(json.dumps({'ok': True, 'command': cmd, 'awcRef': 'b' * 64, 'path': out0, 'bytes': 204}))",
    "    elif mode == 'fail':",
    "        print(json.dumps({'ok': False, 'command': cmd, 'code': 'imported_awc_missing', 'exitCode': 2, 'error': 'imported AWC not found in local store: ' + ref}))",
    "    else:",
    "        os.makedirs(pdir, exist_ok=True)",
    "        out = os.path.join(pdir, ref + '.opus')",
    "        open(out, 'wb').write(b'OggS' + bytes(200))",
    "        print(json.dumps({'ok': True, 'command': cmd, 'awcRef': ref, 'path': out, 'bytes': 204, 'cache_hit': False}))",
  ].join("\n");
  function makeStubEnv(tag) {
    const toolsDir = path.join(subdir(`impstub_${tag}`), "tools");
    fs.mkdirSync(toolsDir, { recursive: true });
    fs.writeFileSync(path.join(toolsDir, "editor_build.py"), STUB_PY, "utf8");
    return { toolsDir, homeDir: subdir(`imphome_${tag}`) };
  }
  const REF = "a".repeat(64);

  test("listImportCandidates validates payload and forwards --limit/--stock-staging", async () => {
    const { toolsDir, homeDir } = makeStubEnv("list");
    const b = createBridge({ toolsDir, homeDir, pythonPath: PYTHON || "python" });
    const r = await b.listImportCandidates({ limit: 5 });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.candidates.length, 1);
    assert.equal(r.candidates[0].name, "Konchelga FM native demo");
    assert.equal(r.candidates[0].kind, "vodka_package");
    for (const bad of [{ limit: 0 }, { limit: 51 }, { limit: 1.5 }, { limit: "5" }, { nope: 1 }]) {
      const x = await b.listImportCandidates(bad);
      assert.equal(x.ok, false, JSON.stringify(bad));
      assert.equal(x.code, "invalid_payload", JSON.stringify(bad));
    }
  });

  test("importLayerStations refuses overlaps/relative paths and forwards the local layer + store", async () => {
    const { toolsDir, homeDir } = makeStubEnv("imp");
    const b = createBridge({ toolsDir, homeDir, pythonPath: PYTHON || "python" });
    const storeDir = path.join(homeDir, "state", "imported-awc");
    const layer = subdir("imp_layer_ok");
    for (const bad of [
      { layerDir: "relative/layer" },
      { layerDir: "" },
      { layerDir: layer, extra: 1 },
      {},
      null,
    ]) {
      const x = await b.importLayerStations(bad);
      assert.equal(x.ok, false, JSON.stringify(bad));
      assert.equal(x.code, "invalid_payload", JSON.stringify(bad));
    }
    const overlap = await b.importLayerStations({ layerDir: path.join(storeDir, "nested") });
    assert.equal(overlap.ok, false);
    assert.equal(overlap.code, "invalid_payload");
    assert.match(overlap.error, /overlap/);
    const r = await b.importLayerStations({ layerDir: layer });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.layer_dir, path.resolve(layer));
    assert.equal(r.store_dir, path.resolve(storeDir));
    assert.equal(r.stations[0].tracks[0].awcRef, REF);
    assert.equal(r.stations_found, 1);
  });

  test("awcPreview validates awcRef, returns base64 audio from its own cache dir and fails closed", async () => {
    const { toolsDir, homeDir } = makeStubEnv("prev");
    const mk = (envExtra = {}) =>
      createBridge({ toolsDir, homeDir, pythonPath: PYTHON || "python", env: { ...process.env, ...envExtra } });
    const b = mk();
    for (const bad of [{ awcRef: "xyz" }, { awcRef: REF.toUpperCase() }, { awcRef: REF.slice(1) }, { awcRef: REF, x: 1 }, {}]) {
      const x = await b.awcPreview(bad);
      assert.equal(x.ok, false, JSON.stringify(bad));
      assert.equal(x.code, "invalid_payload", JSON.stringify(bad));
    }
    const r = await b.awcPreview({ awcRef: REF });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.mime, "audio/ogg");
    assert.equal(r.bytes, 204);
    assert.equal(r.awcRef, REF);
    assert.equal(r.preview_root, path.resolve(path.join(homeDir, "cache", "preview")));
    assert.equal(Buffer.from(r.dataBase64, "base64").length, 204);
    assert.equal(Buffer.from(r.dataBase64, "base64").subarray(0, 4).toString("ascii"), "OggS");

    const esc = await mk({ SIX_TEST_PREVIEW_MODE: "escape" }).awcPreview({ awcRef: REF });
    assert.equal(esc.ok, false);
    assert.equal(esc.code, "preview_unsafe");
    const wrong = await mk({ SIX_TEST_PREVIEW_MODE: "wrongref" }).awcPreview({ awcRef: REF });
    assert.equal(wrong.ok, false);
    assert.equal(wrong.code, "preview_unsafe");
    const fail = await mk({ SIX_TEST_PREVIEW_MODE: "fail" }).awcPreview({ awcRef: REF });
    assert.equal(fail.ok, false);
    assert.match(fail.error, /not found in local store/);
  });
});

describe("bridge-core setup() / checkSetup() / bridge-config.json (first-run folders, no SIX MOD MASTER)", () => {
  function makeFakeEnv(rootName) {
    const root = subdir(rootName);
    const toolsDir = path.join(root, "legacy_tools");
    const staging = path.join(root, "legacy_staging");
    const vicerpf = path.join(root, "legacy_vicerpf", "vicerpf.exe");
    const vodka = path.join(root, "VODKA");
    const mods = path.join(vodka, "mods");
    const game = path.join(root, "jeff_alpha_project");
    const ffmpegDir = path.join(root, "ffmpeg", "bin");
    const runtimeDir = path.join(root, "runtime");
    const emptyRuntime = path.join(root, "empty_runtime");
    fs.mkdirSync(toolsDir, { recursive: true });
    fs.writeFileSync(path.join(toolsDir, "editor_build.py"), "# stub\n", "utf8");
    fs.mkdirSync(staging, { recursive: true });
    fs.writeFileSync(path.join(staging, "vicerpf-mod.json"), "{}", "utf8");
    fs.mkdirSync(path.dirname(vicerpf), { recursive: true });
    fs.writeFileSync(vicerpf, "MZ", "utf8");
    fs.mkdirSync(path.join(mods, "rpf"), { recursive: true });
    fs.writeFileSync(path.join(mods, "vicerpf_mods.dll"), "MZ", "utf8");
    fs.writeFileSync(path.join(vodka, "vodka-launcher.exe"), "MZ", "utf8");
    fs.mkdirSync(game, { recursive: true });
    fs.writeFileSync(path.join(game, "game_scarlett_master.exe"), "MZ", "utf8");
    fs.mkdirSync(ffmpegDir, { recursive: true });
    fs.writeFileSync(path.join(ffmpegDir, "ffmpeg.exe"), "MZ", "utf8");
    fs.writeFileSync(path.join(ffmpegDir, "ffprobe.exe"), "MZ", "utf8");
    const namesFile = path.join(root, "vicerpf-data", "names.txt");
    fs.mkdirSync(path.dirname(namesFile), { recursive: true });
    fs.writeFileSync(namesFile, "radiostationmetadata.zmt\n", "utf8");
    // Bundled runtime layout (tools/ + base-layer/ + vicerpf/ inside resources/runtime)
    fs.mkdirSync(path.join(runtimeDir, "tools"), { recursive: true });
    fs.writeFileSync(path.join(runtimeDir, "tools", "editor_build.py"), "# bundled stub\n", "utf8");
    fs.mkdirSync(path.join(runtimeDir, "base-layer"), { recursive: true });
    fs.writeFileSync(path.join(runtimeDir, "base-layer", "vicerpf-mod.json"), "{}", "utf8");
    fs.mkdirSync(path.join(runtimeDir, "vicerpf"), { recursive: true });
    fs.writeFileSync(path.join(runtimeDir, "vicerpf", "vicerpf.exe"), "MZ", "utf8");
    fs.mkdirSync(emptyRuntime, { recursive: true });
    return { root, toolsDir, staging, vicerpf, vodka, mods, game, ffmpegDir, namesFile, runtimeDir, emptyRuntime };
  }

  test("repoDir is completely gone from setup keys, fields and detection; bundled runtime is self-sufficient", async () => {
    const fx = makeFakeEnv("setup_bundled_only");
    const home = subdir("setup_bundled_only_home");
    const b = createBridge({
      homeDir: home,
      runtimeDir: fx.runtimeDir,
      env: { PATH: "", USERPROFILE: subdir("empty_up"), LOCALAPPDATA: subdir("empty_la") },
      searchRoots: [],
    });
    assert.equal(b.resolveToolsDir(), path.join(fx.runtimeDir, "tools"));
    const r1 = await b.checkSetup({ repoDir: "C:\\somewhere" });
    assert.equal(r1.ok, false);
    assert.equal(r1.code, "invalid_payload");
    const r2 = await b.saveSetup({ repoDir: "C:\\somewhere" });
    assert.equal(r2.ok, false);
    assert.equal(r2.code, "invalid_payload");
    assert.equal(fs.existsSync(path.join(home, "bridge-config.json")), false);

    const rep = await b.setup();
    assert.equal(rep.ok, true);
    assert.equal(rep.setupDone, false, "new user has not completed setup yet");
    assert.equal(rep.configured, false);
    assert.equal("repoDir" in rep.fields, false);
    assert.equal("repoDir" in rep.detected, false);
    assert.equal(rep.fields.tools.ok, true);
    assert.equal(rep.fields.baseStaging.ok, true);
    assert.equal(rep.fields.vicerpf.ok, true);
  });

  test("BOM-prefixed legacy bridge-config.json is honored (no repoDir needed for tools)", async () => {
    const fx = makeFakeEnv("setup_bom");
    const home = subdir("setup_bom_home");
    const cfg = {
      pythonPath: PYTHON || "python",
      toolsDir: fx.toolsDir,
      repoDir: "C:\\definitely\\not\\needed\\SIX MOD MASTER",
      vodkaDir: fx.vodka,
      gameDir: fx.game,
      ffmpegDir: fx.ffmpegDir,
      namesFile: fx.namesFile,
      baseStaging: fx.staging,
      vicerpfPath: fx.vicerpf,
    };
    fs.writeFileSync(path.join(home, "bridge-config.json"), "\uFEFF" + JSON.stringify(cfg, null, 2), "utf8");
    const b = createBridge({ homeDir: home, runtimeDir: fx.emptyRuntime, env: { PATH: process.env.PATH || "" }, searchRoots: [] });
    assert.equal(b.resolveToolsDir(), fx.toolsDir);
    const inf = await b.info();
    assert.equal(inf.toolsReady, true, JSON.stringify(inf));
    const rep = await b.setup();
    assert.equal(rep.ok, true, JSON.stringify(rep));
    assert.equal(rep.configured, true);
    assert.equal(rep.setupDone, false);
    assert.equal(rep.ready, true, JSON.stringify(rep.missing));
    assert.deepEqual(rep.missing, []);
    assert.equal(rep.configError, null);
    assert.equal("repoDir" in rep.fields, false);
    for (const k of ["baseStaging", "vicerpf", "tools", "vodkaDir", "gameDir", "python", "ffmpeg", "names"]) {
      assert.equal(rep.fields[k].ok, true, `${k}: ${JSON.stringify(rep.fields[k])}`);
    }
    assert.equal(rep.fields.names.path, path.resolve(fx.namesFile));
    assert.equal(rep.fields.vodkaDir.rpf, true);
    assert.equal(rep.fields.vodkaDir.loader, true);
    // fields.value and ok always describe the same input (screenshot desync regression)
    assert.equal(rep.fields.vodkaDir.value, fx.vodka);
    assert.equal(rep.fields.gameDir.value, fx.game);
  });

  test("checkSetup() validates typed draft live without writing config; VODKA\\mods and game .exe accepted", async () => {
    const fx = makeFakeEnv("setup_live_draft");
    const home = subdir("setup_live_home");
    // Pre-seed stale saved config: draft check must NOT confuse saved paths with typed paths
    fs.writeFileSync(
      path.join(home, "bridge-config.json"),
      JSON.stringify({ vodkaDir: "C:\\stale\\VODKA", gameDir: "C:\\stale\\game", setupDone: true }),
      "utf8"
    );
    const b = createBridge({
      homeDir: home,
      runtimeDir: fx.runtimeDir,
      env: { PATH: process.env.PATH || "" },
      searchRoots: [],
    });
    const before = fs.readFileSync(path.join(home, "bridge-config.json"), "utf8");

    // User cleared fields or typed wrong paths -> draft is checked verbatim (not replaced by saved/auto paths)
    const bad = await b.checkSetup({
      vodkaDir: "",
      gameDir: "C:\\no\\such\\game",
      pythonPath: "C:\\no\\such\\python.exe",
      ffmpegDir: "C:\\no\\such\\ffmpeg",
      namesFile: "C:\\no\\such\\names.txt",
    });
    assert.equal(bad.ok, true);
    assert.equal(bad.ready, false);
    for (const m of ["vodkaDir", "gameDir", "python", "ffmpeg", "names"]) {
      assert.ok(bad.missing.includes(m), `expected ${m} missing: ${JSON.stringify(bad.missing)}`);
    }
    assert.equal(bad.fields.vodkaDir.value, "");
    assert.equal(bad.fields.vodkaDir.ok, false);

    // User picks VODKA\mods and the game .exe directly -> normalized and green
    const good = await b.checkSetup({
      vodkaDir: path.join(fx.vodka, "mods"),
      gameDir: path.join(fx.game, "game_scarlett_master.exe"),
      pythonPath: PYTHON || "python",
      ffmpegDir: fx.ffmpegDir,
      namesFile: fx.namesFile,
    });
    assert.equal(good.ready, true, JSON.stringify(good.missing));
    assert.equal(good.fields.vodkaDir.resolvedDir, path.resolve(fx.vodka));
    assert.equal(good.fields.vodkaDir.ok, true);
    assert.equal(good.fields.gameDir.resolvedDir, path.resolve(fx.game));
    assert.equal(good.fields.gameDir.ok, true);
    assert.equal(fs.readFileSync(path.join(home, "bridge-config.json"), "utf8"), before, "checkSetup must never write config");
  });

  test("VODKA folder without mods/rpf or loader is still ok (mods/rpf auto-created, loader is warning + button)", async () => {
    const fx = makeFakeEnv("setup_vodka_no_rpf");
    const bareVodka = path.join(fx.root, "FreshVodka");
    fs.mkdirSync(path.join(bareVodka, "mods"), { recursive: true }); // no rpf/, no vicerpf_mods.dll, no launcher exe
    const bareVodka2 = path.join(fx.root, "FreshVodkaLauncherOnly");
    fs.mkdirSync(bareVodka2, { recursive: true }); // no mods/ at all yet
    fs.writeFileSync(path.join(bareVodka2, "vodka-launcher.exe"), "MZ", "utf8");
    const home = subdir("setup_vodka_home");
    const b = createBridge({ homeDir: home, runtimeDir: fx.runtimeDir, env: { PATH: process.env.PATH || "" }, searchRoots: [] });
    for (const v of [bareVodka, bareVodka2]) {
      const r = await b.checkSetup({
        vodkaDir: v,
        gameDir: fx.game,
        pythonPath: PYTHON || "python",
        ffmpegDir: fx.ffmpegDir,
        namesFile: fx.namesFile,
      });
      assert.equal(r.fields.vodkaDir.ok, true, JSON.stringify(r.fields.vodkaDir));
      assert.equal(r.fields.vodkaDir.rpf, false);
      assert.equal(r.fields.vodkaDir.loader, false);
      assert.equal(r.missing.includes("vodkaDir"), false);
      assert.equal(r.missing.includes("loader"), false);
      assert.ok(r.warnings.includes("loader"));
      assert.equal(r.ready, true, "missing loader is a warning, not a hard blocker");
    }
  });

  test("saveSetup() normalizes paths, persists setupDone, writes UTF-8 without BOM and drops legacy repoDir", async () => {
    const fx = makeFakeEnv("setup_roundtrip");
    const home = subdir("setup_rt_home");
    fs.writeFileSync(
      path.join(home, "bridge-config.json"),
      "\uFEFF" + JSON.stringify({ repoDir: "C:\\legacy\\SIX MOD MASTER", toolsDir: fx.toolsDir, setupDone: false }),
      "utf8"
    );
    const b = createBridge({ homeDir: home, runtimeDir: fx.emptyRuntime, env: { PATH: process.env.PATH || "" }, searchRoots: [] });

    const saved = await b.saveSetup({
      vodkaDir: path.join(fx.vodka, "mods"),
      gameDir: path.join(fx.game, "game_scarlett_master.exe"),
      ffmpegDir: path.join(fx.ffmpegDir, "ffmpeg.exe"), // pointing at exe also accepted
      namesFile: fx.namesFile,
      pythonPath: PYTHON || "python",
      baseStaging: fx.staging,
      vicerpfPath: fx.vicerpf,
      setupDone: true,
    });
    assert.equal(saved.ok, true, JSON.stringify(saved));
    assert.equal(saved.saved, true);
    assert.equal(saved.setupDone, true);
    assert.equal(saved.ready, true, JSON.stringify(saved.missing));
    const rawBuf = fs.readFileSync(path.join(home, "bridge-config.json"));
    assert.notEqual(rawBuf[0], 0xef, "config must not start with a UTF-8 BOM");
    const onDisk = JSON.parse(rawBuf.toString("utf8"));
    assert.equal("repoDir" in onDisk, false, "legacy repoDir must be dropped on save");
    assert.equal(onDisk.toolsDir, fx.toolsDir, "legacy toolsDir preserved if present");
    assert.equal(onDisk.vodkaDir, path.resolve(fx.vodka));
    assert.equal(onDisk.gameDir, path.resolve(fx.game));
    assert.equal(onDisk.ffmpegDir, path.resolve(fx.ffmpegDir));
    assert.equal(onDisk.namesFile, path.resolve(fx.namesFile));
    assert.equal(onDisk.setupDone, true);

    // fresh bridge instance (new app launch) sees setupDone=true and never re-opens wizard automatically
    const b2 = createBridge({
      homeDir: home,
      runtimeDir: fx.emptyRuntime,
      env: { PATH: process.env.PATH || "" },
      searchRoots: [],
    });
    assert.equal(b2.resolveToolsDir(), path.resolve(fx.toolsDir));
    const again = await b2.setup();
    assert.equal(again.setupDone, true);
    assert.equal(again.ready, true);
    assert.deepEqual(again.missing, []);

    // clearing a saved folder removes it from config; setup() (no draft) re-applies auto-detect for unset values
    const cleared = await b2.saveSetup({ vodkaDir: "" });
    assert.equal(cleared.ok, true);
    assert.equal(cleared.setupDone, true);
    assert.equal(JSON.parse(fs.readFileSync(path.join(home, "bridge-config.json"), "utf8")).vodkaDir, undefined);
    assert.equal(cleared.fields.vodkaDir.value, cleared.detected.vodkaDir || "");
    assert.equal(cleared.fields.vodkaDir.ok, Boolean(cleared.detected.vodkaDir));
    // but a live draft with explicitly empty vodkaDir is checked verbatim and fails
    const liveEmpty = await b2.checkSetup({ vodkaDir: "" });
    assert.equal(liveEmpty.ready, false);
    assert.ok(liveEmpty.missing.includes("vodkaDir"));

    // strict payload: unknown keys rejected, nothing written
    const bad = await b2.saveSetup({ evil: "x" });
    assert.equal(bad.ok, false);
    assert.equal(bad.code, "invalid_payload");
  });

  test("legacy upgrade: setup() merges auto-detected VODKA/game into empty inputs and ok always matches value", async () => {
    const fx = makeFakeEnv("setup_upgrade");
    const home = subdir("setup_upgrade_home");
    fs.writeFileSync(
      path.join(home, "bridge-config.json"),
      "\uFEFF" + JSON.stringify({
        pythonPath: PYTHON || "python",
        toolsDir: fx.toolsDir,
        ffmpegDir: fx.ffmpegDir,
        namesFile: fx.namesFile,
      }),
      "utf8"
    );
    const b = createBridge({
      homeDir: home,
      runtimeDir: fx.runtimeDir,
      env: { PATH: process.env.PATH || "", USERPROFILE: subdir("up_profile") },
      searchRoots: [fx.vodka, fx.game],
    });
    const rep = await b.setup();
    assert.equal(rep.ok, true, JSON.stringify(rep));
    assert.equal(rep.setupDone, false);
    assert.equal("repoDir" in rep.fields, false);
    assert.equal("repoDir" in rep.detected, false);
    // Auto-detected VODKA & game are surfaced in value AND checked by the same value
    assert.equal(rep.fields.vodkaDir.value, rep.detected.vodkaDir || rep.fields.vodkaDir.value);
    assert.equal(rep.fields.vodkaDir.ok, true);
    assert.equal(rep.fields.gameDir.ok, true);
    assert.equal(rep.ready, true, JSON.stringify(rep.missing));
    const saved = await b.saveSetup({
      vodkaDir: rep.fields.vodkaDir.value,
      gameDir: rep.fields.gameDir.value,
      ffmpegDir: rep.fields.ffmpeg.value || fx.ffmpegDir,
      namesFile: rep.fields.names.value || fx.namesFile,
      pythonPath: PYTHON || "python",
      setupDone: true,
    });
    assert.equal(saved.ready, true, JSON.stringify(saved.missing));
    assert.equal(saved.setupDone, true);
  });

  test("config folders reach the spawned Python via SIX_* env (no repo needed); explicit env wins; cwd is user data dir", async () => {
    const fx = makeFakeEnv("setup_env");
    const home = subdir("setup_env_home");
    const b = createBridge({
      homeDir: home,
      toolsDir: fx.toolsDir,
      runtimeDir: fx.emptyRuntime,
      env: { PATH: process.env.PATH || "" },
      searchRoots: [],
      pythonPath: PYTHON || "python",
    });
    await b.saveSetup({
      vodkaDir: fx.vodka,
      gameDir: fx.game,
      ffmpegDir: fx.ffmpegDir,
      namesFile: fx.namesFile,
      baseStaging: fx.staging,
      vicerpfPath: fx.vicerpf,
      pythonPath: PYTHON || "python",
      setupDone: true,
    });
    let capturedEnv = null;
    let capturedCwd = null;
    const spawnCapture = (_cmd, _args, opts) => {
      capturedEnv = opts.env;
      capturedCwd = opts.cwd;
      const child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.pid = 1;
      child.killed = false;
      child.kill = () => {};
      setImmediate(() => {
        child.stdout.end(JSON.stringify({ ok: true }));
        child.emit("close", 0);
      });
      return child;
    };
    const b2 = createBridge({
      homeDir: home,
      toolsDir: fx.toolsDir,
      runtimeDir: fx.emptyRuntime,
      env: { PATH: process.env.PATH || "", SIX_GAME_DIR: "D:\\override\\game" },
      searchRoots: [],
      pythonPath: PYTHON || "python",
      spawn: spawnCapture,
    });
    const r = await b2.plan({ bundle: minimalZipBuffer() });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.ok(capturedEnv);
    assert.equal(capturedEnv.SIX_GAME_DIR, "D:\\override\\game", "explicit env must win over config");
    assert.equal(capturedEnv.SIX_VODKA_MODS, path.join(path.resolve(fx.vodka), "mods"));
    assert.equal(capturedEnv.SIX_BASE_STAGING, path.resolve(fx.staging));
    assert.equal(capturedEnv.SIX_VICERPF, path.resolve(fx.vicerpf));
    assert.equal(capturedEnv.SIX_FFMPEG, path.join(path.resolve(fx.ffmpegDir), "ffmpeg.exe"));
    assert.equal(capturedEnv.SIX_FFPROBE, path.join(path.resolve(fx.ffmpegDir), "ffprobe.exe"));
    assert.equal(capturedEnv.SIX_VICERPF_NAMES, path.resolve(fx.namesFile));
    assert.equal(capturedEnv.SIX_EDITOR_HOME, path.resolve(home));
    assert.equal(capturedCwd, path.resolve(home), "cwd is writable user home, never read-only install tools dir");
  });
});

describe("bridge-core subprocess behavior with mocked child", () => {
  function mockChildFactory(behavior) {
    return (_cmd, _args, _opts) => {
      const child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.pid = 424242;
      child.killed = false;
      child.kill = () => {
        child.killed = true;
        setImmediate(() => child.emit("close", null));
      };
      behavior(child);
      return child;
    };
  }

  test("streams UTF-8 stderr progress (split multibyte) and parses final JSON", async () => {
    const events = [];
    const b = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON || "python",
      onEvent: (e) => events.push(e),
      spawn: mockChildFactory((child) => {
        setImmediate(() => {
          const s = Buffer.from("[progress] проверка кириллицы\n[progress] готово\n", "utf8");
          // split right in the middle of a Cyrillic 2-byte sequence
          child.stderr.write(s.subarray(0, 11));
          child.stderr.write(s.subarray(11, 13));
          child.stderr.write(s.subarray(13));
          child.stderr.end();
          child.stdout.end(JSON.stringify({ ok: true, value: 42 }));
          child.emit("close", 0);
        });
      }),
    });
    const r = await b.plan({ bundle: minimalZipBuffer() });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.value, 42);
    const lines = events.filter((e) => e.type === "log").map((e) => e.line);
    assert.ok(lines.some((l) => l.includes("проверка кириллицы")), JSON.stringify(lines));
    assert.ok(lines.some((l) => l.includes("готово")));
  });

  test("non-JSON stdout and non-zero exit surface structured failure without throwing", async () => {
    const b = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON || "python",
      spawn: mockChildFactory((child) => {
        setImmediate(() => {
          child.stderr.end("Traceback (most recent call last): boom");
          child.stdout.end("Traceback garbage not json");
          child.emit("close", 1);
        });
      }),
    });
    const r = await b.plan({ bundle: minimalZipBuffer() });
    assert.equal(r.ok, false);
    assert.equal(r.exitCode, 1);
    assert.ok(r.stderrTail.includes("boom"));
  });

  test("timeout kills child and reports code=timeout; cancel reports code=cancelled", async () => {
    const spawnHang = mockChildFactory(() => {
      // never closes on its own; killed via child.kill()
    });
    const b = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON || "python",
      spawn: spawnHang,
      timeouts: { plan: 250 },
    });
    const rt = await b.plan({ bundle: minimalZipBuffer() });
    assert.equal(rt.ok, false);
    assert.equal(rt.code, "timeout");

    const b2 = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON || "python",
      spawn: spawnHang,
      timeouts: { plan: 10000 },
    });
    const pending = b2.plan({ bundle: minimalZipBuffer(), requestId: "req_cancel_me" });
    await new Promise((r) => setTimeout(r, 80));
    const cr = await b2.cancel({ requestId: "req_cancel_me" });
    assert.equal(cr.ok, true);
    assert.ok(cr.cancelledProcesses >= 1);
    const rc = await pending;
    assert.equal(rc.ok, false);
    assert.equal(rc.code, "cancelled");
  });

  test("iconFromUrl fetches allowed image bytes and rejects non-images", async () => {
    const png = solidRgbaPng(16);
    const b = createBridge({
      fetch: async () => ({
        ok: true,
        status: 200,
        url: "https://example.com/icon.png",
        headers: { get: () => "image/png" },
        arrayBuffer: async () => png.buffer.slice(png.byteOffset, png.byteOffset + png.byteLength),
      }),
    });
    const r = await b.iconFromUrl({ url: "https://example.com/icon.png" });
    assert.equal(r.ok, true);
    assert.equal(r.bytes.length, png.length);
    assert.equal(Buffer.compare(Buffer.from(r.bytes), png), 0);

    const bBad = createBridge({
      fetch: async () => ({
        ok: true,
        status: 200,
        url: "https://example.com/page.html",
        headers: { get: () => "text/html" },
        arrayBuffer: async () => new TextEncoder().encode("<html>not an image at all</html>").buffer,
      }),
    });
    const rb = await bBad.iconFromUrl({ url: "https://example.com/page.html" });
    assert.equal(rb.ok, false);
    assert.equal(rb.code, "not_an_image");
  });
});

describe("bridge-core real Python integration (isolated fake CLI + real plan)", () => {
  test("full lifecycle targets -> status -> plan -> build -> install -> rollback with fake CLI", async () => {
    assert.ok(PYTHON, "Python 3.10+ required for integration tests");
    const fakeTools = makeFakeToolsDir();
    const tmpRoot = subdir("it_tmp");
    const buildsRoot = subdir("it_builds");
    const argvLog = path.join(subdir("logs"), "argv.jsonl");
    const events = [];
    const b = createBridge({
      toolsDir: fakeTools,
      pythonPath: PYTHON,
      tmpRoot,
      buildsRoot,
      env: { ...process.env, FAKE_ARGV_LOG: argvLog, FAKE_INSTALL_DELAY: "0.7" },
      onEvent: (e) => events.push(e),
    });

    const info = await b.info();
    assert.equal(info.toolsReady, true);
    assert.equal(info.pythonReady, true);

    const tg = await b.targets();
    assert.equal(tg.ok, true);
    assert.equal(tg.target.profile, "vodka");

    const st = await b.status({ customModsDir: path.join(TEST_ROOT, "fake_mods") });
    assert.equal(st.ok, true, JSON.stringify(st));
    assert.equal(st.statuses.vodka.target.profile, "vodka");
    assert.equal(st.statuses.custom.target.profile, "custom");
    assert.ok(st.defaults.base_staging);

    const pl = await b.plan({
      bundle: minimalZipBuffer(),
      pins: { st1: { t1: 5001 } },
      keepOriginalLoudness: true,
    });
    assert.equal(pl.ok, true, JSON.stringify(pl));
    assert.deepEqual(pl.pins, { st1: { t1: 5001 } });
    assert.ok(events.some((e) => e.type === "log" && e.line.includes("проверка источников")));

    // Failed build never produces an installable job
    const bf = await b.build({ bundle: minimalZipBuffer(), version: "0.0.0" });
    assert.equal(bf.ok, false);
    assert.equal(bf.verifiedOk, false);
    assert.equal(bf.canInstall, false);

    const build = await b.build({ bundle: minimalZipBuffer(), pins: { st1: { t1: 5001 } } });
    assert.equal(build.ok, true, JSON.stringify(build));
    assert.equal(build.verifiedOk, true);
    assert.equal(build.canInstall, true);
    assert.ok(build.jobId.startsWith("job_"));
    assert.ok(fs.existsSync(path.join(build.stagingDir, "vicerpf-mod.json")));

    // Concurrent install on the same target is refused with target_busy
    const inst1Promise = b.install({
      jobId: build.jobId,
      profile: "custom",
      customModsDir: path.join(TEST_ROOT, "fake_mods"),
      closedConfirmed: true,
    });
    await new Promise((r) => setTimeout(r, 200));
    const inst2 = await b.install({
      jobId: build.jobId,
      profile: "custom",
      customModsDir: path.join(TEST_ROOT, "fake_mods"),
      closedConfirmed: true,
    });
    assert.equal(inst2.ok, false);
    assert.equal(inst2.code, "target_busy");
    const inst1 = await inst1Promise;
    assert.equal(inst1.ok, true, JSON.stringify(inst1));
    assert.equal(inst1.installedVerified, true);
    assert.equal(inst1.allPass, true);

    const rb = await b.rollback({
      profile: "custom",
      customModsDir: path.join(TEST_ROOT, "fake_mods"),
      closedConfirmed: true,
    });
    assert.equal(rb.ok, true);
    assert.equal(rb.rolledBack, true);

    // Verify exact argv flags forwarded to Python install/rollback
    const lines = fs.readFileSync(argvLog, "utf8").trim().split("\n").map((l) => JSON.parse(l));
    const instLines = lines.filter((l) => l.cmd === "install");
    assert.equal(instLines.length, 1, "second concurrent install must never spawn Python");
    const iargs = instLines[0].args;
    assert.ok(iargs.includes("--closed"));
    assert.ok(iargs.includes("--staging") && iargs[iargs.indexOf("--staging") + 1] === build.stagingDir);
    assert.ok(iargs.includes("--custom-mods-dir") && iargs[iargs.indexOf("--custom-mods-dir") + 1] === path.join(TEST_ROOT, "fake_mods"));

    // Temp bundle dirs cleaned up (no six-build-* / six-plan-* left)
    assert.equal(fs.readdirSync(tmpRoot).filter((n) => n.startsWith("six-")).length, 0);
  });

  test("real editor_build.py plan accepts bridge-generated project bundle and produces pins", async (t) => {
    assert.ok(PYTHON, "Python 3.10+ required");
    assert.ok(fs.existsSync(path.join(REAL_TOOLS_DIR, "editor_build.py")));
    const isCleanStock = (p) => {
      try {
        const m = JSON.parse(fs.readFileSync(path.join(p, "vicerpf-mod.json"), "utf8").replace(/^\uFEFF/, ""));
        return m && m.version !== "0.47.0";
      } catch {
        return false;
      }
    };
    const realBase = [
      path.join(__dirname, "build-resources", "runtime", "base-layer"),
      path.join(REPO_ROOT, "work", "base-layer-stock"),
    ].find((p) => fs.existsSync(path.join(p, "vicerpf-mod.json")) && isCleanStock(p));
    if (!realBase) {
      t.skip("clean stock base layer not prepared locally (build-resources/runtime/base-layer or work/base-layer-stock)");
      return;
    }
    const dir = subdir("real_plan");
    const zipPath = path.join(dir, "bundle.zip");
    buildBundleZipWithPython(zipPath, "Bridge Test FM");
    const bundle = fs.readFileSync(zipPath);

    const b = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: PYTHON,
      tmpRoot: subdir("real_plan_tmp"),
      buildsRoot: subdir("real_plan_builds"),
    });
    const r = await b.plan({ bundle, deep: true });
    assert.equal(r.ok, true, JSON.stringify(r).slice(0, 1500));
    assert.equal(r.station_count, 1);
    assert.equal(r.track_count, 1);
    assert.ok(r.pins && r.pins["st-real-1"] && typeof r.pins["st-real-1"]["t1"] === "number", JSON.stringify(r.pins));
    assert.equal(r.pins["st-real-1"]["t1"], 1003, "clean stock base: first free trackid is 1003");
    const tracks = r.project.stations[0].identity.tracks;
    assert.equal(tracks.length, 1);
    assert.equal(r.project.stations[0].nameLocales.russian, "Тест FM");

    // Invalid bundle (bad schema) fails cleanly with ok=false and structured issues, not an exception
    const badDir = subdir("real_plan_bad");
    const badZip = path.join(badDir, "bad.zip");
    const code = "import sys, zipfile\nwith zipfile.ZipFile(sys.argv[1], 'w') as z:\n    z.writestr('hello.txt', 'hi')\n";
    const rr = spawnSync(PYTHON, ["-c", code, badZip], { encoding: "utf8", windowsHide: true });
    assert.equal(rr.status, 0);
    const bad = await b.plan({ bundle: fs.readFileSync(badZip) });
    assert.equal(bad.ok, false);
    assert.ok(Array.isArray(bad.issues) && bad.issues.length > 0, JSON.stringify(bad).slice(0, 500));
  });
});

// Build a real ZIP archive in pure Node (local headers + central directory + EOCD).
function makeZipBuffer(entries) {
  const locals = [];
  const centrals = [];
  let offset = 0;
  for (const e of entries) {
    const nameBuf = Buffer.from(e.name, "utf8");
    const raw = Buffer.from(e.data);
    const method = e.method === undefined ? 8 : e.method;
    const comp = method === 8 ? zlib.deflateRawSync(raw) : raw;
    const crc = crc32(raw);
    const lh = Buffer.alloc(30);
    lh.writeUInt32LE(0x04034b50, 0);
    lh.writeUInt16LE(20, 4);
    lh.writeUInt16LE(0, 6);
    lh.writeUInt16LE(method, 8);
    lh.writeUInt16LE(0x0021, 12);
    lh.writeUInt32LE(crc, 14);
    lh.writeUInt32LE(comp.length, 18);
    lh.writeUInt32LE(raw.length, 22);
    lh.writeUInt16LE(nameBuf.length, 26);
    lh.writeUInt16LE(0, 28);
    locals.push(lh, nameBuf, comp);

    const ch = Buffer.alloc(46);
    ch.writeUInt32LE(0x02014b50, 0);
    ch.writeUInt16LE(20, 4);
    ch.writeUInt16LE(20, 6);
    ch.writeUInt16LE(0, 8);
    ch.writeUInt16LE(method, 10);
    ch.writeUInt16LE(0x0021, 14);
    ch.writeUInt32LE(crc, 16);
    ch.writeUInt32LE(comp.length, 20);
    ch.writeUInt32LE(raw.length, 24);
    ch.writeUInt16LE(nameBuf.length, 28);
    ch.writeUInt32LE(offset, 42);
    centrals.push(ch, nameBuf);
    offset += lh.length + nameBuf.length + comp.length;
  }
  const cd = Buffer.concat(centrals);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(cd.length, 12);
  eocd.writeUInt32LE(offset, 16);
  return {
    buf: Buffer.concat([...locals, cd, eocd]),
    localDataOffset: 30 + Buffer.byteLength(entries[0].name, "utf8"),
  };
}

describe("zip-extract (CRC32, zip-slip, selection)", () => {
  test("extracts only selected files to plain basenames, never escapes outDir, verifies CRC32", () => {
    const ffBytes = Buffer.from("MZ-fake-ffmpeg-binary-content", "utf8");
    const fpBytes = Buffer.from("MZ-fake-ffprobe-binary-content-".repeat(5), "utf8");
    const { buf, localDataOffset } = makeZipBuffer([
      { name: "ffmpeg-release-essentials/bin/ffmpeg.exe", data: ffBytes, method: 0 },
      { name: "ffmpeg-release-essentials/bin/ffprobe.exe", data: fpBytes, method: 8 },
      { name: "ffmpeg-release-essentials/doc/readme.txt", data: "readme text" },
      { name: "../../evil.exe", data: "MZ-evil" },
    ]);
    const dir = subdir("zipex_main");
    const zipPath = path.join(dir, "a.zip");
    fs.writeFileSync(zipPath, buf);

    const listed = listZipEntries(zipPath);
    assert.equal(listed.entries.length, 4);
    const outDir = path.join(dir, "out", "bin");
    const written = extractZipSelected(
      zipPath,
      outDir,
      (name) => (name.endsWith("/bin/ffmpeg.exe") || name.endsWith("/bin/ffprobe.exe") ? name.split("/").pop() : null),
      { overwrite: true }
    );
    assert.equal(written.length, 2);
    assert.equal(Buffer.compare(fs.readFileSync(path.join(outDir, "ffmpeg.exe")), ffBytes), 0);
    assert.equal(Buffer.compare(fs.readFileSync(path.join(outDir, "ffprobe.exe")), fpBytes), 0);
    assert.equal(fs.existsSync(path.join(dir, "out", "readme.txt")), false);
    assert.equal(fs.existsSync(path.join(outDir, "..", "evil.exe")), false);

    // selector returning a non-basename is refused
    assert.throws(() => extractZipSelected(zipPath, outDir, () => "../escape.exe"), /plain file name/);

    // Corrupt one byte of the first (stored) entry's payload -> CRC32 mismatch detected
    const corrupt = Buffer.from(buf);
    corrupt[localDataOffset + 2] ^= 0xff;
    fs.writeFileSync(zipPath, corrupt);
    assert.throws(() => listZipEntries(zipPath).readEntry(listZipEntries(zipPath).entries[0]), /CRC32 mismatch/);
  });
});

describe("bridge-core storageInfo() & cleanupTemp() safety", () => {
  test("cleans ONLY temporary files, keeps active staging and user/state/backup/tool data, refuses while running", async () => {
    const home = subdir("clean_home");
    const tmpRoot = subdir("clean_tmp_root");
    fs.mkdirSync(home, { recursive: true });
    const writeAt = (p, size = 128, fill = "a") => {
      fs.mkdirSync(path.dirname(p), { recursive: true });
      fs.writeFileSync(p, Buffer.alloc(size, fill));
    };

    // Temp things that SHOULD be cleaned
    writeAt(path.join(home, "downloads", "installer.exe"), 1000);
    writeAt(path.join(home, "staging-builds", "build-finished", "vicerpf-mod.json"), 50);
    writeAt(path.join(home, "staging-builds", "eb_stage_12345", "tmp.bin"), 200);
    writeAt(path.join(home, "staging-builds", "zmt_eb_999", "tmp.bin"), 200);
    writeAt(path.join(home, "cache", "awc", "hashed.awc"), 5000);
    writeAt(path.join(home, "profile", "Cache", "f_000001"), 4096);
    writeAt(path.join(home, "profile", "GPUCache", "data_0"), 8192);
    writeAt(path.join(tmpRoot, "six-plan-abc123", "bundle.zip"), 700);
    writeAt(path.join(tmpRoot, "six-build-def456", "bundle.zip"), 800);

    // Active job staging that MUST survive
    writeAt(path.join(home, "staging-builds", "build-active-running", "vicerpf-mod.json"), 50);

    // Things that must NEVER be deleted
    const sentinels = [
      writeAt(path.join(home, "backups", "2026-12-25", "vodka.rpf.bak"), 2048) || path.join(home, "backups", "2026-12-25", "vodka.rpf.bak"),
      path.join(home, "state", "installed.json"),
      path.join(home, "tools", "names.txt"),
      path.join(home, "tools", "python", "python.exe"),
      path.join(home, "profile", "IndexedDB", "https_six_studio_0.indexeddb.leveldb", "000001.ldb"),
      path.join(home, "profile", "Local Storage", "leveldb", "000003.log"),
      path.join(home, "staging-builds", "unrelated_user_folder", "keep.txt"),
      path.join(tmpRoot, "six-unrelated-keep", "keep.txt"),
      path.join(tmpRoot, "unrelated-os-temp.txt"),
    ];
    for (const s of sentinels) writeAt(s, 321, "S");

    let webCacheCleared = 0;
    const b = createBridge({
      homeDir: home,
      tmpRoot,
      clearWebCache: async () => {
        webCacheCleared++;
      },
      env: { PATH: "" },
      searchRoots: [],
    });
    b.jobs.set("job_active_1", {
      jobId: "job_active_1",
      stagingDir: path.join(home, "staging-builds", "build-active-running"),
      state: "running",
    });

    const st = await b.storageInfo();
    assert.equal(st.ok, true, JSON.stringify(st));
    assert.deepEqual(
      st.items.map((i) => i.id).sort(),
      ["backups", "cache", "downloads", "home", "profile", "staging", "state", "tools"].sort()
    );
    assert.ok(st.cleanableBytes > 0);
    const stagingItem = st.items.find((i) => i.id === "staging");
    assert.ok(stagingItem.bytes > stagingItem.cleanableBytes, "active job staging is not counted as cleanable");

    const r = await b.cleanupTemp();
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.ok(r.freedBytes > 0);
    assert.ok(r.removedCount > 0);
    assert.equal(r.errors, 0);
    assert.equal(webCacheCleared, 1);

    // Temp entries gone
    assert.equal(fs.readdirSync(path.join(home, "downloads")).length, 0);
    assert.equal(fs.existsSync(path.join(home, "staging-builds", "build-finished")), false);
    assert.equal(fs.existsSync(path.join(home, "staging-builds", "eb_stage_12345")), false);
    assert.equal(fs.existsSync(path.join(home, "staging-builds", "zmt_eb_999")), false);
    assert.equal(fs.readdirSync(path.join(home, "cache")).length, 0);
    assert.equal(fs.existsSync(path.join(home, "profile", "Cache")), false);
    assert.equal(fs.existsSync(path.join(home, "profile", "GPUCache")), false);
    assert.equal(fs.existsSync(path.join(tmpRoot, "six-plan-abc123")), false);
    assert.equal(fs.existsSync(path.join(tmpRoot, "six-build-def456")), false);

    // Active staging + all sentinels untouched
    assert.equal(fs.existsSync(path.join(home, "staging-builds", "build-active-running", "vicerpf-mod.json")), true);
    for (const s of sentinels) assert.equal(fs.existsSync(s), true, `sentinel must survive: ${s}`);

    // While a process is running, cleanup is refused with task_running and touches nothing
    writeAt(path.join(home, "downloads", "after.exe"), 1234);
    b.running.set("tok1", { op: "build" });
    const busy = await b.cleanupTemp();
    assert.equal(busy.ok, false);
    assert.equal(busy.code, "task_running");
    assert.equal(fs.existsSync(path.join(home, "downloads", "after.exe")), true);
    b.running.clear();

    // Setup one-click action running also blocks cleanup
    b._setupActionRunning = "install_ffmpeg";
    const busy2 = await b.cleanupTemp();
    assert.equal(busy2.ok, false);
    assert.equal(busy2.code, "task_running");
    b._setupActionRunning = null;
  });
});

describe("bridge-core setupAction() one-click actions", () => {
  test("strict validation rejects unknown actions/keys without running anything", async () => {
    const b = createBridge({ homeDir: subdir("sa_val_home"), env: { PATH: "" }, searchRoots: [] });
    for (const p of [
      { action: "format_disk" },
      { action: "install_ffmpeg", evil: 1 },
      { action: "install_ffmpeg", draft: { repoDir: "x" } },
      { action: 42 },
    ]) {
      const r = await b.setupAction(p);
      assert.equal(r.ok, false);
      assert.equal(r.code, "invalid_payload");
    }
  });

  test("install_ffmpeg downloads official URL, verifies .sha256, extracts only ffmpeg/ffprobe, deletes zip, patches config", async () => {
    const ffmpegContent = Buffer.from("MZ-ffmpeg-binary-for-test", "utf8");
    const ffprobeContent = Buffer.from("MZ-ffprobe-binary-for-test", "utf8");
    const zip = makeZipBuffer([
      { name: "ffmpeg-8.0-essentials_build/bin/ffmpeg.exe", data: ffmpegContent, method: 0 },
      { name: "ffmpeg-8.0-essentials_build/bin/ffprobe.exe", data: ffprobeContent, method: 8 },
      { name: "ffmpeg-8.0-essentials_build/README.txt", data: "ignore me" },
    ]).buf;
    const sha = crypto.createHash("sha256").update(zip).digest("hex");

    const fetched = [];
    const events = [];
    const home = subdir("sa_ff_home");
    const b = createBridge({
      homeDir: home,
      env: { PATH: "" },
      searchRoots: [],
      onEvent: (e) => events.push(e),
      fetch: async (url) => {
        fetched.push(String(url));
        if (String(url).endsWith(".sha256")) {
          return { ok: true, status: 200, text: async () => `${sha} *ffmpeg-release-essentials.zip` };
        }
        return {
          ok: true,
          status: 200,
          headers: { get: (k) => (String(k).toLowerCase() === "content-length" ? String(zip.length) : null) },
          body: new Response(zip).body, // real web ReadableStream
        };
      },
    });
    const r = await b.setupAction({ action: "install_ffmpeg", draft: { ffmpegDir: "" } });
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.ok(fetched.some((u) => u === "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"));
    assert.ok(fetched.some((u) => u === "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.sha256"));
    const binDir = path.join(home, "tools", "ffmpeg", "bin");
    assert.equal(r.ffmpegDir, binDir);
    assert.equal(Buffer.compare(fs.readFileSync(path.join(binDir, "ffmpeg.exe")), ffmpegContent), 0);
    assert.equal(Buffer.compare(fs.readFileSync(path.join(binDir, "ffprobe.exe")), ffprobeContent), 0);
    assert.equal(fs.readdirSync(binDir).sort().join(","), "ffmpeg.exe,ffprobe.exe");
    assert.equal(fs.existsSync(path.join(home, "downloads", "ffmpeg-release-essentials.zip")), false, "zip removed after install");
    const cfg = JSON.parse(fs.readFileSync(path.join(home, "bridge-config.json"), "utf8"));
    assert.equal(cfg.ffmpegDir, binDir);
    assert.ok(events.some((e) => e.type === "setup-progress" && e.task === "install_ffmpeg"));
    assert.ok(events.some((e) => e.type === "setup-action-end" && e.ok === true));

    // Wrong checksum -> download rejected, corrupt archive deleted from disk
    const homeBad = subdir("sa_ff_bad_sha");
    const bBad = createBridge({
      homeDir: homeBad,
      env: { PATH: "" },
      searchRoots: [],
      fetch: async (url) => {
        if (String(url).endsWith(".sha256")) {
          return { ok: true, status: 200, text: async () => "0".repeat(64) };
        }
        return {
          ok: true,
          status: 200,
          headers: { get: () => String(zip.length) },
          body: new Response(zip).body,
        };
      },
    });
    const rb = await bBad.setupAction({ action: "install_ffmpeg", draft: {} });
    assert.equal(rb.ok, false);
    assert.match(String(rb.error), /SHA-256 mismatch/);
    assert.equal(fs.existsSync(path.join(homeBad, "downloads", "ffmpeg-release-essentials.zip")), false);
    assert.equal(fs.existsSync(path.join(homeBad, "tools", "ffmpeg", "bin", "ffmpeg.exe")), false);
  });

  test("build_names and install_loader refuse when game/VODKA invalid without touching VODKA or spawning vicerpf", async () => {
    const home = subdir("sa_guard_home");
    const emptyVodka = subdir("sa_guard_vodka");
    const b = createBridge({
      homeDir: home,
      runtimeDir: subdir("sa_guard_rt"),
      env: { PATH: "" },
      searchRoots: [],
      spawn: () => {
        throw new Error("must not spawn when inputs invalid");
      },
    });
    const rn = await b.setupAction({
      action: "build_names",
      draft: { gameDir: path.join(home, "nonexistent_game"), vodkaDir: emptyVodka },
    });
    assert.equal(rn.ok, false);
    assert.match(String(rn.error), /game_scarlett_master\.exe not found/);
    assert.equal(fs.readdirSync(emptyVodka).length, 0, "VODKA folder untouched");

    // Loader action on valid VODKA but missing game exe -> refuses before spawning vicerpf mod loader
    const vDir = path.join(subdir("sa_guard_vodka2"), "VODKA");
    fs.mkdirSync(path.join(vDir, "mods"), { recursive: true });
    fs.writeFileSync(path.join(vDir, "vodka-launcher.exe"), "MZ");
    const rl = await b.setupAction({
      action: "install_loader",
      draft: { vodkaDir: vDir, gameDir: path.join(home, "nonexistent_game") },
    });
    assert.equal(rl.ok, false);
    assert.match(String(rl.error), /game_scarlett_master\.exe not found/i);
    assert.equal(fs.existsSync(path.join(vDir, "mods", "vicerpf_mods.dll")), false);
  });
});

describe("pure helper invariants", () => {
  test("validatePins returns clean null-prototype map and rejects prototype keys", () => {
    const out = validatePins({ st: { a: 1001, b: 15102 } });
    assert.equal(Object.getPrototypeOf(out), null);
    assert.equal(Object.getPrototypeOf(out.st), null);
    assert.deepEqual({ ...out, st: { ...out.st } }, { st: { a: 1001, b: 15102 } });
    assert.throws(() => validatePins({ constructor: { a: 1001 } }));
    assert.throws(() => validatePins(JSON.parse('{"st":{"__proto__":{"a":1001}}}')));
    assert.throws(() => validatePins({ st: { a: 0 } }));
    assert.throws(() => validatePins({ st: { a: 15103 } }));
    assert.throws(() => validatePins({ st: { a: 1001.5 } }));
    assert.equal(crypto.createHash("sha256").update("x").digest("hex").length, 64);
  });
});
