# Round 3 package — inventory (TEMPORARY, removed from git after integration)

Everything here is for the external AI task in `BRIEF_FOR_EXTERNAL_AI.md` and
`STATUS_AND_FINDINGS.md`. Owner-provided tracks and game-derived files are included **temporarily** so
the external AI can work from the repo alone; after its result is integrated this whole folder is deleted
from git in one commit (as were `game-assets/` and `game-assets-round2/`).

## Top level

| Path | What it is |
|---|---|
| `BRIEF_FOR_EXTERNAL_AI.md` | task, constraints, questions, deliverables |
| `STATUS_AND_FINDINGS.md` | in-game evidence, decoded formats, hashes, open questions |
| `mod/` | our installed full mod v0.3.0 (8 files + `vicerpf-mod.json`), mirror of `work/konchelga-native/demo-mod-full` |
| `audio/` | the two owner tracks: mp3 (source), opus (48 kHz stereo libopus 160k 20 ms pre-skip 312), awc (our music banks) |
| `game-assets/` | original game files (read-only reference) |
| `tools/` | our tools, `mkrpf.rs` helper, `vicerpf-core-toc-sort.patch` |
| `logs/` | `runs_summary.md` + mod-loader logs of in-game runs A–D |

## audio/

- `budu_tvoim_pesikom.awc` — 4,325,504 bytes, sha256 `df7a248c9d81c9f7e696cd96efa353da0ca378ed823437f75ee5fc085cbf58b7`
- `budu_tvoim_pesikom.mp3` — 6,567,190 bytes, sha256 `8e07797424c132969dddce32845177f4bd7705330153ad27526880ab6a88e46e`
- `budu_tvoim_pesikom.opus` — 3,861,317 bytes, sha256 `e4336050837389c9a07bf89599919a18df5405a78c9104856c8c1d50063135e7`
- `rayskiye_tsvety.awc` — 2,879,616 bytes, sha256 `3ff9510d77f70e3c8761890783a52231e790ec9b792a81576567222d3c11c0d2`
- `rayskiye_tsvety.mp3` — 4,395,256 bytes, sha256 `462e319ea4b0e0ac99a69565d510c212d9d37143ca22c02b0eedb9b886d3f33a`
- `rayskiye_tsvety.opus` — 2,561,305 bytes, sha256 `7601d0e64e9e8f43e6cb35dea5c697c8705e03378b30fa53953c28ab55df1fde`

## mod/ (installed as "Konchelga FM native demo" v0.3.0)

- `vicerpf-mod.json` — 593 bytes, sha256 `c4954e935764b9c63b852de32a460984374f198a7038953ae51593fdb417b241`
- `audio.rpf/core.metadata.rpf/721304c4e3b39fd6` — 11,031,455 bytes, sha256 `3b4cc8010789a7568b7e872fc108aee783f8c753989a28520257bbddee4e3826`
- `audio.rpf/core.metadata.rpf/85428c98e5b4a8a6` — 399,588 bytes, sha256 `a1dd1faed9eb94cc6e7b04dd0f5f1b0a6b5d8f7718de996e545a6e8de1b9472c`
- `audio.rpf/core.metadata.rpf/eea904bacae41bbe` — 15,574,545 bytes, sha256 `85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac`
- `audio.rpf/core.metadata.rpf/config/packlist_rel.txt` — 3,201 bytes, sha256 `7b6fd7915237cb6be31c85c4e21a3f444f6e0ec180ffda64decd7cea3aca98ae`
- `audio.rpf/sfx/core.radiostation.konchelga_fm.rpf` — 7,213,184 bytes, sha256 `fd043a7a95b3a855467e70b3e1cb1e98b4abf798c58792418edaac2397475c38`
- `data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png` — 14,421 bytes, sha256 `5a15e4cc3443fa1e757799107188b04ed0ad08445f6f3ab3bb0f7c648044228d`
- `data.rpf/data/audio/radiostationmetadata.zmt.patch.json` — 292 bytes, sha256 `3dc8fe3d3d702aa1dcdffc1a5ec1f2c11f75f7388f9937432fe9ae7af8f809e1`
- `data.rpf/data/lang/american_final.rpf/global.zldbmt.json` — 35 bytes, sha256 `f3d2d855533e3cc0934ab08f303d2d5be21c8e0cdad245418559f314a9ede67e`

## game-assets/

### audio.rpf/core.metadata.rpf/*.bin — all 18 entries of the original archive (extracted with vicerpf)

