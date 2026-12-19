# Прогон 16 — установка (сессия 52): данные v0.25.0 + хуки v0.4.1

## Данные: «Konchelga FM native demo» v0.25.0 (20 файлов)

- Собрано `tools/build_v0250.py` из `work/konchelga-native/staging-v0.24.0` →
  `work/konchelga-native/staging-v0.25.0` (отчёт `evidence/build-v0250.json`).
- Изменены **только** 19 ссылок слотов и 10 пар категорий нашего class-16 (`0xec536d31`):
  - слоты 0–4, 12, 13 → наш TL `0x0f1bffd1` (7 музыкальных слотов, как у Flash FM);
  - слоты 5–11, 14–18 → 12 стоковых TL Flash FM (`0xfd40959f`, `0xd96ffb9d`, `0x03988039`,
    `0x552339ea`, `0x37aa8946`, `0xb615c84e`, `0xe3e4c682`, `0x6a034479`, `0x51b63100`,
    `0x42d14038`, `0xf16bfe18`, `0x1a2e0c1d`);
  - пары 0–9 → исходные пары Flash FM (музыка, advert `0x949f37d0`, `0x68dcf72c`, `0xaca2a0c4`,
    `0xf2e0deb8`, `0x2bcbae7c`, `0x56f6ab6f`, `0x6b540834`, `0xef7ff3e4`, `0x4888d0ab`).
- Без изменений: наш TL (`byte1=0x04`, 2 трека), class-14 (142), class-30 `0x230acf1d`, sounds
  `970dcf47…`, BankSizes `954192de…`, AWC-пак `a6a8f4ee…`, тексты, иконка; все прочие объекты
  music — байт-в-байт как в v0.24.0 (read-back PASS).
- Music: `85c45bc421835d4cf0d3bcc58631672acee90af9a41f6d30941284d29a985439` (11 032 336 Б).
- `vicerpf mod check`: 20 файлов, 0 ошибок, 2 ожидаемых warning (`mod-check-v0250.txt`).
- Установка патченным CLI (`--layer vodka`): `mod-list-v0250.txt` → `0.25.0 (20 files)`;
  развёрнутый `audio.rpf/core.metadata.rpf/721304c4e3b39fd6` совпадает с staging по SHA-256
  (`85c45bc4…`); `audio.rpf` 28 550 963 488 Б, `data.rpf` 486 041 072 Б (19.12 21:22).
- `verify --deep` установленных `audio.rpf` / `data.rpf` — `verify-deep-*-v0250.txt`.
- Откат: `work/konchelga-native/staging-v0.24.0` (переустановка тем же CLI).

## Хуки: `konchelga_runtime_hooks.asi` v0.4.1

- 12 read-only хуков (11 из v0.4.0 + `track_select 0x1140970`: `(station, out, category, entries)`,
  пишет только для нашей станции и Flash FM, с троттлингом).
- Производительность: лог держится открытым (буферизация 64 КБ, `fflush` раз в 500 мс),
  `category_avail` пишется только при изменении ответа `(station, category)` или раз в 3 с
  (в прогоне 15 он дал 5 862 строки без троттлинга и 797 hitch-предупреждений).
- Сборка MSVC `/W4 /WX` без предупреждений; SHA-256 ASI
  `10bbed062f8b0f54873d89ae2793970af50b7e477469f72607d87506c442c9fe` (`hooks-sha256.txt`,
  совпадает в `work/build/hooks` и `VODKA\plugins`). Копия v0.4.0 —
  `work/session52/backup/konchelga_runtime_hooks-v0.4.0.asi`.
- Гейт `prerun_verify.py` (exe + hooks .c v0.4.1 + music v0.25.0): **PASS** — 12/12 prologue
  match, `arity_errors=[]`, class-14 142, class-30 на месте, TL `byte1=0x04` count 2,
  `eligible_slots=15` (`prerun-report.json`).
- Логи прогона 15 убраны из VODKA в `work/session52/vodka-logs-backup/`; новые логи игра
  создаст заново.
- `konchelga_c208_hook.asi` v0.1.0 и проба `konchelga_probe.dll` — без изменений.
