# In-game runs summary (GTA VI 1.0.2.1 via VODKA v0.7.7 + vicerpf_mods.dll v0.1.1)

All runs: game launched by the owner through VODKA; Custom Radio (`bbc-mods custom_radio`) disabled
(`VODKA\mods.ini`: `custom_radio.on = 0`), so the radio wheel contains only stock stations plus any native
station our mod adds. `vicerpf_mods.log` is the mod loader log; `mod reads` decodes it into entries read.

| Run | Mod variant | Rebuilt files loaded | Changed entries read | New pack opened? | Station in wheel? |
|---|---|---|---|---|---|
| A | v0.1.0: rebuilt music_common + sounds_common + new nested pack, NO packlist line | audio.rpf | 721304c4e3b39fd6 (music_common), eea904bacae41bbe (sounds_common) | no (max audio read 0x6a54d8000 < pack 0x6a5566000) | no |
| B | v0.1.0 + `config/packlist_rel.txt` line `Core.RadioStation.konchelga_fm` | audio.rpf | + config/packlist_rel.txt | no (same offsets) | no |
| C | B + TOC of rebuilt audio.rpf sorted by name64 (vicerpf-core patch) | audio.rpf | same 3 entries | YES: 4 reads at 0x6a5566000 +0x1000 | no (no wheel record yet) |
| D | v0.3.0: C + BankSizes records (2) + radiostationmetadata patch (25th item) + label + icon in ttdb_ui.ttpf | audio.rpf, data.rpf, data/ttdb/ui/ttdb_ui.ttpf | audio.rpf: 4 (the 3 above + 85428c98e5b4a8a6 BankSizes); data.rpf: 0 changed; ttdb_ui.ttpf: 0 textures | YES: 4 reads at 0x6a556f000 +0x1000 | no |

Run D details (`logs/runD-loader.log`):
- loader: `3 rebuilt files under C:/unreal_project/VODKA/mods/rpf` (`audio.rpf`, `data\ttdb\ui\ttdb_ui.ttpf`, `data.rpf`)
- `open G:/audio.rpf -> ...\mods\rpf\audio.rpf`; `open G:/data.rpf -> ...\mods\rpf\data.rpf`;
  `open G:/./data/ttdb/ui/ttdb_ui.ttpf -> ...\mods\rpf\data\ttdb\ui\ttdb_ui.ttpf`
- audio.rpf: 561 reads, 13 entries, 4 changed entries read: music_common, sounds_common, packlist_rel.txt, BankSizes
- data.rpf: 612 reads, 496 entries, 0 changed entries read: **radiostationmetadata.zmt (offset 0x1cb70000)
  and data/lang/american_final.rpf (offset 0x1c0e8000) were NOT read during this session** (max read 0x1c0e6000)
- data/ttdb/ui/ttdb_ui.ttpf: 2 reads only (0x0+0x1000, 0x1000+0x17000 = store header), 0 textures read
- new pack `core.radiostation.konchelga_fm.rpf` (offset 0x6a556f000, 7,213,184 bytes): 4 reads at +0x1000 only
  (same pattern as all 103 stock packs at boot: header/TOC read; no bank inside was read)
- the game did read all 103 stock pack headers at boot (mapping of read offsets to entries in
  `game-assets/audio.rpf/audio-toc-rebuilt-mod.jsonl`), plus our new pack header.
