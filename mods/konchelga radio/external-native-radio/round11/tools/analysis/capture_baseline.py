import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
VICE = str(ROOT / "work/vicerpf-src/target/release/vicerpf.exe")
EXE = r"C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe"
GAME = r"C:/unreal_project/jeff_alpha_project"
VODKA = Path(r"C:/unreal_project/VODKA")
MODS = str(VODKA / "mods")
PKG = VODKA / "mods/vicerpf/packages/Konchelga FM native demo"
OUT = ROOT / "work/session31/baseline"
BACKUP = ROOT / "work/session31/backup"
OUT.mkdir(parents=True, exist_ok=True)
BACKUP.mkdir(parents=True, exist_ok=True)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def run(name, args, binary=False):
    print("RUN", name, flush=True)
    r = subprocess.run(args, capture_output=True)
    out = r.stdout if binary else r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    if not binary:
        (OUT / (name + ".txt")).write_text(out + ("\n--- stderr ---\n" + err if err.strip() else ""), encoding="utf-8")
    return r.returncode, out, err

res = {"schema": "session31-baseline/1", "date": "2026-12-18", "phase": "0 (captured before VISE install)"}

# 1. vicerpf mod list / check / verify
rc, out, err = run("mod-list", [VICE, "--exe", EXE, "--layer", "vodka", "mod", "list", "--game", GAME, "--mods", MODS])
res["mod_list"] = {"rc": rc, "text": out.strip()}
rc, out, err = run("mod-check", [VICE, "--exe", EXE, "mod", "check", str(PKG)])
res["mod_check"] = {"rc": rc, "text": out.strip()}
res["verify_deep"] = {}
for nm, p in [("audio", VODKA / "mods/rpf/audio.rpf"), ("data", VODKA / "mods/rpf/data.rpf"), ("ttdb", VODKA / "mods/rpf/data/ttdb/ui/ttdb_ui.ttpf")]:
    rc, out, err = run("verify-deep-" + nm, [VICE, "--exe", EXE, "verify", "--deep", str(p)])
    lines = [l for l in out.strip().splitlines() if l.strip()]
    res["verify_deep"][nm] = {"rc": rc, "summary": lines[-1] if lines else "", "problems": [l for l in lines if "problem" in l.lower()][:5]}

# 2. deployed entries hashes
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
    res["deployed_entries"][k] = {"entry": rel, "rc": r.returncode, "size": dst.stat().st_size, "sha256": sha(dst) if r.returncode == 0 else None,
                                   "stderr": r.stderr.decode("utf-8", "replace").strip()[:200] if r.returncode else ""}

# 3. DLLs / configs / package tree
def file_info(p):
    p = Path(p)
    return {"size": p.stat().st_size, "sha256": sha(p), "mtime": int(p.stat().st_mtime)}

res["vise_present_before"] = {
    "xinput1_4.dll": file_info(VODKA / "xinput1_4.dll"),
    "vise_core.dll": (VODKA / "vise_core.dll").exists(),
    "vise.ini": (VODKA / "vise.ini").exists(),
    "vise.log": (VODKA / "vise.log").exists(),
    "plugins_dir": (VODKA / "plugins").exists(),
    "profiles_dir": (VODKA / "profiles").exists(),
    "scripts_dir": (VODKA / "scripts").exists(),
}
res["dlls"] = {}
for rel in ["xinput1_4.dll", "bbc_mods.dll", "mods/vicerpf_mods.dll", "mods/konchelga_probe.dll", "mods/custom_radio.dll", "mods/vicerpf_mods.log"]:
    p = VODKA / rel
    if p.exists():
        res["dlls"][rel] = file_info(p)
res["mods_ini"] = {"sha256": sha(VODKA / "mods.ini"), "text": (VODKA / "mods.ini").read_text(encoding="utf-8")}
st = VODKA / "custom-radios/stations.ini"
if st.exists():
    res["stations_ini"] = {"sha256": sha(st), "text": st.read_text(encoding="utf-8", errors="replace")}
res["mods_rpf_files"] = {p.name: {"size": p.stat().st_size} for p in (VODKA / "mods/rpf").iterdir() if p.is_file()}
pkg_tree = {}
for dp, dn, fn in os.walk(PKG):
    for f in fn:
        p = Path(dp) / f
        pkg_tree[str(p.relative_to(PKG)).replace("\\", "/")] = {"size": p.stat().st_size, "sha256": sha(p)}
res["installed_package"] = {"path": str(PKG).replace("\\", "/"), "files": dict(sorted(pkg_tree.items()))}

# 4. backups
backups = {}
for src, name in [(VODKA / "xinput1_4.dll", "xinput1_4.dll.bbc-before-vise"),
                  (VODKA / "mods.ini", "mods.ini.before-vise"),
                  (VODKA / "mods/konchelga_probe.dll", "konchelga_probe.dll.session30"),
                  (VODKA / "mods/vicerpf_mods.dll", "vicerpf_mods.dll.session30"),
                  (VODKA / "mods/custom_radio.dll", "custom_radio.dll.session30")]:
    dst = BACKUP / name
    if not dst.exists():
        shutil.copy2(src, dst)
    backups[name] = {"src": str(src).replace("\\", "/"), "size": dst.stat().st_size, "sha256": sha(dst), "same_as_src": sha(dst) == sha(src)}
res["backups"] = backups

# 5. pre-VISE logs snapshot (copy)
logdir = OUT / "logs-pre-vise"
logdir.mkdir(exist_ok=True)
logmap = {"launcher.log": VODKA / "logs/launcher.log", "konchelga-probe.log": VODKA / "logs/konchelga-probe.log",
          "vicerpf_mods.log": VODKA / "mods/vicerpf_mods.log", "custom-radio.log": VODKA / "logs/custom-radio.log",
          "bbc-mods.log": VODKA / "logs/bbc-mods.log", "bbc-loader.log": VODKA / "logs/bbc-loader.log"}
res["logs_pre_vise"] = {}
for n, p in logmap.items():
    if p.exists():
        shutil.copy2(p, logdir / n)
        res["logs_pre_vise"][n] = {"size": p.stat().st_size, "sha256": sha(p)}

(OUT / "baseline.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({k: res[k] for k in ["mod_list", "mod_check", "verify_deep", "deployed_entries", "vise_present_before", "dlls"]}, indent=2, ensure_ascii=False))
