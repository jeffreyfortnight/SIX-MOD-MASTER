"use strict";
/**
 * SIX Radio Editor — Electron main-process bridge core (stage 2).
 *
 * Pure Node module (no Electron imports) so it can be tested with `node --test`.
 * Spawns `editor_build.py` with argument arrays (shell:false), stdin ignored,
 * UTF-8 env, stdout reserved strictly for the final JSON object, stderr streamed
 * line-by-line as progress events.
 *
 * Safety contract:
 *  - `install` never accepts a renderer-supplied staging path: only a `jobId` of a
 *    verified successful `build` produced by THIS bridge instance (manifest SHA
 *    re-checked right before spawning install).
 *  - `install` and `rollback` require `closedConfirmed === true` (strict boolean)
 *    before `--closed` is forwarded to Python; Python independently enforces
 *    tasklist game-closed checks, path overlap rules and READY session refusal.
 *  - Every IPC payload is validated against a strict key whitelist.
 */

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const { spawn: nodeSpawn, spawnSync: nodeSpawnSync } = require("node:child_process");
const { Readable } = require("node:stream");
const { StringDecoder } = require("node:string_decoder");
const { pipeline } = require("node:stream/promises");
const { extractZipSelected } = require("./zip-extract.cjs");

const TARGET_PROFILES = Object.freeze(["vodka", "custom"]);
const VICERPF_LAYERS = Object.freeze(["vodka", "victory", "larp", "darner"]);
const DEFAULT_MAX_BUNDLE_BYTES = 1024 * 1024 * 1024; // 1 GiB project bundle (compressed source archive)
const DEFAULT_STDOUT_LIMIT = 64 * 1024 * 1024; // 64 MiB JSON report cap
const MAX_ICON_BYTES = 8 * 1024 * 1024; // matches adapter LIMITS.icon_bytes
const MAX_LIBRARY_ICON_BYTES = 4 * 1024 * 1024;
const LIBRARY_SCHEMA = "six.radio.library/1";
const AWC_REF_RE = /^[0-9a-f]{64}$/;
const STOCK_ICON_REL_RE = /^assets[/\\]stock-icons[/\\][0-9a-f]{16}\.png$/;
const MAX_PREVIEW_BYTES = 64 * 1024 * 1024;
const BAD_KEYS = new Set(["__proto__", "prototype", "constructor"]);
const CONTROL_RE = /[\x00-\x1f\x7f]/;
const REQ_ID_RE = /^[A-Za-z0-9_-]{1,80}$/;
const JOB_ID_RE = /^job_[A-Za-z0-9_]{1,80}$/;
const VERSION_RE = /^\d+\.\d+\.\d+$/;
const GAME_EXE_NAME = "game_scarlett_master.exe";
/** Path fields a user can set through the first-run setup (bridge-config.json keys). */
const SETUP_KEYS = Object.freeze([
  "vodkaDir",
  "gameDir",
  "pythonPath",
  "ffmpegDir",
  "namesFile",
  "baseStaging",
  "vicerpfPath",
]);
const SETUP_ACTIONS = Object.freeze([
  "install_python",
  "install_pillow",
  "install_ffmpeg",
  "build_names",
  "install_loader",
]);

// Official one-click installer sources (pinned URLs; verified before execution/extraction).
const PYTHON_INSTALL_VERSION = "3.12.10";
const PYTHON_INSTALL_URL = `https://www.python.org/ftp/python/${PYTHON_INSTALL_VERSION}/python-${PYTHON_INSTALL_VERSION}-amd64.exe`;
const PYTHON_INSTALL_SHA256 = "67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb";
const PYTHON_INSTALL_MAX_BYTES = 64 * 1024 * 1024;
const FFMPEG_ZIP_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip";
const FFMPEG_SHA_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.sha256";
const FFMPEG_ZIP_MAX_BYTES = 400 * 1024 * 1024;

const DEFAULT_TIMEOUTS = Object.freeze({
  targets: 90 * 1000,
  plan: 15 * 60 * 1000,
  build: 3 * 60 * 60 * 1000,
  install: 4 * 60 * 60 * 1000,
  rollback: 4 * 60 * 60 * 1000,
  verify: 30 * 60 * 1000,
  iconFromUrl: 30 * 1000,
  setupAction: 30 * 60 * 1000,
  pipInstall: 8 * 60 * 1000,
  download: 20 * 60 * 1000,
  importLayerStations: 15 * 60 * 1000,
  listImportCandidates: 60 * 1000,
  awcPreview: 5 * 60 * 1000,
});

function isInsideDir(child, parent) {
  const c = path.resolve(child);
  const p = path.resolve(parent);
  const cc = process.platform === "win32" ? c.toLowerCase() : c;
  const pp = process.platform === "win32" ? p.toLowerCase() : p;
  const rel = path.relative(pp, cc);
  return Boolean(rel) && !rel.startsWith("..") && !path.isAbsolute(rel);
}

function stripOuterQuotes(s) {
  const t = String(s || "").trim();
  if (t.length >= 2 && ((t[0] === '"' && t[t.length - 1] === '"') || (t[0] === "'" && t[t.length - 1] === "'"))) {
    return t.slice(1, -1).trim();
  }
  return t;
}

/** Accept `...\VODKA` or `...\VODKA\mods` and always return the VODKA root path. */
function normalizeVodkaRoot(raw) {
  const s = stripOuterQuotes(raw);
  if (!s) return "";
  const p = path.resolve(s);
  const base = path.basename(p).toLowerCase();
  if (base === "mods") {
    const parent = path.dirname(p);
    try {
      if (
        fs.existsSync(path.join(parent, "vodka-launcher.exe")) ||
        path.basename(parent).toLowerCase() === "vodka" ||
        fs.existsSync(path.join(p, "rpf"))
      ) {
        return parent;
      }
    } catch {
      // fall through to raw path
    }
  }
  return p;
}

/** Accept a game folder or a direct path to game_scarlett_master.exe (or any .exe inside it). */
function normalizeGameDir(raw) {
  const s = stripOuterQuotes(raw);
  if (!s) return "";
  const p = path.resolve(s);
  try {
    if (fs.existsSync(p) && fs.statSync(p).isFile() && /\.exe$/i.test(p)) return path.dirname(p);
  } catch {
    // fall through
  }
  if (/\.exe$/i.test(p)) return path.dirname(p);
  return p;
}

function isFileNonEmpty(p) {
  try {
    return fs.statSync(p).isFile() && fs.statSync(p).size > 0;
  } catch {
    return false;
  }
}

function isDir(p) {
  try {
    return fs.statSync(p).isDirectory();
  } catch {
    return false;
  }
}

/** Recursive size with a hard entry budget and NO symlink following. */
function dirSizeSync(root, budget = { n: 0 }) {
  let bytes = 0;
  let files = 0;
  const walk = (dir) => {
    if (budget.n > 300000) return;
    let entries = [];
    try {
      entries = fs.readdirSync(dir);
    } catch {
      return;
    }
    for (const name of entries) {
      if (budget.n++ > 300000) return;
      const p = path.join(dir, name);
      let st = null;
      try {
        st = fs.lstatSync(p);
      } catch {
        continue;
      }
      if (st.isSymbolicLink()) continue;
      if (st.isDirectory()) walk(p);
      else if (st.isFile()) {
        bytes += st.size;
        files++;
      }
    }
  };
  try {
    const st = fs.lstatSync(root);
    if (st.isSymbolicLink()) return { exists: false, bytes: 0, files: 0 };
    if (st.isFile()) return { exists: true, bytes: st.size, files: 1 };
    walk(root);
    return { exists: true, bytes, files };
  } catch {
    return { exists: false, bytes: 0, files: 0 };
  }
}


class ValidationError extends Error {
  constructor(message) {
    super(message);
    this.name = "ValidationError";
    this.code = "invalid_payload";
    this.exitCode = 2;
  }
}

function isPlainMap(v) {
  return (
    v !== null &&
    typeof v === "object" &&
    !Array.isArray(v) &&
    !ArrayBuffer.isView(v) &&
    Object.prototype.toString.call(v) !== "[object ArrayBuffer]"
  );
}

function assertMap(v, where) {
  if (!isPlainMap(v)) throw new ValidationError(`${where} must be an object`);
}

function assertKeys(obj, allowed, where) {
  for (const k of Object.keys(obj)) {
    if (BAD_KEYS.has(k) || !allowed.includes(k)) {
      throw new ValidationError(`${where}: unknown field ${JSON.stringify(String(k)).slice(0, 80)}`);
    }
  }
}

function reqStr(v, where, { min = 1, max = 4096 } = {}) {
  if (typeof v !== "string") throw new ValidationError(`${where} must be a string`);
  if (CONTROL_RE.test(v) || v.includes("\0")) throw new ValidationError(`${where} contains control characters`);
  if (v.length < min || v.length > max) {
    throw new ValidationError(`${where} length must be ${min}..${max} chars (got ${v.length})`);
  }
  return v;
}

function optStr(v, where, opts) {
  if (v === undefined || v === null) return undefined;
  return reqStr(v, where, opts);
}

function reqBool(v, where) {
  if (typeof v !== "boolean") throw new ValidationError(`${where} must be a boolean`);
  return v;
}

function optBool(v, where) {
  if (v === undefined || v === null) return undefined;
  return reqBool(v, where);
}

function optPathStr(v, where) {
  if (v === undefined || v === null) return undefined;
  const s = reqStr(v, where, { min: 1, max: 1024 });
  if (!s.trim()) throw new ValidationError(`${where} must not be blank`);
  return s;
}

function validatePins(raw) {
  if (raw === undefined || raw === null) return undefined;
  assertMap(raw, "pins");
  const stationIds = Object.keys(raw);
  if (stationIds.length === 0 || stationIds.length > 512) {
    throw new ValidationError(`pins must contain 1..512 stations (got ${stationIds.length})`);
  }
  const clean = Object.create(null);
  for (const sid of stationIds) {
    if (BAD_KEYS.has(sid)) throw new ValidationError(`pins: forbidden station key ${sid}`);
    reqStr(sid, "pins station id", { min: 1, max: 128 });
    const tmap = raw[sid];
    assertMap(tmap, `pins[${JSON.stringify(sid)}]`);
    const tids = Object.keys(tmap);
    if (tids.length > 5000) throw new ValidationError(`pins for ${sid} exceeds 5000 tracks`);
    const outT = Object.create(null);
    for (const tid of tids) {
      if (BAD_KEYS.has(tid)) throw new ValidationError(`pins: forbidden track key in ${sid}`);
      reqStr(tid, "pins track id", { min: 1, max: 128 });
      const val = tmap[tid];
      if (typeof val !== "number" || !Number.isInteger(val) || val < 1 || val > 15102) {
        throw new ValidationError(`pins[${sid}][${tid}] must be an integer trackid in 1..15102`);
      }
      outT[tid] = val;
    }
    clean[sid] = outT;
  }
  return clean;
}

function extractBundleBuffer(payload, maxBundleBytes) {
  const rawView = payload.bundle;
  let buf = null;
  if (rawView !== undefined && rawView !== null) {
    if (Buffer.isBuffer(rawView)) {
      buf = rawView;
    } else if (ArrayBuffer.isView(rawView) && !(rawView instanceof DataView)) {
      buf = Buffer.from(rawView.buffer, rawView.byteOffset, rawView.byteLength);
    } else if (
      rawView instanceof ArrayBuffer ||
      Object.prototype.toString.call(rawView) === "[object ArrayBuffer]"
    ) {
      buf = Buffer.from(rawView);
    } else {
      throw new ValidationError("bundle must be Uint8Array / ArrayBuffer bytes (or use bundleBase64)");
    }
  } else if (typeof payload.bundleBase64 === "string") {
    const b64 = payload.bundleBase64.replace(/\s+/g, "");
    if (!/^[A-Za-z0-9+/]*={0,2}$/.test(b64) || b64.length === 0) {
      throw new ValidationError("bundleBase64 is not valid base64");
    }
    const approxBytes = Math.floor((b64.length * 3) / 4);
    if (approxBytes > maxBundleBytes + 3) {
      throw new ValidationError(`bundleBase64 exceeds maximum bundle size (${maxBundleBytes} bytes)`);
    }
    buf = Buffer.from(b64, "base64");
  } else {
    throw new ValidationError("bundle bytes (or bundleBase64) are required");
  }
  if (buf.length < 22) throw new ValidationError(`bundle too small (${buf.length} bytes)`);
  if (buf.length > maxBundleBytes) {
    throw new ValidationError(`bundle is ${buf.length} bytes, limit is ${maxBundleBytes} bytes`);
  }
  const sig0 = buf.readUInt32BE(0);
  if (sig0 !== 0x504b0304 && sig0 !== 0x504b0506) {
    throw new ValidationError("bundle is not a ZIP archive (missing PK header)");
  }
  return buf;
}

function sha256FileSafe(p) {
  return crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
}

function sha256Buffer(b) {
  return crypto.createHash("sha256").update(b).digest("hex");
}

function walkUpForTools(startDir) {
  let cur = path.resolve(startDir);
  for (let i = 0; i < 12; i++) {
    const candidate = path.join(cur, "mods", "konchelga_radio", "tools");
    if (fs.existsSync(path.join(candidate, "editor_build.py"))) return candidate;
    const parent = path.dirname(cur);
    if (parent === cur) break;
    cur = parent;
  }
  return null;
}

function defaultEditorHome(env = process.env) {
  if (env.SIX_EDITOR_HOME) return path.resolve(env.SIX_EDITOR_HOME);
  if (env.LOCALAPPDATA) return path.join(env.LOCALAPPDATA, "SIX Radio Editor");
  return path.join(os.homedir(), ".six-radio-editor");
}

