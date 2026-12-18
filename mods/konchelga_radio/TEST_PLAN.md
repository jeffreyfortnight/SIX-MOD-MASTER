# Local verification and rollback plan

No step in this plan has been run by the external author. Stop at the first
failure. The game installation remains read-only; all archives are rebuilt only
by vicerpf below VODKA's mods folder.

## Gate A — evidence and original assets

- [ ] `vicerpf --version` reports 0.4.0 and `vicerpf_mods.dll` is the already
      verified build in VODKA `mods`.
- [ ] `native_radio.py self-test` prints `"ok": true` for all published hash vectors.
- [ ] `native_radio.py hashes` prints station hash `0xEC536D31`.
- [ ] Both Opus files pass `verify-opus`: stereo, input rate 48000, pre-skip 312,
      and only 20 ms packet durations.
- [ ] The analyzer reproduces the Vault little-endian icon cross-check.
- [ ] The sample AWC correlation is saved. If it is empty, schedule-to-stream
      mapping is still unresolved; do not invent a schedule item.
- [ ] No file below `game-assets/` is modified or copied into the candidate.

## Gate B — offline package checks (only after native records exist)

- [ ] Candidate contains no stock `.rpf`, `.awc`, extracted texture, executable,
      or stock track bytes.
- [ ] A baseline converted metadata file has 24 items and no `0xEC536D31`.
- [ ] `mod check` exits 0. Review every warning: a newly added entry is expected
      to warn that the game reads it only where something names it. That warning
      is not proof of a mount.
- [ ] `mod pack` and `verify --deep` complete with zero errors. Signature notes
      on rebuilt archives are expected; structural errors are not.
- [ ] Convert the rebuilt metadata back: exactly 25 items, all original 24
      item values unchanged, only the KONCHELGA item appended.
- [ ] Convert the rebuilt text table back: exactly one added label; no stock
      label changed.
- [ ] Read back the new icon and two AWC streams. Verify stream IDs/durations,
      stereo 48 kHz Opus, and that the package contains no Chamber sample data.
- [ ] `mod list` reports no conflict with an existing station or track.

## Gate C — isolated in-game test

Disable bbc-mods `custom_radio.dll` for this test so there is no external radio
player and no duplicate KONCHELGA station. Keep a copy of VODKA launcher and
vicerpf logs before each launch.

1. Load a save in a vehicle. Open the radio wheel.
   - [ ] All 24 stock stations retain their names, icons, order behaviour, and
         audio.
   - [ ] One additional **KONCHELGA FM** appears with our icon.
   - [ ] No stock station has become silent or starts playing our demos.
2. Select KONCHELGA FM.
   - [ ] Neon Drift and Midnight Coast play through the game's Media/radio path.
   - [ ] Track changes, radio off/on, station switching, pause/unpause, and
         vehicle entry/exit behave like a stock station.
3. Compare world behaviour against an unchanged stock station in the same car:
   - [ ] With the engine/radio left running, exit and walk around the vehicle;
         sound direction follows the vehicle when the camera/listener moves.
   - [ ] Walk toward and away from the car; falloff is continuous and comparable
         to stock. Do not use the old WASAPI patch's 3 m/25 m values as a target.
   - [ ] Circle the vehicle and test closed/open doors; native occlusion and
         positioning remain attached to the vehicle, not the player's head.
   - [ ] Test a supported fixed world radio/speaker and another NPC vehicle.
4. Persistence and failure cases:
   - [ ] Save/reload, change vehicle, die/restart, and tune away/back.
   - [ ] No original-song burst, Back Country crosstalk, stuck timing, or
         duplicate playback occurs.
   - [ ] `vicerpf mod reads` shows the new entries being read. Absence of reads
         for the new pack means it is not mounted, even if the wheel row exists.
5. Evidence of the audio path:
   - [ ] bbc-mods custom radio log shows no playback for this test.
   - [ ] The implementation contains no external audio endpoint and no DSP
         distance/panning emulation.
   - [ ] World positioning follows the game emitter in the same situations as a
         stock station. A Windows volume change alone is not spatial proof.

## Immediate rollback

Close the game, then run the named uninstall command in the README:

```powershell
& $ViceRpf mod uninstall $Game "konchelga-fm-native" --mods $Mods
& $ViceRpf mod list --mods $Mods --game $Game
```

Then repeat the read-back checks:

- metadata has 24 items and no `0xEC536D31`;
- the American table has no KONCHELGA label;
- the rebuilt stores/archives no longer contain our icon, pack, or streams;
- all stock stations still play;
- the mods folder has no orphaned KONCHELGA package/archive after uninstalling
  the last mod.

Do not use the old blanket `mod uninstall` procedure from the Flash FM test;
uninstall only this named mod so other installed mods are preserved.

## Repository cleanup after integration

```bash
git rm -r "mods/konchelga radio/external-native-radio/game-assets"
git commit -m "Remove temporary game assets after external AI integration"
git push
```

The analysis JSON may be retained only if it contains hashes, names, counts,
and original research conclusions—not extracted audio, raw archives, textures,
or executable content.
