# base/ — not duplicated (session 32)

Per the task, base artefacts are NOT duplicated into round12. They remain tracked in git:

| Path (relative to `mods/konchelga radio/external-native-radio/`) | sha256 |
|---|---|
| `round4/resources/music_common-base.dat86.rel` | 2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08 |
| `round4/resources/sounds_common-base.dat166.rel` | 6ee6638ac7f5b1ad308a6f697150043b1f03272a02cf14daa3efe2ebd236a7d |
| `round4/resources/banksizes-85428c98e5b4a8a6-original.bin` | bacbfd62d30ee136e0ce3d3bffeb14cc68379eaeb399da38c3716ab8c510c5e4 |
| `round4/metadata/audio-toc-original.jsonl` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/radioschedule.zmt.xml` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/global.zldbmt-full.json` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/registry-decode.json` | (see round4/MANIFEST.sha256.tsv) |
| `round5/locale/global.zldbmt-american-patched.json` / `russian-patched.json` | (see round5/MANIFEST.sha256.tsv) |
| `round10/resources/music_common.dat86.rel` (v0.9.0 music) | see round10/MANIFEST.sha256.tsv |
| `round10/resources/sounds_common.dat166.rel` (v0.9.0 sounds) | see round10/MANIFEST.sha256.tsv |
| `round11/` (session-31 bundle, still tracked) | see round11/MANIFEST.sha256.tsv |

The session-32 scripts read these files directly from the repository (`work/session32/*.py`,
`tools/analysis/`); no copy was made in round12.
