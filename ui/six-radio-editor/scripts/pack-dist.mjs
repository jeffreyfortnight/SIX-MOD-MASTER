/**
 * Pack electron-builder `<RELEASE>/win-unpacked` (RELEASE_DIR env or `release` by default) into a
 * shareable SIX RADIO EDITOR folder and a single ZIP whose one root is `SIX RADIO EDITOR`.
 *
 * Produces in `<RELEASE>` (typically `ui/six-radio-editor/release-dist`):
 *   SIX RADIO EDITOR/                  ready-to-run folder (SIX Radio Editor.exe + resources/runtime/...)
 *   SIX-Radio-Editor-win-x64.zip       same folder zipped (root entry: "SIX RADIO EDITOR/...")
 *   SHA256.txt                         sha256 of zip (+ NSIS Setup exe if built)
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const EDITOR_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// Output root of electron-builder: defaults to `release`, overridable via RELEASE_DIR when a
// previous build directory is locked by Windows.
const RELEASE = process.env.RELEASE_DIR
  ? path.resolve(process.env.RELEASE_DIR)
  : path.join(EDITOR_DIR, "release");
const UNPACKED = path.join(RELEASE, "win-unpacked");
const FOLDER_NAME = "SIX RADIO EDITOR";
const DEST_FOLDER = path.join(RELEASE, FOLDER_NAME);
const ZIP_PATH = path.join(RELEASE, "SIX-Radio-Editor-win-x64.zip");
const BS_TAR = path.join(process.env.SystemRoot || "C:\\Windows", "System32", "tar.exe");

function rmSafe(p) {
  const r = path.resolve(p);
  if (path.dirname(r) !== path.resolve(RELEASE)) throw new Error("refusing to remove outside release: " + r);
  fs.rmSync(r, { recursive: true, force: true });
}

if (!fs.existsSync(path.join(UNPACKED, "SIX Radio Editor.exe"))) {
  throw new Error("win-unpacked not found (run electron-builder --win dir first)");
}
if (!fs.existsSync(path.join(UNPACKED, "resources", "runtime", "vicerpf", "vicerpf.exe"))) {
  throw new Error("bundled runtime missing in win-unpacked/resources/runtime (run prepare-runtime.mjs and rebuild)");
}

rmSafe(DEST_FOLDER);
fs.cpSync(UNPACKED, DEST_FOLDER, { recursive: true });
console.log("folder ready:", DEST_FOLDER);

rmSafe(ZIP_PATH);
execFileSync(BS_TAR, ["-a", "-cf", ZIP_PATH, "-C", RELEASE, FOLDER_NAME], {
  stdio: "inherit",
  timeout: 10 * 60 * 1000,
});

const shaFile = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const lines = [];
for (const name of ["SIX-Radio-Editor-win-x64.zip", "SIX-Radio-Editor-Setup.exe"]) {
  const p = path.join(RELEASE, name);
  if (fs.existsSync(p)) lines.push(`${shaFile(p)}  ${name}`);
}
lines.push(`${shaFile(path.join(DEST_FOLDER, "SIX Radio Editor.exe"))}  SIX RADIO EDITOR/SIX Radio Editor.exe`);
fs.writeFileSync(path.join(RELEASE, "SHA256.txt"), lines.join("\n") + "\n", "utf8");
console.log(lines.join("\n"));
console.log("pack-dist OK");
