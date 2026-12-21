#!/usr/bin/env python3
"""Catch the run40 bug class: AWC bytes changed but the BankSizes size row did not (or a stale
pack was installed). Compares the real AWC file size/sha against the BankSizes {key,size,loaded}
row (24-byte rows {key,size,loaded,header,group,flag}) in sounds_common. READ-ONLY.

Usage:
  python check_bank_sync.py --sounds work/session92/staging-v0.40.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --awc mods/konchelga_radio/assets/audio/budu_tvoim_pesikom.awc --key 0x4309e344
"""
from __future__ import annotations
import argparse, hashlib, struct
from pathlib import Path

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sounds", required=True); ap.add_argument("--awc", required=True)
    ap.add_argument("--key", required=True); a = ap.parse_args()
    key = int(a.key, 16); awc = Path(a.awc).read_bytes(); sb = Path(a.sounds).read_bytes()
    awc_bytes = len(awc); awc_sha = hashlib.sha256(awc).hexdigest()
    rows = []
    for off in range(0, len(sb) - 24, 4):
        if struct.unpack_from("<I", sb, off)[0] == key:
            k, size, loaded, header, group, flag = struct.unpack_from("<6I", sb, off)
            rows.append({"offset": off, "size": size, "loaded": loaded, "header": "0x%08x" % header,
                         "group": "0x%08x" % group, "flag": flag})
    ok = any(r["size"] == awc_bytes and r["loaded"] == awc_bytes for r in rows)
    print(f"AWC {a.awc}: bytes={awc_bytes} sha256={awc_sha}")
    print(f"BankSizes rows for key {a.key}: {rows}")
    print("SYNC OK" if ok else f"MISMATCH: AWC={awc_bytes} but BankSizes size != {awc_bytes} -> engine reads wrong length (run40 bug)")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
