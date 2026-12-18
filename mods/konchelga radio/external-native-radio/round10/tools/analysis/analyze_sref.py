import sys, json, struct
from pathlib import Path
sys.path.insert(0, r"C:/unreal_project/SIX MOD MASTER/mods/konchelga radio/native/tools")
import native_author as na

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
BASE = ROOT/"mods/konchelga radio/external-native-radio/round4/resources/sounds_common-base.dat166.rel"
V09 = ROOT/"mods/konchelga radio/external-native-radio/round7/resources/sounds_v09.dat166.rel"
V10 = ROOT/"mods/konchelga radio/external-native-radio/round9/resources/sounds_v10.dat166.rel"

def load(path):
    raw = path.read_bytes()
    m = na.Meta(raw, path.name)
    ref_at, rows = na.sound_ref_table(m)
    return m, ref_at, rows

base, base_ref_at, base_rows = load(BASE)
v09, v09_ref_at, v09_rows = load(V09)
v10, v10_ref_at, v10_rows = load(V10)
u32 = lambda b,o: struct.unpack_from('<I',b,o)[0]

def rows_for(rows, h):
    return [{"row": i, "kind": k} for i,(hh,k) in enumerate(rows) if hh==h]

def obj_info(m, h):
    j = m.by_hash.get(h)
    if j is None: return None
    o = m.objects[j]
    return {"class": o.cls, "size": o.size, "hash": f"0x{h:08x}", "hex": m.obj_bytes(o).hex()}

def leaf_objects(m):
    return [o for o in m.objects if o.cls == 12 and o.size == 21]

stock = {
 "good_4_u": {"wave": 0x4fa36bb9, "container": 0x819ecf49, "leaf": 0x915cb173},
 "angel_of_the_morning": {"wave": 0xb6df9bd8, "container": 0x435c4f33, "leaf": 0xf700dc8f},
 "polk_salad_annie": {"wave": 0xe841f640, "container": 0x6ca85140, "leaf": 0x4aa82be7},
}
report_stock = {}
for name, hh in stock.items():
    ent = {}
    for role in ("wave","container","leaf"):
        h = hh[role]
        ent[role] = {
            "hash": f"0x{h:08x}",
            "base_sref_rows": rows_for(base_rows, h),
            "base_object": obj_info(base, h),
        }
    leaves = []
    for o in leaf_objects(base):
        b = base.obj_bytes(o)
        if u32(b,2) == hh["container"] and u32(b,6) == hh["wave"]:
            cr = u32(b,13); wr = u32(b,17)
            leaves.append({
                "leaf_hash": f"0x{o.hash:08x}", "bytes": b.hex(),
                "container_row": cr, "wave_row": wr,
                "container_row_value": {"hash": f"0x{base_rows[cr][0]:08x}", "kind": base_rows[cr][1], "object": obj_info(base, base_rows[cr][0])},
                "wave_row_value": {"hash": f"0x{base_rows[wr][0]:08x}", "kind": base_rows[wr][1], "object": obj_info(base, base_rows[wr][0])},
            })
    ent["class12_leaves_referencing"] = leaves
    report_stock[name] = ent

special_rows = {}
for idx in (177187, 177188):
    h,k = base_rows[idx]
    special_rows[str(idx)] = {"hash": f"0x{h:08x}", "kind": k, "base_object": obj_info(base, h)}

# statistics of base class-12 21-byte leaves and base sref rows
pairs = {}
for o in leaf_objects(base):
    b = base.obj_bytes(o)
    key = (u32(b,13), u32(b,17))
    pairs[key] = pairs.get(key,0)+1
pair_list = [{"container_row":k[0],"wave_row":k[1],"count":v,
              "container_value":({"hash":f"0x{base_rows[k[0]][0]:08x}","kind":base_rows[k[0]][1]} if k[0]<len(base_rows) else None),
              "wave_value":({"hash":f"0x{base_rows[k[1]][0]:08x}","kind":base_rows[k[1]][1]} if k[1]<len(base_rows) else None)} for k,v in sorted(pairs.items(), key=lambda kv:-kv[1])]
# base rows resolution stats
has_obj = sum(1 for h,k in base_rows if h in base.by_hash)
no_obj = len(base_rows) - has_obj
# sample no-obj rows
no_obj_samples = [{"row":i,"hash":f"0x{h:08x}","kind":k} for i,(h,k) in enumerate(base_rows) if h not in base.by_hash][:10]

def diff_rows(base_rows, rows, meta):
    out = []
    for i,(h,k) in enumerate(rows):
        if i >= len(base_rows) or base_rows[i] != (h,k):
            out.append({"row": i, "hash": f"0x{h:08x}", "kind": k, "object_in_file": obj_info(meta, h)})
    return out

