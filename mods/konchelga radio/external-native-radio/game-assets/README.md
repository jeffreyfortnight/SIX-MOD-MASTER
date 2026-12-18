# TEMPORARY game assets for the external AI

These files are extracted from the owner's local GTA VI build **1.0.2.1** and are committed **temporarily**, only so the external AI can analyse the native radio data formats. They are NOT our assets and must be removed from the repository once its result is integrated.

Cleanup after integration (from the repo root):

```bash
git rm -r "mods/konchelga radio/external-native-radio/game-assets"
git commit -m "Remove temporary game assets after external AI integration"
git push
```

## Contents

### `raw/`

- `data/data/audio/radiostationmetadata.zmt` — 24 native station records.
- `data/global.zldbmt` — English language table containing station labels.
- `levels/radioschedule.zmt` — native radio schedule (the main reverse-engineering blocker).
- `station-pack/audio.rpf/sfx/core.radiostation.the_chamber_unlockables.rpf/` — loose `.awc` files from one small station pack, as an AWC format sample.
- `archive/audio.rpf/sfx/core.radiostation.the_chamber_unlockables.rpf` — the same station pack as an RPF9 archive.
- `vicerpf-names.txt` — name index built from the game (29 MB), useful for `vicerpf whatis`.

### `converted/`

- `metadata/radiostationmetadata.zmt.xml` — vicerpf XML of the station metadata.
- `metadata/radioschedule.zmt.xml` — vicerpf XML of the schedule (14.5 MB).
- `metadata/global.zldbmt.json` — converted language table; station label example: `"0x89290E4E": "Flash FM"`.
- `station-pack/core.radiostation.the_chamber_unlockables.rpf/` — converted Ogg Opus streams from the sample pack, showing the exact format vicerpf accepts for replacements.

Do not commit any additional game files. Do not modify these files; they are reference copies only.
