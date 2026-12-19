# Прогон 20 — установка (сессия 60): данные v0.26.0 + хуки v0.5.2

## Данные v0.26.0 (одна переменная)
- `tools/build_v0260.py` → `staging-v0.26.0` (`evidence/build-v0260.json`): в нашем class-17 TL `0x0F1BFFD1`
  (`byte1=0x04`, count=2) изменены **только две записи** (6 байт): row 98219 → **9437** (стоковый class-15
  `0x3FDE28E0`, звук `0x9FDF8718`, 213.991 с), row 98220 → **9433** (`0x7E1DE288`, `0x9D08BC7A`, 151.590 с);
  обе — из музыкального TL Flash FM `0xE4A0C04A` (71 трек). Всё остальное байт в байт v0.25.0.
- music SHA-256 `216fefd5b818af1b8237ed5d84d95a9181f5f00644729e404c0414f65ca7d913` (11 032 336 Б).
- `mod check`: 20 файлов, 0 ошибок, 2 ожидаемых warning; установлено `mod install --mods VODKA\mods`
  (`mod list`: 0.26.0, 20 файлов, 1 of 1). Откат — `staging-v0.25.0` (тем же CLI).

## Хуки v0.5.2
- 16 read-only хуков (те же RVA): v0.5.1 fast path (SEH, кэш obj→hash, ранний выход для чужих, `stats` 10 с) +
  `type2_entry` (hex 0x40 байт entry + rng618/61a/st61c/st650/st655 для type=2 нашей/Flash) + `rng_before/after`
  в `category_select`/`program_select` + `rng` в `weighted_list`.
- Сборка `/W4 /WX` чисто; SHA-256 ASI `8ef954dac18a822e6d695d0acfd31695a13d94230e7418d751e76c9ef8600a85`;
  бэкап v0.5.1 — `work/session60/backup/konchelga_runtime_hooks-v0.5.1.asi`.
- Гейт `prerun_verify.py` (exe + hooks v0.5.2 + music v0.26.0): **PASS** — 16/16 prologue, `arity_errors=[]`,
  TL entries row 9437/9433 → class-15, class-14 142, eligible_slots 15 (`prerun-report.json`).

## Сценарий прогона 20 (≤ 4 минуты; радиоколесо можно открывать для выбора, потом не трогать)
1. Запуск → мир → сесть в машину. 2. Колесо → POSHLAYA MOLLY → закрыть колесо. 3. **90 с ничего не трогать**
(слушать: звук есть? наш трек или стоковый?). 4. Колесо → Flash FM, 20 с (контроль). 5. Колесо → обратно
POSHLAYA MOLLY, 60 с. 6. Выйти из машины, 15 с рядом, сесть обратно. 7. Закрыть игру. Отчёт: слышал/нет по шагам.
