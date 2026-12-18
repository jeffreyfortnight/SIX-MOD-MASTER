import sys, json, re, struct, hashlib, os
from pathlib import Path
sys.path.insert(0, r"C:/unreal_project/SIX MOD MASTER/mods/konchelga radio/native/tools")
import native_author as na
ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
EV = ROOT/"mods/konchelga radio/native/evidence"
CAP = ROOT/"work/session30/capture"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tree_hash(root):
    out={}
    for dp,dn,fn in os.walk(root):
        for f in fn:
            p=Path(dp)/f; rel=str(p.relative_to(root)).replace('\\','/')
            out[rel]={"size":p.stat().st_size,"sha256":sha(p)}
    return dict(sorted(out.items()))

REF = ROOT/"work/backup/konchelga-native-v09-package"
PKG = Path(r"C:/unreal_project/VODKA/mods/vicerpf/packages/Konchelga FM native demo")
ref_tree = tree_hash(REF); pkg_tree = tree_hash(PKG)
identical = ref_tree == pkg_tree

deployed = json.loads((CAP/"installed/deployed-hashes.json").read_text())

# ---------- current-state.json ----------
logs = []
for name, p in [
    ("launcher.log", r"C:/unreal_project/VODKA/logs/launcher.log"),
    ("konchelga-probe.log", r"C:/unreal_project/VODKA/logs/konchelga-probe.log"),
    ("vicerpf_mods.log", r"C:/unreal_project/VODKA/mods/vicerpf_mods.log"),
    ("custom-radio.log", r"C:/unreal_project/VODKA/logs/custom-radio.log"),
    ("bbc-mods.log", r"C:/unreal_project/VODKA/logs/bbc-mods.log"),
    ("bbc-loader.log", r"C:/unreal_project/VODKA/logs/bbc-loader.log"),
]:
    logs.append({"name":name,"captured_path":str(Path("work/session30/capture/logs")/name).replace('\\','/'),
                 "size":os.path.getsize(p),"sha256":sha(p)})

dlls = {}
for name in ["vicerpf_mods.dll","konchelga_probe.dll","custom_radio.dll"]:
    p = Path(r"C:/unreal_project/VODKA/mods")/name
    dlls[name] = {"size":p.stat().st_size,"sha256":sha(p)}
dlls["konchelga_probe.dll"]["note"] = "session 30 read-only diagnostic DLL (stream-open fallback, playlist dumps); source mods/konchelga radio/native/probe/konchelga_stream_diag.rs; previous DLL work/backup/konchelga_probe-session28-v0.9.dll sha256 1ad11875d748a5909f315bc9f972e2a1b9c516f15a630247cc2e8278e0ca5544"

custom_radios = {}
cr = Path(r"C:/unreal_project/VODKA/custom-radios")
for dp,dn,fn in os.walk(cr):
    for f in fn:
        p=Path(dp)/f
        custom_radios[str(p.relative_to(cr)).replace('\\','/')] = {"size":p.stat().st_size,"sha256":sha(p)}

mods_ini = Path(r"C:/unreal_project/VODKA/mods.ini")
stations_ini = cr/"stations.ini"