def our_leaves(m):
    out=[]
    for o in leaf_objects(m):
        b=m.obj_bytes(o); ch=u32(b,2); wh=u32(b,6)
        if ch in (0xcd340973,0x7ca79c8f) or wh in (0x1da1805c,0x977c8c51):
            cr=u32(b,13); wr=u32(b,17)
            rows = v09_rows if m is v09 else v10_rows
            out.append({"leaf_hash":f"0x{o.hash:08x}","bytes":b.hex(),"container":f"0x{ch:08x}","wave":f"0x{wh:08x}",
                        "container_row":cr,"wave_row":wr,
                        "container_row_value":({"hash":f"0x{rows[cr][0]:08x}","kind":rows[cr][1]} if cr<len(rows) else None),
                        "wave_row_value":({"hash":f"0x{rows[wr][0]:08x}","kind":rows[wr][1]} if wr<len(rows) else None)})
    return out

# class-8 objects (25B) in v09/v10 pointing to our leaf rows
def our_class8(m, rows):
    out=[]
    for o in m.objects:
        if o.cls == 8 and o.size == 25:
            b = m.obj_bytes(o)
            row = u32(b, 21)
            if row >= len(rows): continue
            rh, rk = rows[row]
            if rh in (0x3a80d69f, 0x70af47e1):
                out.append({"hash":f"0x{o.hash:08x}","bytes":b.hex(),"duration_ms":u32(b,15),"sref_row":row,"sref_row_value":{"hash":f"0x{rh:08x}","kind":rk}})
    return out

res = {
 "schema":"sref-name-hash-convention/1",
 "session":30,
 "date":"2026-12-18",
 "status":"verified offline (byte-level parse of saved .rel resources with native_author.Meta/sound_ref_table; no game run)",
 "files":{
   "base":{"path":str(BASE.relative_to(ROOT)).replace('\\','/'),"sha256":na.sha256(BASE.read_bytes()),"size":BASE.stat().st_size,"objects":len(base.objects),"sref_rows":len(base_rows),"sref_table_offset_in_tail":base_ref_at},
   "v09":{"path":str(V09.relative_to(ROOT)).replace('\\','/'),"sha256":na.sha256(V09.read_bytes()),"size":V09.stat().st_size,"objects":len(v09.objects),"sref_rows":len(v09_rows),"sref_table_offset_in_tail":v09_ref_at},
   "v10":{"path":str(V10.relative_to(ROOT)).replace('\\','/'),"sha256":na.sha256(V10.read_bytes()),"size":V10.stat().st_size,"objects":len(v10.objects),"sref_rows":len(v10_rows),"sref_table_offset_in_tail":v10_ref_at},
 },
 "stock_name_hashes": report_stock,
 "rows_177187_177188": special_rows,
 "base_class12_21b_leaves": {"total":len(leaf_objects(base)),"row_pairs":pair_list},
 "base_sref_rows_resolution": {"total":len(base_rows),"rows_with_object_in_index":has_obj,"rows_without_object_in_index":no_obj,"no_object_samples":no_obj_samples},
 "our_name_hashes": {k:{"hash":f"0x{h:08x}","base_sref_rows":rows_for(base_rows,h),"base_object":obj_info(base,h),"v09_sref_rows":rows_for(v09_rows,h),"v10_sref_rows":rows_for(v10_rows,h)} for k,h in {"bank_hash":0xcd340973,"wave_name_hash":0x1da1805c,"bank_hash_2":0x7ca79c8f,"wave_name_hash_2":0x977c8c51}.items()},
 "added_rows_v09": diff_rows(base_rows, v09_rows, v09),
 "added_rows_v10": diff_rows(base_rows, v10_rows, v10),
 "our_leaves_v09": our_leaves(v09),
 "our_leaves_v10": our_leaves(v10),
 "our_class8_v09": our_class8(v09, v09_rows),
 "our_class8_v10": our_class8(v10, v10_rows),
}
outp = ROOT/"mods/konchelga radio/native/evidence/sref-name-hash-convention.json"
outp.write_text(json.dumps(res, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("written", outp)
print("base objects", len(base.objects), "rows", len(base_rows), "rows_with_obj", has_obj, "no_obj", no_obj)
print("v09 added", len(res["added_rows_v09"]), [(r["row"],r["hash"],r["kind"],bool(r["object_in_file"])) for r in res["added_rows_v09"]])
print("v10 added", len(res["added_rows_v10"]), [(r["row"],r["hash"],r["kind"],bool(r["object_in_file"])) for r in res["added_rows_v10"]])
print("stock good_4_u:", json.dumps(report_stock["good_4_u"], indent=1))
print("base row pairs top:", json.dumps(pair_list[:8], indent=1))
print("no_obj samples:", no_obj_samples)
print("our leaves v09:", json.dumps(our_leaves(v09), indent=1))
print("our leaves v10:", json.dumps(our_leaves(v10), indent=1))
print("our class8 v09:", our_class8(v09, v09_rows))
print("our class8 v10:", our_class8(v10, v10_rows))
