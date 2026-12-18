#!/usr/bin/env python3
"""Session 32: assemble the round12 temporary evidence bundle for the reviewer."""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
S32 = ROOT / "work/session32"
R11 = ROOT / "mods/konchelga radio/external-native-radio/round11"
R12 = ROOT / "mods/konchelga radio/external-native-radio/round12"
VODKA = Path(r"C:/unreal_project/VODKA")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


if R12.exists():
    shutil.rmtree(R12)
for d in ["logs/baseline", "logs/run1", "evidence", "audio", "icons", "manifests", "tools", "base"]:
    (R12 / d).mkdir(parents=True, exist_ok=True)

# baseline logs
for f in ["baseline.json", "mod-list.txt", "mod-check.txt", "verify-deep-audio.txt", "verify-deep-data.txt", "verify-deep-ttdb.txt"]:
    copy(S32 / "baseline" / f, R12 / "logs/baseline" / f)
# build/install/deploy logs
for f in ["build-v11.log", "readback-v11.log", "mod-check-v11.txt", "install-v11.log"]:
    if (S32 / f).exists():
        copy(S32 / f, R12 / "logs" / f)
copy(S32 / "installed/deployed-hashes.json", R12 / "logs/deployed-hashes.json")
# run 1 logs
for f in ["launcher.log", "konchelga-probe.log", "vicerpf_mods.log", "vise.log", "vise.ini", "konchelga_c208_hook.log"]:
    p = S32 / "run1" / f
    if p.exists():
        copy(p, R12 / "logs/run1" / f)
# evidence
for f in ["descriptor-clone-build.json", "class208-hook-log.json", "pack-reads.json", "run-result.json", "EXPERIMENT_PLAN.md"]:
    copy(S32 / "evidence" / f, R12 / "evidence" / f)
# audio / icons / manifests duplicated from round11 (self-contained per task)
for sub in ["audio", "icons", "manifests"]:
    for dp, dn, fn in os.walk(R11 / sub):
        for f in fn:
            p = Path(dp) / f
            copy(p, R12 / sub / p.relative_to(R11 / sub))
# tools
for f in ["native_author.py", "test_native_author.py"]:
    copy(ROOT / "mods/konchelga radio/native/tools" / f, R12 / "tools" / f)
copy(ROOT / "mods/konchelga radio/native/vise/konchelga_c208_hook.c", R12 / "tools/konchelga_c208_hook.c")
copy(ROOT / "mods/konchelga radio/native/vise/sdk/vise.h", R12 / "tools/vise-sdk-vise.h")
copy(ROOT / "mods/konchelga radio/native/vise/sdk/VISE-LICENSE.txt", R12 / "tools/VISE-LICENSE.txt")
copy(S32 / "build/konchelga_c208_hook.asi", R12 / "tools/konchelga_c208_hook.asi")
copy(S32 / "build-c208-hook.cmd", R12 / "tools/build-c208-hook.cmd")
for f in ["konchelga_probe.dll"]:
    p = VODKA / "mods" / f
    if p.exists():
        copy(p, R12 / "tools" / f)
for f in ["capture_baseline.py", "analyze_run1.py", "make_round12.py"]:
    p = S32 / f
    if p.exists():
        copy(p, R12 / "tools/analysis" / f)
(R12 / "tools/installed_artifacts.sha256").write_text(
    "".join(f"{sha(p)}  {name}\n" for name, p in [
        ("VODKA/mods/konchelga_probe.dll (installed read-only probe, session 30)", VODKA / "mods/konchelga_probe.dll"),
        ("VODKA/plugins/konchelga_c208_hook.asi (VISE read-only hook plugin v0.1.0)", VODKA / "plugins/konchelga_c208_hook.asi"),
        ("VODKA/vise_core.dll (VISE 0.8.0)", VODKA / "vise_core.dll"),
        ("VODKA/xinput1_4.dll (VISE proxy)", VODKA / "xinput1_4.dll"),
        ("VODKA/mods/vicerpf_mods.dll (mod loader v0.1.1)", VODKA / "mods/vicerpf_mods.dll"),
    ] if p.exists()), encoding="utf-8")
(R12 / "base/README.md").write_text("""# base/ — not duplicated (session 32)

Per the task, base artefacts are NOT duplicated into round12. They remain tracked in git:

| Path (relative to `mods/konchelga radio/external-native-radio/`) | sha256 |
|---|---|
| `round4/resources/music_common-base.dat86.rel` | 2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08 |
| `round4/resources/sounds_common-base.dat166.rel` | 6ee6638ac7f5b1ad308a6f697150043b1f03272a02cf14daa3efe2ebd236a7d |
| `round4/resources/banksizes-85428c98e5b4a8a6-original.bin` | bacbfd62d30ee136e0ce3d3bffeb14cc68379eaeb399da38c3716ab8c510c5e4 |
| `round4/metadata/audio-toc-original.jsonl` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/radioschedule.zmt.xml` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/global.zldbmt-full.json` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/registry-decode.json` | (see round4/MANIFEST.sha256.tsv) |
| `round5/locale/global.zldbmt-american-patched.json` / `russian-patched.json` | (see round5/MANIFEST.sha256.tsv) |
| `round10/resources/music_common.dat86.rel` (v0.9.0 music) | see round10/MANIFEST.sha256.tsv |
| `round10/resources/sounds_common.dat166.rel` (v0.9.0 sounds) | see round10/MANIFEST.sha256.tsv |
| `round11/` (session-31 bundle, still tracked) | see round11/MANIFEST.sha256.tsv |

The session-32 scripts read these files directly from the repository (`work/session32/*.py`,
`tools/analysis/`); no copy was made in round12.
""", encoding="utf-8")
(R12 / "NOT_FOUND.txt").write_text("""round12 bundle — items requested or expected but NOT in this folder, and why
=========================================================================

1. `custom-radio.log`, `bbc-mods.log`, `bbc-loader.log` — NOT produced by this run. With VISE as the
   proxy (`xinput1_4.dll`), the bbc loader is not active (mods.ini custom_radio.on = 0); the VISE
   log and `konchelga-probe.log` are the runtime record. `vise.log` shows `loaded plugin
   'konchelga_c208_hook.asi'` and `plugin directory load complete: loaded=1, failed=0`.

2. `konchelga_c208_hook.log` shutdown summary line — NOT written: the runner ends the title process
   without a clean VISE shutdown (same as session 31: `launcher.log` `title: ending (did not finish
   suspending in time)`), so `vise_plugin_shutdown` did not run. Every event line is flushed
   immediately on the detour thread and is complete; there are 164 sampled event lines.

3. VISE binaries (vise_core.dll, ViceHook.dll, proxy, profiles) — NOT committed (third-party binaries
   are not vendored). SHA-256 of installed files is in `tools/installed_artifacts.sha256`.

4. `base/` — NOT duplicated: see `base/README.md` (round4/round5/round10/round11 paths, still tracked).

5. The exact call that would create the class-208 stream object for our station and the exact
   stream-open call — still NOT identified: the hook observed the two class-208 constructors; they
   are called for other objects (including the stock station +0x038 object 0x2930fbbe0) but never
   produced an object at our station's +0x030/+0x038. No speculative hooks were installed.
""", encoding="utf-8")
print("round12 assembled:", sum(1 for p in R12.rglob("*") if p.is_file()), "files")
