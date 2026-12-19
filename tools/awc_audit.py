#!/usr/bin/env python3
"""tools/awc_audit.py - structural audit of AWC (ours/stock). No audio bytes printed.
  python tools/awc_audit.py --awc ours.awc --compare stock.awc --json out.json
"""
import argparse, json, struct
from pathlib import Path
MK = {0xA6D93246: "trackid", 0xDA8F5F53: "intro", 0x5D40B28D: "outro", 0xE89AE78C: "beat", 0x08DBA0F8: "dj"}
def f32(u): return struct.unpack("<f", struct.pack("<I", u & 0xFFFFFFFF))[0]
def opus_units(pkt):
    if not pkt: return 0
    toc = pkt[0]; cfg = toc >> 3; c = toc & 3
    fs = (480, 960, 1920, 2880)[cfg & 3] if cfg < 12 else (480, 960)[cfg & 1] if cfg < 16 else (120, 240, 480, 960)[cfg & 3]
    nf = 1 if c == 0 else 2 if c in (1, 2) else ((pkt[1] & 0x3F) if len(pkt) > 1 else 0)
    return fs * nf * (2 if (toc & 4) else 1)
def audit(path):
    raw = path.read_bytes(); r = {"file": path.name, "bytes": len(raw)}
    if raw[:4] != b"ADAT": r["error"] = "not ADAT"; return r
    flags, n, end = struct.unpack_from("<III", raw, 4)
    r.update(flags="0x%08X" % flags, streams=n, header_end="0x%X" % end)
    at = 0x10
    if flags & 0x10000: r["first_tags"] = list(struct.unpack_from("<%dH" % n, raw, at)); at += 2 * n
    if flags & 0x200000:
        r["extra"] = ["0x%08X" % v for v in struct.unpack_from("<%dI" % (n + 1), raw, at)]; at += 4 * (n + 1)
    words = struct.unpack_from("<%dI" % n, raw, at); at += 4 * n
    r["stream_words"] = ["0x%08X" % w for w in words]; r["cids"] = ["0x%08X" % (w & 0x1FFFFFFF) for w in words]
    tags = []
    for i in range(sum(w >> 29 for w in words)):
        v = struct.unpack_from("<Q", raw, at + 8 * i)[0]
        tags.append({"type": v >> 56, "size": (v >> 28) & 0x0FFFFFFF, "off": v & 0x0FFFFFFF})
    r["tags"] = [{"type": "0x%02X" % t["type"], "size": t["size"], "off": "0x%X" % t["off"]} for t in tags]
    ty = {t["type"]: t for t in tags}; issues = []
    if 0x48 in ty:
        o = ty[0x48]["off"]; r["m48"] = {"raw": raw[o:o + ty[0x48]["size"]].hex(), "u32": list(struct.unpack_from("<3I", raw, o))}
        r["chan"] = {"cid": "0x%08X" % struct.unpack_from("<I", raw, o + 12)[0], "units": struct.unpack_from("<I", raw, o + 16)[0],
                     "unk8": struct.unpack_from("<H", raw, o + 20)[0], "rate": struct.unpack_from("<H", raw, o + 22)[0],
                     "codec": raw[o + 24], "channels": raw[o + 25], "tail": "0x%04X" % struct.unpack_from("<H", raw, o + 26)[0]}
        if r["chan"]["unk8"] == 0: issues.append("chan.unk8 == 0")
    a3 = []
    if 0xA3 in ty:
        o, sz = ty[0xA3]["off"], ty[0xA3]["size"]; a3 = [struct.unpack_from("<I", raw, o + 4 * i)[0] for i in range(sz // 4)]; r["a3"] = a3
    if 0xBD in ty:
        o, sz = ty[0xBD]["off"], ty[0xBD]["size"]; marks = []
        for i in range(sz // 16):
            k, v, p = struct.unpack_from("<IIQ", raw, o + 16 * i)
            marks.append({"key": MK.get(k, "0x%08X" % k), "value_f32": round(f32(v), 4), "value_u32": "0x%08X" % v, "pos_samples": p, "pos_ms": round(p / 48.0, 3)})
        r["markers"] = marks; tid = [m for m in marks if m["key"] == "trackid"]
        if tid:
            r["title_id"] = tid[0]["value_f32"]
            if not (1001 <= tid[0]["value_f32"] <= 1534): issues.append("trackid %.1f outside stock range 0x3E9..0x3AFE" % tid[0]["value_f32"])
    if 0x55 in ty and 0x48 in ty:
        doff, dsz = ty[0x55]["off"], ty[0x55]["size"]; nb, bs, _ = r["m48"]["u32"]
        r["data"] = {"off": "0x%X" % doff, "size": dsz, "blocks": nb, "block_size": "0x%X" % bs, "align16": doff % 16 == 0, "align2048": doff % 2048 == 0, "align4096": doff % 4096 == 0}
        if doff + dsz != len(raw): issues.append("data_off + data_size != file size")
        blocks, tot_un = [], 0
        for i in range(nb):
            o = doff + i * bs
            if o + 24 > len(raw): issues.append("block %d beyond file" % i); break
            hdr = list(struct.unpack_from("<6I", raw, o)); npg = hdr[1]
            offs = [struct.unpack_from("<I", raw, o + 24 + 4 * j)[0] for j in range(min(npg, (bs - 24) // 4))]
            un = 0
            for j in range(npg):
                p = o + 0x800 + j * 0x800
                if p + 0x800 > len(raw): break
                e = p + 0x800
                while p < e - 1:
                    ln = struct.unpack_from("<H", raw, p)[0]
                    if ln == 0 or p + 2 + ln > e: break
                    un += opus_units(raw[p + 2:p + 2 + ln]); p += 2 + ln
            tot_un += un
            blocks.append({"i": i, "off": "0x%X" % o, "hdr": ["0x%X" % v for v in hdr], "pages": npg, "units": un,
                           "first_off": offs[0] if offs else None, "last_off": offs[-1] if offs else None})
        r["blocks"] = blocks
        r["totals"] = {"units_from_packets": tot_un, "header_units": r["chan"]["units"], "padding_units": tot_un - r["chan"]["units"]}
        for i, b in enumerate(blocks):
            if i < len(a3) and b["first_off"] != a3[i]: issues.append("block %d: first page offset != a3[%d]" % (i, i))
            if i + 1 < len(a3) and b["units"] != a3[i + 1] - a3[i]: issues.append("block %d: units != a3 delta" % i)
            if int(b["hdr"][3], 16) != b["units"]: issues.append("block %d: hdr[3]=%s != units %d (diff %d)" % (i, b["hdr"][3], b["units"], b["units"] - int(b["hdr"][3], 16)))
    r["issues"] = issues; return r
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--awc", type=Path, required=True); ap.add_argument("--compare", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    out = {"ours": audit(a.awc)}
    if a.compare: out["stock"] = audit(a.compare)
    if a.json: a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k in out:
        d = out[k]; print(k, d["file"], "bytes", d["bytes"], "title_id", d.get("title_id"), "unk8", hex(d.get("chan", {}).get("unk8", 0)), "issues", d["issues"][:6])
if __name__ == "__main__": main()
