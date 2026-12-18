import re, json, struct
from pathlib import Path

P = Path(r"C:/unreal_project/SIX MOD MASTER/work/session31/run2/probe7.tmp")
lines = P.read_text(encoding="utf-8", errors="replace").splitlines()

# Collect full 0x660 object dumps: lines "INITIAL ours +0x0000: hex" or "PERIODIC t=2s tick=1 ours +0x0000: hex"
objs = {}  # (tag, label) -> bytes(0x660)
cur = None
def flush():
    global cur
    if cur is not None:
        tag, label, chunks = cur
        if chunks:
            blob = bytearray(0x660)
            for off, data in chunks:
                blob[off:off+len(data)] = data[:max(0, 0x660-off)]
            objs[(tag, label)] = bytes(blob)
    cur = None

pat = re.compile(r'^((?:INITIAL|PERIODIC t=\d+s tick=\d+) )?(ours|control) \+0x([0-9A-F]{4}): ([0-9a-f]+)\s*$')
for ln in lines:
    m = pat.match(ln)
    if not m:
        continue
    tag = m.group(1).strip() if m.group(1) else ''
    label = m.group(2)
    off = int(m.group(3), 16)
    data = bytes.fromhex(m.group(4))
    if cur is None or cur[0] != tag or cur[1] != label:
        flush()
        cur = (tag, label, [])
    cur[2].append((off, data))
flush()

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]

init_o = objs.get(('INITIAL','ours')); init_c = objs.get(('INITIAL','control'))
print("objects parsed:", len(objs), "init ours/control:", bool(init_o), bool(init_c))
if init_o and init_c:
    diffs = []
    for o in range(0, 0x660, 4):
        a, b = u32(init_o, o), u32(init_c, o)
        if a != b:
            diffs.append((o, a, b))
    print(f"INITIAL differing u32 fields: {len(diffs)}")
    # group into ranges
    ranges = []
    s = p = diffs[0][0]
    for o, _, _ in diffs[1:]:
        if o == p + 4: p = o; continue
        ranges.append((s, p)); s = p = o
    ranges.append((s, p))
    print("differing ranges:", [(hex(a), hex(b)) for a, b in ranges])

def show(off, n=0x40):
    print(f"-- offset 0x{off:03X}..0x{off+n:03X}")
    for lab, b in (("ours", init_o), ("ctrl", init_c)):
        if b is None: continue
        row = ' '.join(f"{u32(b, o):08x}" for o in range(off, off+n, 4))
        print(f"  {lab}: {row}")

for off in [0x000, 0x020, 0x030, 0x040, 0x180, 0x1A0, 0x2C0, 0x300, 0x340, 0x360, 0x380, 0x3B8, 0x3D0, 0x600, 0x640]:
    show(off, 0x40)

# class-208 / class-13 pointers over time
def ptr_info(b, off):
    return u64(b, off)
print("\n== pointer fields over time (ours | control):")
for off in [0x020, 0x028, 0x030, 0x038, 0x040, 0x190, 0x1A8]:
    print(f" offset 0x{off:03X}")
    for key in sorted(objs.keys(), key=lambda k: (k[0] != 'INITIAL', k[0], k[1])):
        tag, lab = key
        if lab not in ('ours', 'control'): continue
        if not (tag == 'INITIAL' or tag.startswith('PERIODIC')):
            continue
        b = objs[key]
        v = u64(b, off)
        print(f"   {tag:24s} {lab:7s} 0x{v:016x}")

# nonzero ranges for INITIAL
for lab, b in (("ours", init_o), ("control", init_c)):
    nz = [i for i in range(0, 0x660, 4) if u32(b, i)]
    ranges = []
    if nz:
        s = p = nz[0]
        for o in nz[1:]:
            if o <= p + 8: p = o; continue
            ranges.append((s, p)); s = p = o
        ranges.append((s, p))
    print(f"{lab} nonzero ranges:", [(hex(a), hex(b)) for a, b in ranges])