function isPrivateHost(hostname) {
  const h = String(hostname || "").toLowerCase().replace(/^\[|\]$/g, "");
  if (!h || h === "localhost" || h.endsWith(".localhost") || h === "::1") return true;
  const m4 = h.match(/^(\d+)\.(\d+)\.(\d+)\.(\d+)$/);
  if (m4) {
    const [a, b] = [Number(m4[1]), Number(m4[2])];
    if (a === 0 || a === 10 || a === 127) return true;
    if (a === 169 && b === 254) return true;
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 192 && b === 168) return true;
  }
  if (h.startsWith("fc") || h.startsWith("fd") || h.startsWith("fe80")) return true;
  return false;
}

function imageMime(buf) {
  if (buf.length < 12) return null;
  if (buf[0] === 0x89 && buf.subarray(1, 4).toString("ascii") === "PNG") return "image/png";
  if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return "image/jpeg";
  if (buf.subarray(0, 4).toString("ascii") === "RIFF" && buf.subarray(8, 12).toString("ascii") === "WEBP")
    return "image/webp";
  return null;
}

function looksLikeImage(buf) {
  if (buf.length < 12) return false;
  if (buf[0] === 0x89 && buf.subarray(1, 4).toString("ascii") === "PNG") return true;
  if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return true;
  if (buf.subarray(0, 4).toString("ascii") === "GIF8") return true;
  if (buf.subarray(0, 4).toString("ascii") === "RIFF" && buf.subarray(8, 12).toString("ascii") === "WEBP")
    return true;
  if (buf.subarray(0, 2).toString("ascii") === "BM") return true;
  if (buf.subarray(4, 8).toString("ascii") === "ftyp") return true;
  return false;
}

class Bridge {
  constructor(options = {}) {
    this.options = options;
    this.env = options.env || process.env;
    this.spawnImpl = options.spawn || nodeSpawn;
    this.spawnSyncImpl = options.spawnSync || nodeSpawnSync;
    this.fetchImpl = options.fetch || globalThis.fetch.bind(globalThis);
    this.maxBundleBytes = options.maxBundleBytes || DEFAULT_MAX_BUNDLE_BYTES;
    this.stdoutLimit = options.stdoutLimitBytes || DEFAULT_STDOUT_LIMIT;
    this.timeouts = { ...DEFAULT_TIMEOUTS, ...(options.timeouts || {}) };
    this.tmpRoot = options.tmpRoot ? path.resolve(options.tmpRoot) : os.tmpdir();
    this.homeDir = options.homeDir ? path.resolve(options.homeDir) : defaultEditorHome(this.env);
    this.buildsRoot = path.resolve(
      options.buildsRoot || this.env.SIX_EDITOR_BUILDS_ROOT || path.join(this.homeDir, "staging-builds")
    );
    this.stateDir = options.stateDir ? path.resolve(options.stateDir) : undefined;
    this.backupRoot = options.backupRoot ? path.resolve(options.backupRoot) : undefined;
    this.cacheDir = options.cacheDir ? path.resolve(options.cacheDir) : undefined;
    this.profileDir = options.profileDir
      ? path.resolve(options.profileDir)
      : path.join(this.homeDir, "profile");
    this.clearWebCache = typeof options.clearWebCache === "function" ? options.clearWebCache : null;
    const resRt = process.resourcesPath ? path.join(process.resourcesPath, "runtime") : "";
    this.runtimeDir = path.resolve(
      options.runtimeDir ||
        this.env.SIX_RUNTIME_DIR ||
        (resRt && isFileNonEmpty(path.join(resRt, "tools", "editor_build.py"))
          ? resRt
          : path.join(__dirname, "build-resources", "runtime"))
    );
    this.extraSearchRoots = Array.isArray(options.searchRoots) ? options.searchRoots : [];
    this._setupActionRunning = null;
    this.jobs = new Map();
    this.activeTargets = new Map(); // targetKey -> { op, token }
    this.running = new Map(); // runToken -> { child, op, requestId, jobId }
    this._pythonCache = new Map();
    this._eventSink = typeof options.onEvent === "function" ? options.onEvent : null;
  }

  setEventSink(fn) {
    this._eventSink = typeof fn === "function" ? fn : null;
  }

  _emit(event) {
    if (!this._eventSink) return;
    try {
      this._eventSink({ ts: Date.now(), ...event });
    } catch {
      // event delivery must never break a running build
    }
  }

  _fail(error, code = "bridge_error", exitCode = 1, extra = {}) {
    return { ok: false, error: error instanceof Error ? error.message : String(error), code, exitCode, ...extra };
  }

  _wrap(fn) {
    return Promise.resolve()
      .then(fn)
      .catch((err) => {
        if (err instanceof ValidationError) {
          return this._fail(err.message, err.code || "invalid_payload", 2);
        }
        if (err && typeof err.code === "string" && typeof err.exitCode === "number") {
          return this._fail(err.message || String(err), err.code, err.exitCode);
        }
        return this._fail(err && err.message ? err.message : String(err), "bridge_exception", 1);
      });
  }

  _readBridgeConfig() {
    const p = path.join(this.homeDir, "bridge-config.json");
    try {
      if (!fs.existsSync(p)) {
        this._configLoadError = null;
        return {};
      }
      // Strip a UTF-8 BOM: Windows PowerShell 5.1 `-Encoding utf8` writes one and JSON.parse rejects it.
      const raw = JSON.parse(fs.readFileSync(p, "utf8").replace(/^\uFEFF/, ""));
      if (!isPlainMap(raw)) {
        this._configLoadError = "bridge-config.json: top-level JSON value must be an object";
        return {};
      }
      this._configLoadError = null;
      return raw;
    } catch (e) {
      this._configLoadError = `bridge-config.json: ${e && e.message ? e.message : String(e)}`;
      return {};
    }
  }