| file | bytes | role |
|---|---|---|
| `1f59393d72ae05bb.bin` | 19,947,076 | 19.9 MB resource (not yet identified) |
| `3cd2de86cd9ca31d.bin` | 3,275,304 | 3.27 MB resource (not yet identified) |
| `50834383f0e47910.bin` | 1,136,793 | 1.14 MB resource (not yet identified) |
| `61b725ab1461132d.bin` | 71 | small schema 18 resource (71 B) |
| `721304c4e3b39fd6.bin` | 11,030,779 | `music_common` (schema 86) — station/tracklist/track/song/artist objects |
| `759e7f3215915e3a.bin` | 195,439 | 195 KB resource (not yet identified) |
| `85428c98e5b4a8a6.bin` | 399,540 | BankSizes table (schema 26, 5955 records) |
| `8cb7c678b96b0e13.bin` | 17,412 | 17 KB resource (not yet identified) |
| `8faeafd835b50e8b.bin` | 71 | small schema 18 resource (71 B) |
| `b421088ddbc89176.bin` | 17,964 | 18 KB resource (not yet identified) |
| `b60fb85319323c15.bin` | 521,572 | 522 KB resource (not yet identified) |
| `c83c701d7d8580ca.bin` | 5,242 | string list (`AMB_STREAM_ANAL_01` …) |
| `config_chunklist.txt.bin` | 522 | `config/chunklist.txt` (BaseCommon/Base/Speech… resource list) |
| `config_packlist_rel.txt.bin` | 3,169 | `config/packlist_rel.txt` (102 pack names, CRLF) |
| `e1345fcae0daf6d0.bin` | 895,898 | 896 KB resource (not yet identified) |
| `e8be7d5fe65c69c7.bin` | 52 | small schema 166 resource (52 B) |
| `ee1b1a786e71ff1d.bin` | 1,318,786 | 1.32 MB resource (not yet identified) |
| `eea904bacae41bbe.bin` | 15,574,463 | `sounds_common` (schema 166) — StreamingSound / SimpleSound objects |

### other game-assets

- `audio.rpf/audio-toc-original.jsonl` — 35,115 bytes, sha256 `80e1e1618ea137d5446e55a9368257a120baf0beb890982c857683c4259f7f5e` — TOC of original audio.rpf: 103 nested packs (hash, offset, size, type)
- `audio.rpf/audio-toc-rebuilt-mod.jsonl` — 35,383 bytes, sha256 `c6e76fdb3c49a4a7e6b939340f389f5ebe54a129fa8259cb7d59b8241f23723f` — TOC of our rebuilt audio.rpf: 104 entries (name64-sorted, our pack at index 42)
- `bank_sizes.patched.bin` — 399,588 bytes, sha256 `a1dd1faed9eb94cc6e7b04dd0f5f1b0a6b5d8f7718de996e545a6e8de1b9472c` — our patched BankSizes resource (5957 records; original is 85428c98e5b4a8a6.bin)
- `data.rpf/data/audio/radiostationmetadata.zmt` — 1,808 bytes, sha256 `4205b874150f29114528cbf0b99a32a60d12886d340daec2967e5e3b8d55fb8b` — original PSIN (24 items, 1808 B)
- `data.rpf/data/audio/radiostationmetadata.zmt.xml` — 5,828 bytes, sha256 `e2da0e9b0d00fcc2b1cf5c0afc273c928183b5fbef9bb1e76995478f4fe838ba` — vicerpf XML of the original
- `data.rpf/data/audio/radiostationmetadata.patched.zmt.xml` — 6,089 bytes, sha256 `aa344a6607bd85431d71cb4498f74a2940026fb824dad5eae95eb52b20bb0ccd` — vicerpf XML of our patched resource (25 items)
- `data.rpf/data/lang/american_final.rpf/global.zldbmt` — 3,866,624 bytes, sha256 `54785f705e58d312f0347cf289413e19ffb8f150e0791b9f4b3809d522cb6c06` — original text table (3866624 B, 36888 labels)
- `data.rpf/data/lang/american_final.rpf/global.zldbmt.json` — 2,853,244 bytes, sha256 `4ef12715333157c0f57da947b9305fd07568c6dffe097ff55e36d3ea177e6681` — converted JSON of the original labels
- `data.rpf/data/ttdb/ui/radio_flash_fm.png` — 15,528 bytes, sha256 `63ef35712244d92ba8341b13f4c4b3193d4b39f3120d6b6e467be518c32e7178` — stock radio icon 256x256 RGBA extracted from the loose ttdb_ui.ttpf store (store itself is 845 MB, not included)
- `stock-samples/flash_ident_q_1.awc` — 112,736 bytes, sha256 `fca48078c6bb7b2ab0ae07e4aa09563e2bd6ae51036bc25e801f23fa3870461f` — stock ident bank, streamed music layout, 1 block, no 0xBD
- `stock-samples/flashfm_djbanter_16.awc` — 286,816 bytes, sha256 `f787a7cb86e5f4e4226c0997c33ce417d100a2e8625594af4ad7e8d3b7aa32b7` — stock DJ banter bank, streamed music layout, mono Opus
- `stock-samples/emotion_ident_3.awc` — 221,280 bytes, sha256 `62e117677968a585abd37a4f3fb2f31ab2e592e14de6208a41f485042625b16f` — stock ident bank from another station
- `stock-samples/good_4_u.awc` — 2,908,736 bytes, sha256 `701f8d53cec886a5baec47dd210ed7a3460326244f211ddc409a97e42ae072ac` — stock radio song bank, 6 blocks, 0xBD markers (2.9 MB)
