# dbg-TL1 — отладочный стейджинг run52 (сессия 104, шаг 6)

Статус: **инструментация, НЕ фикс и НЕ v0.41.0** (D45). Игра в сессии 104 не
запускалась; стейджинг собран офлайн, обратимость — обычным `session.py prepare`
на исходный v0.40.0 staging. Данные игры в git не коммитятся (`work/` — рабочая зона).

Метки: **прочитано в файле** / **проверено сборкой и read-back** / **гипотеза**.

## 1. Фактическое состояние установленной v0.40.0 (прочитано в файле)

Источник: `work/session92/staging-v0.40.0` (не изменялся; `vicerpf-mod.json`
version `0.40.0`, SHA-256 `5328aa2f7eda2aa4dcf43cc2f9489838410ac9b998b69d17f4b1d6589acc7ff2`).
Ресурс метаданных музыки:
`audio.rpf/core.metadata.rpf/721304c4e3b39fd6`, schema 86, 11 032 336 Б,
SHA-256 `80ec42d3d073beac6f7345afa4a4f320d815b99895abb305d021ea1526553856`
(объектов 86 726, ext-строк 98 223, relocation-записей 599 080).

- **Наша станция** `0xEC536D31` (class 16, data-offset `0x6D11BC`, размер `0x198`);
  поле `+0x40` — relocation на ext-строку **98221** → TL `0x0F1BFFD1` (kind 4).
- **Наш TL** `0x0F1BFFD1` (class 17, data-offset `0x6D1043`, file-offset `0x6D104B`,
  размер объекта `0xC8`; активный direct-array: `byte1=0x04`, `+0x44=0xFFFFFFFF`,
  `+0x48 count=2`, строки `+0x4C..+0x54`):
  - entry 0: ext-строка **98219** → `(0x29C9079D, 4)` → class-15 наш трек **`0x29C9079D`**
    (data-offset `0x6D101B`, 20 Б) — наш трек;
  - entry 1: ext-строка **9437** → `(0x3FDE28E0, 4)` → class-15 стоковый трек **2 PHONES**
    **`0x3FDE28E0`** (data-offset `0x5F1B00`, 20 Б).
- Обе строки TL имеют relocation-записи (file-offset `0x6D1097` и `0x6D109B`).
  Ext-строка 9437 общая для стоковых ссылок — она **не удаляется** из ext-таблицы,
  убирается только ссылка из TL **нашей** станции.

## 2. Единственная переменная dbg-TL1 (проверено сборкой и read-back)

Сборка: `python mods/konchelga_radio/tools/build_dbg_tl1.py` (по умолчанию
`--src work/session92/staging-v0.40.0 --dst work/session104/staging-dbg-TL1`).

Изменения в ресурсе музыки (и только они):

| Что | Было | Стало |
|---|---|---|
| `TL 0x0F1BFFD1 +0x48` (file `0x6D1093`) count | `2` | `1` |
| `TL +0x50` (file `0x6D109B`) row 1 | `9437` (2 PHONES) | `0` |
| ext_rel запись № 599024 (file `0xA85630`, значение `0x6D109B`) | есть | удалена |
| ext_rel count (file `0x83C66C`) | `599080` | `599079` |
| размер файла музыки | `11032336` Б | `11032332` Б (-4 Б) |

