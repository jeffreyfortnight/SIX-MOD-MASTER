# KONCHELGA FM / POSHLAYA MOLLY — Round 13: отчёт по контрольному прогону

Дата: 19.12.2026. Конвенция: проверено запуском / проверено офлайн / гипотеза.
Игра READ-ONLY; стоковые станции, расписание, WASAPI не трогались.

## 0. Коротко

1. **Патч и ТЗ интегрированы:** `sound-set.patch` применён к коммиту `2529635…`, тесты 7/7 OK,
   `build_ab.py` собрал A и B, хеши совпали с `OFFLINE.txt` (A `ea3a75dc…`, B `9c88d107…`,
   sounds `71a940ca…`). Доказательства: `evidence/sound-set-ab13.json`, `source.diff`.
2. **B (v0.12.0) установлен** патченным CLI: `mod list` 0.12.0, `mod check` 0 ошибок, `verify --deep`
   0 проблем; извлечённый из слоя music = `9c88d107…` (11031539 Б), sounds `71a940ca…`, остальное без
   изменений. TOC заново: пак `0x6A556F000` (7213184 Б), AWC rel `0x1000` (2879616 Б) и `0x2C1000`
   (4325504 Б).
3. **Прогон 1 из 1 (N=1): регресс UI — наша станция исчезла из радиоколеса** (нет ни слота, ни
   иконки, ни названия; только стоковые). Звук оценить не удалось.
4. **Причина найдена офлайн (проверено по логам/данным):** прошитый в probe DLL ID реестра
   `STATION_LIST_ID = 0x00217FAE` (`0x200000 | 98222`) был верен для A (v0.11.0), где external-row
   станции = 98222. B добавляет одну external-строку (class-2 set), и строки сдвигаются:
   B: 98221 = `0x4A69CA61` (set), 98222 = `0x0F1BFFD1` (class-17 tracklist), **98223 = `0xEC536D31`
   (class-16 station)**. Правильный ID для B — `0x00217FAF`. Probe добавил старый `0x00217FAE`, который
   в B указывает на class-17 tracklist, а не на class-16 станцию. `InitStations` создал 141 станцию
   (наша отсутствует в менеджере), поэтому колесо показало только стоковые. **Это регресс ID пробы, а
   не отказ движка от class-2 sound-set; эксперимент B в игре фактически не проверен.**
5. **Откат на A (v0.11.0) выполнен** тем же патченным CLI; `mod list` 0.11.0, music `ea3a75dc…`
   (11031507 Б), sounds `71a940ca…`, `radiostationmetadata.zmt` 2416 Б `bf5482c6…`, пакет равен
   бэкапу v0.11.0, `verify --deep` 0 проблем. Второй эксперимент без согласования не запускался.

## 1. Таблица A/B

| | A (v0.11.0, direct-track) | B (v0.12.0, class-2 sound-set) |
|---|---|---|
| music_common sha256 | `ea3a75dca3ce19ffb2aaecfd2427ca44daf46ebba085524597821387a8976a14` | `9c88d10750bf0ff81a1d89e4773c70b61cb4951d89c83a9b5614fd9009a03497` |
| music size | 11031507 | 11031539 |
| sounds_common | `71a940ca…440fa6ad` | `71a940ca…440fa6ad` (без изменений) |
| граф | class-16 → class-17 (2 трека напрямую) | class-16 → class-17 (76 Б, `+0x48=0`) → `+0x44` class-2 `0x4A69CA61` (20 Б, 2 ссылки kind 4 на class-15) |
| external rows (хвост) | 98221 tracklist, 98222 station | 98221 set, 98222 tracklist, 98223 station |
| ID реестра (факт) | `0x00217FAE` (row 98222) | правильный `0x00217FAF` (row 98223); probe добавил `0x00217FAE` |
| установлен/проверен | да; `mod check` 0, `verify --deep` 0 | да; `mod check` 0, `verify --deep` 0 |
| прогон в игре | сессия 32: станция в колесе, class-13 t=34–70 с, class-208 нет, AWC 0, звука нет | регресс: `m_TotalStations=141`, `konchelga_station=false`, UI[24] в UI-таблице есть, но станции нет в менеджере; колесо — только стоковые |
| звук | нет | не оценивался (станция не выбирается) |
| откат | — | выполнен на A, хеши и `mod list` 0.11.0 сверены |

## 2. Прогон 1 из 1 (Round 13) — детали

- Владелец: игра загрузилась, **стоковое радио в полном порядке**; наше радио исчезло из списка —
  нет ни иконки, ни названия, ни слота; звук оценить не смог.
