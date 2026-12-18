# TEMPORARY round-2 game assets — native audio-config graph

Committed temporarily at the owner's explicit request so the external AI can work on the remaining blocker. Remove this whole directory from git after its result is integrated:

```bash
git rm -r "mods/konchelga radio/external-native-radio/game-assets-round2"
git commit -m "Remove temporary round-2 game assets after external AI integration"
git push
```

The local game installation was NOT modified. All files here are copies/derived from the owner's read-only GTA VI build 1.0.2.1.

## What was added

- `raw/audio_config_region.bin` — raw bytes of `audio.rpf` from the end of the encrypted RPF index (`0x1350`) to the first AWC bank at file offset `0x129B000` (19,504,304 bytes). This is the region RadioSim calls the audio config.
- `converted/audio_config_blob.bin` — concatenated zlib pages carved from that region (835 pages, 54,143,351 bytes, SHA-256 `35b55a1d6df41d1c9997145238fb4315b14cb3db80259f358d86d6b053356d87`). This is the byte blob that `RadioSim.Game.AudioConfig` parses.
- `converted/audio_config_report.json` — page offsets, compressed/output sizes and per-page SHA-256; hashes only, no game code.
- `converted/radiosim-schedule.json` — RadioSim's read-only export of the native station/category/track/sound graph built from the above blob plus the text tables (665 KB).
- `SOURCE_REF.txt` — exact public RadioSim commit and the source files that document the parser.

## How the blob was produced (local reproduction)

1. Read RPF9 header field `f1` at `audio.rpf+4` → index size `0x1350`.
2. Scan 4 KiB boundaries for an AWC header: `ADAT` plus `(flags & 0xFF00FFFF) == 0xFF000001`; first bank at `0x129B000`.
3. Take bytes `[0x1350, 0x129B000)` → `raw/audio_config_region.bin`.
4. Carve every complete zlib stream whose output is at least 256 bytes and concatenate the inflated pages → `converted/audio_config_blob.bin`.
5. Run `RadioSim --game <game> --rescan --export radiosim-schedule.json` (RadioSim commit in `SOURCE_REF.txt`).

Do not commit more game files. Do not modify these reference copies. They are temporary research material only.
