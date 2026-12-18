#!/usr/bin/env python3
"""Session 32 phase 0: capture the working v0.9.0 baseline and back up rollback inputs."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
VICE = str(ROOT / "work/vicerpf-src/target/release/vicerpf.exe")
EXE = r"C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe"
GAME = r"C:/unreal_project/jeff_alpha_project"
VODKA = Path(r"C:/unreal_project/VODKA")
MODS = str(VODKA / "mods")
PKG = VODKA / "mods/vicerpf/packages/Konchelga FM native demo"
REF_PKG = ROOT / "work/backup/konchelga-native-v09-package"
OUT = ROOT / "work/session32/baseline"
BACKUP = ROOT / "work/session32/backup"
OUT.mkdir(parents=True, exist_ok=True)
BACKUP.mkdir(parents=True, exist_ok=True)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(name: str, args: list[str]) -> tuple[int, str, str]:
    r = subprocess.run(args, capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    (OUT / (name + ".txt")).write_text(out + ("\n--- stderr ---\n" + err if err.strip() else ""), encoding="utf-8")
    return r.returncode, out, err


def tree(root: Path) -> dict[str, dict]:
    res = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            rel = str(p.relative_to(root)).replace("\\", "/")
            res[rel] = {"size": p.stat().st_size, "sha256": sha(p)}
    return dict(sorted(res.items()))


res: dict = {"schema": "session32-baseline/1", "date": "2026-12-18", "phase": "0 (before v0.11.0 build/install)"}

rc, out, err = run("mod-list", [VICE, "--exe", EXE, "--layer", "vodka", "mod", "list", "--game", GAME, "--mods", MODS])
res["mod_list"] = {"rc": rc, "text": out.strip()}
rc, out, err = run("mod-check", [VICE, "--exe", EXE, "mod", "check", str(PKG)])
res["mod_check"] = {"rc": rc, "text": out.strip()}
res["verify_deep"] = {}
for nm, p in [("audio", VODKA / "mods/rpf/audio.rpf"), ("data", VODKA / "mods/rpf/data.rpf"),
              ("ttdb", VODKA / "mods/rpf/data/ttdb/ui/ttdb_ui.ttpf")]:
    rc, out, err = run("verify-deep-" + nm, [VICE, "--exe", EXE, "verify", "--deep", str(p)])
    lines = [l for l in out.strip().splitlines() if l.strip()]
    res["verify_deep"][nm] = {"rc": rc, "summary": lines[-1] if lines else "",
                              "problems": [l for l in lines if "problem" in l.lower()][:5]}

entries = {
    "music_common": "audio.rpf/core.metadata.rpf/721304c4e3b39fd6",
    "sounds_common": "audio.rpf/core.metadata.rpf/eea904bacae41bbe",
    "banksizes": "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6",
    "packlist_rel": "audio.rpf/core.metadata.rpf/config/packlist_rel.txt",
    "awc_rayskiye": "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/d72bb06613dfc763",
    "awc_budu": "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/6effc19377dcb13d",
    "radiostationmetadata_zmt": "data.rpf/data/audio/radiostationmetadata.zmt",
    "locale_russian": "data.rpf/data/lang/russian_final.rpf/global.zldbmt",
    "locale_american": "data.rpf/data/lang/american_final.rpf/global.zldbmt",
}
res["deployed_entries"] = {}
tmpd = OUT / "deployed"
tmpd.mkdir(exist_ok=True)
for k, rel in entries.items():
    src = VODKA / "mods/rpf" / rel
    dst = tmpd / (k + ".bin")
    with open(dst, "wb") as f:
        r = subprocess.run([VICE, "--exe", EXE, "cat", str(src)], stdout=f, stderr=subprocess.PIPE)
    res["deployed_entries"][k] = {
        "entry": rel, "rc": r.returncode, "size": dst.stat().st_size,
        "sha256": sha(dst) if r.returncode == 0 else None,
        "stderr": r.stderr.decode("utf-8", "replace").strip()[:200] if r.returncode else "",
    }

def file_info(p: Path) -> dict:
    return {"size": p.stat().st_size, "sha256": sha(p), "mtime": int(p.stat().st_mtime)}

res["dlls"] = {}
for rel in ["xinput1_4.dll", "xinput1_4.dll.pre-vise.bak", "bbc_mods.dll", "vise_core.dll", "ViceHook.dll",
            "mods/vicerpf_mods.dll", "mods/konchelga_probe.dll", "mods/custom_radio.dll"]:
    p = VODKA / rel
    if p.exists():
        res["dlls"][rel] = file_info(p)
res["mods_ini"] = {"sha256": sha(VODKA / "mods.ini"), "text": (VODKA / "mods.ini").read_text(encoding="utf-8")}
res["vise_ini"] = {"sha256": sha(VODKA / "vise.ini"), "text": (VODKA / "vise.ini").read_text(encoding="utf-8")}
res["plugins"] = sorted(p.name for p in (VODKA / "plugins").iterdir()) if (VODKA / "plugins").exists() else []
res["mods_rpf_files"] = {p.name: {"size": p.stat().st_size} for p in (VODKA / "mods/rpf").iterdir() if p.is_file()}
pkg_tree = tree(PKG)
ref_tree = tree(REF_PKG)
res["installed_package"] = {"path": str(PKG).replace("\\", "/"), "files": pkg_tree}
res["v09_reference_package"] = {"path": str(REF_PKG).replace("\\", "/"), "files": ref_tree}
res["package_equals_v09_reference"] = pkg_tree == ref_tree

backups = {}
for src, name in [
    (VODKA / "mods/konchelga_probe.dll", "konchelga_probe.dll.session32-before"),
    (VODKA / "mods.ini", "mods.ini.before-session32"),
    (VODKA / "vise.ini", "vise.ini.before-session32"),
    (VODKA / "mods/vicerpf_mods.dll", "vicerpf_mods.dll.before-session32"),
    (VODKA / "mods/custom_radio.dll", "custom_radio.dll.before-session32"),
    (VODKA / "xinput1_4.dll", "xinput1_4.dll.vise.before-session32"),
]:
    dst = BACKUP / name
    if not dst.exists():
        shutil.copy2(src, dst)
    backups[name] = {"src": str(src).replace("\\", "/"), "size": dst.stat().st_size,
                     "sha256": sha(dst), "same_as_src": sha(dst) == sha(src)}
res["backups"] = backups
if not (BACKUP / "konchelga-native-v09-package").exists():
    shutil.copytree(REF_PKG, BACKUP / "konchelga-native-v09-package")
res["rollback_package_backup"] = {
    "path": str(BACKUP / "konchelga-native-v09-package").replace("\\", "/"),
    "equals_v09_reference": tree(BACKUP / "konchelga-native-v09-package") == ref_tree,
}

(OUT / "baseline.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({
    "package_equals_v09_reference": res["package_equals_v09_reference"],
    "rollback_package_equals": res["rollback_package_backup"]["equals_v09_reference"],
    "mod_list": res["mod_list"]["text"],
    "verify_deep": {k: v["summary"] for k, v in res["verify_deep"].items()},
    "deployed": {k: {"size": v["size"], "sha256": v["sha256"][:12] if v["sha256"] else None} for k, v in res["deployed_entries"].items()},
    "dlls": {k: v["sha256"][:12] for k, v in res["dlls"].items()},
}, indent=2, ensure_ascii=False))
