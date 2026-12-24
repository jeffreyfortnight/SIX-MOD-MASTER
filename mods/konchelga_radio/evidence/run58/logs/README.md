# Логи прогона 58 (сессия 112, слой v0.44.0)

Закрыта сессия 112: `session.py finish --closed --id 112` → `CLOSED` (24.12.2026, игра закрыта владельцем штатно в 9:30 на его таймере, `launcher.log` → `Play finished`).

## Состав

- `SHA256SUMS.txt` — точная копия исходного файла закрытой сессии (`work/session112/logs/SHA256SUMS.txt`); все 6 исходных `.log` перед упаковкой проверены по этим хешам побайтно (совпали все 6/6).
- `hooks.log.gz` — gzip (`filename=""`, `mtime=0`, детерминированно) от `hooks.log` (64 621 567 Б → 4 716 981 Б).
- `probe.log.gz` — gzip (`filename=""`, `mtime=0`) от `probe.log` (17 073 925 Б → 2 298 320 Б).
- `SHA256SUMS.gz.txt` — SHA-256 самих `.gz`-файлов. Распаковка обоих `.gz` проверена round-trip (SHA-256 распакованных байтов равен исходным из `SHA256SUMS.txt`).

Остальные 4 лога закрытой сессии (`c208.log`, `vise.log`, `vicerpf_mods.log`, `launcher.log`) остаются в `work/session112/logs/` до следующей гигиены `work/` (их SHA-256 зафиксированы в `SHA256SUMS.txt`, разбор `launcher.log` приведён в `../ANALYSIS.md`).

## Как проверить

```powershell
python -c "import gzip,hashlib,pathlib; p=pathlib.Path('mods/konchelga_radio/evidence/run58/logs'); [print(n, hashlib.sha256(gzip.decompress((p/n).read_bytes())).hexdigest()) for n in ('hooks.log.gz','probe.log.gz')]"
```
