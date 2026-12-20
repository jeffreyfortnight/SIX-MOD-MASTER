# Native radio evidence index

## Сессия 26 — v0.8.0 (проверено офлайн)

- `station-body-fix.json` — независимая перепроверка `music_v07` и полные тела шаблонов.
  Подтверждено: 494 class-17 (`493 × 0x0A00`, naive `1 × 0`), 144 class-16
  (единственная с `+0x14=0` — наша `0xEC536D31`), общие объекты `0x52286504`
  (class-21), `0x3A273640` (class-30), `0xC76F5BDA` (kind-32, только external row),
  `0xDA766FFD` (class-22).
- Writer `native_author.py`: class-16 `+0x10 = -2.0`, общие external-строки переиспользуются
  по hash (новых дублей нет), `+0x1C..+0x2C = 0xFFFFFFFF`; class-17 `+0x10 = 0x0A00`.
- Base (не менялся): `music_common.dat86.rel` SHA-256
  `2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08`;
  `sounds_common.dat166.rel` SHA-256
  `6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d`.
- Новый `music_common` (v0.8.0) SHA-256
  `2d65cf224697f0bbef4f1b8dfba16b696175eaf831a2ca925798fbb6d403b5f3`, 11 031 475 Б, +7 объектов.
- `sounds_common` не изменился: SHA-256
  `85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac`, 15 574 545 Б, +4 объекта.
- `native_author.py build` + `readback` — PASS; стоковые объекты байт-в-байт на своих смещениях.
  Тесты `test_native_author.py` — 6/6 OK.
- Мод v0.8.0 установлен; `music_common` внутри установленного `audio.rpf` совпадает с хешем выше.
  `mod check` — 20 файлов, 0 ошибок, 2 ожидаемых warning; `verify --deep` — `audio.rpf`
  105 архивов / 7286 записей / 0 проблем, `data.rpf` 42 архива / 23075 записей / 0 проблем,
  `ttdb_ui.ttpf` 0 проблем.

Контрольный запуск владельцем 18.12.2026: **проверено запуском — звука нет** (имя и иконка на месте,
стоковые станции играют). Логи — `external-native-radio/round6/logs/`.

## Сессия 27 — v0.9.0 (проверено офлайн и запуском)

- `stock-radio-sound-template.json`: полная цепочка Flash FM до AWC; измеренная header-форма class-8
  `08 0B 00 01 02`, duration `+0x0F`, `0C 01` + sref-индекс `+0x15`; class-12 21 Б с container/wave sref.
- `schedule-linkage.json`: 0 совпадений хешей расписания со звуковыми hash_a/hash_b; строка
  расписания **не добавлена**.
- `EXPERIMENT_PLAN.md`: ровно N=1 прогон, только граф звука; откат — v0.8.0.
- Новый `sounds_common` SHA-256 `71a940cad34d79e9605d36dad7fa42723ca1c8c771c5cecf6c6ef663440fa6ad`;
  `music_common` не менялся. Тесты 6/6, readback PASS, стоки байт-в-байт, mod check 0 ошибок,
  verify --deep 0 проблем.
- Прогон 1 из 1: **проверено запуском — тишина**. В логе только чтения `0x6A556F000` (rel `0x9000`),
  чтений AWC за пределами заголовка (rel > `0xA000`) — 0. Логи — `external-native-radio/round7/logs/`.
  Прогон 2 не запрашивался; стоки/расписания/WASAPI не трогались.

## Сессия 28 — read-only диагностика (один прогон)
- `radio-tuning-surfaces.json`: 7 ZMT-поверхностей, станционные хеши только в `radiostationmetadata`;
  `_0x6098A50E`/`_0xA734530E` — имена полей, не хеши станций. Офлайн.
- `schedule-linkage.json`: добавлен `session28_hypothesis_checks` (27 групп кандидатов, только WWFM).
- `static-signature-check.json`: Capstone не нашёл vtable в `audRadioStation`; хук не ставился.
- `playback-gate-diagnosis.json`: **проверено запуском** — playlist/счётчики работают, но class-208
  stream/voice-объекты на `+0x030/+0x038` не создаются и данные AWC не читаются. Гейт локализован
  после выбора трека; точный отказ-вызов — гипотеза. Логи — `external-native-radio/round8/logs/`.

## Сессия 30 — захват состояния и офлайн-диагноз (без фиксов)

- `current-state.json` — снятое «как есть»: мод v0.9.0 (20 файлов), 21/21 файлов пакета == эталон
  v0.9.0, deployed-хеши, DLL (`konchelga_probe.dll` `e5c32e33…c13c`), `mods.ini`/`stations.ini`,
  логи и их sha256, раскладка пака (`0x6A556F000`, AWC rel `0x1000`/`0x2C1000`).
- `install-layout-compare.json` — установка байт-в-байт == v0.9.0; раскладка не менялась;
  исправление «базы 0x6A5566000» → реальный offset `0x6A556F000`; инвентарь персистентных кэшей
  (`VODKA\cache\dstorage` 11.5 ГБ, entries 80250→80252→80252→80255; saves 20:29) — гипотеза.
- `sref-name-hash-convention.json` — у стоковых name-хешей нет sref-строк/объектов; строки
  177187/177188 → `0xB301223E`/`0x20E07DFF`; v0.9.0 добавила 4 строки без объектов, v0.10.0 — 2
  листовых и корректные ссылки. Проверено офлайн на base/v09/v10.
