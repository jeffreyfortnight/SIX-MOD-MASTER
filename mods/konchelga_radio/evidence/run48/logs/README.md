# Логи прогона 48 (4 запуска, 22.12.2026)

Собраны `session.py finish --closed --id 99`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 26.9 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.32.0** `7678a193…` | 4 attach-маркера, leafwatch поток 220 мс (38 285 строк: `role=parent/cont/leaf/none`), PERIODIC-дампы, `s4_gate`/`state_trace`; каденс: max gap 250–266 мс, **0 разрывов >400 мс** во всех 4 запусках |
| `launcher.log` | 934 КиБ | `VODKA\logs\launcher.log` | 4 запуска `vodka.exe` (UTC 12:29:35 / 12:36:45 / 12:44:24 / 12:49:29), `konchelga_probe.dll` + `vicerpf_mods.dll` загружены в каждом, 4 штатных закрытия; 4 упоминания `crash` — только предупреждение `RTSSHooks64.dll`, не аварии |
| `vicerpf_mods.log` | 88 КиБ | `VODKA\mods\vicerpf_mods.log` (последний запуск, перезаписывается) | 3 rebuilt файла, loader зарегистрирован, слой v0.40.0 активен |

**Чего нет и почему (важно):** **`hooks.log` и `c208.log` отсутствуют** — хуки v0.10.0
(`detour19 state_set`) **не загрузились**: VISE v0.8.0 в этом прогоне не стартовал
(`VODKA\vise.log` остался от 10:27, entry-proxy `VODKA\xinput1_4.dll` находится как
`xinput1_4.dll.off`). Проба v0.32.0 — это VODKA-мод (`mods\konchelga_probe.dll`), она не
зависит от VISE и отработала во всех 4 запусках. Следовательно **данных `state_set` (автор
`state 3`) за прогон 48 нет**; целевой вопрос №1 ТЗ не отвечен. Радио78 не запускается без
`hooks.log` (честно зафиксировано), radio80 и новый `radio81.py` отработали по `probe.log`.
