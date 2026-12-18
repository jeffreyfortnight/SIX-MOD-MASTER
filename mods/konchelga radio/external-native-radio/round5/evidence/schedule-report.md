# Does the station need a `radioschedule.zmt` row?

Status: **read in source, not proven in game**. No schedule row was added.

Sources inspected on the owner's machine (public RadioSim copy):

- `work/radiosim-src/RadioSim/Game/GameIndex.cs`, header comment:
  "Builds the radio schedule straight from the game's own files (audio.rpf and data.rpf), with no
  extraction step: stations, their categories and scheduling tables come from the audio config,
  song titles and station names from the text tables, DJ lines from the speech voice table…"
- `RadioSim/Game/GameIndex.cs`, `StationRows(AudioConfig cfg, List<TextTable> text)`:
  finds class-16 station objects (`d[0] == 0x10`, `d[2] == 0xa0`, `d[3] == 0xaa`, `d[4] == 0xaa`),
  then iterates `cfg.Categories(d)` -> `cfg.Tracks(c)` -> `cfg.StreamOf(tr)`.
- `RadioSim/Game/AudioConfig.cs`, `Categories(byte[] d)` and `Tracks(uint n, …)`:
  both walk the audio-config graph only. For a class-17 tracklist with direct tracks they find
  the `0xFFFFFFFF` sentinel, read the following count and refs. This is exactly the shape of
  our tracklist (`+0x44 = 0xFFFFFFFF`, `+0x48 = 2`, refs at `+0x4C/+0x50`).
- No code path in `GameIndex.cs` reads `radioschedule.zmt` to enumerate station tracks;
  that resource is associated with DJ/presentation records in this codebase.

Conclusion: the graph `station -> tracklist -> track -> sound` is sufficient for track
enumeration in RadioSim's reading of the game format. Adding a speculative `radioschedule.zmt`
row is forbidden by the owner's rules and was not done. This does not prove that the game's
audio engine accepted our AWC banks — that remains the open playback gate.
