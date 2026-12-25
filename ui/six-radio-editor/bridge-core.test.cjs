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

const PY_CANDIDATES = [
  process.env.SIX_PYTHON,
  "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe",
  "python",
].filter(Boolean);
function findPython() {
  for (const cmd of PY_CANDIDATES) {
    try {
      const r = spawnSync(cmd, ["-c", "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"], {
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

  test("real repo editor_library.json is accepted (POSHLAYA MOLLY + MOBLAND)", async () => {
    if (!fs.existsSync(path.join(REAL_TOOLS_DIR, "..", "editor_library.json"))) return;
    const b = createBridge({ toolsDir: REAL_TOOLS_DIR, homeDir: subdir("libhome_real") });
    const r = await b.library();
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.base_layer.version, "0.47.0");
    assert.deepEqual(
      r.base_layer.stations.map((s) => s.name),
      ["POSHLAYA MOLLY", "MOBLAND"]
    );
    assert.deepEqual(
      r.base_layer.stations.map((s) => s.tracks.length),
      [3, 3]
    );
    for (const s of r.base_layer.stations) {
      assert.match(s.icon, /^data:image\/png;base64,/);
      assert.ok(s.icon.length > 1000);
    }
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
      pythonPath: "python",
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
      pythonPath: "python",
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
      pythonPath: "python",
      spawn: spawnHang,
      timeouts: { plan: 250 },
    });
    const rt = await b.plan({ bundle: minimalZipBuffer() });
    assert.equal(rt.ok, false);
    assert.equal(rt.code, "timeout");

    const b2 = createBridge({
      toolsDir: REAL_TOOLS_DIR,
      pythonPath: "python",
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

  test("real editor_build.py plan accepts bridge-generated project bundle and produces pins", async () => {
    assert.ok(PYTHON, "Python 3.10+ required");
    assert.ok(fs.existsSync(path.join(REAL_TOOLS_DIR, "editor_build.py")));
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