- `banksizes-compare.json` — обе наши записи стоковой формы (24 Б, flags 0x800, group 0x2df83b87,
  kind 2, size=size2=размер AWC); отличий нет.
- `pack-region-reads-current.json` — по реальной раскладке: s27/s28 — 4 чтения заголовка пака
  `0x6A556F000`, AWC-данных 0; s29/s30 — 0 чтений внутри пака (оговорка про DirectStorage).
- `station-dumps-analysis.json` — разбор всех трёх запусков: s28 (v0.9.0, UI ок), s29 (v0.10.0,
  UI сломан), s30 (v0.9.0 после отката, UI сломан); class-208 у нас нет, class-13 на `+0x1A8`
  транзиентно, регион `+0x040..+0x330`.
- `stream-open-target.json` — офлайн-реверс vtable class-208 (RVA 0x61DA2D0), сигнатура stream-open
  не найдена, хук не ставился; fallback — playlist-дампы (прогон N=1 в сессии 30).
- Пакет `external-native-radio/round10/` — отчёт, логи, evidence, ресурсы, аудио, инструменты.

## Сессия 30, дополнение — причина регресса UI

- `ui-regression-root-cause.json` — чистый кэш не помог (гипотеза кэша опровергнута); причина:
  установка v0.10.0 и откат в сессии 29 сделаны релизным `vicerpf 0.4.0` без `.patch.json` →
  `radiostationmetadata.zmt` остался базовым (1808 Б, 24 строки). Переустановка v0.9.0 патченным
  CLI дала 2416 Б, 25 записей, `0xEC536D31`; `verify --deep` 0 проблем.

## Сессия 35 — Round 14, кандидат C (v0.13.0): офлайн-сборка и установка

- `build-c-offline.json` — офлайн-сборка C (`build_c.py`): music `9c88d107…09a03497` (11031539 Б,
  тот же, что B), sounds `d38c1444…4593be3fbe` (15574603 Б), `byte_identical=true`, readback PASS;
  diff sounds C vs B/v0.9 (стоковые общие class-17 definition-строки 177187 `0xb301223e` / 177188
  `0x20e07dff`, +2 sref-строки вместо +6); пакет v0.13.0, установка и проверки; контекст — прогон B
  с исправленной пробой `0x00217FAF` (142 станции, class-13, без class-208, 0 чтений AWC, откат 00:37).
- `SESSION35_CANDIDATE_C.md` — план одного контрольного прогона C и откат на v0.11.0.
- `run-c/` — **логи прогона C (19.12, 01:46–01:48):** `konchelga-probe.log`, `vicerpf_mods.log`,
  `konchelga_c208_hook.log`, `vise.log`, `launcher.log`, `vise.ini`, `mods.json`,
  `run-c-summary.json`, `install/`. Итог: регистрация и class-13 на `+0x1A8` (t=34–58 с) есть,
  class-208 на `+0x030/+0x038` нет, чтений AWC 0 (только 4 чтения TOC) — тот же гейт, что у B.
- `session36-c-run-result.json`, `NEXT_DIAGNOSTIC.md`, `refactor-audit.json` — итог сессии 36 и
  план read-only диагностики (+0x018, +0x358, stream-open hook).
- `probe-id-b13.json` / `probe-dynamic-id.json` — проба `STATION_LIST_ID` для B (сессия 34).

## Сессия 42 — прогон 8 (v0.18.0) и статический RE

- `SESSION42_RESEARCH.md` — полный отчёт исследований сессии 42:
  - **прогон 8 (проверено запуском):** станция зарегистрирована (`RegisterRadioList #1`
    141→142, `m_TotalStations=142`, index 22, `NameHash=0xec536d31`, `flags=0xaaaaa000`),
    class-208 на `+0x030` почти непрерывен `t=16..374 с`, но категория `+0x378` —
    advert `0x949f37d0` / identfromads `0xef7ff3e4` / `0x56f6ab6f` (музыка `0x2be42a81`
    не выбиралась); хешей нашего треклиста/треков в телеметрии 0. Контроль Flash FM играл
    стоковую музыку. Логи — `run8/run/` (первый сегмент; `launcher.log`, `konchelga-probe.log`,
    `konchelga_c208_hook.log`), установка — `run8/setup/`.
  - **статический RE:** class-16/парсер `0xf3d620` (выравнивание mod4==0), все 19 слотов
    Flash FM, путь `0x1dff140` → `0x242ea80` (class-14 списки → runtime-станции и
    регистрация TL через `0x14d88e0`/`0x14d8ab0`, бит активности = `byte1&3==1`),
    выбор категории `0x1cb250`/`0x1cb460`/`0x1cb630` + class-30 `0x230acf1d` и
    default program `0x43623a0f`, обход треклиста `0x1d29560`/`0x245f090`,
    `0xf3d4f0`/`0x133af30` (частично).
  - **ключевое наблюдение:** class-14 объект `0x14da885c` (572 Б, count 141) в base и v0.18
    идентичен и **не содержит** нашу class-16 `0xec536d31` → главный подозреваемый:
    wrapper'ы нашей станции не получают наш TL; плюс гипотеза выбора стартовой категории
    из default program при нулевых флагах.
  - **отвергнуто/уточнено:** сырой `+0x08=0xb2` — no-op (ref резолвится через ext row 178);
    глобальная карта wrapper'ов `0x133a950` — только news; `radioschedule.zmt` не нужен;
    class-16 v0.18 = 392 Б ядро + 16 Б нулевого паддинга; TL = 84 Б ядро + 100 Б старый
    дескриптор + 16 Б нулей.
