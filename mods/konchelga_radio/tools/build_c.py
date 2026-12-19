#!/usr/bin/env python3
"""Build candidate C (v0.13.0) offline. Never installs, never writes the game folder.
C = music B + sounds_common по стоковой sref-конвенции. Относительно B меняется только sounds.
Ожидаемые байт-в-байт выходы (проверено офлайн, сессия 35):
  music  sha256 9c88d10750bf0ff81a1d89e4773c70b61cb4951d89c83a9b5614fd9009a03497
  sounds sha256 d38c144455cc7858ba58203eef77e81d109b03dfa6e34413fbe6374593be3fbe
"""
from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
MUSIC_SHA = "2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08"
SOUNDS_SHA = "6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d"
EXPECT_MUSIC = "9c88d10750bf0ff81a1d89e4773c70b61cb4951d89c83a9b5614fd9009a03497"
EXPECT_SOUNDS = "d38c144455cc7858ba58203eef77e81d109b03dfa6e34413fbe6374593be3fbe"
def sha(b): return hashlib.sha256(b).hexdigest()
def find_base(explicit):
    cands = ([Path(explicit)] if explicit else []) + [
        REPO/"work/konchelga-native/base/config", REPO/"work/konchelga-native/base", MOD/"work/base"]
    for c in cands:
        if (c/"music_common.dat86.rel").exists() and (c/"sounds_common.dat166.rel").exists(): return c
    raise SystemExit("base .rel not found; pass --base-dir")
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base-dir"); ap.add_argument("--out", default=str(REPO/"work/konchelga-build-c"))
    a = ap.parse_args(); base = find_base(a.base_dir)
    music, sounds = base/"music_common.dat86.rel", base/"sounds_common.dat166.rel"
    if sha(music.read_bytes()) != MUSIC_SHA: raise SystemExit("base music SHA mismatch")
    if sha(sounds.read_bytes()) != SOUNDS_SHA: raise SystemExit("base sounds SHA mismatch")
    cfg = json.loads((MOD/"konchelga.json").read_text(encoding="utf-8"))  # session 41: direct tracklist (no sound-set)
    for t in cfg["tracks"]: t["awc"] = str(MOD/"assets/audio"/Path(t["awc"]).name)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    mf = out/"C.json"; mf.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    subprocess.run([sys.executable, str(HERE/"native_author.py"), "build", "--manifest", str(mf),
        "--music", str(music), "--music-sha256", MUSIC_SHA,
        "--sounds", str(sounds), "--sounds-sha256", SOUNDS_SHA,
        "--out", str(out/"C"), "--force"], check=True)
    gm = sha((out/"C/config/music_common.dat86.rel").read_bytes())
    gs = sha((out/"C/config/sounds_common.dat166.rel").read_bytes())
    ok = gm == EXPECT_MUSIC and gs == EXPECT_SOUNDS
    (out/"build-c-result.json").write_text(json.dumps({"music":gm,"sounds":gs,"byte_identical":ok,"installed":False}, indent=2), encoding="utf-8")
    print(json.dumps({"music":gm,"sounds":gs,"byte_identical":ok}, indent=2))
    if not ok: raise SystemExit("C did NOT reproduce verified hashes — do not install.")
    print("OK. Install with the PATCHED vicerpf CLI, then one N=1 run.")
    return 0
if __name__ == "__main__": raise SystemExit(main())
