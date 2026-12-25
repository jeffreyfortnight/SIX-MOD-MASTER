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
const { StringDecoder } = require("node:string_decoder");

const TARGET_PROFILES = Object.freeze(["vodka", "custom"]);
const VICERPF_LAYERS = Object.freeze(["vodka", "victory", "larp", "darner"]);
const DEFAULT_MAX_BUNDLE_BYTES = 1024 * 1024 * 1024; // 1 GiB project bundle (compressed source archive)
const DEFAULT_STDOUT_LIMIT = 64 * 1024 * 1024; // 64 MiB JSON report cap
const MAX_ICON_BYTES = 8 * 1024 * 1024; // matches adapter LIMITS.icon_bytes
const MAX_LIBRARY_ICON_BYTES = 4 * 1024 * 1024;
const LIBRARY_SCHEMA = "six.radio.library/1";
const BAD_KEYS = new Set(["__proto__", "prototype", "constructor"]);
const CONTROL_RE = /[\x00-\x1f\x7f]/;
const REQ_ID_RE = /^[A-Za-z0-9_-]{1,80}$/;
const JOB_ID_RE = /^job_[A-Za-z0-9_]{1,80}$/;
const VERSION_RE = /^\d+\.\d+\.\d+$/;

const DEFAULT_TIMEOUTS = Object.freeze({
  targets: 90 * 1000,
  plan: 15 * 60 * 1000,
  build: 3 * 60 * 60 * 1000,
  install: 4 * 60 * 60 * 1000,
  rollback: 4 * 60 * 60 * 1000,
  verify: 30 * 60 * 1000,
  iconFromUrl: 30 * 1000,
});

const PYTHON_CANDIDATES_WIN = [
  "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe",
];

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
    this.extraSearchRoots = Array.isArray(options.searchRoots) ? options.searchRoots : [];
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
        return this._fail(err && err.message ? err.message : String(err), "bridge_exception", 1);
      });
  }

  _readBridgeConfig() {
    const p = path.join(this.homeDir, "bridge-config.json");
    try {
      if (!fs.existsSync(p)) return {};
      const raw = JSON.parse(fs.readFileSync(p, "utf8"));
      return isPlainMap(raw) ? raw : {};
    } catch {
      return {};
    }
  }

  _configOrOption(key, optionVal) {
    if (typeof optionVal === "string" && optionVal.trim()) return optionVal.trim();
    const cfg = this._readBridgeConfig();
    if (typeof cfg[key] === "string" && cfg[key].trim()) return cfg[key].trim();
    return undefined;
  }

  resolvePython() {
    const explicit =
      this.options.pythonPath ||
      this.env.SIX_PYTHON ||
      this._configOrOption("pythonPath", undefined);
    const cacheKey = explicit || "__default__";
    if (this._pythonCache.has(cacheKey)) {
      const cached = this._pythonCache.get(cacheKey);
      if (cached && fs.existsSync(cached.cmd)) return cached;
      if (cached && cached.isPathLike === false) return cached;
    }
    const candidates = [];
    if (explicit) candidates.push({ cmd: explicit, prefix: [] });
    for (const p of PYTHON_CANDIDATES_WIN) candidates.push({ cmd: p, prefix: [] });
    candidates.push({ cmd: "python", prefix: [], isPathLike: false });
    candidates.push({ cmd: "python3", prefix: [], isPathLike: false });
    candidates.push({ cmd: "py", prefix: ["-3"], isPathLike: false });

    const probeCode = "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)";
    for (const c of candidates) {
      const isPathLike = /[\\/]/.test(c.cmd);
      if (isPathLike && !fs.existsSync(c.cmd)) continue;
      try {
        const r = this.spawnSyncImpl(c.cmd, [...c.prefix, "-c", probeCode], {
          timeout: 8000,
          windowsHide: true,
          shell: false,
          stdio: ["ignore", "ignore", "pipe"],
          encoding: "utf8",
          maxBuffer: 1024 * 1024,
        });
        if (!r.error && r.status === 0) {
          const entry = { cmd: c.cmd, prefix: c.prefix, isPathLike };
          this._pythonCache.set(cacheKey, entry);
          return entry;
        }
      } catch {
        // try next candidate
      }
    }
    this._pythonCache.set(cacheKey, null);
    return null;
  }

  resolveToolsDir() {
    const explicit =
      this.options.toolsDir ||
      this.env.SIX_KONCHELGA_TOOLS_DIR ||
      this._configOrOption("toolsDir", undefined);
    if (explicit) {
      const dir = path.resolve(explicit);
      if (fs.existsSync(path.join(dir, "editor_build.py"))) return dir;
      return null;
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
        pythonReady: Boolean(py),
        toolsDir,
        script: toolsDir ? path.join(toolsDir, "editor_build.py") : null,
        toolsReady: Boolean(toolsDir && py),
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

  _scriptPathOrFail() {
    const toolsDir = this.resolveToolsDir();
    if (!toolsDir) {
      const err = new Error(
        "editor_build.py tools directory not found (set SIX_KONCHELGA_TOOLS_DIR or bridge-config.json toolsDir, or run from the SIX MOD MASTER repo)"
      );
      err.code = "tools_not_found";
      err.exitCode = 2;
      throw err;
    }
    const py = this.resolvePython();
    if (!py) {
      const err = new Error(
        "Python 3.10+ not found (set SIX_PYTHON or pythonPath in bridge-config.json to your Python executable)"
      );
      err.code = "python_not_found";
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
          const iconPath = path.resolve(modRoot, st.icon);
          const rel = path.relative(modRoot, iconPath);
          if (rel && !rel.startsWith("..") && !path.isAbsolute(rel)) {
            try {
              const stat = fs.statSync(iconPath);
              if (stat.isFile() && stat.size > 12 && stat.size <= MAX_LIBRARY_ICON_BYTES) {
                const buf = fs.readFileSync(iconPath);
                const mime = imageMime(buf);
                if (mime) icon = `data:${mime};base64,${buf.toString("base64")}`;
              }
            } catch {
              // icon missing: the station stays listed without a cover
            }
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
      let child;
      try {
        const toolsDir = this.resolveToolsDir();
        child = this.spawnImpl(cmd, args, {
          shell: false,
          windowsHide: true,
          cwd: toolsDir || undefined,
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
};
