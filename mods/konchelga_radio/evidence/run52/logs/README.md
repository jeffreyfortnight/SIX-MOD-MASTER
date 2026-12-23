# Логи прогона 52 (повтор, сессия 105, 3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 105`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 15.0 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.37.0** `c86cba8c…e8c9c` | 3 attach (`version=0.37.0`), `dec_ok=1` 23265, `voice` 12843, **`ring` 14573** (D59), `gate_mgr=0x7ffd7e7d56e8` 57/57 валидных `s4_gate` (D60);our `song=0x137e` vs control |
| `hooks.log.gz` | 4.3 МиБ (81.3 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.11.0** `7b539c81…a318` | gzip ради лимита GitHub 100 МиБ/файл; SHA исходника `b8b616dc…408af`, SHA `.gz` в `SHA256SUMS.txt`; 21/21 `ok(0)` ×3 (63), 21819 `voice_start`, `kill`/`state_set` |
| `c208.log` | 51 КиБ | `VODKA\konchelga_c208_hook.log` | class-208 без изменений |
| `vise.log` | 6.7 КиБ | `VODKA\vise.log` | `loaded=2, failed=0` |
| `vicerpf_mods.log` | 87 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой dbg-TL1 (v0.40.0) |
| `launcher.log` | 588 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

Владелец тестировал только POSHLAYA MOLLY (2-мин stock-smoke `detour20` пройден в первом
прогоне 52). Разбор — [`../ANALYSIS.md`](../ANALYSIS.md) §5, наблюдение —
[`../RUN52_OBSERVATION.md`](../RUN52_OBSERVATION.md), `work/session105/radio81.json`
(schema `run52-radio81/4`).