- `konchelga-probe.log` (pid 20596):
  - `list patch: OK appended ID=0x00217fae at index 141; count 141 -> 142`;
  - `post#1: m_TotalStations=141 m_NumWheelStations=22 … m_UIStations.m_Count=25`;
  - `station_slots_valid=141/141 konchelga_station=false visible_stations=22 max_visible_wheel_pos=23000`;
  - `UI[24] station_hash=0xec536d31 label_hash=0xec536d31 icon=0x0f1bd6be66f3a428 match=true`,
    `ui_item_konchelga=present index=24`, `GetRadioStationUiData(0xEC536D31) returned_hash=0xec536d31`;
  - `INITIAL ours: station not found in manager`.
- `vicerpf_mods.log`: 4 чтения в диапазоне пака — только TOC rel `0x0` (`+0x1000`); данных AWC — 0.
- `konchelga_c208_hook.log`: 160 событий (A 82, B 78), caller RVA только `0x11742e7`/`0x807c71`,
  подсказок `class16` — 0; привязанных к нашей станции вызовов нет (станции нет в менеджере).
- `launcher.log`: fps 34.0–60.1 (последний замер 39.0), трейсер VISE выключен.
- `vise.log`: `loaded plugin 'konchelga_c208_hook.asi'`, `loaded=1, failed=0`.

## 3. Причина регресса и доказательство

`native/probe/konchelga_diag.rs:1418` и `konchelga_stream_diag.rs:1480`:
`assert_eq!(STATION_LIST_ID, 0x0021_7fae);` — константа `0x00200000 | 98222`.

A (v0.11.0): external rows хвост — 98221 `0x0F1BFFD1` (tracklist), 98222 `0xEC536D31` (station) →
ID `0x00217FAE` указывает на станцию.

B: `native_author.py` добавляет class-2 set и его external-row в порядке сборки:
98218 `0x29C9079D` (track1), 98219 `0x8F405242` (track2), 98220 `0x2BE42A81` (category),
98221 `0x4A69CA61` (set), 98222 `0x0F1BFFD1` (tracklist), **98223 `0xEC536D31` (station)**.
Старый ID `0x00217FAE` = row 98222 = tracklist (class-17), поэтому `InitStations` пропустил нашу
строку (создано 141 станция вместо 142), менеджер не содержит нашу станцию, колесо пустое; UI-таблица
при этом ещё содержит `UI[24]` с нашим хешем/иконкой, но колесо рисует станции из менеджера.

Вывод: **class-2 sound-set граф не был проверен движком**; прогон нужно повторить с исправленной
пробой (ID `0x00217FAF` для B или динамическое чтение строки станции) либо собрать B так, чтобы
корневая строка станции осталась 98222. ТЗ запрещает второй эксперимент без согласования — он не
запускался.

## 4. Откат

- Команда: `work/vicerpf-src/target/release/vicerpf.exe --exe <game.exe> --layer vodka mod install
  <game> work/session33/backup/konchelga-native-v11-package --mods C:\unreal_project\VODKA\mods`.
- Результат: `mod list` → `1 Konchelga FM native demo 0.11.0 (game 1.0.2.1, 20 files)`; пакет
  байт-в-байт равен бэкапу v0.11.0; извлечено из слоя: music `ea3a75dc…` (11031507 Б), sounds
  `71a940ca…`, `radiostationmetadata.zmt` 2416 Б `bf5482c6…`; `verify --deep` 0 проблем
  (audio 105/7286, data 42/23075, ttdb 0). Логи: `logs/rollback/`.

## 5. Что дальше (по согласованию с владельцем)

1. Исправить ID реестра: либо probe DLL с `STATION_LIST_ID = 0x00217FAF` для B (или динамическим
   вычислением `0x200000 | external_row` станции), либо пересобрать B с порядком external-строк, где
   корневая строка станции остаётся 98222. Предпочтительно — динамический ID в пробе, чтобы будущие
   изменения графа не ломали регистрацию.
2. Один новый номерной прогон по тому же сценарию (Flash FM 20 с → наша 45 с → Flash FM 20 с).
3. Сравнить привязанные к станции class-208 (`+0x030/+0x038`), class-13 (`+0x1A8`), чтения внутри
   диапазонов AWC и слышимость.

## 6. Состав round13

- `TZ.md`, `OFFLINE.txt`, `sound-set.patch`, `EXPERIMENT_PLAN.md`, `source.diff`.
- `evidence/sound-set-ab13.json` — офлайн A/B и установка B; `evidence/run-result.json` — прогон,
  регресс, причина, откат.
- `logs/run1/` — `launcher.log`, `konchelga-probe.log`, `vicerpf_mods.log`, `vise.log`, `vise.ini`,
  `konchelga_c208_hook.log`; `logs/rollback/` — установка B, `mod check`, `verify --deep`, откат A,
  `mod list`.
- VISE-бинарники и игровые файлы не коммитятся.

## 7. Commit confirmation
Bundle commit: `ad1ee0774ca5df5ac37746fbce83e4283c18409d`
(Follow-up commits after the bundle commit refresh only this line and `MANIFEST.sha256.tsv`.)
