# Прогон 12 — v0.22.0 (TL `byte1 0x05 → 0x04`)

Изменение одно: у нашего треклиста `0x0f1bffd1` байт `byte1` стал `0x04` вместо `0x05`
(бит wrapper'а при `(byte1 & 3) == 1` больше не выставляется → item попадает в перечисление
`0x245f090` и в гейт `0x4f22990`). Остальное — как в v0.21.0; хуки те же (7/7 `ok(0)` в прогоне 11).

## Что сделать

1. Запустить игру через VODKA, сесть в машину / включить радио, выбрать **POSHLAYA MOLLY**.
2. Слушать 60–120 с: должны пойти наши 2 трека (Neon Drift, Midnight Coast) — нативный звук.
   Проверить и стоковую станцию (Flash FM) для контроля.
3. Выйти из игры.
4. Скопировать в `mods/konchelga_radio/evidence/run12/run/`:
   - `C:\unreal_project\VODKA\logs\konchelga-probe.log`
   - `C:\unreal_project\VODKA\logs\launcher.log`
   - `C:\unreal_project\VODKA\konchelga_runtime_hooks.log`
   - `C:\unreal_project\VODKA\konchelga_c208_hook.log`
   - `C:\unreal_project\VODKA\vise.log`
   - `C:\unreal_project\VODKA\mods\vicerpf_mods.log`
5. Написать коротко: есть ли звук наших треков / что слышно / стоковое радио.

## Признаки успеха в логах

- `konchelga_runtime_hooks.log`: `category_select station=0xec536d31` (music `0x2be42a81`),
  `wrapper_enum`/`tracklist_enum` с нашим TL (`count=2`), `tracklist_enum ... ret=0x2`.
- `konchelga-probe.log`: у ours `+0x657` сбрасывается в 0, `+0x378=0x10e143748` (music),
  `+0x030/+0x038` (class-208), `+0x020/+0x028` (playlist), `+0x14=4`.

## Если снова тишина

Логи всё равно нужны: по ним решим, добавлять ли read-only хуки на `0x4f22990`, `0x93560`,
`0x2199c0`. Откат: `work/konchelga-native/staging-v0.21.0` (или v0.18.0) + probe v0.18.
