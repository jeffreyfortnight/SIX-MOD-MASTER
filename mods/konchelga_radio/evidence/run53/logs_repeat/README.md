# Логи прогона 53, повтор (сессия 107, 3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 107`; контрольные суммы — `SHA256SUMS.txt`.
Первый прогон (v0.38.0, INVALID D61/D62) — в [`../logs/`](../logs/).

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 14.9 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.39.0** `3df7eae7…2714f` | 3 attach (`version=0.39.0`), `dec_ok=1` 19209, `ring` 10043, `decseek` 10041 (`blk_cnt=32`, `blk_lim=254`, `seek0=320`), `cache` 935 (527 `owns=1`, `state=4`, `free=0`), `handle` 1532, `voice` 9245; `gate_mgr=0x7ffd7e7d56e8` |
| `hooks.log.gz` | 3.7 МиБ (60.5 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.11.0** `7b539c81…a318` | gzip ради лимита GitHub; SHA исходника `b536455d…53e85`, SHA `.gz` в `SHA256SUMS.txt`; 21/21 `ok(0)` ×3 (63), 18542 `voice_start` |
| `c208.log` | 47 КиБ | `VODKA\konchelga_c208_hook.log` | class-208 без изменений |
| `vise.log` | 6.9 КиБ | `VODKA\vise.log` | `loaded=2, failed=0` |
| `vicerpf_mods.log` | 87 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой dbg-TL1 (v0.40.0) |
| `launcher.log` | 592 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

Слух — [`../RUN53_OBSERVATION.md`](../RUN53_OBSERVATION.md); вердикт —
[`../ANALYSIS.md`](../ANALYSIS.md) §5; `work/session107/radio81.json` (schema `run53-radio81/5`).