- `run8-result.json` — отчёт прогона 8, добавлен блок `run8_observed`.
- `work/session42/` — дизассемблеры `dis_*.asm` (~84 файла), `objects_dump.txt`,
  `cond_dump.txt`, `flash-slots-base.txt`, `class23_and_c16.txt` (вне git, как `work/`).

## Сессия 43 — class-14 регистрация + только наша музыка (v0.19.0)

- `SESSION43_PLAN.md` — принятая поправка: литеральная правка `+0x08=0xb2` — no-op
  (это индекс строки релокации; наш row 98218 уже резолвится в music); TZ3 — data-only
  добавление нашей class-16 в class-14 `0x14da885c` (141→142, 572→576 Б, `+0x23C`,
  релокация); TZ2 — все 19 слотов → наш TL, все 10 пар → music, class-30 ref снят
  (ветка `0x1cb2e3 → 0x1cb3f8` возвращает music). Граница доказательностей и откат — там же.
- `run9-result.json` — **прогон 9 провален по звуку**: владелец подтвердил тишину, стоковое радио
  работает. Регистрация 142/наша станция подтверждена, но class-208/`+0x378`/наш TL отсутствуют;
  подробности и подозреваемые — `run9/ANALYSIS.md`. `run9/RUN9_INSTRUCTIONS.md` — исходная инструкция.
- `run9/setup/` — `install-v019.log`, `mod-check-v019.txt`, `mod-list-v019.txt`,
  `verify-deep-v019.txt`, `v0.19.0-patch-report.json`, `probe-sha256.txt`,
  `VERIFICATION.md`. Проверки до запуска; логи VODKA тогда были очищены.
- `run9/run/` — фактические логи прогона 9 (`konchelga-probe.log`, `launcher.log`,
  sha256 и разбор в `run9/ANALYSIS.md`).
- `NEXT_STEP_PLUS08.md`, `NEXT_STEP_ALL_SLOTS.md`, `tracklist-plus08-fix.json`
  помечены как частично/superseded сессией 43.

## Сессия 44 — v0.20.0: откат только class-30 + обязательные хуки

- `SESSION44_PLAN.md` — v0.20.0 = v0.19.0 с единственным откатом class-30 (`+0x18 = 0x230acf1d`
  + релокация); всё остальное сохранено. Дерево решений и дисциплина «одна переменная за прогон».
- `run10-result.json` — статус «установлено, ждёт прогон 10», хеши, список семи обязательных
  хуков и ожидаемые признаки. `run10/RUN10_INSTRUCTIONS.md` — что скопировать в `run10/run/`.
- `run10/setup/` — `install-v020.log`, `mod-check-v020.txt`, `mod-list-v020.txt`,
  `verify-deep-v020.txt`, `v0.20.0-patch-report.json`, `hooks-sha256.txt`, `VERIFICATION.md`.
- Исходник хуков — `../vise/konchelga_runtime_hooks.c` (VISE `register_hook`, 7 RVA,
  read-only, expected prologue 16 Б); лог прогона будет `VODKA\konchelga_runtime_hooks.log`.
- **Прогон 10 провален:** владелец подтвердил тишину, стоковое радио работает; class-208 снова 0.
  5 из 7 хуков не зарегистрировались из-за незаполненных до 16 Б expected-массивов; разбор и
  логи — `run10/ANALYSIS.md`, `run10-result.json`, `run10/run/` (probe, launcher, hook-логи, vise).

## Сессия 45 — обязательный pre-run gate

- `hooks-audit.json` и `PRERUN_GATE.md` — независимый аудит: короткие prologue-массивы,
  потеря `rdx` в `detour0`, чтение u8 как u32, нулевые вызовы `0x242ea80`, неверный первый
  аргумент `0x1d29560`. Программа `prerun_verify.py` проверяет реальные байты exe, arity и data build.
- `SESSION45_PLAN.md` — исправления и статус: Step 1 PASS, Step 2 pending, Step 3 не запрашивается.
- `run11-result.json`, `run11/GATE_INSTRUCTIONS.md`, `run11/setup/` — v0.21.0, данные v0.20.0
  без изменений, хуки v0.2.0 `bb78acff…8c305e`, `prerun-report.json` с `PASS=true`.
- Прослушивание владельца **не запрашивается**, пока gate-запуск не покажет 7/7 `ok(0)` и
  реальные строки `class14_walk`.

## Сессия 46 — прогон 11: хуки 7/7, TL в wrapper'е, станция не активируется

