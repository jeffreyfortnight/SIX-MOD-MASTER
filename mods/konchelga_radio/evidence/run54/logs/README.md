# Логи прогона 54 (сессия 108, 3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 108`; контрольные суммы — `SHA256SUMS.txt`.
Исходный `hooks.log` (35.5 МБ, SHA256 `7ab8c704f21b3ce8cc14bd999f016631519ad4ed05951666506d84d394aa9ede`)
сжат в `hooks.log.gz` ради лимита GitHub; остальные файлы — байт-в-байт из `work/session108/logs/`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 11.5 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.40.0** `c7b3ec42…44ef` | 3 attach (`pid=0.40.0`); строки по видам: зап.1 `voice` 1517, `v_writer` 611, `ring` 1677, `decseek` 1677, `cache` 218, `leafwatch` 1034, `handle` 317; зап.2 — 2561/507/2718/2707/269/2273/429; зап.3 — 1436/516/1608/1594/207/1220/305 |
| `hooks.log.gz` | 2.5 МиБ (35.5 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.12.0** `44783a5d…df3a` | 22/22 `ok(0)` ×3; `state_set` 39439/49926/35104, `voice_start` 9042/16240/8775, `v_writer` 856/753/761, `release_eval` 1400/1080/1002, `state5_eval` 634/597/595 |
| `c208.log` | 51.9 КиБ | `VODKA\konchelga_c208_hook.log` | class-208 без изменений |
| `vise.log` | 6.7 КиБ | `VODKA\vise.log` | `loaded=2, failed=0` |
| `vicerpf_mods.log` | 86.7 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой dbg-TL1 (v0.40.0) |
| `launcher.log` | 790 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

Слух — [`../RUN54_OBSERVATION.md`](../RUN54_OBSERVATION.md); разбор — [`../ANALYSIS.md`](../ANALYSIS.md);
`work/session108/radio81.json` (schema `run54-radio81/6`).
