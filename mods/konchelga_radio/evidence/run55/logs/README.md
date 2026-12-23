# Логи прогона 55 (сессия 109, 1 запуск, 23.12.2026)

Собраны `session.py finish --closed --id 109`; контрольные суммы — `SHA256SUMS.txt`.
Исходный `hooks.log` (54.5 МБ, SHA256 `a3f7db5a5faa5862752854e3f8831f0231a690efa72742bed9f753fbdaaa0bb4`)
сжат в `hooks.log.gz` ради лимита GitHub; остальные файлы — байт-в-байт из `work/session109/logs/`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 11.4 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.40.0** `c7b3ec42…44ef` | 1 attach (`pid=0.40.0`), ~455 с; строки: `ring` 5525, `decseek` 5525, `voice` 5350, `leafwatch` 3356, `v_writer` 1112, `handle` 801, `cache` 459 |
| `hooks.log.gz` | 3.7 МиБ (54.5 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.12.0** `44783a5d…df3a` | 22/22 `ok(0)`; `state_set` 193594, `voice_start` 59213, `release_eval` 3843, `position` 1694, `state5_eval` 1661, `duration` 1654, `v_writer` 1366, `stream_pick` 399, `stream_setup` 388, `program_select` 359, `tracklist_enum` 348, `wrapper_enum` 347, `category_select` 346, `state_wr` 96, `kill` 23 |
| `c208.log` | 36.0 КиБ | `VODKA\konchelga_c208_hook.log` | class-208 без изменений |
| `vise.log` | 6.7 КиБ | `VODKA\vise.log` | `loaded=2, failed=0` |
| `vicerpf_mods.log` | 86.7 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой dbg-TL1-v0.41.0 |
| `launcher.log` | 397 КиБ | `VODKA\logs\launcher.log` | запуск 13:07:14 UTC, выход 13:15:05 UTC (~7 мин 51 с), штатное закрытие, аварий нет |

Слух — [`../RUN55_OBSERVATION.md`](../RUN55_OBSERVATION.md); разбор — [`../ANALYSIS.md`](../ANALYSIS.md);
`work/session109/radio81.json` (schema `run54-radio81/6`).