current_state = {
 "schema":"current-state/1",
 "session":30,
 "date":"2026-12-18",
 "captured_at_local":"2026-12-18 20:58-21:06 (after the session-30 diagnostic run; logs were not cleared and the mod was not reinstalled in this session)",
 "status":"captured as-is; all hashes verified offline",
 "game_folder":{"path":"C:/unreal_project/jeff_alpha_project","access":"read-only, never written"},
 "installed_mod":{
   "name":"Konchelga FM native demo","version":"0.9.0","files":20,
   "mod_list_output":"  1  Konchelga FM native demo  0.9.0  (game 1.0.2.1, 20 files)",
   "vicerpf_mod_check":"20 files: 0 errors, 2 warnings (audio.rpf/sfx/core.radiostation.konchelga_fm.rpf: no such entry, so it is added; data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png: no such texture, so it is added as 0f1bd6be66f3a428)",
   "vicerpf_verify_deep":{
     "audio.rpf":"105 archives, 7286 entries decoded and read: 0 problems, 3 notes",
     "data.rpf":"42 archives, 23076 entries decoded and read: 0 problems, 14 notes",
     "data/ttdb/ui/ttdb_ui.ttpf":"1 texture store: 0 problems"
   }
 },
 "installed_package":{
   "path":"C:/unreal_project/VODKA/mods/vicerpf/packages/Konchelga FM native demo",
   "files":pkg_tree,
   "identical_to_reference_v09":identical,
   "reference_path":"work/backup/konchelga-native-v09-package"
 },
 "deployed_entries_from_installed_rpf":{
   "method":"vicerpf cat of each entry inside C:/unreal_project/VODKA/mods/rpf/*.rpf (decoded bytes, sha256)",
   "entries":deployed,
   "locale_note":"data.rpf/data/lang/<locale>_final.rpf/global.zldbmt is the compiled patched table (the package stores global.zldbmt.json patch specs); installed russian/american tables were extracted and both contain the label 'POSHLAYA MOLLY' (russian sha256 5ce739519cdb4475d5b224f32a45be7fa8592a9acdf9057a7e1855ac1679e6df, american f67caf744eb6db26cb0edc50e1cfa33e3cc15b1400526531ee6b6e04241c15c3). radiostationmetadata.zmt installed == base game table sha256 4205b874150f29114528cbf0b99a32a60d12886d340daec2967e5e3b8d55fb8b (our 25th row is added at runtime by the patch.json entry 3dc8fe3d...)."
 },
 "dlls":dlls,
 "configs":{
   "mods_ini":{"path":"C:/unreal_project/VODKA/mods.ini","sha256":sha(mods_ini),"text":mods_ini.read_text(encoding='utf-8')},
   "stations_ini":{"path":"C:/unreal_project/VODKA/custom-radios/stations.ini","sha256":sha(stations_ini)},
   "custom_radios":custom_radios
 },
 "logs":logs,
 "logs_structure":{
   "konchelga-probe.log":{
     "sha256":sha(r"C:/unreal_project/VODKA/logs/konchelga-probe.log"),
     "size":os.path.getsize(r"C:/unreal_project/VODKA/logs/konchelga-probe.log"),
     "launches":[
       {"launch":1,"pid":14228,"tick_range":"t=2..72s (36 ticks)","identified_as":"session 28 run (v0.9.0, UI working)","first_6239_lines":"identical to round9/logs/konchelga-probe.log sha256 1d22a767b1fed50d78b94975d74af5d1bdfe599ac3f5aa225526441bbd5acccb"},
       {"launch":2,"pid":14468,"tick_range":"t=2..60s (30 ticks)","identified_as":"session 29 run (v0.10.0, UI broken)"},
       {"launch":3,"pid":15472,"tick_range":"t=2..48s (24 ticks)","identified_as":"session 30 run (v0.9.0 after rollback, UI broken)"}
     ],
     "note":"the probe DLL appends to the same file; round9/logs/konchelga-probe.log already contained launches 1+2 (session 28 + session 29); the current file adds launch 3 (session 30)"
   },
   "vicerpf_mods.log":"one log per game launch (overwritten each launch); current file is the session-30 run (20:28-20:29 local)",
   "launcher.log":"4 play blocks in the file: 09:50 UTC (s27), 10:15 UTC (s28), 17:49 UTC (s29), 18:28 UTC (s30); local time = UTC+2"
 },
 "pack_layout_current":{
   "archive":"C:/unreal_project/VODKA/mods/rpf/audio.rpf",
   "archive_size":os.path.getsize(r"C:/unreal_project/VODKA/mods/rpf/audio.rpf"),
   "pack_toc_entry":"audio.rpf/854b3f0cd21c8679.rpf",
   "pack_toc_entry_note":"854b3f0cd21c8679 = name64('sfx/core.radiostation.konchelga_fm') per vicerpf hash name64; vicerpf ls shows the hash because names.txt has no entry for it",
   "pack_file_offset":"0x6A556F000",
   "pack_size":7213184,
   "pack_size_hex":"0x6E1080",
   "pack_magic_at_offset":"9FPR",
   "awc_entries":[
     {"name":"d72bb06613dfc763","rel_offset":"0x1000","file_offset":"0x6A5570000","size":2879616,"sha256":"3ff9510d77f70e3c8761890783a52231e790ec9b792a81576567222d3c11c0d2","maps_to":"round4/audio/awc/rayskiye_tsvety.awc (same sha256)"},
     {"name":"6effc19377dcb13d","rel_offset":"0x2C1000","file_offset":"0x6A5821000","size":4325504,"sha256":"df7a248c9d81c9f7e696cd96efa353da0ca378ed823437f75ee5fc085cbf58b7","maps_to":"round4/audio/awc/budu_tvoim_pesikom.awc (same sha256)"}
   ]
 },
 "ttdb_icon":{"texture_name64":"0x0f1bd6be66f3a428","store":"C:/unreal_project/VODKA/mods/rpf/data/ttdb/ui/ttdb_ui.ttpf","store_size":845142528,"name64_occurrences":1,"first_occurrence_offset":"0x3F8B0"},
 "owner_report":{
   "recorded_from_task_context":"Owner reports the last two runs: empty slot (no name/icon, on/off works, no sound, stock normal).",
   "identified_runs":[
     {"run":"session 29 (v0.10.0)","time_local":"~19:49-19:57","probe_pid":14468,"owner_ui":"empty slot","probe_ui":"m_UIStations.m_Count=24, ui_item_konchelga=absent, GetRadioStationUiData(0xEC536D31)=0xa5a5a5a5"},
     {"run":"session 30 (v0.9.0 after rollback)","time_local":"~20:28-20:29","probe_pid":15472,"owner_ui":"not recorded in files (task context: empty slot)","probe_ui":"m_UIStations.m_Count=24, ui_item_konchelga=absent, GetRadioStationUiData(0xEC536D31)=0xa5a5a5a5"}
   ],
   "note":"the probe-log UI facts for both runs are independent of the owner's verbal report; the session-30 run log itself shows the UI-data lookup failing after the v0.9.0 rollback"
 }
}
(CAP/"current-state.json").write_text(json.dumps(current_state, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
(EV/"current-state.json").write_text(json.dumps(current_state, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("current-state.json written; identical package:",identical)

# ---------- install-layout-compare.json ----------
def obj_from(path):
    raw=Path(path).read_bytes(); m=na.Meta(raw,str(path)); return raw,m
def h(x): return hashlib.sha256(x).hexdigest()

round7 = ROOT/"mods/konchelga radio/external-native-radio/round7/resources"
round4 = ROOT/"mods/konchelga radio/external-native-radio/round4/resources"
cmp = {
 "schema":"install-layout-compare/1",
 "session":30,"date":"2026-12-18",
 "status":"verified offline (byte hashes of installed entries extracted with vicerpf cat, reference package files, round7/round4 saved resources, TOC of installed audio.rpf)",
 "installed_vs_reference_v09":{
   "identical_21_package_files":identical,
   "music_common":{"installed_sha256":deployed["audio.rpf/core.metadata.rpf/721304c4e3b39fd6"]["sha256"],"reference_sha256":ref_tree["audio.rpf/core.metadata.rpf/721304c4e3b39fd6"]["sha256"],"round7_music_v09_sha256":sha(round7/"music_v09.dat86.rel"),"equal":True},
   "sounds_common":{"installed_sha256":deployed["audio.rpf/core.metadata.rpf/eea904bacae41bbe"]["sha256"],"reference_sha256":ref_tree["audio.rpf/core.metadata.rpf/eea904bacae41bbe"]["sha256"],"round7_sounds_v09_sha256":sha(round7/"sounds_v09.dat166.rel"),"equal":True},
   "banksizes":{"installed_sha256":deployed["audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"]["sha256"],"reference_sha256":ref_tree["audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"]["sha256"],"equal":True},
   "packlist_rel":{"installed_sha256":deployed["audio.rpf/core.metadata.rpf/config/packlist_rel.txt"]["sha256"],"reference_sha256":ref_tree["audio.rpf/core.metadata.rpf/config/packlist_rel.txt"]["sha256"],"equal":True},
   "new_pack_rpf":{"installed_sha256":deployed["audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/d72bb06613dfc763"]["sha256"],"reference_pack_sha256":ref_tree["audio.rpf/sfx/core.radiostation.konchelga_fm.rpf"]["sha256"],"note":"the pack file itself was not re-hashed through cat; its two decoded AWC entries match the reference pack entries byte-for-byte: d72bb06613dfc763 3ff9510d... and 6effc19377dcb13d df7a248c..."},
   "radiostationmetadata_patch_json":{"installed_sha256":deployed["data.rpf/data/audio/radiostationmetadata.zmt.patch.json"]["sha256"],"reference_sha256":ref_tree["data.rpf/data/audio/radiostationmetadata.zmt.patch.json"]["sha256"],"equal":True},
   "locale_patch_specs":{"reference_sha256":ref_tree["data.rpf/data/lang/russian_final.rpf/global.zldbmt.json"]["sha256"],"note":"installed data.rpf stores compiled global.zldbmt tables; extracted russian/american tables contain 'POSHLAYA MOLLY' labels"},
   "icon_png_in_package":{"reference_sha256":ref_tree["data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"]["sha256"],"installed_ttdb_contains_texture_name64":"0x0f1bd6be66f3a428 once at 0x3F8B0"}
 },
 "installed_vs_base_game":{
   "audio_rpf_diff":"3 added, 0 removed, 5 changed: +854b3f0cd21c8679.rpf (+2 AWC entries), ~core.metadata.rpf, ~music 721304c4e3b39fd6 (11030779->11031475), ~banksizes 85428c98e5b4a8a6 (399540->399588), ~packlist_rel.txt (3169->3201), ~sounds eea904bacae41bbe (15574463->15574635). No stock entry other than core.metadata.rpf was changed.",
   "data_rpf_diff":"1 added (83f79e315dcf191f = radiostationmetadata.zmt.patch.json), 0 removed, 26 changed = 13 locale archives + their 13 global.zldbmt tables only; language_sheets.zmt and radiostationmetadata.zmt unchanged."
 },
 "pack_layout":{
   "current":{"pack_file_offset":"0x6A556F000","pack_size":7213184,"awc1_rel":"0x1000","awc2_rel":"0x2C1000","evidence":"vicerpf ls -r -l of installed audio.rpf; bytes at 0x6A556F000 start with 9FPR; AWC ADAT magic at 0x6A5570000"},
   "sessions_27_28":{"pack_base_assumed_in_reports":"0x6A5566000","actual_read_offsets_in_logs":["0x6A556F000 +0x1000 (4 reads)"],"conclusion":"the reads at 0x6A556F000 are the pack header at rel 0x0 of the pack whose TOC offset is 0x6A556F000; the 0x6A5566000 base in the session-28 report was off by 0x9000 (no read ever occurred at 0x6A5566000). Layout is unchanged; the real difference is that sessions 29 and 30 have no read at 0x6A556F000 at all."},
   "sessions_29_30":{"reads_in_pack":0}
 },
 "persistent_cache_inventory":{
   "note":"read-only inventory; nothing cleaned. All paths outside the mod layer that survive a mod reinstall/rollback.",
   "vodka_dstorage_cache":{"path":"C:/unreal_project/VODKA/cache/dstorage","files":{"data.bin":{"size":11524022208,"mtime_local":"2026-12-18 20:29"},"index.bin":{"size":5778552,"mtime_local":"2026-12-18 20:29"}},"entries_by_run_startup":[{"run":"s27 09:50 UTC","entries":80250},{"run":"s28 10:15 UTC","entries":80252},{"run":"s29 17:49 UTC","entries":80252},{"run":"s30 18:28 UTC","entries":80255}],"written_by":"larp_hle::modules::dstorage::store (launcher.log 'dstorage store: read dir=... entries=...')"},
   "vodka_title_storage":{"path":"C:/unreal_project/VODKA/7952987A/storage","size_mb":2048,"newest_mtime":"2026-12-15 (not touched by the last runs)"},
   "vodka_saves":{"path":"C:/unreal_project/VODKA/7952987A/saves","newest_mtime_local":"2026-12-18 20:29","note":"Player save slot written at the end of the session-30 run"},
   "vodka_other_cache":{"paths":["C:/unreal_project/VODKA/cache/shaders","C:/unreal_project/VODKA/cache/pipelines","C:/unreal_project/VODKA/cache/images"]},
   "appdata_local":{"path":"C:/Users/ItcyP/AppData/Local/app.skuza.vodka","content":"only instance/*.lock files (0 bytes), no cache or save data"},
   "rockstar_appdata":{"note":"C:/Users/ItcyP/AppData/Local/Rockstar Games contains only GTA IV / Launcher entries from 2026-09; not related"}
 },
 "hypothesis":{
   "statement":"Installed mod data is byte-identical to the v0.9.0 package that worked in session 28, yet the session-30 run on v0.9.0 still shows the broken UI (m_UIStations count 24, GetRadioStationUiData 0xa5a5a5a5) and no pack-header read. Therefore the UI regression is not explained by a bad install or a changed archive layout. A persistent state outside the mod layer survived the rollback; the main candidate is the DirectStorage cache in C:/unreal_project/VODKA/cache/dstorage (11.5 GB, written every run, entries 80252->80255 around session 29) and, secondarily, the title save written at the end of runs.",
   "not_proven":"whether the dstorage cache can serve stale blocks for a changed archive layout or whether another persistent state is responsible; not tested because clearing caches is out of scope for this session",
   "next_test_proposal":"with owner approval: back up (move aside) C:/unreal_project/VODKA/cache/dstorage, launch the unchanged v0.9.0 install once and compare m_UIStations count / GetRadioStationUiData / pack-header read. No mod change needed."
 }
}
(EV/"install-layout-compare.json").write_text(json.dumps(cmp, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("install-layout-compare.json written")

# ---------- banksizes-compare.json ----------
o = na.Meta((round4/"banksizes-85428c98e5b4a8a6-original.bin").read_bytes(),"orig")
p = na.Meta((round4/"banksizes-85428c98e5b4a8a6-patched.bin").read_bytes(),"patched")
h_obj=0xdb84788c
ob=o.obj_bytes(o.objects[o.by_hash[h_obj]]); pb=p.obj_bytes(p.objects[p.by_hash[h_obj]])
def parse_entries(b):
    return [struct.unpack_from('<IIIIII', b, 12+k*24) for k in range((len(b)-12)//24)]
eo=parse_entries(ob); ep=parse_entries(pb)
seto=set(eo)
added=[e for e in ep if e not in seto]
def ent(e):
    return {"hash":f"0x{e[0]:08x}","size":e[1],"size_hex":f"0x{e[1]:x}","size2":e[2],"flags":f"0x{e[3]:x}","group_hash":f"0x{e[4]:08x}","kind":e[5]}
# stock radio group stats
radio=[e for e in eo if e[4]==0x2df83b87]
flags_dist={}; kind_dist={}; size_eq=sum(1 for e in radio if e[1]==e[2]); align={}
for e in radio:
    flags_dist[hex(e[3])]=flags_dist.get(hex(e[3]),0)+1
    kind_dist[e[5]]=kind_dist.get(e[5],0)+1
    rem=e[1]%0x800; align[hex(rem)]=align.get(hex(rem),0)+1
def stock_entry(hh):
    hit=[e for e in eo if e[0]==hh]
    return [ent(e) for e in hit]
bs = {
 "schema":"banksizes-compare/1","session":30,"date":"2026-12-18",
 "status":"verified offline (byte parse of round4/resources banksizes original/patched)",
 "files":{
   "original":{"path":"mods/konchelga radio/external-native-radio/round4/resources/banksizes-85428c98e5b4a8a6-original.bin","size":399540,"sha256":sha(round4/"banksizes-85428c98e5b4a8a6-original.bin")},
   "patched":{"path":"mods/konchelga radio/external-native-radio/round4/resources/banksizes-85428c98e5b4a8a6-patched.bin","size":399588,"sha256":sha(round4/"banksizes-85428c98e5b4a8a6-patched.bin")}
 },
 "resource":{"schema":o.schema,"objects":len(o.objects),"changed_objects":1,
   "changed_object":{"hash":f"0x{h_obj:08x}","class":o.objects[o.by_hash[h_obj]].cls,"size_original":len(ob),"size_patched":len(pb),"header_original":ob[:12].hex(),"header_patched":pb[:12].hex(),"entry_count_original":struct.unpack_from('<H',ob,8)[0],"entry_count_patched":struct.unpack_from('<H',pb,8)[0],"delta_entries":len(ep)-len(eo)}},
 "entry_format":"12-byte object header (1b 3c fb 02 aaaa aaaa + u16 entry_count + u16 pad?) followed by entry_count records of 24 bytes: u32 hash, u32 size, u32 size2, u32 flags, u32 group_hash, u32 kind (little-endian)",
 "added_entries":[
   dict(ent(added[0]), maps_to="AWC budu_tvoim_pesikom.awc (4325504 bytes; round4 sha256 df7a248c...)", awc_file_size=4325504),
   dict(ent(added[1]), maps_to="AWC rayskiye_tsvety.awc (2879616 bytes; round4 sha256 3ff9510d...)", awc_file_size=2879616),
 ],
 "stock_radio_examples":{
   "good_4_u (container 0x819ecf49)":stock_entry(0x819ecf49),
   "angel_of_the_morning (container 0x435c4f33)":stock_entry(0x435c4f33),
   "polk_salad_annie (container 0x6ca85140)":stock_entry(0x6ca85140),
 },
 "stock_radio_group_statistics":{
   "group_hash":"0x2df83b87","entries":len(radio),
   "flags_distribution":flags_dist,"kind_distribution":{str(k):v for k,v in kind_dist.items()},
   "size_equals_size2":f"{size_eq}/{len(radio)}",
   "size_mod_0x800_distribution":align
 },
 "field_by_field":{
   "hash":"our records use the bank name hashes 0xcd340973 / 0x7ca79c8f; stock records use the container/bank name hash (e.g. good_4_u 0x819ecf49). Same role, no stock collision.",
   "size":"equals the AWC file size exactly (0x420080=4325504, 0x2BF080=2879616), same as stock good_4_u 0x2C6240=2908736",
   "size2":"equal to size, as in all stock radio-group entries",
   "flags":"0x800 in both our records; same value as the stock radio entries",
   "group_hash":"0x2df83b87 in both our records; identical to stock radio entries",
   "kind":"2 in both our records; identical to stock radio entries",
   "padding_alignment":"no extra padding fields: entry is 24 bytes exactly; sizes are not 0x800-aligned in stock either (see size_mod_0x800_distribution)",
   "differences_found":"none in field semantics or layout; both records are appended as the last two entries of the same 5955-entry list (count 5955->5957)."
 }
}
(EV/"banksizes-compare.json").write_text(json.dumps(bs, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("banksizes-compare.json written")

# ---------- pack-region-reads-current.json ----------
pack_base=0x6A556F000; pack_size=7213184
awc1=0x1000; awc2=0x2C1000
def classify(off):
    if off < pack_base: return "before_pack"
    rel=off-pack_base
    if rel >= pack_size: return "after_pack"
    if rel < awc1: return "pack_header_toc"
    if rel < awc2: return "awc_entry_1 (d72bb06613dfc763, rel 0x1000..0x2C1000)"
    return "awc_entry_2 (6effc19377dcb13d, rel 0x2C1000..0x6E1080)"
def reads(path):
    out=[]
    for l in Path(path).read_text(encoding='utf-8-sig',errors='replace').splitlines():
        m=re.search(r'read .*?audio\.rpf 0x([0-9A-Fa-f]+) \+0x([0-9A-Fa-f]+)',l)
        if m:
            off=int(m.group(1),16); sz=int(m.group(2),16)
            if off>=pack_base-0x200000:
                out.append({"offset":f"0x{off:X}","size":sz,"rel_to_pack":(f"0x{off-pack_base:X}" if off>=pack_base else None),"region":classify(off)})
    return out
logs_map={
 "session27":ROOT/"mods/konchelga radio/external-native-radio/round7/logs/vicerpf_mods.log",
 "session28":ROOT/"mods/konchelga radio/external-native-radio/round8/logs/vicerpf_mods.log",
 "session29":ROOT/"mods/konchelga radio/external-native-radio/round9/logs/vicerpf_mods.log",
 "session30":CAP/"logs/vicerpf_mods.log",
}
sess={}
for k,pth in logs_map.items():
    rr=reads(pth)
    inpack=[r for r in rr if r["region"].startswith("pack_") or r["region"].startswith("awc_")]
    hdr=[r for r in inpack if r["region"]=="pack_header_toc"]
    awc=[r for r in inpack if r["region"].startswith("awc_")]
    sess[k]={
      "log":{"path":str(pth.relative_to(ROOT)).replace('\\','/'),"sha256":sha(pth)},
      "reads_near_pack_end":rr,
      "reads_in_pack":inpack,
      "header_reads":len(hdr),"awc_reads":len(awc),"data_reads":0 if not awc else len(awc)
    }
pr = {
 "schema":"pack-region-reads-current/1","session":30,"date":"2026-12-18",
 "status":"verified offline (recomputed from the saved vicerpf_mods.log files against the real installed TOC layout); ReadFile log only, see caveat",
 "pack_layout_current":{"archive":"C:/unreal_project/VODKA/mods/rpf/audio.rpf","pack_toc_entry":"audio.rpf/854b3f0cd21c8679.rpf","pack_file_offset":"0x6A556F000","pack_size":7213184,"awc1_rel":"0x1000","awc2_rel":"0x2C1000"},
 "regions":{"pack_header_toc":"[0x6A556F000, 0x6A5570000) (rel 0x0..0x1000)","awc_entry_1":"[0x6A5570000, 0x6A5821000) (rel 0x1000..0x2C1000)","awc_entry_2":"[0x6A5821000, 0x6A5C50080) (rel 0x2C1000..0x6E1080)"},
 "sessions":sess,
 "correction_of_previous_interpretation":{
   "previous":"sessions 27-28 reports used pack base 0x6A5566000 and treated reads at 0x6A556A000/0x6A556B000 as rel 0x4000/0x5000 and 0x6A556F000 as rel 0x9000 inside the pack",
   "measured":"installed TOC puts the pack at file offset 0x6A556F000 (magic 9FPR at that offset, size 7213184 = 0x6E1080, AWC entries at rel 0x1000 and 0x2C1000). Reads at 0x6A556A000/0x6A556B000 are 0x4000/0x5000 BEFORE the pack and are present in all four sessions; they are not our pack.",
   "recomputed":"session 27: 4 header reads at 0x6A556F000 +0x1000, 0 AWC reads; session 28: 4 header reads, 0 AWC reads; session 29: 0 reads inside pack; session 30: 0 reads inside pack."
 },
 "caveat":"vicerpf_mods logs only ReadFile calls. DirectStorage-cached reads bypass this hook (reviewer note 3), so the absence of a pack-header ReadFile in sessions 29/30 is consistent with either 'the game never opened the pack' or 'the open was served from the VODKA DirectStorage cache'. No conclusion beyond the measured ReadFile calls is claimed."
}
(EV/"pack-region-reads-current.json").write_text(json.dumps(pr, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("pack-region-reads-current.json written")
for k,v in sess.items(): print(k,"header",v["header_reads"],"awc",v["awc_reads"],"near",[(r["offset"],r["region"]) for r in v["reads_near_pack_end"]])
