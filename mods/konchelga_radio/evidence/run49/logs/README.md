# Логи прогона 49 (4 запуска, 22.12.2026)

Собраны `session.py finish --closed --id 100`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 20.4 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.33.0** `a3ae0312…44895e7` | 4 attach-маркера, 30 154 строк leafwatch, 3987 строк `role=wave`; каденс max 250–266 мс, **0 разрывов >400 мс** |
| `hooks.log.gz` | 6.0 МиБ (109.2 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.10.0** `1ad9caca…793576` | gzip ради лимита GitHub 100 МиБ/файл; SHA исходника `4bf1be58…f95a0b32`, SHA `.gz` в `SHA256SUMS.txt`. 80/80 `# hook … status=ok(0)` (20/20 в каждом запуске), включая `# hook 19 state_set`; evt `state_set`/`bundle_dtor`/`state_wr`/`kill` |
| `c208.log` | 85 КиБ | `VODKA\konchelga_c208_hook.log` | 4 запуска, class-208 без изменений |
| `vise.log` | 6.8 КиБ | `VODKA\vise.log` | `plugin directory load complete: loaded=2, failed=0` — VISE стартовал (в отличие от run48) |
| `vicerpf_mods.log` | 88 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой 0.40.0 |
| `launcher.log` | 928 КиБ | `VODKA\logs\launcher.log` | 4 запуска, 4 штатных закрытия, аварий нет |

**Отличие от run48:** хуки v0.10.0 **реально загрузились** (прокси `xinput1_4.dll` active,
`vise.log` fresh), поэтому `state_set` (автор `state 3`) впервые получен. `radio78.py`
при этом всё ещё требует v0.5.5 и один запуск (`radio73.py`) → `report.json` содержит
`HOOKS_UNAVAILABLE: Wrong hooks version` (честно, не потеря данных); основной разбор
сделан `radio81.py` (+`radio80.py`).