- `run11/ANALYSIS.md` — разбор прогона 11 (v0.21.0, 87 с, 08:04–08:06 локально):
  все 7 хуков `ok(0)`, данные дали 6 из 7; `0x242ea80` — 0 вызовов (объяснено: `InitStations`
  регистрирует wrapper'ы через соседнюю `0x242ecb0`, `0x1dff296`); наш TL `0x0f1bffd1`
  зарегистрирован в wrapper'е (`station=0xec536d31`, `byte1=0x05`, `ret=0` = дубль);
  наша станция не активируется (`+0x657=1`, `+0x378=0`, class-208/playlist = 0), контроль
  Flash FM в норме; 85 станций в фоновых заданиях, нашей нет.
- **Корневая причина (кандидат, RE + корреляция):** бит wrapper'а при `(byte1 & 3) == 1`
  означает «исключён»: `0x245f090` и `0x93560` (гейт `0x4f22990` в `0x2199c0`) item'ы с
  выставленным битом пропускают. Наш TL `byte1=0x05` → единственный item исключён → гейт
  не проходит → `0x245ddb0`/`0x1cb250` не вызываются → тишина. Поправка к SESSION42 внесена
  в начало `SESSION42_RESEARCH.md`.
- `run11-result.json` — статус прогона 11, SHA-256 логов, разбор, следующий шаг.
- `run11/run/` — логи прогона 11 (probe, runtime-hooks, c208-hook, launcher, vise,
  vicerpf_mods), `git add -f` (`.gitignore` блокирует `*.log`).
- `run9/setup/install-v019.log` — ранее пропущенный (игнорируемый) лог установки v0.19.0,
  добавлен в git задним числом.
- Дальше: v0.22.0 — одна переменная данных `byte1 0x05 → 0x04` у нашего TL; гейт
  `prerun_verify.py` переворачивает проверку (`(byte1 & 3) != 1`).
- `run12-result.json`, `run12/RUN12_INSTRUCTIONS.md`, `run12/setup/` — v0.22.0 собрана и
  установлена: `native_author.py patch-v0220` (изменён ровно 1 байт, read-back PASS; music
  `bc72a9b9…f2ffe9`), `mod check` 0 ошибок, `verify --deep` 0 проблем, music из слоя совпал;
  обновлённый `prerun_verify.py` (TL `byte1=0x04`, `eligible_slots=19`) — PASS. Хуки те же
  (7/7 в прогоне 11). Логи VODKA прогона 11 убраны в `work/session46/vodka-logs-run11-backup/`.
  Ждёт прогон 12 (владелец, 60–120 с).

## Сессия 47 — прогон 12: гейт пройден, stream не стартует; хуки v0.3.0

- `run12/ANALYSIS.md` — разбор прогона 12 (v0.22.0, ~154 с): `byte1=0x04` сработал — наш TL
  перечисляется, `category_select` = music (383 из 439 строк для `0xec536d31`), `tracklist_enum`
  count=2 ret=2 (376 строк), probe `+0x657=0`, `+0x378=0x10e015108`, `+0x020` class-32; но
  `+0x14=1` (контроль 4), `+0x028/+0x030/+0x038=0` → stream не стартует. Место отказа —
  `0x245e150` → `0x1168860` → `0x11741b0` → `0x11b0a90` → `0x11b13e0`; гипотезы: имя банка ≠ имя
  потока, либо false в `0x11b0a90`.
- `run12-result.json`, `run12/run/` — статус и логи прогона 12 (6 файлов, `-text` в .gitattributes).
- `run13-result.json`, `run13/RUN13_INSTRUCTIONS.md`, `run13/setup/` — хуки v0.3.0 (11 read-only:
  +`0x245e150 stream_pick`, `0x11b0a90 stream_setup`, `0x2199c0 station_tick`, `0x4f22990
  wrapper_gate`), ASI `9f93ee0d…838d4a`, `prerun-report.json` PASS (11/11 prologue, arity 0),
  `hooks-sha256.txt`, `VERIFICATION.md`. Данные v0.22.0 не менялись. Ждёт прогон 13 (20–30 с).

## Сессия 48 — прогон 13: диагностика потока, инцидент 1 fps; v0.24.0 (имя волны = имя банка)

- `run13/ANALYSIS.md` — разбор прогона 13 (v0.22.0 + хуки v0.3.0; два запуска): **1 fps в геймплее**
  из-за горячих хуков `0x2199c0`/`0x4f22990` (вызываются для всех 142 станций с job-потоков;
  VirtualQuery/лог на каждом вызове). Диагностика: type-1 `stream_pick` для `0xec536d31` успешен
  5 раз (`stream_setup ret=0x1`, class-32 `0x2930A3A20`; часы станции идут, треки чередуются),
  405/410 — `track=0 ret=0`; class-208 у нас не появляется (`+0x14=1`), у стока есть type 2/3
  и 3 class-208. Вывод: планировщик играет, голосовой поток не открывается; отклонение от стока —
  имя волны ≠ имя банка.
- `run13-result.json`, `run13/run/` — статус и логи прогона 13 (6 файлов, `-text`).
- `run14-result.json`, `run14/RUN14_INSTRUCTIONS.md`, `run14/setup/` — **v0.24.0**: AWC пересобраны
  с `--stream <bank>` (cid `0x17082b91`/`0x08de8da2`, размеры те же), два leaf в sounds `+0x06` →
  `0xd7082b91`/`0x08de8da2`; music/BankSizes/хеши/class-19 без изменений. Хуки **v0.3.1** (9):
  удалены `0x2199c0`/`0x4f22990`. Гейт PASS (9/9 prologue, arity 0), `mod check` 0, `verify --deep`
  0, слой сверен (music `bc72a9b9…`, sounds `970dcf47…`, AWC `015802c0…`/`1ac0205d…`). Ждёт прогон 14.

## Сессия 49 — прогон 14 (v0.24.0 + хуки v0.3.1): тишина, 1 fps устранён; актуализация

- `run14/ANALYSIS.md` — разбор прогона 14 (19.12, 07:13:49–07:16:57 UTC, ~188 с): 9/9 хуков
  `ok(0)`, меню 60 fps, геймплей ~17 fps (инцидент 1 fps прогона 13 устранён). v0.24.0 (имя волны =
  имя банка) **не помог**: `stream_pick` для `0xec536d31` — 466 строк, все type=1 (1 успех
  `t=33781`, track `0x10E6CE79B`, `out00=0.0`; 465 — `track=0 out00=-1 ret=0`); probe `+0x14=1`,
  `+0x020=0x2930a39e0` (class-32), `+0x028/+0x030/+0x038=0`, `+0x370/+0x378` music, `+0x657=0`;
  c208-hook 289 строк (150 A / 133 B) — в вектор нашей станции ничего. У стока: 75 type=1 (74
  успеха), 3 type=2 (1 успех), 6 type=3 (6 успехов).
- `run14-result.json` — статус прогона 14 (обновлён после прогона), `run14/run/` — логи (6 файлов,
  `git add -f`), `run14/RUN14_INSTRUCTIONS.md`, `run14/setup/` — установка v0.24.0.
- Удалены устаревшие материалы (269 файлов: `research/rounds/*`, `round3-result/`, `run4–7`,
  `run-c`, `run-sub`, старые JSON/скрипты); актуальные `tools/`, `vise/`, `probe/`, `templates/`,
  `assets/`, `evidence/run8–14` сохранены.

## Сессия 50 — статический RE веток тика `0x2199c0` (без запусков)

- `SESSION50_STATIC_RE.md` — полный отчёт: 4 ветки `0x245e150` (type=1 → class-32; type=2 → пул
  case 2 `0x1174840`; type=3 → пул case 3 → **class-208** `0x11746d0`); class-208 создаёт только
  ветка 4 (`0x4eddac0`); гейт веток 2/3 `0x4e66270([class16+0x1c]) >= 1` (подтверждён
  распределением type=2/3 по станциям в run 14); предикат ветки 4 требует **двух** type-1 объектов
  (`0x74630` — первый, `0x4eddcc0` — второй) и при `v != 0` — `[первый+0x3a4]==0`, `[второй+0x3a3]==0`;
  `w44=0x0101` ставится при `byte [cat+0x18]&1` (музыка `0x2be42a81` → `0x0101`, `0x68dcf72c` →
  `0x0000`); probe-дамп run 14: наш class-32 state `+0x54` 1→4→5 (69/73 — 5), handle `0x133`,
  `+0x62=0`; разбор `0x1cb250`/`0x1cb460`/`0x1cb630`/`0x1cb5a0`/`0x1cb9c0`; сток vs мы по логам.
- Вывод (гипотеза): у нас `category_select` 460/460 — только музыка → нет entry с `w44=0` → нет
  второго type-1 объекта → ветки 2/3/4 закрыты → class-208 нет → тишина. Дальше: офлайн
  `0x1cb910`/`0x1cb9c0`/class-30 `0x230acf1d`; при необходимости прогон 15 с холодными хуками
  `0x1cb250`/`0x1cb630` (по согласованию с владельцем).

## Сессия 51 — офлайн: таблица категорий/программ, wrapper-доступность; хуки v0.4.0 (прогон 15)

- `SESSION50_STATIC_RE.md` п. 11 — class-30 `0x230acf1d` (default program `0x43623a0f` + 10 пар),
  6 категорий default-программы и их веса; категории class 28 (`+0x18 & 1` → `w44=0x0101` только у
  музыки); Flash FM — 19 слотов → 10 категорий, наш v0.24 — 19 слотов → 1 категория; wrapper'ы по
  категориям TL (`0x14d88e0`), доступность `0x1cb9c0`; сверка с прогонами 6 и 8.
- `run15/setup/` — `VERIFICATION.md` (хуки v0.4.0: 11 read-only, ASI `411969bc…34e51d`, данные
  v0.24.0 без изменений, логи прогона 14 убраны в `work/session51/vodka-logs-backup/`),
  `prerun-report.json` (PASS, 11/11 prologue, arity 0), `hooks-sha256.txt`.

## Сессия 52 — прогон 15, v0.25.0, хуки v0.4.1, дорожная карта

- `run15/ANALYSIS.md`, `run15-result.json`, `run15/run/` — прогон 15 (v0.24.0 + хуки v0.4.0):
  подтверждена гипотеза сессии 51 (у нас `category_avail` только музыка, `weighted_list=1`,
  `stream_pick` 460× type=1, class-208 нет; у Flash FM 5/6 категорий → `0x68dcf72c` → `w44=0` →
  type=2/3 → class-208); 797 hitch из-за небуферизованного лога → хуки v0.4.1 (12 read-only:
  +`track_select 0x1140970`, буфер 64 КБ, `category_avail` по изменению/3 с).
- `build-v0250.json`, `tools/build_v0250.py` — v0.25.0: наш TL в 7 музыкальных слотах + 12 стоковых
  TL и 10 пар Flash FM; `run16/setup/` — установка и гейт.

## Сессия 53 — прогон 16: стена 10 пробита (class-208 создан)

- `run16/ANALYSIS.md`, `run16-result.json`, `run16/run/` — прогон 16 (v0.25.0 + хуки v0.4.1):
  `category_avail` 5/6; на конце первого трека (`out00=199.4187`, t=238.9 с) `weighted_list=3` →
  `program_select` `0xaca2a0c4` → второй type-1 `0x2930A2F10` (`w44=0`, track `0x10E5700E0`) →
  class-208 `0x2930fd6c0` на `+0x030` (t=239.625); станция переключена через 0.3 с — class-208 жил
  0.15 с, чтений AWC 0. Перф: 1189 hitch; проба пересобрана (один handle + `flush`, `c7601fe4…671dd`,
  тесты 7/7), хуки v0.4.2 (`54747113…f8a`, без троттлинга для нас и Flash FM) — `run17/setup/`.
- `docs/KONCHELGA_ROADMAP.md` — стены 1–13, реестр опровергнутого D1–D10.

## Сессия 54 — прогон 17: до конца трека не хватило ~7 с (стена 11 не проверялась)

- `run17/ANALYSIS.md`, `run17-result.json`, `run17/run/` — прогон 17 (v0.25.0 + хуки v0.4.2 +
  буферизованная проба; 230.9 с): станция работала непрерывно `t=29.156…228.2 с`, `stream_setup`
  611× (все type=1 музыка, obj=`0x2930A3A60`), `out00` 0 → 192.6773, `weighted_list` 560×
  `list_count=1`, `program_select`/`category_select` только музыка, class-208 нет, AWC 0 чтений
  (4 TOC). В прогоне 16 окно немузыки открылось на `out00=199.4187` (205.94 с после первого
  `stream_setup`); в прогоне 17 игру закрыли на t≈229.6 с — за ~6.9 с до этого. v0.25.0 не
  опровергнута. Перф: 1216 hitch при логе пробы в 2.7× меньше → гипотеза «лог пробы — причина
  hitch» опровергнута (D12); ~8 fps в городе с +74.9 с.
- `SESSION54_STATIC_NOTES.md` — class-208 по коду (ctor `0x11746d0`, vtable `0x61DA2D0`,
  деструктор `0x807c60`→`0x807d40`, `0x12deb60`, `0x245e480`, гейт `0x1168950`).
- Дальше — прогон 18 на том же build: держать POSHLAYA MOLLY ≥ 4:30–5:00 после включения.

## Сессия 55 — прогон 18: class-208 создан и жил, но станция снова переключена в момент создания; улика state 0/1

- `run18/ANALYSIS.md`, `run18-result.json`, `run18/run/` — прогон 18 (v0.25.0 + хуки v0.4.2). В логах
  VODKA три сегмента подряд: прогон 17, попытка seg2 (19:55:20–19:59:02 UTC, 222 с) и основной seg3
  (20:00:23–20:13:25 UTC, 782 с). seg3: станция 7:10 (`out00` 0→424.03), категория музыка,
  `weighted_list` lc=1 до 458.6 с; окно на t=458.66 с (advert `0x949f37d0` → type=1 `0x2930DC110`
  стоковый трек `0x10E6E97D0` → type=3 `0x293111020`, жил 158 с); станция переключена через 0.1 с
  (радиоколесо +459.95 с). seg2: станция 2:15 (`out00` 0→128.49), окно на t=163.94 с (`list_count=2`
  музыка + `0xaca2a0c4` → type=1 `0x2930DC1D0` → type=3 `0x2930FDAE0`, жил 53 с до конца игры);
  переключена через 0.3 с (радиоколесо +164.99 с). Улика probe: class-32 (`+0x020`) не держит
  state 5 — `handle=0xffff`, state 0↔1, `+0x60=0` (у Flash FM — state 5); второй type-1 — state 1.
  `vicerpf_mods.log` по AWC неинформативен (стоковые AWC тоже не видны). Перф: seg3 3 813 hitch,
  seg2 740; город ~8 fps.
- Дальше — офлайн-RE state-машины class-32 (4→5 и сброс в 0); прогон 19 — после понимания причины.

## Сессия 56 — офлайн-RE state-машины class-32

- `STATE_MACHINE_RE.md` — карта состояний 0→1→2→3→4→5 + kill (`0x127320`), насос `0x4fd4020`,
  переходы (`0x1276e0`/`0x127760`/`0x127680`/`0x127220`/`0xc40e40`/`0x4fd4150`/`0x126f60`),
  предикат `0x51cc9a0` и таблица handle (`0x51cca70`/`0x51ccaa0`), сброс флагов `0x11b0b30`.
  Ветка отказа в `0x126f60` для нашего потока — не доказана (кандидаты перечислены). Прогона не было.

## Сессия 57 — поправки run18, RE duration/position, хуки v0.5.0

- `state5-observations.json`, `NEXT_STEP_KILL_HOOK.md` (fd7f8ae) — независимый переразбор probe run18.
- `STATE_MACHINE_RE.md` п. 5–6 — `0x4fc4550` (duration, источник — class-8 через `0xe10050`),
  `0x51d3b90` (position = voice_time − out00 + `+0x88`), хуки v0.5.0 (16 read-only: +kill, state5_eval,
  duration, position).
- `run19/setup/` — `VERIFICATION.md`, `prerun-report.json` (PASS 16/16), `hooks-sha256.txt`.

## Сессия 66 — прогон 22 INVALID, цепочка/стриминг, v0.29.0 (не установлен), протокол прогона 23

- `run22/ANALYSIS.md`, `run22-result.json` — `INVALID (control failed)`; доказанный подшаг: FF×16 убрал
  kill(2) (218→0), голос выдан; поправки `f94` и источник заголовка (D26).
- `SESSION66_CHAIN_FULL.md`, `chain-audit-v0280.json` — `class-8 +0x15` = строка sref (kind 2 → leaf);
  v0.28.0 `+0x15`=198193 → наш leaf `0x3A80D69F` = байты стокового leaf `good_4_u`; `class-12 +0x50..+0x5F`
  = 4 слота ссылок (FF = нет ссылки, 804/804); исправлен `stock-chain-9437.json` (RTT `0x1992C1CD`, vcrr).
- `SESSION66_STREAM_RE.md` — пул 16×2048 слотов (`0xAB73AA0`, 0x8AD0), таблица хендлов 768 (`mgr+0x608`),
  kill слот не освобождает; долг: очередь блоков AWC, читатель `+0x50..+0x5F`.
- `SESSION66_MUSIC_HEALTH.md`, `run19–22/music-health.json`, `music-health-summary.json` — часы музыки не
  вставали; run22 Flash FM 349.7–472.1 с — блок рекламы/джинглов, затем музыка вернулась.
- `SESSION62_CHAIN_DIFF.md` (перегенерирован), `SESSION66_CHAIN_DIFF_GOOD4U.md`, `stock-chain-good4u.json`,
  `ours-chain.json` (v0.28.0).
- `build-v0290.json` — v0.29.0: v0.28.0 + наша цепочка → наш банк (container `0xCD340973`, wave `0xD7082B91`,
  duration 196341, RTT `0x3EB`, наша сетка RTB, FF×16); staging-v0.29.0, НЕ установлен.
- `stock-integrity.json` — гейт целостности стока (PASS).
- `run23/PROTOCOL.md` — контрольный прогон 23 (v0.28.0 + хуки v0.5.4, без пересборки).

## Сессия 66 (продолжение) — прогон 23 INVALID (instrumentation), откат хуков на v0.5.3, прогон 24

- `run23/ANALYSIS.md`, `run23-result.json`, `run23/run/`, `run23/music-health.json` — сток молчал с первой
  минуты; причина — хук v0.5.4 `stream_ready 0x245BA80` (1 аргумент вместо 8) ломал открытие потока у всех
  станций (D27); `stream_ready` ret=2 7060/7060 у нас.
- Хуки откачены на v0.5.3 (`work/session64/backup/konchelga_runtime_hooks-v0.5.3.asi`), ASI v0.5.4 — в
  `work/session66/backup/`; `prerun_verify.py` арность `0x245BA80` = 8.
- `run24/PROTOCOL.md` — повторный контрольный прогон: v0.28.0 + хуки v0.5.3 (2 мин Flash FM → 2 мин
  POSHLAYA MOLLY → 30 с Flash FM).

## Сессия 66 (прогон 24) — ВАЛИДЕН: сток звучит, entry 1 (2 PHONES) слышим на нашей станции, entry 0 — 209× kill(2)

- `run24/ANALYSIS.md`, `run24-result.json`, `run24/run/`, `run24/music-health.json`.
- Итог: хуки v0.5.3 чисты (сток звучит); наша станция слышимо играет стоковый entry 1; наша цепочка
  (entry 0) — 209× kill(2), handle 0xffff; сентинел FF×16 не помог (D25 опровергнут, D24 в силе).
- Дальше: 8-аргументный хук `stream_ready` v0.5.5 / дамп пробы `+0x2F0..+0x340` — найти ветку ret 2.

## Сессия 67 — офлайн-RE номеров строк, инструменты, хуки v0.5.5, v0.30.0 (прогон 25 готов)

- `SESSION67_ROWID_RE.md` — цензус sref-блока (`sref-range-check.json`: 2834 class-8 25 Б, блоки
  177186..180166, наши 198193/198194 — ВНЕ блока и ВНЕ стоковой таблицы 198193 строк), `0x4E66270`/
  `0x149E6E0` кратко, как `native_author` выделяет строки (sref 198193/198194 → счётчик 198195;
  ext 98212..98222 → счётчик 98223), проверяемые гипотезы H-ID2/H-R1 и H-ID1/H-R2 и план лестницы.
- `SESSION67_ID_VALIDATION.md` — все пять веток ret 2 `0x245BA80` с адресами/условиями/полями;
  поправка `r9 = [obj+0x318]` (ветка 2 — `[[obj+0x318]+0x48]==0`, не `[obj+0x388]`); полный разбор
  `0x4E66270` → `0x4E66290` → `0x4DDB100` → `0x4E662D0` (стор `0x764E3A0`, группа `id>>24`, плотный
  массив `+0x94/+0x98`, запись 10 Б, граница `id & 0x7FFFF < dword[g+0x94]`) и `0x149E6E0` →
  `0x4DD3330` → `0x149E720/750/820` → `0x16BB6C0(hash)`; письменные вердикты по `0x4E66270(98214)`,
  `0x4E66270(97082)`, sref `198193`/`198194`.
- `sref-range-check.json` — машинный вывод `tools/sref_range_check.py`.
- `hook-arity-callsites.json` — `tools/arity_check.py` по 16 хукам (`kRva`/`detourN`): арность по телу
  (входящие стековые аргументы, CFG-обход кадра) + call-site info; калибровка `0x245BA80` = 8.
- `build-v0300.json`, `stock-integrity-v0300.json` — v0.30.0: v0.28.0 + 3 изменённых байта в поле
  `class-8 0x852BF263 +0x15..+0x18` (198193 → 177968, sref-строка стокового good_4_u); sounds
  `f550ba49…`, music `64bafd6c…` без изменений; сток не тронут (PASS).
- `run25/PROTOCOL.md`, `run25/setup/SETUP.md`, `run25/setup/prerun-report.json`,
  `run25/setup/verify-deep.txt` — протокол и установка прогона 25 (хуки v0.5.5 `16254200…2755`, 16 хуков:
  `kill_fields`/`kill_hex` + проба реестра id внутри существующего kill-detour; данных v0.30.0).

## Сессия 67 (прогон 25) — ВАЛИДЕН; H-ID1/H-R2 опровергнута, H-ID2/H-R1 не подтверждена; ветка 4 `0x245BA80`

- `run25/ANALYSIS.md`, `run25-result.json`, `run25/run/` — разбор прогона 25 (v0.30.0 + хуки v0.5.5):
  контроль Flash FM/2 PHONES в порядке; entry 0 снова без звука. Проба реестра id: наш id `0x217FA6`
  (0x200000|98214) в store2, cnt=98223, запись `{hash 0x852BF263; offset 0x00922E6F; flags 1}` (offset
  совпал с v0.30.0 sounds); сток `0x217B3A` — `{0x9FDF8718; 0x00893F59; 1}` → ветки 2 и 3 `0x245BA80`
  проходят. Фаза 1 entry 0 (st61c=-1): state 5 без провайдера (f94=0, p340 пуст), часы 1:1 до 169.591,
  kill(7) в тишине. Фаза 3 (t=354.19, st61c=3): 3× kill(2) при пустом p340 → ветка 4 (провайдер пуст
  после `0x149E6E0`); стоковая sref-строка 177968 не лечит.

## Сессия 68 — class-8 = good_4_u (1 байт), спутники, таблица отказов провайдера, проба v0.20.0, v0.31.0

- `SESSION68_CLASS8_IDENTITY.md` — A1/A3: наш class-8 `0x852BF263` vs стоковый good_4_u `0x124EE6F9` — 24/25,
  единственное отличие `+0x0F` duration 169591 vs 169590; sref[177968] = `(0x915CB173, 2)` без обратной
  ссылки на хеш звука.
- `SESSION68_COMPANIONS.md`, `companions.json` (`tools/companion_census.py`) — спутники по 4 хешам: у наших
  есть RTT/RTB, нет RTDJ; RTDJ есть лишь у 755 из 2697 стоковых музыкальных class-8 (RTT 909, RTB 803).
- `SESSION68_PROVIDER_RE.md` — таблица отказов `0x149E6E0/0x149E750/0x149E820/0x16BB6C0/0x16BBBB0/0x4DD3390/
  0x45F6E0/0x1511190`; offset vs hash (dword1 записи = offset class-8 в data `sounds_common`); H-P1 (store1).
- `build-v0310.json`, `stock-integrity-v0310.json` — v0.31.0: v0.30.0 + 1 байт (`+0x0F` 0x77→0x76, duration
  169590; class-8 побайтно = good_4_u); sounds `a35bff48…`, music `64bafd6c…`.
- `run26/PROTOCOL.md`, `run26/setup/SETUP.md`, `run26/setup/prerun-report.json`, `run26/setup/verify-deep.txt`
  — протокол/установка прогона 26 (v0.31.0 + хуки v0.5.5 + проба v0.20.0 `42a4dc5a…`).

## Сессия 69 — разбор run 26, инструменты radio69, контроль alias 0.32.0 (прогон 27)

- `run26/ANALYSIS.md`, `run26-result.json`, `run26/coverage.json`, `run26/run/` (сегмент 2: hooks-seg2.log,
  probe-seg2.log, launcher.log, vise.log, SHA256SUMS-original.txt) — run 26 (v0.31.0 + хуки v0.5.5 + проба
  v0.20.0): ВАЛИДЕН; entry 0 state 5 без провайдера (f94=0, p340 пуст), `0x245BA80` ret 2 в eval-цикле,
  kill(7) 163.39, kill(2)=0; `store1 g0cnt=9580235`, `ours@0x922e6f` = наш class-8 (MATCH25) → H-P1
  опровергнута; H-REL: runtime-блок переписывает стоковые объекты (sref `+0x100000`, leaf container →
  runtime-id), наши — нет.
- `build-v0320-alias.json`, `stock-integrity-v0320-alias.json`, `run27/PROTOCOL.md`, `run27/setup/`
  — контроль alias 0.32.0 (`ext[98214].hash` → `0x124EE6F9`; music `8e657f47…`, sounds `a35bff48…`),
  гейт `--profile v31` PASS, установлен.
- Инструменты: `tools/audit_run26.py`, `tools/build_control.py`, `tools/check_owner_audio.py`,
  `tools/test_radio69.py` (9/9 тестов).