  _writeBridgeConfig(cfg) {
    fs.mkdirSync(this.homeDir, { recursive: true });
    const p = path.join(this.homeDir, "bridge-config.json");
    const tmp = `${p}.${process.pid}.${Date.now().toString(36)}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(cfg, null, 2) + "\n", "utf8");
    fs.renameSync(tmp, p);
  }

  _patchConfig(patch) {
    const prev = this._readBridgeConfig();
    const next = {};
    for (const [k, v] of Object.entries(prev)) {
      if (BAD_KEYS.has(k) || k === "repoDir" || v === undefined) continue;
      next[k] = v;
    }
    for (const [k, v] of Object.entries(patch)) {
      if (v === undefined || v === "") delete next[k];
      else next[k] = v;
    }
    this._writeBridgeConfig(next);
    this._pythonCache.clear();
  }

  _resolveVicerpfPath(cfg) {
    const c = cfg || this._readBridgeConfig();
    const str = (k) => (typeof c[k] === "string" && c[k].trim() ? c[k].trim() : "");
    const cands = [
      str("vicerpfPath"),
      this.options.vicerpfPath,
      this.env.SIX_VICERPF,
      path.join(this.runtimeDir, "vicerpf", "vicerpf.exe"),
      path.join(this.homeDir, "tools", "vicerpf", "vicerpf.exe"),
    ].filter(Boolean);
    for (const p of cands) {
      const r = path.resolve(p);
      if (isFileNonEmpty(r)) return r;
    }
    for (const root of [__dirname, process.cwd(), ...this.extraSearchRoots]) {
      if (!root) continue;
      const tools = walkUpForTools(root);
      if (!tools) continue;
      const repo = path.resolve(tools, "..", "..", "..");
      const devV = path.join(repo, "work", "vicerpf-src", "target", "release", "vicerpf.exe");
      if (isFileNonEmpty(devV)) return devV;
    }
    return path.resolve(cands[0] || path.join(this.runtimeDir, "vicerpf", "vicerpf.exe"));
  }

  _isCleanBaseDir(dir) {
    const r = path.resolve(dir);
    const manPath = path.join(r, "vicerpf-mod.json");
    if (!fs.existsSync(manPath)) return false;
    // Never fall back to the old v0.47.0 base (it contains PM + MOBLAND); a clean base has 24-item stock roots.
    if (path.basename(r).toLowerCase() === "base-layer-v0.47.0") return false;
    try {
      const man = JSON.parse(fs.readFileSync(manPath, "utf8").replace(/^\uFEFF/, ""));
      if (man && man.version === "0.47.0") return false;
    } catch {
      return false;
    }
    return true;
  }

  _repoRootFromTools() {
    for (const root of [__dirname, process.cwd(), ...this.extraSearchRoots]) {
      if (!root) continue;
      const tools = walkUpForTools(root);
      if (!tools) continue;
      return path.resolve(tools, "..", "..", "..");
    }
    return null;
  }

  _resolveBaseStaging(cfg) {
    const c = cfg || this._readBridgeConfig();
    const str = (k) => (typeof c[k] === "string" && c[k].trim() ? c[k].trim() : "");
    const cands = [str("baseStaging"), this.options.baseStaging, this.env.SIX_BASE_STAGING].filter(Boolean);
    const bundled = path.join(this.runtimeDir, "base-layer");
    cands.push(bundled);
    const repo = this._repoRootFromTools();
    if (repo) cands.push(path.join(repo, "work", "base-layer-stock"));
    for (const p of cands) {
      const r = path.resolve(p);
      if (this._isCleanBaseDir(r)) return r;
    }
    return path.resolve(bundled);
  }

  _importedAwcStoreDir() {
    const stateDir = this.stateDir || path.join(this.homeDir, "state");
    return path.resolve(stateDir, "imported-awc");
  }

  _previewDir() {
    return path.resolve(this.homeDir, "cache", "preview");
  }

  /** Environment overrides passed to editor_build.py so it never needs the SIX MOD MASTER repo. */
  configEnv(cfg) {
    const c = cfg || this._readBridgeConfig();
    const str = (k) => (typeof c[k] === "string" && c[k].trim() ? c[k].trim() : "");
    const out = {
      SIX_EDITOR_HOME: this.homeDir,
      SIX_EDITOR_STATE_DIR: this.stateDir || path.join(this.homeDir, "state"),
      SIX_EDITOR_BACKUP_DIR: this.backupRoot || path.join(this.homeDir, "backups"),
      SIX_EDITOR_CACHE_DIR: this.cacheDir || path.join(this.homeDir, "cache", "awc"),
    };
    const gameDir = str("gameDir") ? normalizeGameDir(str("gameDir")) : "";
    if (gameDir) out.SIX_GAME_DIR = gameDir;
    const vodkaDir = str("vodkaDir") ? normalizeVodkaRoot(str("vodkaDir")) : "";
    if (vodkaDir) out.SIX_VODKA_MODS = path.join(vodkaDir, "mods");
    out.SIX_VICERPF = this._resolveVicerpfPath(c);
    out.SIX_BASE_STAGING = this._resolveBaseStaging(c);
    out.SIX_IMPORTED_AWC_DIR = this._importedAwcStoreDir();
    out.SIX_EDITOR_PREVIEW_DIR = this._previewDir();
    const ff = this._resolveFfmpeg(str("ffmpegDir"));
    if (ff.ffmpeg && ff.ffprobe) {
      out.SIX_FFMPEG = ff.ffmpeg;
      out.SIX_FFPROBE = ff.ffprobe;
    }
    const namesFile = this._resolveNames(str("namesFile"));
    if (namesFile) out.SIX_VICERPF_NAMES = namesFile;
    return out;
  }

  /**
   * vicerpf entry-name list (`names.txt`): explicit value (strict if given) or auto-detect in the
   * exact same order as Python `find_vicerpf_names()` so bridge and builder never disagree.
   */
  _resolveNames(explicitOrCfg) {
    let raw = "";
    let strict = false;
    if (typeof explicitOrCfg === "string") {
      raw = stripOuterQuotes(explicitOrCfg);
      strict = Boolean(raw);
    } else if (explicitOrCfg && typeof explicitOrCfg === "object") {
      raw = typeof explicitOrCfg.namesFile === "string" ? stripOuterQuotes(explicitOrCfg.namesFile) : "";
      strict = Boolean(raw);
    }
    if (strict) {
      const p = path.resolve(raw);
      if (isFileNonEmpty(p)) return p;
      if (isDir(p) && isFileNonEmpty(path.join(p, "names.txt"))) return path.join(p, "names.txt");
      return null;
    }
    const cands = [];
    const add = (p) => {
      if (typeof p === "string" && p.trim()) cands.push(path.resolve(p.trim()));
    };
    add(this.env.SIX_VICERPF_NAMES);
    add(this.env.VICERPF_NAMES);
    add(path.join(this.homeDir, "tools", "names.txt"));
    const local = this.env.LOCALAPPDATA || process.env.LOCALAPPDATA;
    if (local) add(path.join(local, "vicerpf", "names.txt"));
    for (const root of [__dirname, process.cwd(), ...this.extraSearchRoots]) {
      if (!root) continue;
      const tools = walkUpForTools(root);
      if (tools) add(path.join(path.resolve(tools, "..", "..", ".."), "work", "vicerpf-names.txt"));
    }
    for (const p of cands) {
      if (isFileNonEmpty(p)) return p;
    }
    return null;
  }

  _namesTargetFile(cfg, draft) {
    const raw = (draft && typeof draft.namesFile === "string" ? stripOuterQuotes(draft.namesFile) : "") ||
      (cfg && typeof cfg.namesFile === "string" ? stripOuterQuotes(cfg.namesFile) : "");
    if (raw) {
      const p = path.resolve(raw);
      if (isDir(p) || raw.endsWith("\\") || raw.endsWith("/")) return path.join(p, "names.txt");
      return p;
    }
    return path.join(this.homeDir, "tools", "names.txt");
  }

  _probePython(cmd, prefix = []) {
    const isPathLike = /[\\/]/.test(cmd) || /^[A-Za-z]:/.test(cmd);
    if (isPathLike && !fs.existsSync(cmd)) return null;
    const probeCode =
      "import sys, json\n" +
      "d={'exe': sys.executable, 'version': '%d.%d.%d' % tuple(sys.version_info[:3]), 'ok': sys.version_info >= (3, 10)}\n" +
      "try:\n" +
      "    import PIL\n" +
      "    d['pillow'] = True; d['pillowVersion'] = getattr(PIL, '__version__', '')\n" +
      "except Exception:\n" +
      "    d['pillow'] = False\n" +
      "print(json.dumps(d))\n";
    try {
      const r = this.spawnSyncImpl(cmd, [...prefix, "-c", probeCode], {
        timeout: 8000,
        windowsHide: true,
        shell: false,
        stdio: ["ignore", "pipe", "pipe"],
        encoding: "utf8",
        maxBuffer: 2 * 1024 * 1024,
      });
      if (r.error || r.status !== 0 || !r.stdout) return null;
      const lines = String(r.stdout).trim().split(/\r?\n/);
      const j = JSON.parse(lines[lines.length - 1]);
      if (!j || typeof j !== "object") return null;
      return {
        cmd: typeof j.exe === "string" && j.exe ? j.exe : cmd,
        prefix: j.exe ? [] : prefix,
        isPathLike: true,
        ok: Boolean(j.ok),
        version: typeof j.version === "string" ? j.version : "",
        pillow: Boolean(j.pillow),
        pillowVersion: typeof j.pillowVersion === "string" ? j.pillowVersion : "",
      };
    } catch {
      return null;
    }
  }

  _pythonCandidates(explicit) {
    if (explicit) {
      const s = stripOuterQuotes(explicit);
      if (/^py(\.exe)?$/i.test(s)) return [{ cmd: s, prefix: ["-3"] }];
      return [{ cmd: s, prefix: [] }];
    }
    const list = [];
    const managed = path.join(this.homeDir, "tools", "python", "python.exe");
    list.push({ cmd: managed, prefix: [] });
    list.push({ cmd: "python", prefix: [] });
    list.push({ cmd: "python3", prefix: [] });
    list.push({ cmd: "py", prefix: ["-3"] });
    const local = this.env.LOCALAPPDATA || process.env.LOCALAPPDATA;
    const pyDirs = [];
    if (local) pyDirs.push(path.join(local, "Programs", "Python"));
    const pf = this.env.ProgramFiles || process.env.ProgramFiles;
    if (pf) pyDirs.push(pf);
    pyDirs.push("C:\\");
    for (const base of pyDirs) {
      try {
        for (const entry of fs.readdirSync(base)) {
          if (!/^Python3\d+$/i.test(entry)) continue;
          list.push({ cmd: path.join(base, entry, "python.exe"), prefix: [] });
        }
      } catch {
        // directory not readable / absent
      }
    }
    return list;
  }

  /** Find a Python 3.10+ interpreter; prefer one that already has Pillow, else first valid one. */
  _findPythonInfo(explicit) {
    const key = explicit ? stripOuterQuotes(explicit) : "__auto__";
    if (this._pythonCache.has(key)) {
      const cached = this._pythonCache.get(key);
      if (!cached || (cached.isPathLike && cached.cmd && fs.existsSync(cached.cmd))) return cached;
    }
    let best = null;
    for (const c of this._pythonCandidates(explicit)) {
      const info = this._probePython(c.cmd, c.prefix);
      if (!info || !info.ok) continue;
      if (!best) best = info;
      if (info.pillow) {
        best = info;
        break;
      }
    }
    this._pythonCache.set(key, best);
    return best;
  }

  resolvePython(explicitOverride) {
    const explicit =
      (typeof explicitOverride === "string" && explicitOverride.trim()) ||
      this.options.pythonPath ||
      this.env.SIX_PYTHON ||
      this._readBridgeConfig().pythonPath;
    return this._findPythonInfo(typeof explicit === "string" && explicit.trim() ? explicit.trim() : "");
  }

  resolveToolsDir() {
    const explicit = this.options.toolsDir || this.env.SIX_KONCHELGA_TOOLS_DIR;
    if (explicit) {
      const dir = path.resolve(explicit);
      if (fs.existsSync(path.join(dir, "editor_build.py"))) return dir;
      return null;
    }
    const bundled = path.join(this.runtimeDir, "tools");
    if (fs.existsSync(path.join(bundled, "editor_build.py"))) return bundled;
    const cfg = this._readBridgeConfig();
    if (typeof cfg.toolsDir === "string" && cfg.toolsDir.trim()) {
      const dir = path.resolve(cfg.toolsDir.trim());
      if (fs.existsSync(path.join(dir, "editor_build.py"))) return dir;
    }
    const roots = [__dirname, process.cwd(), ...this.extraSearchRoots];
    for (const root of roots) {
      if (!root) continue;
      const found = walkUpForTools(root);
      if (found) return found;
    }
    return null;
  }

  info() {
    return this._wrap(() => {
      const py = this.resolvePython();
      const toolsDir = this.resolveToolsDir();
      return {
        ok: true,
        available: true,
        platform: process.platform,
        python: py ? py.cmd : null,
        pythonPrefix: py ? py.prefix : [],
        pythonReady: Boolean(py && py.pillow),
        pythonFound: Boolean(py),
        toolsDir,
        runtimeDir: this.runtimeDir,
        script: toolsDir ? path.join(toolsDir, "editor_build.py") : null,
        toolsReady: Boolean(toolsDir && py && py.pillow),
        bridgeHome: this.homeDir,
        buildsRoot: this.buildsRoot,
        defaultsHint: {
          configFile: path.join(this.homeDir, "bridge-config.json"),
          envTools: "SIX_KONCHELGA_TOOLS_DIR",
          envPython: "SIX_PYTHON",
        },
      };
    });
  }

  /** First-run setup report using saved config + auto-detected defaults for unset values. */
  setup() {
    return this._wrap(() => this._setupReport());
  }

  /** Live validation of draft form values WITHOUT writing anything to bridge-config.json. */
  checkSetup(payload = {}) {
    return this._wrap(() => {
      if (payload !== undefined && payload !== null) {
        assertMap(payload, "checkSetup payload");
        assertKeys(payload, [...SETUP_KEYS], "checkSetup");
      }
      const draft = {};
      for (const k of SETUP_KEYS) {
        if (!Object.prototype.hasOwnProperty.call(payload || {}, k)) continue;
        const v = payload[k];
        if (v === undefined || v === null) {
          draft[k] = "";
          continue;
        }
        draft[k] = reqStr(v, k, { min: 0, max: 1024 });
      }
      return this._setupReport(draft);
    });
  }

  async saveSetup(payload) {
    return this._wrap(() => {
      assertMap(payload, "setup payload");
      assertKeys(payload, [...SETUP_KEYS, "setupDone"], "setup");
      const prev = this._readBridgeConfig();
      const next = {};
      for (const k of ["pythonPath", "toolsDir", ...SETUP_KEYS]) {
        if (typeof prev[k] === "string" && prev[k].trim()) next[k] = prev[k].trim();
      }
      if (prev.setupDone === true) next.setupDone = true;
      for (const k of SETUP_KEYS) {
        if (!Object.prototype.hasOwnProperty.call(payload, k)) continue;
        const raw = payload[k];
        if (raw === null || raw === undefined || String(raw).trim() === "") {
          delete next[k];
          continue;
        }
        const s = reqStr(String(raw), k, { min: 1, max: 1024 }).trim();
        if (k === "vodkaDir") next[k] = normalizeVodkaRoot(s);
        else if (k === "gameDir") next[k] = normalizeGameDir(s);
        else if (k === "ffmpegDir") {
          const p = path.resolve(stripOuterQuotes(s));
          next[k] = isFileNonEmpty(p) ? path.dirname(p) : p;
        } else if (k === "namesFile") {
          const p = path.resolve(stripOuterQuotes(s));
          next[k] = isDir(p) ? path.join(p, "names.txt") : p;
        } else {
          next[k] = k === "pythonPath" && !/[\\/]/.test(s) ? stripOuterQuotes(s) : path.resolve(stripOuterQuotes(s));
        }
      }
      if (Object.prototype.hasOwnProperty.call(payload, "setupDone")) {
        next.setupDone = reqBool(payload.setupDone, "setupDone");
      }
      this._writeBridgeConfig(next);
      this._pythonCache.clear();
      return { ...this._setupReport(), saved: true };
    });
  }

  _resolveFfmpeg(ffmpegDir) {
    const strictRaw = stripOuterQuotes(ffmpegDir || "");
    const dirCandidates = [];
    const addDir = (d) => {
      if (!d || !String(d).trim()) return;
      let p = path.resolve(stripOuterQuotes(d));
      try {
        if (fs.existsSync(p) && fs.statSync(p).isFile()) p = path.dirname(p);
      } catch {
        // keep path
      }
      if (/\.exe$/i.test(p)) p = path.dirname(p);
      dirCandidates.push(p);
      if (path.basename(p).toLowerCase() !== "bin") dirCandidates.push(path.join(p, "bin"));
    };
    if (strictRaw) {
      addDir(strictRaw);
    } else {
      addDir(this.env.SIX_FFMPEG);
      addDir(path.join(this.homeDir, "tools", "ffmpeg", "bin"));
      addDir(path.join(this.runtimeDir, "ffmpeg", "bin"));
      addDir("C:\\ffmpeg\\bin");
      const local = this.env.LOCALAPPDATA || process.env.LOCALAPPDATA;
      if (local) addDir(path.join(local, "Microsoft", "WinGet", "Links"));
      const pathVar = this.env.PATH || process.env.PATH || process.env.Path || "";
      for (const d of String(pathVar).split(path.delimiter)) {
        if (d && d.trim()) addDir(d);
      }
    }
    const seen = new Set();
    for (const d of dirCandidates) {
      const key = process.platform === "win32" ? d.toLowerCase() : d;
      if (seen.has(key)) continue;
      seen.add(key);
      const ff = path.join(d, "ffmpeg.exe");
      const fp = path.join(d, "ffprobe.exe");
      if (isFileNonEmpty(ff) && isFileNonEmpty(fp)) return { dir: d, ffmpeg: ff, ffprobe: fp };
    }
    return { dir: null, ffmpeg: null, ffprobe: null };
  }

  _detectSetup() {
    const searchBases = [];
    const addBase = (p) => {
      if (!p || !String(p).trim()) return;
      const r = path.resolve(String(p));
      if (!searchBases.some((x) => x.toLowerCase() === r.toLowerCase())) searchBases.push(r);
    };
    addBase("C:\\unreal_project");
    addBase("D:\\unreal_project");
    addBase("C:\\Games");
    addBase("D:\\Games");
    addBase("C:\\");
    addBase("D:\\");
    addBase(this.env.USERPROFILE || process.env.USERPROFILE);
    if (this.env.USERPROFILE || process.env.USERPROFILE) {
      addBase(path.join(this.env.USERPROFILE || process.env.USERPROFILE, "Desktop"));
    }
    for (const r of this.extraSearchRoots) {
      if (!r) continue;
      addBase(path.dirname(path.resolve(r)));
      addBase(path.resolve(r));
    }

    const looksLikeVodka = (dir) =>
      isDir(dir) && (isFileNonEmpty(path.join(dir, "vodka-launcher.exe")) || isDir(path.join(dir, "mods")));
    let vodkaDir = null;
    let gameDir = null;
    for (const base of searchBases) {
      if (!isDir(base)) continue;
      if (!vodkaDir) {
        const cand = path.join(base, "VODKA");
        if (looksLikeVodka(cand)) vodkaDir = cand;
      }
      if (!gameDir) {
        const direct = path.join(base, "jeff_alpha_project");
        if (isFileNonEmpty(path.join(direct, GAME_EXE_NAME))) {
          gameDir = direct;
        } else if (isFileNonEmpty(path.join(base, GAME_EXE_NAME))) {
          gameDir = base;
        }
      }
    }
    // Bounded shallow (1-level) fallback for custom folder names next to VODKA / on common roots.
    if (!gameDir || !vodkaDir) {
      for (const base of searchBases.slice(0, 8)) {
        if (!isDir(base)) continue;
        let subs = [];
        try {
          subs = fs.readdirSync(base).slice(0, 80);
        } catch {
          continue;
        }
        for (const s of subs) {
          if (!gameDir) {
            const g = path.join(base, s);
            if (isDir(g) && isFileNonEmpty(path.join(g, GAME_EXE_NAME))) gameDir = g;
          }
          if (!vodkaDir) {
            const v = path.join(base, s);
            if (looksLikeVodka(v) && (s.toLowerCase().includes("vodka") || isFileNonEmpty(path.join(v, "vodka-launcher.exe")))) {
              vodkaDir = v;
            }
          }
        }
        if (gameDir && vodkaDir) break;
      }
    }
    const py = this._findPythonInfo("");
    const ff = this._resolveFfmpeg("");
    const names = this._resolveNames("");
    return {
      vodkaDir: vodkaDir || null,
      gameDir: gameDir || null,
      ffmpegDir: ff.dir || null,
      pythonPath: py ? py.cmd : null,
      pythonVersion: py ? py.version : null,
      pythonPillow: py ? py.pillow : false,
      namesFile: names || null,
      baseStaging: this._resolveBaseStaging(),
      vicerpfPath: this._resolveVicerpfPath(),
    };
  }

  _setupReport(draft) {
    const cfg = this._readBridgeConfig();
    const configError = this._configLoadError || null;
    const str = (o, k) => (o && typeof o[k] === "string" && o[k].trim() ? o[k].trim() : "");
    const hasDraftKey = (k) => Boolean(draft) && Object.prototype.hasOwnProperty.call(draft, k);
    const detected = this._detectSetup();

    // VODKA
    const rawVodka = hasDraftKey("vodkaDir") ? stripOuterQuotes(draft.vodkaDir) : str(cfg, "vodkaDir") || detected.vodkaDir || "";
    const vodkaDir = rawVodka ? normalizeVodkaRoot(rawVodka) : "";
    const vodkaMods = vodkaDir ? path.join(vodkaDir, "mods") : "";
    const launcher = Boolean(vodkaDir && isFileNonEmpty(path.join(vodkaDir, "vodka-launcher.exe")));
    const modsExists = Boolean(vodkaMods && isDir(vodkaMods));
    const vodkaOk = Boolean(vodkaDir && (launcher || modsExists));
    const rpf = Boolean(vodkaMods && isDir(path.join(vodkaMods, "rpf")));
    const loader = Boolean(vodkaMods && isFileNonEmpty(path.join(vodkaMods, "vicerpf_mods.dll")));

    // Game
    const rawGame = hasDraftKey("gameDir") ? stripOuterQuotes(draft.gameDir) : str(cfg, "gameDir") || detected.gameDir || "";
    const gameDir = rawGame ? normalizeGameDir(rawGame) : "";
    const gameExe = gameDir ? path.join(gameDir, GAME_EXE_NAME) : "";
    const gameOk = Boolean(gameExe && isFileNonEmpty(gameExe));

    // Python (empty input = auto-detect; explicit input = probe exactly that interpreter)
    const rawPy = hasDraftKey("pythonPath") ? stripOuterQuotes(draft.pythonPath) : str(cfg, "pythonPath");
    const py = rawPy ? this._findPythonInfo(rawPy) : this._findPythonInfo("");
    const pythonOk = Boolean(py && py.ok);
    const pillowOk = Boolean(py && py.pillow);

    // ffmpeg
    const rawFf = hasDraftKey("ffmpegDir") ? stripOuterQuotes(draft.ffmpegDir) : str(cfg, "ffmpegDir");
    const ff = this._resolveFfmpeg(rawFf);
    const ffmpegOk = Boolean(ff.ffmpeg && ff.ffprobe);

    // names.txt
    const rawNames = hasDraftKey("namesFile") ? stripOuterQuotes(draft.namesFile) : str(cfg, "namesFile");
    const names = this._resolveNames(rawNames);
    const namesTarget = this._namesTargetFile(cfg, draft && hasDraftKey("namesFile") ? draft : undefined);

    // Bundled components (normally always present inside SIX RADIO EDITOR folder)
    const stagingPath = this._resolveBaseStaging(cfg);
    const stagingOk = fs.existsSync(path.join(stagingPath, "vicerpf-mod.json"));
    const vicerpfPath = this._resolveVicerpfPath(cfg);
    const vicerpfOk = isFileNonEmpty(vicerpfPath);
    const toolsDir = this.resolveToolsDir();

    const fields = {
      vodkaDir: {
        value: rawVodka,
        resolvedDir: vodkaDir,
        modsDir: vodkaMods,
        ok: vodkaOk,
        modsExists,
        rpf,
        loader,
        launcher,
      },
      gameDir: { value: rawGame, resolvedDir: gameDir, ok: gameOk, exe: gameExe },
      python: {
        value: rawPy,
        ok: pythonOk,
        pillow: pillowOk,
        pillowVersion: py ? py.pillowVersion : "",
        version: py ? py.version : null,
        path: py ? py.cmd : rawPy || null,
      },
      ffmpeg: { value: rawFf, ok: ffmpegOk, dir: ff.dir, ffmpeg: ff.ffmpeg, ffprobe: ff.ffprobe },
      names: { value: rawNames, ok: Boolean(names), path: names, target: namesTarget },
      baseStaging: { value: stagingPath, ok: stagingOk },
      vicerpf: { value: vicerpfPath, ok: vicerpfOk },
      tools: { value: toolsDir, ok: Boolean(toolsDir) },
    };
    const missing = [];
    if (!vodkaOk) missing.push("vodkaDir");
    if (!gameOk) missing.push("gameDir");
    if (!pythonOk) missing.push("python");
    else if (!pillowOk) missing.push("pillow");
    if (!ffmpegOk) missing.push("ffmpeg");
    if (!names) missing.push("names");
    if (!stagingOk) missing.push("baseStaging");
    if (!vicerpfOk) missing.push("vicerpf");
    if (!toolsDir) missing.push("tools");

    const warnings = [];
    if (vodkaOk && !loader) warnings.push("loader");

    const setupDone = cfg.setupDone === true;
    const configured = Boolean(setupDone || str(cfg, "vodkaDir") || str(cfg, "gameDir") || str(cfg, "pythonPath"));
    return {
      ok: true,
      setupDone,
      configured,
      ready: missing.length === 0,
      missing,
      warnings,
      configFile: path.join(this.homeDir, "bridge-config.json"),
      configError,
      fields,
      detected,
    };
  }

  // ------------------------------------------------------------------ storage & temp cleanup

  _collectCleanupTargets() {
    const targets = [];
    const push = (target, parent, opts = {}) => {
      const t = path.resolve(target);
      const p = path.resolve(parent);
      if (opts.contentsOnly ? !isInsideDir(t, p) : path.dirname(t) !== p) return;
      try {
        const st = fs.lstatSync(t);
        if (st.isSymbolicLink()) return;
        targets.push({ path: t, parent: p, contentsOnly: Boolean(opts.contentsOnly) });
      } catch {
        // absent
      }
    };

    // 1. Downloaded installers / archives (temporary by definition)
    const downloads = path.join(this.homeDir, "downloads");
    push(downloads, this.homeDir, { contentsOnly: true });

    // 2. Build staging folders (keep only jobs actively running/installing in this process)
    const keepDirs = new Set();
    for (const j of this.jobs.values()) {
      if ((j.state === "running" || j.state === "installing") && j.stagingDir) {
        keepDirs.add(path.resolve(j.stagingDir).toLowerCase());
      }
    }
    try {
      for (const name of fs.readdirSync(this.buildsRoot)) {
        const p = path.join(this.buildsRoot, name);
        if (name.startsWith("build-") && keepDirs.has(p.toLowerCase())) continue;
        if (name.startsWith("build-") || name.startsWith("eb_stage_") || name.startsWith("zmt_eb_")) {
          push(p, this.buildsRoot);
        }
      }
    } catch {
      // buildsRoot not created yet
    }

    // 3. Bridge temp folders in OS temp (strict prefix whitelist directly under tmpRoot)
    try {
      for (const name of fs.readdirSync(this.tmpRoot)) {
        if (name.startsWith("six-plan-") || name.startsWith("six-build-")) {
          push(path.join(this.tmpRoot, name), this.tmpRoot);
        }
      }
    } catch {
      // tmpRoot unreadable
    }

    // 4. AWC audio conversion cache (pure cache: rebuilt automatically on next build)
    const cacheDir = this.cacheDir || path.join(this.homeDir, "cache");
    push(cacheDir, path.dirname(cacheDir), { contentsOnly: true });

    // 5. Chromium caches inside profile/ (IndexedDB / localStorage user projects are NOT touched)
    const prof = this.profileDir;
    for (const rel of ["Cache", "Code Cache", "GPUCache", "DawnGraphiteCache", "DawnWebGPUCache"]) {
      push(path.join(prof, rel), prof);
    }
    push(path.join(prof, "Service Worker", "CacheStorage"), path.join(prof, "Service Worker"));
    return targets;
  }

  _storageReport() {
    const cleanTargets = this._collectCleanupTargets();
    const cleanableIn = (dir) => {
      const d = path.resolve(dir);
      let sum = 0;
      for (const t of cleanTargets) {
        const tp = path.resolve(t.path);
        if (tp.toLowerCase() === d.toLowerCase() || isInsideDir(tp, d)) {
          sum += t.contentsOnly ? dirSizeSync(tp).bytes : dirSizeSync(tp).bytes;
        }
      }
      return sum;
    };
    const mk = (id, p, kind, cleanable, note) => {
      const s = dirSizeSync(p);
      const cleanableBytes =
        id === "profile"
          ? cleanableIn(this.profileDir)
          : ["staging", "cache", "downloads"].includes(id)
            ? cleanableIn(p)
            : 0;
      return { id, path: path.resolve(p), kind, cleanable, note, bytes: s.bytes, files: s.files, exists: s.exists, cleanableBytes };
    };
    const cacheDir = this.cacheDir || path.join(this.homeDir, "cache");
    const items = [
      mk("home", this.homeDir, "root", false, "all-data"),
      mk("profile", this.profileDir, "user", false, "projects-and-ui-cache"),
      mk("staging", this.buildsRoot, "temp", true, "staging-builds"),
      mk("cache", cacheDir, "temp", true, "awc-cache"),
      mk("downloads", path.join(this.homeDir, "downloads"), "temp", true, "installers"),
      mk("tools", path.join(this.homeDir, "tools"), "tool", false, "managed-tools"),
      mk("state", this.stateDir || path.join(this.homeDir, "state"), "state", false, "install-state"),
      mk("backups", this.backupRoot || path.join(this.homeDir, "backups"), "backup", false, "rollback-backups"),
    ];
    // `home` already contains the other in-home folders, so never sum `items.bytes` directly.
    const homeItem = items.find((i) => i.id === "home");
    let totalBytes = homeItem ? homeItem.bytes : 0;
    for (const it of items) {
      if (it.id !== "home" && !isInsideDir(it.path, this.homeDir)) totalBytes += it.bytes;
    }
    // Sum unique clean-target sizes so overlapping containers are never counted twice.
    const seenClean = new Set();
    let cleanableBytes = 0;
    for (const t of cleanTargets) {
      const key = path.resolve(t.path).toLowerCase();
      if (seenClean.has(key)) continue;
      seenClean.add(key);
      cleanableBytes += dirSizeSync(t.path).bytes;
    }
    return {
      ok: true,
      homeDir: this.homeDir,
      configFile: path.join(this.homeDir, "bridge-config.json"),
      profileDir: this.profileDir,
      running: this.running.size > 0 || Boolean(this._setupActionRunning),
      items,
      totalBytes,
      cleanableBytes,
    };
  }

  storageInfo() {
    return this._wrap(() => this._storageReport());
  }

  async cleanupTemp() {
    return this._wrap(async () => {
      if (this.running.size > 0 || this._setupActionRunning) {
        return this._fail(
          "A build, install or setup task is currently running — wait for it to finish before cleaning temporary files",
          "task_running",
          2
        );
      }
      const targets = this._collectCleanupTargets();
      let freedBytes = 0;
      let removedCount = 0;
      let errors = 0;
      const rmEntry = (sp) => {
        let st;
        try {
          st = fs.lstatSync(sp);
        } catch {
          return;
        }
        if (st.isSymbolicLink()) return;
        const sz = st.isDirectory() ? dirSizeSync(sp).bytes : st.size;
        try {
          fs.rmSync(sp, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 });
          freedBytes += sz;
          removedCount++;
        } catch {
          errors++;
        }
      };
      for (const t of targets) {
        if (t.contentsOnly) {
          if (!isInsideDir(t.path, t.parent)) continue;
          try {
            for (const sub of fs.readdirSync(t.path)) rmEntry(path.join(t.path, sub));
          } catch {
            // directory absent
          }
        } else {
          if (path.dirname(t.path) !== t.parent) continue;
          rmEntry(t.path);
        }
      }
      if (this.clearWebCache) {
        try {
          await this.clearWebCache();
        } catch {
          // best-effort Chromium cache flush
        }
      }
      const storage = this._storageReport();
      return { ok: true, freedBytes, removedCount, errors, storage };
    });
  }

  // ------------------------------------------------------------------ one-click setup actions

  async setupAction(payload = {}) {
    return this._wrap(async () => {
      assertMap(payload, "setupAction payload");
      assertKeys(payload, ["action", "draft"], "setupAction");
      const action = reqStr(payload.action, "action", { min: 3, max: 40 });
      if (!SETUP_ACTIONS.includes(action)) {
        throw new ValidationError(`action must be one of ${SETUP_ACTIONS.join(", ")}`);
      }
      const draftRaw = payload.draft === undefined || payload.draft === null ? {} : payload.draft;
      assertMap(draftRaw, "draft");
      assertKeys(draftRaw, [...SETUP_KEYS], "draft");
      const draft = {};
      for (const k of SETUP_KEYS) {
        if (!Object.prototype.hasOwnProperty.call(draftRaw, k)) continue;
        draft[k] = draftRaw[k] === undefined || draftRaw[k] === null ? "" : reqStr(String(draftRaw[k]), k, { min: 0, max: 1024 });
      }
      if (this._setupActionRunning) {
        return this._fail("Another setup task is already running", "setup_busy", 2);
      }
      this._setupActionRunning = action;
      this._emit({ type: "setup-action-start", task: action });
      try {
        let result;
        if (action === "install_python") result = await this._actInstallPython(draft);
        else if (action === "install_pillow") result = await this._actInstallPillow(draft);
        else if (action === "install_ffmpeg") result = await this._actInstallFfmpeg(draft);
        else if (action === "build_names") result = await this._actBuildNames(draft);
        else result = await this._actInstallLoader(draft);
        this._emit({ type: "setup-action-end", task: action, ok: Boolean(result && result.ok) });
        return result;
      } catch (e) {
        this._emit({ type: "setup-action-end", task: action, ok: false, error: e && e.message ? e.message : String(e) });
        throw e;
      } finally {
        this._setupActionRunning = null;
      }
    });
  }

  _logSetup(task, line, stream = "bridge") {
    const clean = String(line || "").trimEnd();
    if (!clean) return;
    this._emit({ type: "setup-progress", task, line: clean.slice(0, 2000), stream });
  }

  async _downloadToFile(url, dest, { expectedSha256, shaUrl, maxBytes, task }) {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    if (fs.existsSync(dest)) {
      try {
        fs.rmSync(dest, { force: true });
      } catch {
        // overwritten below
      }
    }
    let expected = expectedSha256 ? expectedSha256.toLowerCase() : "";
    if (!expected && shaUrl) {
      this._logSetup(task, `checksum source: ${shaUrl}`);
      const r = await this.fetchImpl(shaUrl, { redirect: "follow" });
      if (!r || !r.ok) throw new Error(`could not download SHA-256 checksum (${r ? r.status : "network error"})`);
      const txt = await r.text();
      const m = String(txt).trim().match(/\b([0-9a-fA-F]{64})\b/);
      if (!m) throw new Error("could not parse SHA-256 checksum file");
      expected = m[1].toLowerCase();
    }

    this._logSetup(task, `download: ${url}`);
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), this.timeouts.download);
    try {
      const res = await this.fetchImpl(url, { method: "GET", redirect: "follow", signal: ctrl.signal });
      if (!res || !res.ok) throw new Error(`download failed (HTTP ${res ? res.status : "?"})`);
      const cl = res.headers && typeof res.headers.get === "function" ? Number(res.headers.get("content-length")) : NaN;
      if (Number.isFinite(cl) && cl > maxBytes) throw new Error(`download too large (${cl} bytes, limit ${maxBytes})`);

      const hash = crypto.createHash("sha256");
      let received = 0;
      let lastReport = Date.now();

      if (res.body && typeof res.body.getReader === "function") {
        const reader = res.body.getReader();
        const outStream = fs.createWriteStream(dest, { flags: "w" });
        try {
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            const buf = Buffer.from(value.buffer, value.byteOffset, value.byteLength);
            received += buf.length;
            if (received > maxBytes) throw new Error(`download exceeded limit (${maxBytes} bytes)`);
            hash.update(buf);
            if (!outStream.write(buf)) {
              await new Promise((r) => outStream.once("drain", r));
            }
            const now = Date.now();
            if (now - lastReport > 800) {
              lastReport = now;
              const pct = Number.isFinite(cl) && cl > 0 ? Math.round((received * 100) / cl) : null;
              this._logSetup(task, `downloaded ${(received / 1048576).toFixed(1)} MB${pct !== null ? ` (${pct}%)` : ""}`);
            }
          }
          await new Promise((resolve, reject) => {
            outStream.end((err) => (err ? reject(err) : resolve()));
          });
        } catch (err) {
          outStream.destroy();
          throw err;
        }
      } else if (res.body && typeof res.body.pipe === "function") {
        const ws = fs.createWriteStream(dest);
        const counter = async function* (src) {
          for await (const chunk of src) {
            const b = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
            received += b.length;
            if (received > maxBytes) throw new Error("download exceeded size limit");
            hash.update(b);
            yield b;
          }
        };
        await pipeline(Readable.from(counter(res.body)), ws);
      } else {
        const ab = await res.arrayBuffer();
        const buf = Buffer.from(ab);
        if (buf.length > maxBytes) throw new Error("download exceeded size limit");
        received = buf.length;
        hash.update(buf);
        fs.writeFileSync(dest, buf);
      }
      const digest = hash.digest("hex");
      if (expected && digest !== expected) {
        try { fs.rmSync(dest, { force: true }); } catch {}
        throw new Error(`SHA-256 mismatch: expected ${expected}, got ${digest}`);
      }
      this._logSetup(task, `downloaded & verified SHA-256 (${(received / 1048576).toFixed(1)} MB): ${digest.slice(0, 16)}…`);
      return { path: dest, sha256: digest, bytes: received };
    } finally {
      clearTimeout(timer);
    }
  }

  _spawnTool(cmd, args, { task, timeout, envExtra, cwd } = {}) {
    return new Promise((resolve) => {
      const env = {
        ...process.env,
        ...this.env,
        PYTHONUTF8: "1",
        PYTHONIOENCODING: "utf-8",
        PYTHONDONTWRITEBYTECODE: "1",
        ...(envExtra || {}),
      };
      const runCwd = cwd || (fs.mkdirSync(this.homeDir, { recursive: true }), this.homeDir);
      let child;
      try {
        child = this.spawnImpl(cmd, args, {
          shell: false,
          windowsHide: true,
          cwd: runCwd,
          env,
          stdio: ["ignore", "pipe", "pipe"],
        });
      } catch (e) {
        resolve({ exitCode: -1, stdout: "", stderrTail: String(e.message || e), spawnError: String(e.message || e), timedOut: false });
        return;
      }
      let out = "";
      let errTail = "";
      let settled = false;
      let timedOutFlag = false;
      const MAX_OUT = 4 * 1024 * 1024;
      const decOut = new StringDecoder("utf8");
      const decErr = new StringDecoder("utf8");
      let bufOut = "";
      let bufErr = "";

      const emitLines = (text, isErr, final) => {
        const lines = text.split(/\r?\n/);
        const keep = final ? "" : lines.pop() || "";
        for (const l of lines) {
          const s = l.trimEnd();
          if (s) this._logSetup(task || "setup", s, isErr ? "stderr" : "stdout");
        }
        return keep;
      };

      const timer = setTimeout(() => {
        timedOutFlag = true;
        this._logSetup(task || "setup", `operation timed out after ${Math.round(timeout / 1000)}s — terminating`);
        this._killTree(child);
      }, timeout || this.timeouts.setupAction);

      child.stdout.on("data", (c) => {
        const s = decOut.write(Buffer.isBuffer(c) ? c : Buffer.from(c));
        out = (out + s).slice(-MAX_OUT);
        bufOut = emitLines(bufOut + s, false, false);
      });
      child.stderr.on("data", (c) => {
        const s = decErr.write(Buffer.isBuffer(c) ? c : Buffer.from(c));
        errTail = (errTail + s).slice(-16000);
        bufErr = emitLines(bufErr + s, true, false);
      });
      const finish = (exitCode, spawnErr) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        emitLines(bufOut + decOut.end(), false, true);
        emitLines(bufErr + decErr.end(), true, true);
        resolve({
          exitCode: typeof exitCode === "number" ? exitCode : -1,
          stdout: out,
          stderrTail: errTail,
          timedOut: timedOutFlag,
          spawnError: spawnErr,
        });
      };
      child.on("error", (e) => finish(-1, e.message || String(e)));
      child.on("close", (code) => finish(typeof code === "number" ? code : -1, undefined));
    });
  }

  async _ensurePillowFor(pyInfo, task) {
    const pyArgs = (extra) => [...pyInfo.prefix, ...extra];
    let r = await this._spawnTool(
      pyInfo.cmd,
      pyArgs(["-m", "pip", "install", "--disable-pip-version-check", "--no-warn-script-location", "pillow"]),
      { task, timeout: this.timeouts.pipInstall }
    );
    if (r.exitCode !== 0 && /ensurepip|No module named pip/i.test(r.stderrTail)) {
      await this._spawnTool(pyInfo.cmd, pyArgs(["-m", "ensurepip", "--upgrade"]), {
        task,
        timeout: this.timeouts.pipInstall,
      });
      r = await this._spawnTool(
        pyInfo.cmd,
        pyArgs(["-m", "pip", "install", "--disable-pip-version-check", "--no-warn-script-location", "pillow"]),
        { task, timeout: this.timeouts.pipInstall }
      );
    }
    if (r.exitCode !== 0) {
      r = await this._spawnTool(
        pyInfo.cmd,
        pyArgs(["-m", "pip", "install", "--user", "--disable-pip-version-check", "--no-warn-script-location", "pillow"]),
        { task, timeout: this.timeouts.pipInstall }
      );
    }
    this._pythonCache.clear();
    const check = this._probePython(pyInfo.cmd, pyInfo.prefix);
    if (!check || !check.pillow) {
      throw new Error(
        `Pillow install failed (rc=${r.exitCode}): ${(r.stderrTail || "see log").split(/\r?\n/).filter(Boolean).slice(-3).join(" ")}`
      );
    }
    return check;
  }

  async _actInstallPython(draft) {
    const task = "install_python";
    const downloads = path.join(this.homeDir, "downloads");
    const installer = path.join(downloads, `python-${PYTHON_INSTALL_VERSION}-amd64.exe`);

    let reuse = false;
    if (isFileNonEmpty(installer)) {
      try {
        if (sha256FileSafe(installer).toLowerCase() === PYTHON_INSTALL_SHA256) reuse = true;
      } catch {
        // re-download
      }
    }
    if (!reuse) {
      await this._downloadToFile(PYTHON_INSTALL_URL, installer, {
        expectedSha256: PYTHON_INSTALL_SHA256,
        maxBytes: PYTHON_INSTALL_MAX_BYTES,
        task,
      });
    } else {
      this._logSetup(task, "using already downloaded & verified Python installer");
    }

    const targetDir = path.join(this.homeDir, "tools", "python");
    fs.mkdirSync(path.dirname(targetDir), { recursive: true });
    this._logSetup(task, `installing Python ${PYTHON_INSTALL_VERSION} into ${targetDir}`);
    const r = await this._spawnTool(
      installer,
      [
        "/quiet",
        "InstallAllUsers=0",
        `TargetDir=${targetDir}`,
        "PrependPath=1",
        "Include_pip=1",
        "Include_launcher=1",
        "Include_test=0",
        "Include_doc=0",
        "Shortcuts=0",
        "AssociateFiles=0",
      ],
      { task, timeout: 12 * 60 * 1000 }
    );
    if (r.exitCode !== 0 && r.exitCode !== 3010) {
      throw new Error(`Python installer failed (rc=${r.exitCode})${r.stderrTail ? ": " + r.stderrTail.slice(-300) : ""}`);
    }
    try { fs.rmSync(installer, { force: true }); } catch {}

    this._pythonCache.clear();
    let pyExe = path.join(targetDir, "python.exe");
    if (!isFileNonEmpty(pyExe)) {
      const found = this._findPythonInfo("");
      if (found) pyExe = found.cmd;
    }
    let info = this._probePython(pyExe, []);
    if (!info || !info.ok) {
      throw new Error("Python was installed but python.exe could not be verified (try restarting the editor)");
    }
    this._logSetup(task, `Python ${info.version} installed — installing Pillow (PIL)…`);
    info = await this._ensurePillowFor(info, task);
    this._patchConfig({ pythonPath: info.cmd });
    this._logSetup(task, `Python ${info.version} + Pillow ${info.pillowVersion || ""} ready`);
    return { ok: true, action: task, pythonPath: info.cmd, report: this._setupReport() };
  }

  async _actInstallPillow(draft) {
    const task = "install_pillow";
    const rawPy = stripOuterQuotes(draft.pythonPath || "") || undefined;
    const py = this._findPythonInfo(rawPy || this._readBridgeConfig().pythonPath || "");
    if (!py || !py.ok) throw new Error("Python 3.10+ not found — install Python first");
    this._logSetup(task, `installing Pillow into ${py.cmd}`);
    const info = await this._ensurePillowFor(py, task);
    if (rawPy) this._patchConfig({ pythonPath: info.cmd });
    return { ok: true, action: task, pythonPath: info.cmd, report: this._setupReport() };
  }

  async _actInstallFfmpeg() {
    const task = "install_ffmpeg";
    const downloads = path.join(this.homeDir, "downloads");
    const zipPath = path.join(downloads, "ffmpeg-release-essentials.zip");
    const destBin = path.join(this.homeDir, "tools", "ffmpeg", "bin");
    await this._downloadToFile(FFMPEG_ZIP_URL, zipPath, {
      shaUrl: FFMPEG_SHA_URL,
      maxBytes: FFMPEG_ZIP_MAX_BYTES,
      task,
    });
    this._logSetup(task, `extracting ffmpeg.exe & ffprobe.exe into ${destBin}`);
    const written = extractZipSelected(
      zipPath,
      destBin,
      (name) => {
        const lower = name.toLowerCase();
        if (!lower.includes("/bin/")) return null;
        const base = name.split("/").pop().toLowerCase();
        if (base === "ffmpeg.exe" || base === "ffprobe.exe") return base;
        return null;
      },
      { overwrite: true }
    );
    try { fs.rmSync(zipPath, { force: true }); } catch {}
    const ff = path.join(destBin, "ffmpeg.exe");
    const fp = path.join(destBin, "ffprobe.exe");
    if (written.length !== 2 || !isFileNonEmpty(ff) || !isFileNonEmpty(fp)) {
      throw new Error("ffmpeg archive did not contain both ffmpeg.exe and ffprobe.exe");
    }
    this._patchConfig({ ffmpegDir: destBin });
    this._logSetup(task, "ffmpeg and ffprobe installed (zip archive removed)");
    return { ok: true, action: task, ffmpegDir: destBin, report: this._setupReport() };
  }

  async _actBuildNames(draft) {
    const task = "build_names";
    const cfg = this._readBridgeConfig();
    const rawGame = stripOuterQuotes(draft.gameDir || "") || cfg.gameDir || this._detectSetup().gameDir || "";
    const gameDir = rawGame ? normalizeGameDir(rawGame) : "";
    const gameExe = gameDir ? path.join(gameDir, GAME_EXE_NAME) : "";
    if (!gameDir || !isFileNonEmpty(gameExe)) {
      throw new Error(`cannot create names list: ${GAME_EXE_NAME} not found in "${gameDir}" — set the game folder first`);
    }
    const vicerpf = this._resolveVicerpfPath(cfg);
    if (!isFileNonEmpty(vicerpf)) throw new Error("vicerpf.exe not found");
    const target = this._namesTargetFile(cfg, draft);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    this._logSetup(task, `building names list from game files into ${target} (this can take several minutes)…`);
    const r = await this._spawnTool(
      vicerpf,
      ["names", "build", gameDir, "--exe", gameExe, "--names", target, "--json"],
      { task, timeout: this.timeouts.setupAction, envExtra: { VICERPF_NAMES: target } }
    );
    if (r.exitCode !== 0 || !isFileNonEmpty(target)) {
      throw new Error(`vicerpf names build failed (rc=${r.exitCode})${r.stderrTail ? ": " + r.stderrTail.slice(-300) : ""}`);
    }
    this._patchConfig({ namesFile: target });
    this._logSetup(task, `names list ready (${(fs.statSync(target).size / 1048576).toFixed(1)} MB)`);
    return { ok: true, action: task, namesFile: target, report: this._setupReport() };
  }

  async _actInstallLoader(draft) {
    const task = "install_loader";
    const cfg = this._readBridgeConfig();
    const rawVodka = stripOuterQuotes(draft.vodkaDir || "") || cfg.vodkaDir || this._detectSetup().vodkaDir || "";
    const vodkaDir = rawVodka ? normalizeVodkaRoot(rawVodka) : "";
    if (!vodkaDir || !(isFileNonEmpty(path.join(vodkaDir, "vodka-launcher.exe")) || isDir(path.join(vodkaDir, "mods")))) {
      throw new Error("VODKA folder is not valid — set the VODKA folder first");
    }
    const rawGame = stripOuterQuotes(draft.gameDir || "") || cfg.gameDir || this._detectSetup().gameDir || "";
    const gameDir = rawGame ? normalizeGameDir(rawGame) : "";
    const gameExe = gameDir ? path.join(gameDir, GAME_EXE_NAME) : "";
    if (!gameExe || !isFileNonEmpty(gameExe)) {
      throw new Error("game_scarlett_master.exe not found — set the game folder first");
    }
    const vicerpf = this._resolveVicerpfPath(cfg);
    if (!isFileNonEmpty(vicerpf)) throw new Error("vicerpf.exe not found");

    const vodkaMods = path.join(vodkaDir, "mods");
    if (path.basename(vodkaMods).toLowerCase() !== "mods" || isInsideDir(vodkaMods, gameDir) || isInsideDir(gameDir, vodkaMods)) {
      throw new Error("unsafe loader target path refused");
    }
    const tl = await this._spawnTool("tasklist", ["/FI", `IMAGENAME eq ${GAME_EXE_NAME}`, "/FO", "CSV", "/NH"], {
      task,
      timeout: 30000,
    });
    if (tl.exitCode === 0 && String(tl.stdout).toLowerCase().includes(GAME_EXE_NAME.toLowerCase())) {
      throw new Error("close the game before installing vicerpf_mods.dll");
    }
    this._logSetup(task, "installing official vicerpf_mods.dll loader (SHA-256 verified by vicerpf)…");
    const args = ["mod", "loader", "--mods", vodkaMods, "--layer", "vodka", "--yes", "--json"];
    if (isFileNonEmpty(gameExe)) args.push("--exe", gameExe);
    const r = await this._spawnTool(vicerpf, args, { task, timeout: 5 * 60 * 1000 });
    const loaderPath = path.join(vodkaMods, "vicerpf_mods.dll");
    if (r.exitCode !== 0 || !isFileNonEmpty(loaderPath)) {
      throw new Error(`mod loader install failed (rc=${r.exitCode})${r.stderrTail ? ": " + r.stderrTail.slice(-300) : ""}`);
    }
    this._logSetup(task, "vicerpf_mods.dll installed");
    return { ok: true, action: task, loaderPath, report: this._setupReport() };
  }

  _scriptPathOrFail() {
    const toolsDir = this.resolveToolsDir();
    if (!toolsDir) {
      const err = new Error("editor_build.py tools directory not found in SIX RADIO EDITOR runtime");
      err.code = "tools_not_found";
      err.exitCode = 2;
      throw err;
    }
    const py = this.resolvePython();
    if (!py || !py.ok) {
      const err = new Error("Python 3.10+ not found (install it from Setup or set pythonPath)");
      err.code = "python_not_found";
      err.exitCode = 2;
      throw err;
    }
    if (!py.pillow) {
      const err = new Error("Python Pillow (PIL) package is not installed — click Install Pillow in Setup");
      err.code = "pillow_missing";
      err.exitCode = 2;
      throw err;
    }
    return { py, script: path.join(toolsDir, "editor_build.py") };
  }

  _validateTarget(p, { defaultProfile = "vodka", allowStateDir = false } = {}) {
    const profile = p.profile === undefined ? defaultProfile : p.profile;
    if (!TARGET_PROFILES.includes(profile)) {
      throw new ValidationError(`profile must be one of ${TARGET_PROFILES.join(", ")}`);
    }
    let customModsDir;
    if (profile === "custom") {
      customModsDir = reqStr(p.customModsDir, "customModsDir", { min: 1, max: 1024 }).trim();
      if (!customModsDir) throw new ValidationError("customModsDir must not be blank for profile 'custom'");
    } else if (p.customModsDir !== undefined && p.customModsDir !== null) {
      throw new ValidationError("customModsDir is only valid when profile is 'custom'");
    }
    const layer = optStr(p.layer, "layer", { min: 1, max: 32 });
    if (layer !== undefined && !VICERPF_LAYERS.includes(layer)) {
      throw new ValidationError(`layer must be one of ${VICERPF_LAYERS.join(", ")}`);
    }
    if (profile === "vodka" && layer !== undefined && layer !== "vodka") {
      throw new ValidationError("target profile 'vodka' only supports layer 'vodka'");
    }
    const targetArgs = ["--profile", profile];
    if (customModsDir) targetArgs.push("--custom-mods-dir", customModsDir);
    if (layer) targetArgs.push("--layer", layer);
    if (allowStateDir && this.stateDir) targetArgs.push("--state-dir", this.stateDir);
    const targetKey =
      profile === "custom"
        ? `custom:${process.platform === "win32" ? path.resolve(customModsDir).toLowerCase() : path.resolve(customModsDir)}|${layer || "default"}`
        : "vodka";
    return { targetArgs, targetKey, profile, customModsDir, layer };
  }

  _pushTargetCommon(extraAllowed = []) {
    return ["profile", "customModsDir", "layer", ...extraAllowed];
  }

  async targets(payload = {}) {
    return this._wrap(async () => {
      if (payload !== undefined && payload !== null) assertMap(payload, "targets payload");
      const p = payload || {};
      assertKeys(p, this._pushTargetCommon(), "targets");
      const { targetArgs } = this._validateTarget(p, { defaultProfile: "vodka", allowStateDir: true });
      const r = await this._runPython("targets", [...targetArgs], {
        timeout: this.timeouts.targets,
        requestId: this._optRequestId(p),
      });
      return this._mergeReport(r, "targets");
    });
  }

  async status(payload = {}) {
    return this._wrap(async () => {
      if (payload !== undefined && payload !== null) assertMap(payload, "status payload");
      const p = payload || {};
      assertKeys(p, ["customModsDir", "requestId"], "status");
      const customModsDir = optPathStr(p.customModsDir, "customModsDir");
      const requestId = this._optRequestId(p);
      const vRes = await this._callTargetsInner({ profile: "vodka" }, requestId);
      const out = {
        ok: vRes.ok,
        statuses: { vodka: vRes },
        defaults: vRes.defaults || null,
        customModsDir: customModsDir || null,
      };
      if (customModsDir) {
        const cRes = await this._callTargetsInner(
          { profile: "custom", customModsDir },
          requestId
        );
        out.statuses.custom = cRes;
        if (!cRes.ok) out.ok = false;
      }
      if (!out.ok) out.error = vRes.error || (out.statuses.custom && out.statuses.custom.error) || "status failed";
      return out;
    });
  }

  async _callTargetsInner(t, requestId) {
    const { targetArgs } = this._validateTarget(t, { defaultProfile: "vodka", allowStateDir: true });
    const r = await this._runPython("targets", [...targetArgs], {
      timeout: this.timeouts.targets,
      requestId,
    });
    return this._mergeReport(r, "targets");
  }

  _optRequestId(p) {
    if (p.requestId === undefined || p.requestId === null) return undefined;
    const s = reqStr(p.requestId, "requestId", { min: 1, max: 80 });
    if (!REQ_ID_RE.test(s)) throw new ValidationError("requestId must match /^[A-Za-z0-9_-]{1,80}$/");
    return s;
  }

  _mergeReport(r, op) {
    const rep = r.report && typeof r.report === "object" ? r.report : {};
    const base = { ...rep, op, exitCode: r.exitCode };
    const reportOk = rep.ok === undefined ? r.exitCode === 0 : Boolean(rep.ok);
    const ok = r.exitCode === 0 && reportOk && !r.timedOut && !r.cancelled && !r.spawnError && !r.parseError;
    base.ok = ok;
    if (!ok) {
      base.code = rep.code || r.code || (r.timedOut ? "timeout" : r.cancelled ? "cancelled" : "python_failed");
      base.error =
        rep.error ||
        (r.timedOut ? `operation timed out after ${r.timeoutMs} ms` : null) ||
        (r.cancelled ? "operation cancelled by user" : null) ||
        (r.spawnError ? `failed to spawn Python: ${r.spawnError}` : null) ||
        (r.parseError ? `could not parse Python JSON report: ${r.parseError}` : null) ||
        `Python exited with code ${r.exitCode}`;
      if (r.stderrTail) base.stderrTail = r.stderrTail.slice(-6000);
    }
    return base;
  }

  async plan(payload) {
    return this._wrap(async () => {
      assertMap(payload, "plan payload");
      assertKeys(
        payload,
        ["bundle", "bundleBase64", "baseStaging", "pins", "keepOriginalLoudness", "deep", "requestId"],
        "plan"
      );
      const requestId = this._optRequestId(payload);
      const buf = extractBundleBuffer(payload, this.maxBundleBytes);
      const baseStaging = optPathStr(payload.baseStaging, "baseStaging");
      const pins = validatePins(payload.pins);
      const keepOriginalLoudness = optBool(payload.keepOriginalLoudness, "keepOriginalLoudness") || false;
      const deep = optBool(payload.deep, "deep") || false;
      const { py, script } = this._scriptPathOrFail();

      const tmp = fs.mkdtempSync(path.join(this.tmpRoot, "six-plan-"));
      try {
        const zipPath = path.join(tmp, "project-bundle.zip");
        fs.writeFileSync(zipPath, buf);
        const args = [...py.prefix, script, "plan", "--project", zipPath];
        if (baseStaging) args.push("--staging", baseStaging);
        if (pins) {
          const pinsPath = path.join(tmp, "pins.json");
          fs.writeFileSync(pinsPath, JSON.stringify(pins), "utf8");
          args.push("--pins", pinsPath);
        }
        if (keepOriginalLoudness) args.push("--keep-original-loudness");
        if (deep) args.push("--deep");
        const r = await this._spawnPython(py.cmd, args, {
          op: "plan",
          timeout: this.timeouts.plan,
          requestId,
        });
        return this._mergeReport(r, "plan");
      } finally {
        this._rmTempDir(tmp, "six-plan-");
      }
    });
  }

  async build(payload) {
    return this._wrap(async () => {
      assertMap(payload, "build payload");
      assertKeys(
        payload,
        ["bundle", "bundleBase64", "baseStaging", "pins", "keepOriginalLoudness", "version", "requestId"],
        "build"
      );
      const requestId = this._optRequestId(payload);
      const buf = extractBundleBuffer(payload, this.maxBundleBytes);
      const baseStaging = optPathStr(payload.baseStaging, "baseStaging");
      const pins = validatePins(payload.pins);
      const keepOriginalLoudness = optBool(payload.keepOriginalLoudness, "keepOriginalLoudness") || false;
      const version = optStr(payload.version, "version", { min: 5, max: 40 });
      if (version !== undefined && !VERSION_RE.test(version)) {
        throw new ValidationError("version must look like X.Y.Z (e.g. 0.48.1)");
      }
      const { py, script } = this._scriptPathOrFail();

      const jobId = this._newJobId();
      fs.mkdirSync(this.buildsRoot, { recursive: true });
      const outDir = path.join(this.buildsRoot, `build-${jobId}`);
      if (fs.existsSync(outDir)) {
        throw new ValidationError(`internal build output path unexpectedly exists: ${outDir}`);
      }
      const tmp = fs.mkdtempSync(path.join(this.tmpRoot, "six-build-"));
      this.jobs.set(jobId, {
        jobId,
        requestId,
        op: "build",
        state: "running",
        stagingDir: null,
        verifiedOk: false,
        createdAt: Date.now(),
      });
      this._emit({ type: "job-start", jobId, requestId, op: "build" });
      try {
        const zipPath = path.join(tmp, "project-bundle.zip");
        fs.writeFileSync(zipPath, buf);
        const args = [...py.prefix, script, "build", "--project", zipPath, "--out", outDir];
        if (baseStaging) args.push("--staging", baseStaging);
        if (pins) {
          const pinsPath = path.join(tmp, "pins.json");
          fs.writeFileSync(pinsPath, JSON.stringify(pins), "utf8");
          args.push("--pins", pinsPath);
        }
        if (keepOriginalLoudness) args.push("--keep-original-loudness");
        if (version) args.push("--version", version);
        if (this.cacheDir) args.push("--cache-dir", this.cacheDir);
        args.push("--imported-awc-dir", this._importedAwcStoreDir());

        const r = await this._spawnPython(py.cmd, args, {
          op: "build",
          timeout: this.timeouts.build,
          requestId,
          jobId,
        });
        const rep = r.report && typeof r.report === "object" ? r.report : {};
        const resolvedOut = path.resolve(outDir);
        const reportedDir = rep.staging_dir ? path.resolve(String(rep.staging_dir)) : resolvedOut;
        const modCheckOk = rep.mod_check ? rep.mod_check.ok !== false : true;
        const success =
          r.exitCode === 0 &&
          rep.ok === true &&
          rep.published !== false &&
          modCheckOk &&
          !r.timedOut &&
          !r.cancelled &&
          reportedDir === resolvedOut &&
          fs.existsSync(path.join(resolvedOut, "vicerpf-mod.json"));

        if (success) {
          const manPath = path.join(resolvedOut, "vicerpf-mod.json");
          const manifestSha256 = sha256FileSafe(manPath);
          this.jobs.set(jobId, {
            jobId,
            requestId,
            op: "build",
            state: "built",
            stagingDir: resolvedOut,
            manifestSha256,
            version: rep.version || null,
            modName: rep.mod_name || null,
            verifiedOk: true,
            createdAt: Date.now(),
          });
          const merged = this._mergeReport(r, "build");
          merged.jobId = jobId;
          merged.verifiedOk = true;
          merged.stagingDir = resolvedOut;
          merged.canInstall = true;
          this._emit({ type: "job-end", jobId, requestId, op: "build", ok: true, exitCode: r.exitCode });
          return merged;
        }

        this.jobs.delete(jobId);
        // outDir is only ever removed when it is our exact per-job path under buildsRoot
        if (path.resolve(outDir).dirname === path.resolve(this.buildsRoot) && path.basename(outDir) === `build-${jobId}`) {
          try {
            fs.rmSync(outDir, { recursive: true, force: true, maxRetries: 4, retryDelay: 200 });
          } catch {
            // best-effort cleanup of unpublished leftovers; Python already refuses to publish failures
          }
        }
        const merged = this._mergeReport(r, "build");
        merged.jobId = jobId;
        merged.verifiedOk = false;
        merged.canInstall = false;
        this._emit({ type: "job-end", jobId, requestId, op: "build", ok: false, exitCode: r.exitCode });
        return merged;
      } finally {
        this._rmTempDir(tmp, "six-build-");
      }
    });
  }

  async verify(payload) {
    return this._wrap(async () => {
      assertMap(payload, "verify payload");
      assertKeys(payload, this._pushTargetCommon(["jobId", "expected", "requestId"]), "verify");
      const requestId = this._optRequestId(payload);
      let expectedDir;
      if (payload.jobId !== undefined) {
        reqStr(payload.jobId, "jobId", { min: 1, max: 100 });
        const job = this.jobs.get(payload.jobId);
        if (!job || !job.stagingDir) throw new ValidationError(`unknown build jobId ${payload.jobId}`);
        expectedDir = job.stagingDir;
      } else {
        expectedDir = reqStr(payload.expected, "expected", { min: 1, max: 1024 });
      }
      const { targetArgs } = this._validateTarget(payload, { defaultProfile: "vodka" });
      const { py, script } = this._scriptPathOrFail();
      const args = [...py.prefix, script, "verify", "--expected", expectedDir, ...targetArgs];
      const r = await this._spawnPython(py.cmd, args, {
        op: "verify",
        timeout: this.timeouts.verify,
        requestId,
        jobId: payload.jobId,
      });
      const merged = this._mergeReport(r, "verify");
      merged.allPass = Boolean(merged.ALL_PASS);
      return merged;
    });
  }

  async install(payload) {
    return this._wrap(async () => {
      assertMap(payload, "install payload");
      assertKeys(
        payload,
        this._pushTargetCommon(["jobId", "closedConfirmed", "requestId"]),
        "install"
      );
      if (payload.closedConfirmed !== true) {
        return this._fail(
          "Install refused: confirm that the game is closed (closedConfirmed must be true)",
          "closed_required",
          2
        );
      }
      const jobId = reqStr(payload.jobId, "jobId", { min: 1, max: 100 });
      if (!JOB_ID_RE.test(jobId)) throw new ValidationError("jobId format is invalid");
      const { targetArgs, targetKey } = this._validateTarget(payload, {
        defaultProfile: "vodka",
        allowStateDir: true,
      });
      // Target lock is checked BEFORE the job state: while an install is running the job is in
      // state "installing", and a concurrent request for the same target must report target_busy
      // (not job_not_verified) without spawning Python.
      if (this.activeTargets.has(targetKey)) {
        return this._fail(
          "Another install or rollback is already running on this target",
          "target_busy",
          2
        );
      }
      const job = this.jobs.get(jobId);
      if (!job) {
        return this._fail(
          "Install refused: unknown jobId — build the project in this editor session first",
          "unknown_job",
          2
        );
      }
      if (!job.verifiedOk || job.state !== "built" || !job.stagingDir) {
        return this._fail(
          `Install refused: job ${jobId} is not in a verified built state (state=${job.state}, verifiedOk=${job.verifiedOk})`,
          "job_not_verified",
          2
        );
      }
      const manPath = path.join(job.stagingDir, "vicerpf-mod.json");
      if (!fs.existsSync(manPath)) {
        return this._fail("Staging folder from this build is missing on disk — rebuild", "staging_missing", 2);
      }
      const currentSha = sha256FileSafe(manPath);
      if (currentSha !== job.manifestSha256) {
        return this._fail(
          "Staging manifest changed after build — refusing to install an unverified modified staging",
          "staging_modified",
          2
        );
      }
      const lockToken = Symbol("install-lock");
      this.activeTargets.set(targetKey, { op: "install", token: lockToken });
      const runJobToken = Symbol("install-run");
      try {
        const { py, script } = this._scriptPathOrFail();
        const args = [...py.prefix, script, "install", "--staging", job.stagingDir, ...targetArgs, "--closed"];
        if (this.backupRoot) args.push("--backup-root", this.backupRoot);
        job.state = "installing";
        this._emit({ type: "job-start", jobId, requestId: payload.requestId, op: "install" });
        const r = await this._spawnPython(py.cmd, args, {
          op: "install",
          timeout: this.timeouts.install,
          requestId: payload.requestId,
          jobId,
          token: runJobToken,
        });
        const merged = this._mergeReport(r, "install");
        merged.jobId = jobId;
        merged.allPass = Boolean(merged.verify && merged.verify.ALL_PASS);
        merged.installedVerified = Boolean(
          merged.ok &&
            merged.allPass &&
            merged.game_folder_untouched !== false &&
            merged.loader_untouched !== false
        );
        merged.ok = merged.ok && merged.installedVerified;
        if (!merged.ok && merged.installedVerified !== true) {
          merged.error =
            merged.error ||
            "Install did not pass full post-install read-back verification — do NOT treat as installed; check Rollback";
        }
        this._emit({
          type: "job-end",
          jobId,
          requestId: payload.requestId,
          op: "install",
          ok: merged.ok,
          exitCode: merged.exitCode,
        });
        return merged;
      } finally {
        if (job.state === "installing") job.state = "built";
        if (this.activeTargets.get(targetKey)?.token === lockToken) this.activeTargets.delete(targetKey);
      }
    });
  }

  async rollback(payload) {
    return this._wrap(async () => {
      assertMap(payload, "rollback payload");
      assertKeys(payload, this._pushTargetCommon(["closedConfirmed", "requestId"]), "rollback");
      if (payload.closedConfirmed !== true) {
        return this._fail(
          "Rollback refused: confirm that the game is closed (closedConfirmed must be true)",
          "closed_required",
          2
        );
      }
      const requestId = this._optRequestId(payload);
      const { targetArgs, targetKey } = this._validateTarget(payload, {
        defaultProfile: "vodka",
        allowStateDir: true,
      });
      const lockToken = Symbol("rollback-lock");
      if (this.activeTargets.has(targetKey)) {
        return this._fail(
          "Another install or rollback is already running on this target",
          "target_busy",
          2
        );
      }
      this.activeTargets.set(targetKey, { op: "rollback", token: lockToken });
      try {
        const { py, script } = this._scriptPathOrFail();
        const args = [...py.prefix, script, "rollback", ...targetArgs, "--closed"];
        const r = await this._spawnPython(py.cmd, args, {
          op: "rollback",
          timeout: this.timeouts.rollback,
          requestId,
        });
        const merged = this._mergeReport(r, "rollback");
        merged.rolledBack = Boolean(
          merged.ok && merged.game_folder_untouched !== false && merged.loader_untouched !== false
        );
        merged.ok = merged.ok && merged.rolledBack;
        return merged;
      } finally {
        if (this.activeTargets.get(targetKey)?.token === lockToken) this.activeTargets.delete(targetKey);
      }
    });
  }

  async cancel(payload = {}) {
    return this._wrap(async () => {
      if (payload !== undefined && payload !== null) assertMap(payload, "cancel payload");
      const p = payload || {};
      assertKeys(p, ["requestId", "jobId"], "cancel");
      const requestId = optStr(p.requestId, "requestId", { min: 1, max: 80 });
      const jobId = optStr(p.jobId, "jobId", { min: 1, max: 100 });
      if (!requestId && !jobId) throw new ValidationError("cancel requires requestId or jobId");
      let killed = 0;
      for (const entry of Array.from(this.running.values())) {
        if ((requestId && entry.requestId === requestId) || (jobId && entry.jobId === jobId)) {
          entry.cancelled = true;
          this._killTree(entry.child);
          killed++;
        }
      }
      return { ok: true, cancelledProcesses: killed };
    });
  }

  cancelAll() {
    for (const entry of Array.from(this.running.values())) {
      entry.cancelled = true;
      this._killTree(entry.child);
    }
  }

  /**
   * Base-layer station library: reads `<mods>/konchelga_radio/editor_library.json`
   * (schema six.radio.library/1) next to the resolved tools dir and returns its stations
   * with icons inlined as data URLs. Read-only; never spawns Python.
   */
  library() {
    return this._wrap(() => {
      const toolsDir = this.resolveToolsDir();
      if (!toolsDir) {
        return { ok: false, code: "tools_not_found", error: "editor_build.py tools directory not found", base_layer: null };
      }
      const modRoot = path.resolve(toolsDir, "..");
      const manifestPath = path.join(modRoot, "editor_library.json");
      let raw;
      try {
        raw = JSON.parse(fs.readFileSync(manifestPath, "utf8").replace(/^\uFEFF/, ""));
      } catch (e) {
        return {
          ok: false,
          code: "library_not_found",
          error: `cannot read ${manifestPath}: ${e && e.message ? e.message : String(e)}`,
          base_layer: null,
        };
      }
      const base = raw && typeof raw === "object" && !Array.isArray(raw) ? raw.base_layer : null;
      if (
        !raw ||
        raw.schema !== LIBRARY_SCHEMA ||
        !base ||
        typeof base !== "object" ||
        Array.isArray(base) ||
        !Array.isArray(base.stations)
      ) {
        return { ok: false, code: "library_invalid", error: "editor_library.json: unexpected schema", base_layer: null };
      }
      const stations = [];
      for (const st of base.stations) {
        if (!st || typeof st !== "object" || Array.isArray(st)) continue;
        const id = typeof st.id === "string" ? st.id.trim() : "";
        const name = typeof st.name === "string" ? st.name.trim() : "";
        if (!id || !name) continue;
        let icon = null;
        if (typeof st.icon === "string" && st.icon && !path.isAbsolute(st.icon)) {
          const tryIconUnder = (rootDir, relOverride) => {
            if (!rootDir || icon) return;
            const iconPath = path.resolve(rootDir, relOverride === undefined ? st.icon : relOverride);
            const rel = path.relative(path.resolve(rootDir), iconPath);
            if (!rel || rel.startsWith("..") || path.isAbsolute(rel)) return;
            try {
              const lst = fs.lstatSync(iconPath);
              if (!lst.isFile() || lst.isSymbolicLink()) return;
              const stat = fs.statSync(iconPath);
              if (stat.isFile() && stat.size > 12 && stat.size <= MAX_LIBRARY_ICON_BYTES) {
                const buf = fs.readFileSync(iconPath);
                const mime = imageMime(buf);
                if (mime) icon = `data:${mime};base64,${buf.toString("base64")}`;
              }
            } catch {
              // icon missing here: try next candidate root
            }
          };
          tryIconUnder(modRoot);
          tryIconUnder(this.runtimeDir);
          if (!icon && STOCK_ICON_REL_RE.test(st.icon.replace(/\//g, "\\"))) {
            // Dev checkout: stock icons are extracted by stock_base_layer.py into <repo>/work/stock-icons/<name64>.png
            const repo = this._repoRootFromTools();
            if (repo) tryIconUnder(path.join(repo, "work"), path.join("stock-icons", path.basename(st.icon)));
          }
        }
        const tracks = [];
        for (const tr of Array.isArray(st.tracks) ? st.tracks : []) {
          if (!tr || typeof tr !== "object" || Array.isArray(tr)) continue;
          if (typeof tr.title !== "string" || typeof tr.artist !== "string") continue;
          if (!Number.isFinite(tr.duration_ms) || tr.duration_ms <= 0) continue;
          if (!Number.isInteger(tr.trackid)) continue;
          tracks.push({
            title: tr.title.slice(0, 120),
            artist: tr.artist.slice(0, 100),
            duration_ms: Math.round(tr.duration_ms),
            trackid: tr.trackid,
            stream: typeof tr.stream === "string" ? tr.stream.slice(0, 80) : "",
          });
        }
        stations.push({
          id: id.slice(0, 128),
          name: name.slice(0, 128),
          hash: typeof st.hash === "string" ? st.hash.slice(0, 32) : "",
          label: typeof st.label === "string" ? st.label.slice(0, 128) : "",
          wheel_pos: Number.isInteger(st.wheel_pos) ? st.wheel_pos : null,
          icon,
          tracks,
        });
      }
      return {
        ok: true,
        manifest: manifestPath,
        base_layer: {
          name: typeof base.name === "string" ? base.name.slice(0, 128) : "",
          version: typeof base.version === "string" ? base.version.slice(0, 32) : "",
          staging: typeof base.staging === "string" ? base.staging.slice(0, 260) : null,
          wheel_total: Number.isInteger(base.wheel_total) ? base.wheel_total : null,
          wheel_proven_total: Number.isInteger(base.wheel_proven_total) ? base.wheel_proven_total : null,
          stations,
        },
      };
    });
  }

  async listImportCandidates(payload = {}) {
    return this._wrap(async () => {
      const p = payload === undefined || payload === null ? {} : payload;
      assertMap(p, "listImportCandidates payload");
      assertKeys(p, ["limit", "requestId"], "listImportCandidates");
      let limit = 20;
      if (p.limit !== undefined && p.limit !== null) {
        if (!Number.isInteger(p.limit) || p.limit < 1 || p.limit > 50) {
          throw new ValidationError("limit must be an integer between 1 and 50");
        }
        limit = p.limit;
      }
      const requestId = this._optRequestId(p);
      const r = await this._runPython(
        "list-import-candidates",
        ["--limit", String(limit), "--stock-staging", this._resolveBaseStaging()],
        { timeout: this.timeouts.listImportCandidates, requestId }
      );
      return this._mergeReport(r, "list-import-candidates");
    });
  }

  async importLayerStations(payload) {
    return this._wrap(async () => {
      assertMap(payload, "importLayerStations payload");
      assertKeys(payload, ["layerDir", "requestId"], "importLayerStations");
      const layerDir = reqStr(payload.layerDir, "layerDir", { min: 1, max: 1024 }).trim();
      if (!layerDir || !path.isAbsolute(layerDir)) {
        throw new ValidationError("layerDir must be an absolute folder path");
      }
      const requestId = this._optRequestId(payload);
      const storeDir = this._importedAwcStoreDir();
      const stockStaging = this._resolveBaseStaging();
      const resolvedLayer = path.resolve(layerDir);
      const clash = [storeDir, stockStaging].some((d) => {
        const a = process.platform === "win32" ? path.resolve(d).toLowerCase() : path.resolve(d);
        const b = process.platform === "win32" ? resolvedLayer.toLowerCase() : resolvedLayer;
        return a === b || a.startsWith(b + path.sep) || b.startsWith(a + path.sep);
      });
      if (clash) {
        throw new ValidationError("layerDir must not overlap the imported-AWC store or clean stock base layer");
      }
      const r = await this._runPython(
        "import-layer",
        [
          "--layer", resolvedLayer,
          "--stock-staging", stockStaging,
          "--store-dir", storeDir,
        ],
        { timeout: this.timeouts.importLayerStations, requestId }
      );
      return this._mergeReport(r, "import-layer");
    });
  }

  async awcPreview(payload) {
    return this._wrap(async () => {
      assertMap(payload, "awcPreview payload");
      assertKeys(payload, ["awcRef", "requestId"], "awcPreview");
      const awcRef = reqStr(payload.awcRef, "awcRef", { min: 64, max: 64 });
      if (!AWC_REF_RE.test(awcRef)) {
        throw new ValidationError("awcRef must be 64 lowercase hex characters (SHA-256)");
      }
      const requestId = this._optRequestId(payload);
      const storeDir = this._importedAwcStoreDir();
      const previewDir = this._previewDir();
      const r = await this._runPython(
        "awc-preview",
        ["--awc-ref", awcRef, "--store-dir", storeDir, "--preview-dir", previewDir],
        { timeout: this.timeouts.awcPreview, requestId }
      );
      const merged = this._mergeReport(r, "awc-preview");
      if (!merged.ok) return merged;
      const expectedDir = path.resolve(previewDir);
      const gotPath = merged.path ? path.resolve(String(merged.path)) : "";
      const norm = (s) => (process.platform === "win32" ? s.toLowerCase() : s);
      const sameDir = gotPath && norm(path.dirname(gotPath)) === norm(expectedDir);
      const rightName = gotPath && path.basename(gotPath).toLowerCase() === `${awcRef}.opus`;
      if (!sameDir || !rightName || merged.awcRef !== awcRef) {
        return this._fail("preview file path failed containment check", "preview_unsafe", 2);
      }
      try {
        const lst = fs.lstatSync(gotPath);
        if (!lst.isFile() || lst.isSymbolicLink() || lst.size <= 64 || lst.size > MAX_PREVIEW_BYTES) {
          return this._fail("preview file has invalid type or size", "preview_unsafe", 2);
        }
        const buf = fs.readFileSync(gotPath);
        return {
          ...merged,
          path: gotPath,
          preview_root: expectedDir,
          mime: "audio/ogg",
          bytes: buf.length,
          dataBase64: buf.toString("base64"),
        };
      } catch (e) {
        return this._fail(`cannot read preview file: ${e && e.message ? e.message : String(e)}`, "preview_read_failed", 1);
      }
    });
  }

  iconFromUrl(payload) {
    return this._wrap(async () => {
      assertMap(payload, "iconFromUrl payload");
      assertKeys(payload, ["url"], "iconFromUrl");
      const urlStr = reqStr(payload.url, "url", { min: 8, max: 2048 });
      const u = new URL(urlStr);
      if (u.protocol !== "http:" && u.protocol !== "https:") {
        throw new ValidationError("icon URL must use http:// or https://");
      }
      if (isPrivateHost(u.hostname)) {
        throw new ValidationError("icon URL host must not be a private/loopback address");
      }
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), this.timeouts.iconFromUrl);
      try {
        const res = await this.fetchImpl(u.toString(), {
          method: "GET",
          redirect: "follow",
          signal: ctrl.signal,
          headers: { Accept: "image/*,*/*;q=0.5" },
        });
        if (!res || !res.ok) {
          return this._fail(`image download failed (HTTP ${res ? res.status : "?"})`, "http_error", 1);
        }
        if (res.url) {
          const ru = new URL(res.url);
          if ((ru.protocol !== "http:" && ru.protocol !== "https:") || isPrivateHost(ru.hostname)) {
            return this._fail("redirect led to a disallowed address", "redirect_blocked", 2);
          }
        }
        const cl = res.headers && typeof res.headers.get === "function" ? Number(res.headers.get("content-length")) : NaN;
        if (Number.isFinite(cl) && cl > MAX_ICON_BYTES) {
          return this._fail(`image is larger than ${MAX_ICON_BYTES} bytes`, "icon_too_large", 2);
        }
        const ab = await res.arrayBuffer();
        if (ab.byteLength > MAX_ICON_BYTES) {
          return this._fail(`image is larger than ${MAX_ICON_BYTES} bytes`, "icon_too_large", 2);
        }
        const bytes = new Uint8Array(ab);
        if (!looksLikeImage(Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength))) {
          return this._fail("downloaded URL content is not a recognizable image", "not_an_image", 2);
        }
        const contentType =
          res.headers && typeof res.headers.get === "function"
            ? res.headers.get("content-type") || "image/*"
            : "image/*";
        return { ok: true, bytes, contentType, finalUrl: res.url || u.toString() };
      } finally {
        clearTimeout(timer);
      }
    });
  }

  // ---------------------------------------------------------------- internals

  _newJobId() {
    const ts = Date.now().toString(36);
    const rnd = crypto.randomBytes(5).toString("hex");
    return `job_${ts}_${rnd}`;
  }

  _rmTempDir(dir, prefix) {
    try {
      const resolved = path.resolve(dir);
      if (path.dirname(resolved) !== path.resolve(this.tmpRoot)) return;
      if (!path.basename(resolved).startsWith(prefix)) return;
      fs.rmSync(resolved, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 });
    } catch {
      // best-effort temp cleanup
    }
  }

  _killTree(child) {
    if (!child || child.killed) return;
    const pid = child.pid;
    try {
      if (process.platform === "win32" && pid) {
        try {
          this.spawnImpl("taskkill", ["/PID", String(pid), "/T", "/F"], {
            shell: false,
            windowsHide: true,
            stdio: "ignore",
          }).unref?.();
        } catch {
          child.kill();
        }
      }
      child.kill(process.platform === "win32" ? undefined : "SIGKILL");
    } catch {
      // child already exited
    }
  }

  _runPython(op, tailArgs, opts = {}) {
    const { py, script } = this._scriptPathOrFail();
    return this._spawnPython(py.cmd, [...py.prefix, script, op, ...tailArgs], { ...opts, op });
  }

  _spawnPython(cmd, args, { op, timeout, requestId, jobId, token }) {
    const runToken = token || Symbol(`run-${op}`);
    return new Promise((resolve) => {
      const env = {
        ...process.env,
        ...this.env,
        PYTHONUTF8: "1",
        PYTHONIOENCODING: "utf-8",
        PYTHONDONTWRITEBYTECODE: "1",
      };
      // Folder settings from bridge-config.json (first-run setup) reach editor_build.py via env;
      // an explicit process/option env variable always wins over the config file.
      for (const [k, v] of Object.entries(this.configEnv())) {
        if (!env[k]) env[k] = v;
      }
      if (!env.VICERPF_NAMES && env.SIX_VICERPF_NAMES) env.VICERPF_NAMES = env.SIX_VICERPF_NAMES;
      let child;
      try {
        const toolsDir = this.resolveToolsDir();
        const runCwd = fs.existsSync(this.homeDir) && fs.statSync(this.homeDir).isDirectory() ? this.homeDir : toolsDir || undefined;
        child = this.spawnImpl(cmd, args, {
          shell: false,
          windowsHide: true,
          cwd: runCwd,
          env,
          stdio: ["ignore", "pipe", "pipe"],
        });
      } catch (e) {
        resolve({
          exitCode: 1,
          spawnError: e.message || String(e),
          report: null,
          stderrTail: "",
          timeoutMs: timeout,
        });
        return;
      }

      const entry = {
        child,
        op,
        requestId,
        jobId,
        cancelled: false,
        timedOut: false,
      };
      this.running.set(runToken, entry);

      const outChunks = [];
      let outLen = 0;
      let overflow = false;
      let settled = false;
      const stderrDecoder = new StringDecoder("utf8");
      let stderrBuf = "";
      let stderrAllTail = "";
      const MAX_LINE = 8192;

      const emitLine = (line, stream) => {
        const trimmed = line.trimEnd();
        if (!trimmed) return;
        const clean = trimmed.length > MAX_LINE ? trimmed.slice(0, MAX_LINE) + "…" : trimmed;
        this._emit({
          type: "log",
          op,
          jobId: jobId || null,
          requestId: requestId || null,
          stream,
          line: clean,
        });
      };

      const flushStderr = (final) => {
        if (final) stderrBuf += stderrDecoder.end();
        const lines = stderrBuf.split(/\r?\n/);
        stderrBuf = final ? "" : lines.pop() || "";
        for (const l of lines) emitLine(l, "stderr");
      };

      const timer = setTimeout(() => {
        entry.timedOut = true;
        emitLine(`bridge: operation timed out after ${timeout} ms — terminating process tree`, "bridge");
        this._killTree(child);
      }, timeout);

      child.stdout.on("data", (chunk) => {
        if (overflow) return;
        const b = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
        outLen += b.length;
        if (outLen > this.stdoutLimit) {
          overflow = true;
          this._killTree(child);
          return;
        }
        outChunks.push(b);
      });

      child.stderr.on("data", (chunk) => {
        const b = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
        stderrAllTail = (stderrAllTail + b.toString("utf8")).slice(-32768);
        stderrBuf += stderrDecoder.write(b);
        const parts = stderrBuf.split(/\r?\n/);
        stderrBuf = parts.pop() || "";
        while (stderrBuf.length > MAX_LINE) {
          emitLine(stderrBuf.slice(0, MAX_LINE), "stderr");
          stderrBuf = stderrBuf.slice(MAX_LINE);
        }
        for (const l of parts) emitLine(l, "stderr");
      });

      const finish = (exitCode, spawnError) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        this.running.delete(runToken);
        flushStderr(true);

        let report = null;
        let parseError = null;
        const txt = Buffer.concat(outChunks).toString("utf8").trim();
        if (txt) {
          try {
            report = JSON.parse(txt);
          } catch (e) {
            parseError = e.message || String(e);
            // fallback: find last standalone JSON object line (defensive; editor_build keeps stdout pure JSON)
            const lines = txt.split(/\r?\n/);
            for (let i = lines.length - 1; i >= 0; i--) {
              const s = lines[i].trim();
              if (s.startsWith("{") && s.endsWith("}")) {
                try {
                  report = JSON.parse(s);
                  parseError = null;
                  break;
                } catch {
                  // keep searching earlier line
                }
              }
            }
          }
          if (report !== null && (typeof report !== "object" || Array.isArray(report))) {
            report = null;
            parseError = parseError || "stdout JSON is not an object";
          }
        }
        if (overflow) {
          parseError = `Python stdout exceeded ${this.stdoutLimit} byte cap`;
        }
        resolve({
          exitCode: typeof exitCode === "number" ? exitCode : exitCode == null ? -1 : Number(exitCode),
          report,
          parseError: report === null && !overflow ? parseError || (txt ? "stdout is not JSON" : "empty stdout") : overflow ? parseError : null,
          code: overflow ? "stdout_limit" : undefined,
          timedOut: entry.timedOut,
          cancelled: entry.cancelled,
          spawnError: spawnError || undefined,
          stderrTail: stderrAllTail,
          timeoutMs: timeout,
        });
      };

      child.on("error", (err) => {
        finish(-1, err.message || String(err));
      });
      child.on("close", (code) => {
        finish(typeof code === "number" ? code : -1, undefined);
      });
    });
  }
}

function createBridge(options) {
  return new Bridge(options);
}

module.exports = {
  Bridge,
  createBridge,
  ValidationError,
  validatePins,
  extractBundleBuffer,
  TARGET_PROFILES,
  VICERPF_LAYERS,
  SETUP_KEYS,
  SETUP_ACTIONS,
  normalizeVodkaRoot,
  normalizeGameDir,
};
