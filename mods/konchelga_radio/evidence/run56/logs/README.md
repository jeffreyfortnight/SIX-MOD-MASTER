# Логи прогона 56 (сессия 110, CLOSED, v0.42.0)

Архивированы в сессии 112 (23.12.2026) перед очисткой `work/session110` по гигиене `work/`.

## Состав

- `hooks.log.gz` — gzip (`mtime=0`) от `hooks.log` (54 717 702 Б, `hooks` v0.12.0);
- `probe.log.gz` — gzip (`mtime=0`) от `probe.log` (21 439 717 Б, проба v0.40.0, `c7b3ec42…44ef`);
- `SHA256SUMS.txt` — точная копия `work/session110/logs/SHA256SUMS.txt` (SHA-256 шести исходных
  распакованных логов из `work/session110/logs/`: `c208.log`, `hooks.log`, `launcher.log`,
  `probe.log`, `vicerpf_mods.log`, `vise.log`). Перед архивацией все 6 SHA сверены — совпадают.
- `SHA256SUMS.gz.txt` — SHA-256 самих файлов `hooks.log.gz` и `probe.log.gz`.

## Проверки целостности

1. Все 6 файлов `work/session110/logs/*.log` побайтово совпали с `SHA256SUMS.txt` сессии 110.
2. `work/session111/prior/` содержал ровно те же 6 файлов (побайтово те же SHA-256) — дубликат
   не архивировался.
3. Распакованные байты `hooks.log.gz` и `probe.log.gz` повторно проверены против
   `SHA256SUMS.txt` (`hooks.log` `16180f98…dc0624`, `probe.log` `5cdeb179…45ef2e`) — совпадают.
4. `work/session110/prior/` — это логи прогона 55: все 6 файлов совпали с
   `evidence/run55/logs/SHA256SUMS.txt`, повторно не архивировались.

## Где читать разбор

- Разбор: [`../ANALYSIS.md`](../ANALYSIS.md) (budu звучит полностью, A1/A2 закрыты, news остался
  через class-30, rayskiye крутится без провайдера — см. также D72 в `../../run57/ANALYSIS.md` §4).
- Протокол: [`../PROTOCOL.md`](../PROTOCOL.md).
- Сборка: [`../build-v0.42.0.json`](../build-v0.42.0.json).
