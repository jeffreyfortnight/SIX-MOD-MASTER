/**
 * Assemble the self-contained SIX Radio Editor runtime into `build-resources/runtime/` (gitignored).
 *
 * Layout produced (copied verbatim into `<SIX RADIO EDITOR>/resources/runtime/` by electron-builder
 * `extraResources`, so the whole program + all its build components live in one SIX RADIO EDITOR folder):
 *   runtime/
 *     tools/                  editor_build.py + full local Python import closure (*.py only)
 *     base-layer/             verified base layer staging v0.47.0 (+ vicerpf-mod.json)
 *     vicerpf/                official vicerpf release binary (SHA256-verified) + LICENSE + notices
 *     editor_library.json     base-layer library manifest (POSHLAYA MOLLY, MOBLAND read-only cards)
 *     assets/icons/           base-layer station icons
 *     runtime-manifest.json   bundled component versions
 *
 * Nothing here is committed to git: base-layer audio and binaries stay out of the public repo.
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { extractZipSelected } = require("../zip-extract.cjs");

const EDITOR_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO = path.resolve(EDITOR_DIR, "..", "..");
const MOD_DIR = path.join(REPO, "mods", "konchelga_radio");
const SRC_TOOLS = path.join(MOD_DIR, "tools");
const OUT_ROOT = path.join(EDITOR_DIR, "build-resources");
const OUT_RT = path.join(OUT_ROOT, "runtime");
const CACHE_DIR = path.join(OUT_ROOT, "_cache");

const VICERPF_VERSION = "0.13.0";
const VICERPF_ZIP_NAME = `vicerpf-v${VICERPF_VERSION}-windows-x64.zip`;
const VICERPF_URL = `https://github.com/0x000NULL/vicerpf/releases/download/v${VICERPF_VERSION}/${VICERPF_ZIP_NAME}`;
// Verified against the release's published SHA256SUMS on 2026-12-25 (cross-checked again below when online).
const VICERPF_ZIP_SHA256 = "9ba3f8a6313f943589366c3df5107cd8bef8e7ff44d7a54f8a5495ea0129df28";

const BASE_STAGING_SRC = path.join(REPO, "work", "session117", "staging-v0.47.0");

function rmDirSafe(dir, expectedParent) {
  const r = path.resolve(dir);
  if (path.dirname(r) !== path.resolve(expectedParent)) {
    throw new Error(`refusing to remove unexpected directory ${r}`);
  }
  fs.rmSync(r, { recursive: true, force: true });
}

function pyClosure(entryFile, toolsDir) {
  const local = new Set(
    fs.readdirSync(toolsDir)
      .filter((f) => f.endsWith(".py") && !f.startsWith("test_"))
      .map((f) => f.slice(0, -3)),
  );
  const seen = new Set();
  const queue = [path.basename(entryFile, ".py")];
  const reFrom = /^\s*from\s+([A-Za-z_]\w*)\s+import\b/;
  const reImport = /^\s*import\s+([^#]+)/;
  while (queue.length) {
    const mod = queue.shift();
    if (seen.has(mod) || !local.has(mod)) continue;
    seen.add(mod);
    const src = fs.readFileSync(path.join(toolsDir, `${mod}.py`), "utf8");
    for (const line of src.split(/\r?\n/)) {
      const deps = [];
      const m1 = line.match(reFrom);
      if (m1) deps.push(m1[1]);
      const m2 = line.match(reImport);
      if (m2) {
        for (const part of m2[1].split(",")) {
          const name = part.trim().split(/\s+/)[0];
          if (/^[A-Za-z_]\w*$/.test(name)) deps.push(name);
        }
      }
      for (const d of deps) if (local.has(d) && !seen.has(d)) queue.push(d);
    }
  }
  return [...seen].sort().map((m) => `${m}.py`);
}

async function sha256File(p) {
  return crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
}

async function downloadFile(url, dest) {
  const res = await fetch(url, { redirect: "follow" });
  if (!res.ok) throw new Error(`download failed HTTP ${res.status} for ${url}`);
  const buf = Buffer.from(await res.arrayBuffer());
  fs.writeFileSync(dest, buf);
  return buf;
}

async function ensureVicerpfZip() {
  fs.mkdirSync(CACHE_DIR, { recursive: true });
  const zipPath = path.join(CACHE_DIR, VICERPF_ZIP_NAME);
  // Cross-check pinned hash against live SHA256SUMS (best effort; pinned hash is the floor).
  try {
    const sumsUrl = `https://github.com/0x000NULL/vicerpf/releases/download/v${VICERPF_VERSION}/SHA256SUMS`;
    const r = await fetch(sumsUrl);
    if (r.ok) {
      const txt = await r.text();
      const line = txt.split(/\r?\n/).find((l) => l.includes(VICERPF_ZIP_NAME));
      if (line) {
        const liveHash = line.trim().split(/\s+/)[0].toLowerCase();
        if (liveHash !== VICERPF_ZIP_SHA256) {
          throw new Error(`SHA256SUMS mismatch for ${VICERPF_ZIP_NAME}: live=${liveHash} expected=${VICERPF_ZIP_SHA256}`);
        }
      }
    }
  } catch (e) {
    if (String(e.message || e).includes("SHA256SUMS mismatch")) throw e;
    console.warn("warning: could not fetch live SHA256SUMS, using pinned SHA256:", e.message || e);
  }

  if (fs.existsSync(zipPath)) {
    if ((await sha256File(zipPath)) === VICERPF_ZIP_SHA256) return zipPath;
    rmDirSafe(zipPath, CACHE_DIR); // single file path; fs.rmSync handles files too
  }
  // Also reuse the session125 verified download if present and hash-verified.
  const prior = path.join(REPO, "work", "session125", "vicerpf-test", VICERPF_ZIP_NAME);
  if (fs.existsSync(prior) && (await sha256File(prior)) === VICERPF_ZIP_SHA256) {
    fs.copyFileSync(prior, zipPath);
    return zipPath;
  }
  console.log("downloading", VICERPF_URL);
  await downloadFile(VICERPF_URL, zipPath);
  const got = await sha256File(zipPath);
  if (got !== VICERPF_ZIP_SHA256) {
    throw new Error(`vicerpf zip SHA256 mismatch: got ${got}, expected ${VICERPF_ZIP_SHA256}`);
  }
  return zipPath;
}

async function main() {
  if (!fs.existsSync(path.join(SRC_TOOLS, "editor_build.py"))) {
    throw new Error(`editor_build.py not found in ${SRC_TOOLS}`);
  }
  if (!fs.existsSync(path.join(BASE_STAGING_SRC, "vicerpf-mod.json"))) {
    throw new Error(`base staging v0.47.0 not found at ${BASE_STAGING_SRC}`);
  }
  fs.mkdirSync(OUT_ROOT, { recursive: true });
  rmDirSafe(OUT_RT, OUT_ROOT);
  fs.mkdirSync(OUT_RT, { recursive: true });

  // 1. Python tools closure
  const pyFiles = pyClosure("editor_build.py", SRC_TOOLS);
  const outTools = path.join(OUT_RT, "tools");
  fs.mkdirSync(outTools, { recursive: true });
  for (const f of pyFiles) {
    fs.copyFileSync(path.join(SRC_TOOLS, f), path.join(outTools, f));
  }
  console.log(`copied ${pyFiles.length} Python build files into runtime/tools`);

  // 2. Base layer staging
  fs.cpSync(BASE_STAGING_SRC, path.join(OUT_RT, "base-layer"), { recursive: true });
  console.log("copied base layer staging v0.47.0 into runtime/base-layer");

  // 3. Library manifest + icons + module-level evidence file read by radio72.py at import time
  fs.copyFileSync(path.join(MOD_DIR, "editor_library.json"), path.join(OUT_RT, "editor_library.json"));
  fs.cpSync(path.join(MOD_DIR, "assets", "icons"), path.join(OUT_RT, "assets", "icons"), { recursive: true });
  fs.mkdirSync(path.join(OUT_RT, "evidence"), { recursive: true });
  fs.copyFileSync(
    path.join(MOD_DIR, "evidence", "build-v0330.json"),
    path.join(OUT_RT, "evidence", "build-v0330.json"),
  );

  // 4. Official vicerpf binary (SHA256-verified)
  const zipPath = await ensureVicerpfZip();
  const outV = path.join(OUT_RT, "vicerpf");
  extractZipSelected(zipPath, outV, (name) => {
    const b = name.split("/").pop();
    return ["vicerpf.exe", "LICENSE", "THIRD_PARTY_NOTICES.md"].includes(b) ? b : null;
  });
  fs.writeFileSync(path.join(outV, "VERSION.txt"), `${VICERPF_VERSION}\n`, "utf8");

  // 5. Manifest + license notes
  const manifest = {
    schema: "six.radio.runtime/1",
    generatedAt: new Date().toISOString(),
    vicerpf: VICERPF_VERSION,
    baseLayer: "0.47.0",
    pythonFiles: pyFiles,
    pythonPipPackages: ["Pillow"],
  };
  fs.writeFileSync(path.join(OUT_RT, "runtime-manifest.json"), JSON.stringify(manifest, null, 2) + "\n", "utf8");

  // Sanity check: import editor_build.py from the copied runtime with an isolated cwd and verify defaults.
  const code = "import json, editor_build as eb, editor_adapter as ea; print(json.dumps({'vicerpf': str(eb.DEFAULT_VICERPF), 'staging': str(eb.DEFAULT_BASE_STAGING), 'ok': eb.DEFAULT_VICERPF.is_file() and (eb.DEFAULT_BASE_STAGING / 'vicerpf-mod.json').is_file()}))";
  const env = { ...process.env };
  delete env.SIX_VICERPF;
  delete env.SIX_BASE_STAGING;
  delete env.SIX_KONCHELGA_TOOLS_DIR;
  const pyCandidates = [
    process.env.SIX_TEST_PYTHON,
    "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe",
    process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "Programs", "Python", "Python310", "python.exe") : null,
    "python",
  ].filter(Boolean);
  let out = null;
  let lastErr = null;
  for (const py of pyCandidates) {
    try {
      out = execFileSync(py, ["-c", code], {
        cwd: outTools,
        env: { ...env, PYTHONPATH: outTools, PYTHONDONTWRITEBYTECODE: "1" },
        encoding: "utf8",
        timeout: 30000,
      });
      break;
    } catch (e) {
      lastErr = e;
    }
  }
  if (out === null) throw lastErr;
  const check = JSON.parse(out.trim().split(/\r?\n/).pop());
  if (!check.ok || path.resolve(check.vicerpf) !== path.resolve(outV, "vicerpf.exe") ||
      path.resolve(check.staging) !== path.resolve(OUT_RT, "base-layer")) {
    throw new Error("standalone runtime self-check failed: " + out);
  }
  // Remove any __pycache__ if Python still wrote bytecode.
  rmDirSafe(path.join(outTools, "__pycache__"), outTools);
  console.log("standalone runtime self-check OK:", JSON.stringify(check));
  console.log("runtime prepared at", OUT_RT);
}

main().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(1);
});
