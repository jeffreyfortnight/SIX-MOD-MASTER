# Логи прогона 50 (3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 101`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 27.3 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.34.0** `f366eba9…887fb0` | 3 attach-маркера, 39 400 строк leafwatch, 40 строк `bitflip` (0 из них `bit10 0→1`), 3 строки `role=wavevt`, 300 строк `role=wave`; каденс 220 мс, 0 разрывов >400 мс |
| `hooks.log.gz` | 7.5 МиБ (130.5 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.10.0** `1ad9caca…793576` | gzip ради лимита GitHub 100 МиБ/файл; SHA исходника `9c9bb733…91648`, SHA `.gz` в `SHA256SUMS.txt`. 60/60 `# hook … status=ok(0)` (20/20 в каждом запуске), включая `# hook 19 state_set`; evt `state_set`/`bundle_dtor`/`state_wr`/`kill` |
| `c208.log` | 97 КиБ | `VODKA\konchelga_c208_hook.log` | 3 запуска, class-208 без изменений |
| `vise.log` | 6.9 КиБ | `VODKA\vise.log` | `plugin directory load complete: loaded=2, failed=0` — VISE стартовал |
| `vicerpf_mods.log` | 87 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой 0.40.0 |
| `launcher.log` | 957 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

**Новое в инструментации:** проба v0.34.0 добавила `bitflip` (смена `f7/f8/f9/f1f` у
parent/cont/leaf с `bit10`, `s1`, `u120`, `t48`, `nowtbl`, `wait_elapsed`, `expired`),
поля `t48/nowtbl` в leafwatch и разовый `role=wavevt` (8 qword vtable wave-объекта).
Хуки v0.10.0 (`state_set`) без изменений. Основной разбор — `radio81.py` + `ANALYSIS.md`.