Больше в ресурсе не изменено ничего: data-объекты (кроме 8 байт TL: count + row1),
object index, pre-index таблицы, ext-таблица — байт-в-байт как в v0.40.0; сдвиг
хвоста только за счёт удалённых 4 байт relocation-таблицы; значения всех остальных
relocation-записей не менялись (data-offset'ы объектов не сдвигались).

Итог: **единственная music-entry нашей станции = наш трек** `0x29C9079D`
(entry 0, ext row 98219); строка 2 PHONES из TL нашей станции удалена (count=1,
row1=0, relocation снят). **Стоковые станции и их TL не тронуты** — read-back
подтвердил побайтовое равенство всех объектов, кроме нашего TL, и неизменность
object index/ext-таблицы. Ext-строка 9437 и объект трека 2 PHONES остаются в
ресурсе для стоковых станций.

Манифест `vicerpf-mod.json`: изменено только `description` (пометка `dbg-TL1`,
debug instrumentation, NOT a fix); `version` остался `0.40.0`. Изменённые файлы
стейджинга ровно два: `audio.rpf/core.metadata.rpf/721304c4e3b39fd6` и
`vicerpf-mod.json`; остальные 20 файлов (включая `audio.rpf` с AWC, `data.rpf`,
`data/`, sounds, BankSizes, конфиг) — байт-в-байт как в v0.40.0.

- Новый SHA-256 музыки: `395982c0dfc8e1f0a475eb2a2af8527bde97983635b255a51dcb47f32ca53e72`.
- После установки dbg-TL1 (`session.py prepare`, шаг 7) пересобранный слой `VODKA\mods\rpf\audio.rpf`
  имеет SHA-256 `c7d2151055719983cb111158446da003caa24c50d10a726533477c6810285d19` (это
  ожидаемо: dbg-TL1 — отдельный стейджинг, слой отличается от v0.40.0 ровно одной переменной —
  метаданными музыки; AWC/BankSizes/кодек не трогаются). Исходный слой v0.40.0
  (`audio.rpf` SHA `4ba237434535fd8667058be08e1ceef69d2f62acd37a3d73f439279014ea01c4`)
  восстанавливается обычным стейджингом `work/session92/staging-v0.40.0`.
- Отчёт сборки: `work/session104/gates/dbg_tl1_build.json`
  (`status=STAGED_ONLY`, `readback=PASS`, `tree_readback=PASS`, `source_unchanged=PASS`).

## 3. Зачем (гипотеза инструментации, не доказательство)

При одной music-entry планировщик выбирает наш трек **каждый цикл** → больше
целевых стартов голоса/деки за запуск (≈ «трек → тишина → повтор»), поэтому чаще
наблюдаются и A1 (кольцо/подача), и A2 (`state 3→4→5`). Это не меняет причину
A1/A2 и не является исправлением; контроль — стоковые станции (например Flash FM)
и стоковые реклама/перебивки нашей станции, которые остаются в стоке.

## 4. Гейты (проверено запуском инструментов офлайн)

- Read-back сборщика (включая проверку, что изменились ровно count, row1 и одна
  запись relocation): **PASS**; исходный v0.40.0 staging после сборки не изменён.
- `prerun_verify.py --profile dbg-tl1 --music work/session104/staging-dbg-TL1/audio.rpf/core.metadata.rpf/721304c4e3b39fd6`
  → **PASS** (`work/session104/gates/prerun_dbg_tl1.json`):
  - TL: `byte1=0x04`, eligible, `count=1`, `+0x44=0xffffffff`,
    entries `[{row:98219, hash:0x29c9079d, class:15}]`,
    `row1_value=0x00000000`, `row1_relocated=false`;
  - RTT/chain-проверки те же, что у v0.37/v0.40 (RTT key `0x03EB`, leaf
    `0x3A80D69F` → container `0x4309E344`, wave `0xD7082B91`, duration `196341` мс);
  - хуки: 21/21 прологов и arity **PASS**, `voice_start` 1 арг, калибровка
    `stream_ready=8` OK, `arity_errors=[]`.
- Негативная проверка: тот же dbg-TL1 с обычным `--profile v37` → **FAIL**
  (`tl_count_expected_2=1`, `tl_rows_expected_98219_9437`, `tl_entry_hashes_unexpected`;
  `work/session104/gates/prerun_dbg_tl1_negative_v37.json`). Исходный v0.40.0 с
  `--profile v37` по-прежнему **PASS** (`prerun_v37_recheck.json`) — обычный гейт не ослаблен.
- `arity_check.py --hooks mods/konchelga_radio/vise/konchelga_runtime_hooks.c`
  → 21/21 PASS (`work/session104/gates/hook_arity_callsites.json`).

## 5. Обратимость и границы

- Исходный `work/session92/staging-v0.40.0` остаётся нетронутым; dbg-TL1 —
  отдельная копия `work/session104/staging-dbg-TL1` (одна переменная, debug only).
  Для run52 dbg-TL1 установлен `session.py prepare --closed --id 104` → READY
  (`work/session104/session.json`; см. `PROTOCOL.md`), пересобранный `audio.rpf` SHA
  `c7d21510…5d19`.
- Откат: `session.py prepare --closed --id <NN> --staging work/session92/staging-v0.40.0`
  (обычный стейджинг, вернёт `audio.rpf` SHA `4ba23743…01c4`); `session.py finish --closed`
  выключает пробу/хуки и сверяет SHA слоя.
- Не коммитить `work/session104/staging-dbg-TL1` и отчёты `work/` в git; в репозитории
  только сборщик `tools/build_dbg_tl1.py` и этот рецепт.
- dbg-TL1 сам по себе **не доказывает** A1/A2; выводы — только по протоколу
  `evidence/run52/PROTOCOL.md` после запусков владельца.
