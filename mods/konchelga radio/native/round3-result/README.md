# round3-result

Native, data-only KONCHELGA FM correction for the run-D mod.

## Files

- `REPORT.md` — answers to all four questions, with `[FILE]`, `[SOURCE]` and `[TEST]` evidence boundaries.
- `tools/round3_patch.py` — deterministic staging builder and offline verifier.
- `patches/native_author_wheel_position.patch` — direct fix for future clean graph builds.
- `templates/radiostationmetadata.zmt.patch.json` — unchanged, valid 25th UI record.
- `templates/vicerpf-mod.json.example` — manifest emitted by the builder (version 0.4.0).
- `workbench/src/lib/radio.ts` and the accompanying web workbench — browser-local implementation of the station audit/patch (no uploads).

No game asset, AWC, stock texture, executable or archive is committed here. The builder reads them from the owner's temporary `round3/` directory and writes a staging folder elsewhere.

## Build the staging mod

Python 3.10+; standard library only:

```bash
python round3-result/tools/round3_patch.py build \
  --round3 "/path/to/external-native-radio/round3" \
  --out "/path/to/staging/konchelga-native-v0.4.0"
```

The output directory must be empty and must be outside `round3/` and the game folder. Use `--force` only to replace a previous generated staging directory. Source hash pinning is on by default; do not disable it for an install candidate.

Optional wheel spacing (default 1000):

```bash
python round3-result/tools/round3_patch.py build \
  --round3 "/path/to/round3" --out "/path/to/staging" --wheel-step 1000
```

To emit just the four CText additions without reading game files:

```bash
python round3-result/tools/round3_patch.py labels --out global.zldbmt.json
```

## Expected output

```text
staging/
  vicerpf-mod.json
  round3-verification.json
  audio.rpf/core.metadata.rpf/721304c4e3b39fd6       # corrected run-D music
  audio.rpf/core.metadata.rpf/eea904bacae41bbe       # run-D sounds, preserved
  audio.rpf/core.metadata.rpf/85428c98e5b4a8a6       # verified run-D BankSizes
  audio.rpf/core.metadata.rpf/config/packlist_rel.txt
  audio.rpf/sfx/core.radiostation.konchelga_fm.rpf   # two owner AWCs only
  data.rpf/data/audio/radiostationmetadata.zmt.patch.json
  data.rpf/data/lang/american_final.rpf/global.zldbmt.json
  data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png
```

`round3-verification.json` distinguishes `offline_result: PASS` from `in_game_result: NOT TESTED`. Do not install unless the offline pass succeeds.

## Integration and runtime gates

Use the owner's already patched vicerpf/vicerpf-core with sorted added-entry TOC insertion. Run its normal `mod check`, install, archive read-back/`verify --deep`, and uninstall workflow on the staging folder. Keep bbc-mods Custom Radio disabled for the registration test.

For run E/F, collect both the ordinary mod-loader read report and VIctory's DirectStorage request log. Follow `REPORT.md` for pass/fail criteria and the read-only runtime probe if the station is still absent.

## Browser workbench

The web app accepts the clean original `music_common`, run-D `music_common`, optional run-D `sounds_common`, and optional original/patched BankSizes resources. Processing is entirely local. It:

- computes the visible stock maximum wheel position;
- checks original object preservation;
- walks the two-track graph;
- patches only the new station and downloads a corrected resource;
- audits BankSizes records against actual AWC sizes;
- exports a JSON evidence report and the four CText labels.

The browser and Python paths are test/build aids, not evidence of in-game success.
