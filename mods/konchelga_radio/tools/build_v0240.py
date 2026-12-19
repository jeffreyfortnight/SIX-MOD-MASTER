#!/usr/bin/env python3
"""Build the v0.24.0 data patch on top of a v0.22.0 staging folder.

Session 48 change (the only data change of v0.24.0): make the stream (wave) name equal to
the bank name, following the stock radio convention:
  class-12 leaf +0x02 = joaat('<pack>/<bank>')  (container)
  class-12 leaf +0x06 = joaat('<bank>')         (wave name == bank / pack entry stem)
  AWC header stream1  = joaat('<bank>') & 0x1FFFFFFF | 0x20000000
In v0.22 the bank was e.g. 'budu_tvoim_pesikom' while the stream name was
'konchelga_fm_budu_tvoim_pesikom'.  This script rebuilds both AWCs with --stream <bank>
(same file sizes, only the cid changes), patches the two sounds leaves +0x06, rebuilds the
AWC pack and bumps the manifest to 0.24.0.  The music resource, BankSizes, class-8/leaf
object hashes and class-19 keys are untouched.

Usage:
  python build_v0240.py [--src work/konchelga-native/staging-v0.22.0]
                        [--dst work/konchelga-native/staging-v0.24.0]
                        [--vicerpf work/vicerpf-src/target/release/vicerpf.exe]
                        [--exe C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe]
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, struct, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

SOUNDS_ENTRY = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
PACK_ENTRY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.22.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.24.0"))
    ap.add_argument("--vicerpf", default=str(REPO / "work/vicerpf-src/target/release/vicerpf.exe"))
    ap.add_argument("--exe", default="C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe")
    ap.add_argument("--work", default=str(REPO / "work/build-v0240"))
    a = ap.parse_args()
    src, dst, work = Path(a.src), Path(a.dst), Path(a.work)
    cfg = json.loads((MOD / "konchelga.json").read_text(encoding="utf-8"))
    slug = cfg["station"]["slug"]
    tracks = cfg["tracks"]

    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    work.mkdir(parents=True, exist_ok=True)

    # 1. rebuild both AWCs with --stream <bank> and patch the sounds leaves +0x06
    snd_path = dst / SOUNDS_ENTRY
    raw = bytearray(snd_path.read_bytes())
    sounds = na.Meta(bytes(raw), "sounds-before")
    awc_files = []
    for t in tracks:
        bank = t["bank"]
        opus = MOD / "assets/audio" / f"{t['id']}.opus"
        out = work / "awc" / f"{bank}.awc"
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, str(HERE / "make_awc.py"), "--opus", str(opus),
                        "--stream", bank, "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
        awc_files.append((bank, out))
        sound_name = f"{slug}_sound_{t['id']}"
        leaf_hash = na.joaat(f"{sound_name}__wave")
        o = sounds.objects[sounds.by_hash[leaf_hash]]
        b = sounds.obj_bytes(o)
        old_wave = struct.unpack_from("<I", b, 6)[0]
        new_wave = na.joaat(bank)
        assert o.cls == 12 and o.size == 21, (leaf_hash, o.cls, o.size)
        struct.pack_into("<I", raw, 8 + o.off + 6, new_wave)
        print(f"leaf {leaf_hash:#010x} ({bank}): +0x06 {old_wave:#010x} -> {new_wave:#010x}")
    snd_path.write_bytes(bytes(raw))
    after = na.Meta(bytes(raw), "sounds-after")
    assert after.ext == sounds.ext and after.ext_rel == sounds.ext_rel and after.index == sounds.index
    assert after.tables == sounds.tables and after.sections == sounds.sections
    assert len([i for i in range(len(raw)) if raw[i] != sounds.raw[i]]) == 4 * len(tracks)
    print("sounds sha256:", sha(bytes(raw)))

    # 2. rebuild the AWC pack (same entry sizes -> BankSizes stays valid)
    cur = dst / PACK_ENTRY
    tmp = work / "pack"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    for i, (bank, awc) in enumerate(awc_files):
        out = tmp / f"p{i}.rpf"
        r = subprocess.run([a.vicerpf, "--exe", a.exe, "add", str(cur), f"{bank}.awc", str(awc),
                            "--out", str(out)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        cur = out
    shutil.copyfile(cur, dst / PACK_ENTRY)
    print("pack:", (dst / PACK_ENTRY).stat().st_size, sha((dst / PACK_ENTRY).read_bytes()))

    # 3. manifest
    man = json.loads((dst / "vicerpf-mod.json").read_text(encoding="utf-8"))
    man["version"] = "0.24.0"
    man["description"] = (
        "POSHLAYA MOLLY v0.24.0 (session 48): stream/wave name made equal to the bank name "
        "(stock convention) - both AWCs rebuilt with --stream <bank> (same sizes) and the two sounds "
        "leaves +0x06 patched to joaat(bank). Music (TL byte1=0x04, class-14 142, class-30), "
        "BankSizes, class-8/leaf hashes and class-19 keys unchanged.")
    (dst / "vicerpf-mod.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print("staging:", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
