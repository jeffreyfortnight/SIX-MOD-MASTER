# Логи прогона 57 (сессия 111, 1 запуск, 23.12.2026)

Собраны штатным `session.py finish --closed --id 111` в `work/session111/logs/`.
Исходные файлы проверены на побайтовое совпадение с `SHA256SUMS.txt` выхода `finish` (`True`).
Для git логи сжаты детерминированным gzip (`mtime=0`), исходные SHA-256 — в `SHA256SUMS.txt`,
SHA-256 самих `.gz` — в `SHA256SUMS.gz.txt`. Структурированные счётчики — в [`../summary.json`](../summary.json).

| Сжатый файл | Размер в git | Исходный размер | Источник и версия |
|---|---:|---:|---|
| `hooks.log.gz` | 4 080 666 Б | 55 946 426 Б (273 156 строк) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.12.0** `44783a5d…df3a`, `image_base=0x7ff83fdf0000` (1 запуск) |
| `probe.log.gz` | 2 948 662 Б | 21 669 191 Б (101 529 строк) | `VODKA\logs\konchelga-probe.log`, проба **v0.41.0** `805f2ecb…513b` (`pid=0.41.0`, 1 attach) |

Контрольные суммы остальных 4 исходных логов (`c208.log` 63 045 Б, `launcher.log` 596 978 Б, `vise.log` 6 858 Б,
`vicerpf_mods.log` 88 774 Б) также зафиксированы в `SHA256SUMS.txt` (сырые `.log` в git не коммитятся — правило `.gitignore`).

- Запуск по `launcher.log`: `2026-12-23T16:44:17.003680Z` → `2026-12-23T16:57:35.119613Z` (**18:44:17 → 18:57:35 UTC+2**, 13 мин 18 с). Штатное закрытие владельцем (`title: ending`, `TerminateProcess` при выходе), аварий/крашей нет.
- `vise.log`: `plugin directory load complete: loaded=2, failed=0, plain=0` (хуки и c208 загружены).
- Часовая шкала: `t` в `hooks.log` — миллисекунды от старта хуков (макс. `795782` мс); `t` в `probe.log` — миллисекунды от его attach (`probe t = hooks t + 43 321 000 мс`); `c208.log` на часах `hooks.log`.
- Разбор — [`../ANALYSIS.md`](../ANALYSIS.md); сырой отчёт владельца — [`../RUN57_OBSERVATION.md`](../RUN57_OBSERVATION.md); RE механизма коротких перебивок — [`../RE/BREAKS_TYPE3.md`](../RE/BREAKS_TYPE3.md).
