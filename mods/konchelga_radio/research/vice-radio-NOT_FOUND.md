# ViceRadio source — NOT FOUND (session 31)

What was requested by the task: `src/larp/radio.rs` and `src/larp/sound.rs` of ViceRadio
(the ViceHook plugin that adds radio stations beside the stock ones and makes them play).

What was attempted (2026-12-18, verified offline via GitHub API / web search):

| Attempt | Result |
|---|---|
| `GET https://api.github.com/repos/Ember-ReD/ViceRadio` | `404 Not Found` (repo does not exist publicly or is private) |
| `GET https://api.github.com/users/Ember-ReD/repos?per_page=100` | empty / no public repositories |
| GitHub search `ViceRadio` | 3 unrelated repositories: `YoSoyMarco/viceradio`, `DanielDevs1/ViceRadio` ("Vice City Radio"), `a1qan/ViceRadio` — none is the GTA VI mod |
| VISE repo `letilav0/VISE` tree (v0.8.0) | no `radio.rs` / `sound.rs`; only `docs/ui/radio.md`, `core/src/game_ui.cpp`, `scripts/examples/game_ui_radio.luau`, `plugins/luau/src/{opus_audio,spatial_audio}.cpp` |
| VODKA repo `skuza-oss/vodka` tree (main) | no `src/larp/radio.rs` / `sound.rs`; only `crates/larp-hle/src/modules/audio.rs` (console APU emulation: AcpHal, XMA decoder, voices) |
| Web search `ViceRadio Ember-ReD GTA VI radio mod src/larp/radio.rs` | no matching results |

**Conclusion:** the ViceRadio implementation is not publicly available. The only first-hand
description of its mechanism is in VISE v0.8.0 `docs/ui/radio.md` (section "Stations beside the
stock ones (seen working in ViceRadio)"), copied verbatim into
`research/vise-0.8.0-docs-ui-radio.md`. What that document says and what it does **not** say is
summarised in `evidence/vice-radio-mechanism.json`.

What is missing and cannot be answered from public sources:
- whether ViceRadio feeds decoded PCM into a voice / stream buffer of the game's
  `audRadioAudioEntity` (so the engine does spatial/DSP) or outputs audio externally;
- the concrete call/field that starts playback for an appended station;
- how ViceRadio's "own decoder" talks to the larp layer (`src/larp/radio.rs`, `sound.rs`).

How to obtain it (needs the owner): ask in the VISE Fluxer community (`https://fluxer.gg/qVj9nZUv`)
for the ViceRadio author / source, or obtain the ViceRadio 2.2.0 plugin binary and observe it
(read-only) in a separate session. No speculative implementation is proposed from guesses.
