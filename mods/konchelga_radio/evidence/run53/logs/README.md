# Логи прогона 53 (сессия 106, 3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 106`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 16.2 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.38.0** `f942d444…466e24` | 3 attach (`version=0.38.0`), `dec_ok=1` 19209, `ring` 11780, `decseek` 11753, `handle` 1732, `voice` 10860; **`cache`-строк 0 (D61)**, `decseek` blk_* мусор (D62) |
| `hooks.log.gz` | 3.7 МиБ (69.8 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.11.0** `7b539c81…a318` | gzip ради лимита GitHub; SHA исходника `07381f14…d9b1f7d87`, SHA `.gz` в `SHA256SUMS.txt`; 21/21 `ok(0)` ×3 (63), 19070 `voice_start` |
| `c208.log` | 49 КиБ | `VODKA\konchelga_c208_hook.log` | class-208 без изменений |
| `vise.log` | 6.7 КиБ | `VODKA\vise.log` | `loaded=2, failed=0` |
| `vicerpf_mods.log` | 87 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой dbg-TL1 (v0.40.0) |
| `launcher.log` | 597 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

Слух владельца — [`../RUN53_OBSERVATION.md`](../RUN53_OBSERVATION.md); разбор и вердикт —
[`../ANALYSIS.md`](../ANALYSIS.md); `work/session106/radio81.json` (schema `run53-radio81/5`).
