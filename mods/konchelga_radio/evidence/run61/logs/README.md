# Логи прогона 61 (сессия 117, слой v0.47.0)

Один запуск игры 25.12.2026: `launcher.log` старт `07:50:58.192Z`, штатный выход
`08:06:19.711Z title: ending` → `08:06:19.719Z TerminateProcess` → `[launcher] Play finished`
(15 мин 21.5 с). Сессия 117 закрыта 25.12.2026 в 10:10:48 местного (`session.py finish --closed --id 117`,
`audio_sha256` не изменился, `archive_unchanged=true`).

Файлы `*.log.gz` — сжатые без потерь копии `work/session117/logs/*.log` (SHA-256 распакованного содержимого
совпадает с исходным `SHA256SUMS.txt`, проверено при создании архива). Распаковка: `gzip -dk <file>.log.gz`.

Состав: `hooks.log` (v0.12.0, 22 хука), `probe.log` (v0.41.0, 1 attach), `c208.log` (хук v0.1.0),
`vise.log`, `launcher.log`, `vicerpf_mods.log`. `SHA256SUMS.txt` — SHA-256 распакованных файлов,
`SHA256SUMS_ALL.txt` — плюс SHA-256 самих `.log.gz`.

Скриншот владельца (`Screenshot 2026-12-25 100228.png`, 10:02:28 местного = UTC+2) — уменьшенная копия
`../screenshot_mobland_100228.png` (1280×719 из 2557×1437).

См. `../ANALYSIS.md`, `../summary.json` и `../scripts/run61_metrics.py`.
