/**
 * Assemble the self-contained SIX Radio Editor runtime into `build-resources/runtime/` (gitignored).
 *
 * Layout produced (copied verbatim into `<SIX RADIO EDITOR>/resources/runtime/` by electron-builder
 * `extraResources`, so the whole program + all its build components live in one SIX RADIO EDITOR folder):
 *   runtime/
 *     tools/                  editor_build.py + full local Python import closure (*.py only)
 *     hooks/                  konchelga_runtime_hooks.asi (duplicate-track fix plugin, v0.15.0)
 *     base-layer/             verified clean stock base layer 1.0.2: 30 stock files only
 *                             (music_common / sounds_common / BankSizes / 24-item ZMT / 13 stock
 *                             locale label pairs; zero AWC, zero PNG, zero PM/MOBLAND/KONCHELGA)
 *     vicerpf/                official vicerpf release binary (SHA256-verified) + LICENSE + notices
 *     editor_library.json     24 stock GTA VI wheel stations (read-only reference cards)
 *     assets/stock-icons/     the game's own 256x256 PNG icons for those 24 stock stations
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

const BASE_STAGING_SRC = process.env.SIX_BASE_STAGING
  ? path.resolve(process.env.SIX_BASE_STAGING)
  : path.join(REPO, "work", "base-layer-stock");
const STOCK_ICONS_SRC = process.env.SIX_STOCK_ICONS_DIR
  ? path.resolve(process.env.SIX_STOCK_ICONS_DIR)
  : path.join(REPO, "work", "stock-icons");
const STOCK_LAYER_VERSION = "1.0.2";
const STOCK_LAYER_FILES = 30;
const STOCK_WHEEL_STATIONS = 24;
const HOOKS_ASI_NAME = "konchelga_runtime_hooks.asi";
const HOOKS_VERSION = "0.15.0";
const HOOKS_ASI_SRC = process.env.SIX_HOOKS_ASI
  ? path.resolve(process.env.SIX_HOOKS_ASI)
  : path.join(REPO, "work", "build", "hooks", HOOKS_ASI_NAME);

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
  // Also reuse the local verified cache if present and hash-verified.
  const prior = path.join(REPO, "work", "cache", "vicerpf", VICERPF_ZIP_NAME);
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
    throw new Error(`clean stock base layer not found at ${BASE_STAGING_SRC} (run stock_base_layer.py first)`);
  }
  if (!fs.existsSync(STOCK_ICONS_SRC) || fs.readdirSync(STOCK_ICONS_SRC).filter((f) => f.endsWith(".png")).length !== STOCK_WHEEL_STATIONS) {
    throw new Error(`stock icons (${STOCK_WHEEL_STATIONS} PNG) not found at ${STOCK_ICONS_SRC} (run stock_base_layer.py first)`);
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

  // 2. Clean stock base layer (verify identity before copying: never bundle a custom layer)
  const stockMan = JSON.parse(fs.readFileSync(path.join(BASE_STAGING_SRC, "vicerpf-mod.json"), "utf8").replace(/^\uFEFF/, ""));
  if (stockMan.name !== "Konchelga FM native demo" || stockMan.version !== STOCK_LAYER_VERSION ||
      !Array.isArray(stockMan.files) || stockMan.files.length !== STOCK_LAYER_FILES ||
      stockMan.files.some((f) => /\.(awc|png|zldbmt)$/i.test(f))) {
    throw new Error(`base layer at ${BASE_STAGING_SRC} is not the clean stock layer ${STOCK_LAYER_VERSION} (name=${stockMan.name}, version=${stockMan.version}, files=${stockMan.files?.length})`);
  }
  fs.cpSync(BASE_STAGING_SRC, path.join(OUT_RT, "base-layer"), { recursive: true });
  console.log(`copied clean stock base layer ${STOCK_LAYER_VERSION} (${STOCK_LAYER_FILES} stock files) into runtime/base-layer`);

  // 3. Stock station library + the game's own stock icons
  fs.copyFileSync(path.join(MOD_DIR, "editor_library.json"), path.join(OUT_RT, "editor_library.json"));
  const lib = JSON.parse(fs.readFileSync(path.join(MOD_DIR, "editor_library.json"), "utf8"));
  const libStations = lib?.base_layer?.stations;
  if (!Array.isArray(libStations) || libStations.length !== STOCK_WHEEL_STATIONS) {
    throw new Error(`editor_library.json must list ${STOCK_WHEEL_STATIONS} stock stations`);
  }
  const outIcons = path.join(OUT_RT, "assets", "stock-icons");
  fs.mkdirSync(outIcons, { recursive: true });
  for (const st of libStations) {
    const rel = String(st.icon || "");
    const m = /^assets\/stock-icons\/([0-9a-f]{16}\.png)$/.exec(rel);
    if (!m) throw new Error(`editor_library.json: unexpected stock icon path ${rel}`);
    fs.copyFileSync(path.join(STOCK_ICONS_SRC, m[1]), path.join(outIcons, m[1]));
  }
  console.log(`copied editor_library.json (${libStations.length} stock stations) and ${libStations.length} stock icons`);

  // 4. Official vicerpf binary (SHA256-verified)
  const zipPath = await ensureVicerpfZip();
  const outV = path.join(OUT_RT, "vicerpf");
  extractZipSelected(zipPath, outV, (name) => {
    const b = name.split("/").pop();
    return ["vicerpf.exe", "LICENSE", "THIRD_PARTY_NOTICES.md"].includes(b) ? b : null;
  });
  fs.writeFileSync(path.join(outV, "VERSION.txt"), `${VICERPF_VERSION}\n`, "utf8");

  // 4b. Duplicate-fix VISE plugin (installed into VODKA\plugins + scoped by install_layer)
  if (!fs.existsSync(HOOKS_ASI_SRC)) {
    throw new Error(
      `duplicate-fix hooks plugin not found at ${HOOKS_ASI_SRC} — run mods/konchelga_radio/vise/build-runtime-hooks.cmd first`
    );
  }
  const hooksSha = await sha256File(HOOKS_ASI_SRC);
  const outHooks = path.join(OUT_RT, "hooks");
  fs.mkdirSync(outHooks, { recursive: true });
  fs.copyFileSync(HOOKS_ASI_SRC, path.join(outHooks, HOOKS_ASI_NAME));
  console.log(`copied hooks plugin ${HOOKS_ASI_NAME} (${hooksSha.slice(0, 12)}…) into runtime/hooks`);

  // 5. Manifest + license notes
  const manifest = {
    schema: "six.radio.runtime/1",
    generatedAt: new Date().toISOString(),
    vicerpf: VICERPF_VERSION,
    baseLayer: STOCK_LAYER_VERSION,
    stockStations: STOCK_WHEEL_STATIONS,
    stockIcons: libStations.length,
    hooks: { file: `hooks/${HOOKS_ASI_NAME}`, version: HOOKS_VERSION, sha256: hooksSha },
    pythonFiles: pyFiles,
    pythonPipPackages: ["Pillow"],
  };
  fs.writeFileSync(path.join(OUT_RT, "runtime-manifest.json"), JSON.stringify(manifest, null, 2) + "\n", "utf8");

  // Sanity check: import editor_build.py from the copied runtime with an isolated cwd and verify defaults.
  const code = "import json, editor_build as eb, editor_adapter as ea; print(json.dumps({'vicerpf': str(eb.DEFAULT_VICERPF), 'staging': str(eb.DEFAULT_BASE_STAGING), 'hooks': str(eb.default_hooks_asi()), 'stockWheel': ea.STOCK_WHEEL_COUNT, 'stockProven': ea.WHEEL_PROVEN_TOTAL, 'ok': eb.DEFAULT_VICERPF.is_file() and (eb.DEFAULT_BASE_STAGING / 'vicerpf-mod.json').is_file() and eb.default_hooks_asi().is_file()}))";
  const env = { ...process.env };
  delete env.SIX_VICERPF;
  delete env.SIX_BASE_STAGING;
  delete env.SIX_KONCHELGA_TOOLS_DIR;
  delete env.SIX_HOOKS_ASI;
  const pyCandidates = [
    process.env.SIX_TEST_PYTHON,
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
      path.resolve(check.staging) !== path.resolve(OUT_RT, "base-layer") ||
      path.resolve(check.hooks) !== path.resolve(outHooks, HOOKS_ASI_NAME) ||
      check.stockWheel !== STOCK_WHEEL_STATIONS || check.stockProven !== 27) {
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
