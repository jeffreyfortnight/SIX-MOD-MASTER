# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY и MOBLAND

**Прогон 63 — `CLOSED VALID`: ДУБЛИ ПОБЕЖДЕНЫ (сессия 123, 25.12.2026).** Владелец: «Мы победили дубли. Картина
выглядит идеальной». Логи: хуки **v0.14.0** (`fc59bed2…116a`) 26/26 `ok(0)`, `# fix early_commit=1`, проба v0.42.0,
VISE `loaded=2, failed=0`; **11 строк `fix_commit`** (PM 6, MOB 5) — в каждой голова кольца истории переехала на
стартовавший трек до предвыбора, и `seq_pick` через 15–265 мс выбрал следующего по TL: `successor_ok 11/11`,
**дублей 0** (в run 62 было 10 из 16 окон); двойного коммита нет (поздние вызовы `0x1733E70` с `p310=0` → no-op);
`kill(7)` 10/10, `kill(2)`=0. Слух ↔ логи (сдвиг часов ≈76 с): MOB foggy (~35 с) → Lust For Life (300.093 с ≈
полная), PM rayskiye (~35 с) → Beamer Boy (180.125 с ≈ полная, кончился на 5:38) → «Буду твоим пёсиком» до
закрытия в 6:35. Причина и лечение — [`run62/ANALYSIS.md`](mods/konchelga_radio/evidence/run62/ANALYSIS.md),
разбор прогона — [`run63/ANALYSIS.md`](mods/konchelga_radio/evidence/run63/ANALYSIS.md) (+ `summary.json`);
слой **v0.47.0** не менялся (`audio.rpf` `54db809d…3ef6`), `session 123 CLOSED`, `archive_unchanged=true`.

**SIX Radio Editor 0.2.0 — пересборка 25.12.2026 (сессия 126):** компактный **Release** (крупные «Собрать слой» и
«Установить в цель», «Игра и лаунчер закрыты» включено по умолчанию, вторичное — в сворачиваемых секциях), быстрые
действия у станций («В сборке»/«Не в сборке», «Редактировать», «Удалить» с подтверждением), фон по умолчанию — тёмный
градиент, свой фон в «Настройках» (`zaun.jpg` удалён). `build-windows.cmd` починен (сборка в `release-dist`), EXE
пересобран: `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` sha256 `14584e91…1fc8f8` (ZIP `97a20e8d…94d8cc`,
Setup `aa2dd6f3…e071d`, см. `release-dist/SHA256.txt`). **Владелец проверил в игре третью станцию** — установленный слой
`0.48.359212013` (v0.47.0: POSHLAYA MOLLY + MOBLAND + KONCHELGA) работает, 27 станций на колесе (логи не снимались).
**План «Полный контроль над модом»** — в [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md) (сессия 126): чистая
стоковая база без PM/MOBLAND, шаблон станции без `0xEC536D31`, импорт PM/MOBLAND/KONCHELGA в редактируемый проект,
сборка только из выбранных станций, отключение/удаление/правка треков и иконки без остатков; подробности —
[`CHANGELOG.md`](CHANGELOG.md), [`PROJECT_STATE.md`](PROJECT_STATE.md), [`ui/README.md`](ui/README.md).

**SIX Radio Editor 0.2.0 — самодостаточная папка `SIX RADIO EDITOR` (сессия 125, готовое окно Windows):** готовые
артефакты в `ui/six-radio-editor/release-dist/` (не в git): **`SIX RADIO EDITOR/SIX Radio Editor.exe`**, **`SIX-Radio-Editor-win-x64.zip`**
(~181 МБ — один корень `SIX RADIO EDITOR/` внутри, для передачи другим) и **`SIX-Radio-Editor-Setup.exe`** (~145 МБ —
установщик NSIS с выбором папки и деинсталлятором), хэши — в `release-dist/SHA256.txt` и [`ui/README.md`](ui/README.md).
Внутри `resources/runtime/` уже лежат сборщик Python (20 модулей), базовый слой **v0.47.0** и официальный **`vicerpf`
v0.13.0** — репозиторий `SIX MOD MASTER` не нужен. При первом запуске у любого пользователя открывается мастер
**CONNECT SIX RADIO EDITOR** из 5 шагов без пункта `SIX MOD MASTER`: живые проверки введённых путей (ложные ошибки VODKA и
игры устранены), автоопределение и установка в 1 клик Python 3.12.10+Pillow, ffmpeg/ffprobe и списка имён (`vicerpf names
build`), кнопка установки загрузчика (`vicerpf mod loader`), RU/EN. «Династии» и музыки у нового пользователя нет (`userData`
в `<home>/profile`), вкладка «Редактор» чистая без иконки/названия станции; в «Настройках» — панель «Диск и временные файлы»
с безопасной очисткой. Подробно — [`ui/README.md`](ui/README.md), [`ui/six-radio-editor/README.md`](ui/six-radio-editor/README.md),
[`docs/EDITOR_ADAPTER.md`](docs/EDITOR_ADAPTER.md) и `CHANGELOG.md` (сессия 125). Ранее (сессия 124): два языка **RU/EN**,
«Мои радиостанции» с базовым слоем (POSHLAYA MOLLY, MOBLAND — read-only), выделение трека + `Del` + «Вернуть», вкладка
**Release** (чекбоксы «В сборке», Check/Build/Verify/Install/Rollback через `window.sixBridge`).
- **SIX Radio Editor, ступень 2 + Electron-мост (сессия 120):** `editor_build.py` (сборка слоя из `six.radio.source/1`
  и бандла `six.radio.project/1`: AWC, объекты, `BankSizes`, ZMT, иконка 768→512, локали, install/rollback `vodka`/`custom`),
  адаптер ступени 2, `ui/six-radio-editor/{bridge-core,preload,desktop}.cjs`; `session.py tests` 309 OK, node 12/12,
  изолированный smoke установки PASS — [`docs/EDITOR_ADAPTER.md`](docs/EDITOR_ADAPTER.md), [`ui/README.md`](ui/README.md).

**Прогон 61 на v0.47.0 — CLOSED VALID с оговорками (сессия 119, 25.12.2026)**
([`run61/ANALYSIS.md`](mods/konchelga_radio/evidence/run61/ANALYSIS.md),
[`summary.json`](mods/konchelga_radio/evidence/run61/summary.json),
[`run61/logs/`](mods/konchelga_radio/evidence/run61/logs/)):
- **Колесо/UI 26/26:** `m_TotalStations` 142→**143**, `m_NumWheelStations` 23→**24**, `m_UIStations.m_Count`/`ui_cap`
  25→**26/26**, `visible_stations` 23→**24**, `max_visible_wheel_pos` 24000→**25000**. `UI[24]` — `POSHLAYA MOLLY`
  (`0xec536d31`), `UI[25]` — `MOBLAND` (`0x657c50d8`, иконка `0x9854bafe287adcc5`). Скриншот владельца: колесо с
  выбранной MOBLAND и HUD «MOBLAND / STARBURSTER / FONTAINES D.C.».
- **`POSHLAYA MOLLY` — музыка без перебивок и все треки до EOF:** 7 окон звучания (вход с середины, реинит 42.640),
  все 5 окон с `5->6` доиграны до естественного конца (`kill(7)` 10/10, `kill(2)`=0, `weighted_list` 9/9 музыка,
  `track_select`=0), но **гонка предвыбора жива**: 4 дубля из 9 `type=1` setup — rayskiye×2 на входе, `budu→budu`
  (402.406), `rayskiye→rayskiye` (795.094, слот не дошёл).
- **`MOBLAND` — вход подтверждён, цикл 3 треков логами не покрыт:** 6 строк входа в 677.812 (`type=1`,
  `tracklist count=3`, музыкальная программа `0x002000b2`/`0x2be42a81`), в эфире **112.235 с** до реинита PM /
  **117.25 с** до звука PM (117 с < 264.8 с — все 3 трека не могли прозвучать). Её `state_wr`/`duration`/`position`/
  `kill`/банки — вне фильтров хуков v0.12.0 и пробы v0.41.0.
- **Повтор прогона сейчас не нужен:** он не даст логов MOBLAND и не лечит гонку. Для лог-доказательства цикла MOBLAND
  сначала нужны хуки v0.13.0 / проба v0.42.0 с `0x657C50D8` в фильтрах, затем один прогон с полным прослушиванием
  обеих станций. Следующий шаг — UI: адаптер SIX Radio Editor, ступень 2 (AWC/объекты/`BankSizes`/ZMT/иконка/
  локали/staging) + Electron-мост.
- **Слой в VODKA:** v0.47.0 (`session 117 CLOSED`, установленный `audio.rpf` SHA `54db809d…3ef6`); откат —
  `work/session116/staging-v0.46.0` + проба v0.41.0.
- **Безопасность лаунчера:** `C:\unreal_project\VODKA\vodka-launcher.exe` полностью заблокирован от интернета
  правилами брандмауэра Windows по пути `.exe` (вход + исход, все профили; доменная подмена не обойдёт).

**Слой v0.47.0 (сессия 117) — установлен и проверен прогоном 61**
([`run61/PROTOCOL.md`](mods/konchelga_radio/evidence/run61/PROTOCOL.md),
[`build-v0.47.0.json`](mods/konchelga_radio/evidence/run61/build-v0.47.0.json),
[`post-install-verify.json`](mods/konchelga_radio/evidence/run61/post-install-verify.json)):
- **Станция №1 `POSHLAYA MOLLY` побайтно без правок к run 60:** те же 3 трека (`budu 1003` → `rayskiye 1005` →
  `beamer_boy 1006`) и `flags_byte = 3`.
- **Вторая станция `MOBLAND`** (`radio_mobland`, `0x657C50D8`, `name64` `0x9854BAFE287ADCC5`,
  `WheelPosition = 25000`, `flags_byte = 3`, свой плейлист `0x45E3F4FD`):
  1. **Starburster — Fontaines D.C.** (опенинг MobLand, `trackid 1008`, 264.824 с, банк **4993/`0x1381`**);
  2. **The Foggy Dew — The Young Dubliners** (`trackid 1010`, 191.913 с, банк **4994/`0x1382`**);
  3. **Lust For Life (The Prodigy Remix) — Iggy Pop** (`trackid 1012`, 300.141 с, банк **4995/`0x1383`**).
  Все AWC Opus CBR 256k/20 мс (640 Б), −10.3 LUFS, TP ≤ −1.0 dBTP, свои class-7 теги исполнителей; иконка в
  `ttdb_ui.ttpf`, запись в `radiostationmetadata.zmt` (26 станций), `class-14` 143 станции, метки 13 локалей
  (`trackid` 1715, `global` +10 на локаль).
- **Гейты (сессия 117):** `test_build_v0470.py` 18/18 OK, `session.py tests` 242 OK (skipped=56), `prerun_verify
  --profile v47` PASS (staging и извлечённое из VODKA), негативы `v47↔v46` FAIL, `v46` регрессия PASS, `vicerpf mod
  check` 0 errors / 8 штатных added-entry warnings, `probe_offset_audit` 89/89, Rust 34/34, post-install read-back
  **`ALL_PASS: true`**. Проба v0.41.0 и хуки v0.12.0 не менялись.

**Прогон 60 (сессия 116, слой v0.46.0) — CLOSED, VALID, одна стартовая аномалия**
([`run60/ANALYSIS.md`](mods/konchelga_radio/evidence/run60/ANALYSIS.md),
[`summary.json`](mods/konchelga_radio/evidence/run60/summary.json),
[`логи .log.gz`](mods/konchelga_radio/evidence/run60/logs/)): 1 запуск ~15 мин 11 с, `finish --closed --id 116`,
`archive_unchanged=true`. **O1 закрыт вживую:** `flags_byte=3` дал штатный цикл `0x245E880` без `track_select` —
все 3 трека звучат (`beamer` с банком `0x1380`), со 2-го трека строго `beamer → budu → rayskiye → beamer → budu`
(след. `rayskiye`), `kill(7)` 10/10, `kill(2)=0`, `track_select` = 0, `weighted_list` 100 % музыка, 0 перебивок.
Единственная аномалия: трек №1 `beamer` (62.26 с) повторился полным 2-м — перепланирование тюнинга `0x808300` /
`0x807870` до коммита трека №1 в историю (`0x1733E70`).

**Прогон 59 (сессия 113/115, слой v0.45.0) — CLOSED, VALID, повтор не нужен**
([`run59/ANALYSIS.md`](mods/konchelga_radio/evidence/run59/ANALYSIS.md),
[`summary.json`](mods/konchelga_radio/evidence/run59/summary.json); сырые логи — в `work/session113/logs/`,
в git не коммитятся). Три запуска владельца по протоколу «по факту»:
- **Валидность:** 3 чистых запуска/закрытия, хуки v0.12.0 **22/22 `ok(0)`** в каждом, проба v0.41.0 (3 attach,
  банк rayskiye `loaded=4768224` в каждом `INITIAL`), VISE `loaded=2, failed=0`; наша станция — только
  `kill(7)` (1/1/3), **`kill(2)` = 0**; программа 100 % music (584/609/616 `weighted_list`, все
  `prog_entries=1, list_count=1`).
- **Все три правки v0.45.0 подтверждены вживую:**
  1. **D72 («Райские цветы»):** провайдер создан; в запуске 3 трек прозвучал **полностью 138.5 с**
     (`0.18 → 138.73 с`), в запуске 1 доигран до EOF; серий `kill(2)` нет.
  2. **D73 (перебивки):** движок в запуске 3 по-прежнему запросил переход `type=3` (один тихий `cat`),
     но окна `state=5` у него нет (`4→5` и `5→6` в одну мс) — **чистый переход budu → rayskiye без
     перебивки и приглушения**.
  3. **D26 (названия):** владелец видел на экране «Буду твоим пёсиком» и «Райские цветы» + исполнитель
     `POSHLAYA MOLLY` (скриншоты `061953`, `062439`).
- **Открытые наблюдения (важно до больших плейлистов):** **O1** — после `kill(7)` последнего потока движок
  не запросил следующий трек до закрытия игры (L1 — 123 с, L2 — 43 с, L3 — 25 с тишины); непрерывная
  ротация 2 треков по кругу в run 59 **не показана** (круги run 57/58 шли только из-за мгновенной смерти
  rayskiye). **O2** — в L1/L2 оба стартовых `track_select` выбрали один и тот же трек, пока станция ещё
  не «текущая» (в L3 — чередование и отдельный NEXT-дек). **O3** — провайдер/звук стартует в момент
  фактического включения станции, а не предварительного `stream_setup`. Подробно — `ANALYSIS.md` §4,
  `docs/RADIO_FULL_PICTURE.md` §15.2, D76 в роадмапе.
- **Ответы владельцу (полностью — `docs/RADIO_FULL_PICTURE.md` §15.3–15.4):** свои станции — да, 1 доказана;
  счётчик станций class-14 — байт (формально до 255 → ещё до 113), но UI-таблица колеса заполнена 25/25,
  её рост не проверен до пилота 2-й станции. Треков в станции — счётчик TL до 65 535; практические стены —
  размер AWC (6.75 МБ на 3:16 при 256k), пересборка `audio.rpf` 28.5 ГБ, память/банки, по одному
  HUD-`trackid` + 2 ключа × 13 локалей на трек; порядок для N > 2 — `flags_byte = 3` (проверить пилотом
  3–4 трека). **Когда UI:** UI, адаптер и валидатор редактора можно начинать сейчас; «собрать мод в
  редакторе» — после трёх шагов: (1) RE O1, (2) пилот v0.46.0 на 3–4 треках с `flags_byte=3` → прогон 60,
  (3) вторая станция → прогон 61.

**Прогон 58 (сессия 112, v0.44.0) — CLOSED, VALID**
([`run58/ANALYSIS.md`](mods/konchelga_radio/evidence/run58/ANALYSIS.md),
[`RUN58_OBSERVATION.md`](mods/konchelga_radio/evidence/run58/RUN58_OBSERVATION.md),
[`логи`](mods/konchelga_radio/evidence/run58/logs/)): 1 запуск ~9:30 без Flash FM, часы владельца и логов
синхронны < 1 с; программа 100 % music; найдены и доказаны корневые причины всех трёх проблем (D72 —
пропуск `0x922EC0` в секции 1 `sounds_common`; D73 — пул джинглов Flash FM `type=3`; D26 — ключи
`trackID`-меток в `trackid.zldbmt`), что привело к слою v0.45.0.

**Слой v0.45.0** (`work/session113/staging-v0.45.0` — теперь **rollback-слой** для v0.46.0; был установлен в
`VODKA\mods\rpf\audio.rpf` SHA `0916eca3…e97e9cd`, **33 файла** манифеста; `work/session113/session.json` =
`CLOSED`, `id=113`):
- **D72 (`sounds_common`):** `0x922EC0` добавлен последним в секцию 1 (`count` 51 814 → 51 815, `+4 Б`),
  ключ `0x5AD782C9` → ID **`4991` (`0x137F`)**, прежние ID `0..4990` неизменны; `ext_rel` из v0.44.0 сохранён.
- **D73 (`music_common`):** 10 полей пар `+0x12C+8*i` нашего `class-16` изменены `10361 → 10485` — стоковый
  тихий `class-22` `0xE8110925` (звук-маркер `0xE38FCF16`: голоса нет, огибающие `0xFFFFFFFF`, сдвиг часов 0 мс).
- **D26 (`music_common` RTT + AWC + локали):** budu `trackid = 1003`, rayskiye `trackid = 1005`; в
  `trackid.zldbmt` (и страховочно в `global.zldbmt`) всех 13 локалей добавлены 4 ключа: «Буду твоим
  пёсиком», «Райские цветы», исполнитель `POSHLAYA MOLLY` (все 1 703 стоковых ключа сохранены, по 1 707).
- **Гейты:** `post_install_verify` **`ALL_PASS: true`** на установленных архивах VODKA, `prerun_verify
  --profile v45` PASS, Python **208 тестов OK**, `mod check` 0 ошибок / 3 известных warning,
  `probe_offset_audit` 89/89, Rust 34/34.
- **Откат:** `work/session113/staging-v0.45.0` + проба `work/probe/konchelga_probe_v0.41.0.dll`.

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0); 4991-е имя контейнера (v0.37.0) + BankSizes
  (v0.40.0) → валидный провайдер.
- [x] **Полное звучание трека (v0.41.0, run55):** A1 снят data-рычагом (D67) — Opus CBR 320 Б,
  `AWC_DEFECT.md`; трек доигран до конца, 3 захода.
- [x] **Своя программа music-only (D70):** v0.43.0 (`cls16+0x18` → новый class-30/31, 1 категория music
  вес 1.0) — **проверено прогоном 57** (100 % music, 0 новостей/рекламы/подкастов в программе).
- [x] **Перенос AWC rayskiye внутрь `flash_fm.rpf` + громкость стока (D71):** v0.43.0 — банк грузится в
  память (`0x5AD782C9`), громкость = сток (прогон 57).
- [x] **Прогон 58 (v0.44.0, CLOSED, VALID):** `ext_rel` сработал, но «Райские цветы» падали из-за отсутствия
  `0x922EC0` в секции 1 `sounds_common`; перебивки доказаны как пул джинглов Flash FM `type=3` (D73); причина
  пустого названия — отсутствие ключей `joaat("1003S/A")` в `trackid.zldbmt` (D26). Повтор run 58 не нужен.
- [x] **Слой v0.45.0 (сессия 113):** исправлены все три причины (секция 1 `0x922EC0`, тихий переход
  `0xE8110925` в парах нашего `class-16`, `trackid` 1003/1005 + метки в `trackid.zldbmt` 13 локалей).
  Установлен, все гейты и post-install read-back `ALL_PASS: true` пройдены.
- [x] **Прогон 59 (v0.45.0, CLOSED, VALID):** все три правки подтверждены вживую — rayskiye прозвучал
  полностью 138.5 с (D72), переход budu → rayskiye чистый без перебивки (D73), названия и исполнитель на
  экране (D26). [`run59/ANALYSIS.md`](mods/konchelga_radio/evidence/run59/ANALYSIS.md), [`summary.json`](mods/konchelga_radio/evidence/run59/summary.json).
  Открыты O1 (после здорового `kill(7)` новый поток не запрошен: 123/43/25 с тишины), O2 (дубль выбора на
  старте, пока станция не «текущая»), O3 (провайдер стартует в момент включения) — D76 в роадмапе.
- [x] **RE O1 — планировщик после здорового EOF (сессия 116, код):** найден штатный последовательный путь
  `0x245E880` при `flags_byte & 1` (`list[(i+1) % N]` по кольцу истории, **без `track_select`**; коммит
  истории `0x1733E70` из `state5_eval 0x126F60`), бит 1 (`0x1BE0D70`) — случайный первый трек; тег-фильтр
  (`desc+0x38 = 6`) сравнивает указатели class-7 тегов. Детали — `docs/RE_O1_SESSION116_ADDENDUM2.md`,
  `RADIO_FULL_PICTURE.md` §16.1.
- [x] **Сборка v0.46.0 — пилот N = 3 (сессия 116):** собрана, гейты зелёные, установлена (`session 116
  READY`): 3 трека [budu 1003, rayskiye 1005, beamer_boy 1006], теги разведены, `flags_byte = 3`,
  `beamer_boy.awc` в `flash_fm.rpf`, банк ID 4992 (`0x1380`), `BankSizes` +строка, table1 4993, метки
  13 локалей 1709 ключей (1006S/1006A, `0xB417AB3E` «Beamer Boy»). Отчёт — `evidence/run60/build-v0.46.0.json`,
  read-back `ALL_PASS: true` — `evidence/run60/post-install-verify.json`.
- [x] **Прогон 60 (v0.46.0, владелец, по факту) — CLOSED VALID:** все 3 трека звучат, цикл 1→2→3→1 работает
  через `flags_byte=3` без `track_select`, стойла нет, перебивок нет. Зафиксирован и разобран стартовый дубль
  трека №1 (гонка `0x808300`/`0x807870` до коммита истории). Отчёт — `evidence/run60/ANALYSIS.md`.
- [x] **Плейлисты N > 2 — «живой эфир» с циклическим порядком плейлиста (принцип владельца):** точка входа
  любая, порядок дальше строго по плейлисту — подтверждено в прогоне 60 (`flags_byte=3`, `0x245E880`).
- [x] **Сборка и установка второй станции (v0.47.0, сессия 117):** `MOBLAND` (`0x657C50D8`, 3 трека сериала,
  иконка, ZMT 26, `class-14` 143, метки 13 локалей); станция №1 побайтно не тронута. Все гейты и read-back зелёные.
- [x] **Прогон 61 (v0.47.0, владелец, по факту) — CLOSED VALID с оговорками:** колесо/UI **26/26** (26-я станция
  `MOBLAND` с именем и иконкой), `POSHLAYA MOLLY` — без перебивок и все треки до EOF; но гонка предвыбора жива
  (4 дубля из 9 `type=1` setup: rayskiye×2, `budu→budu`, `rayskiye→rayskiye` запланирован), а `MOBLAND` была в
  эфире 112–117 с и её цикл логами не покрыт (вне фильтров хуков v0.12.0/пробы v0.41.0). Отчёт —
  `evidence/run61/ANALYSIS.md`.
- [x] **Набросок интерфейса SIX Radio Editor 0.1.0 — в репозитории (сессия 118):**
  [`ui/six-radio-editor/`](ui/six-radio-editor/README.md) — побайтная копия исходников
  `C:\unreal_project\UI\arcane-style-radio-builder (2)` (36 файлов); только UI и локальный экспорт ZIP
  с `station.json` (`six.radio.source/1`), без установки в игру.
- [x] **Адаптер SIX Radio Editor — ступень 1 (сессия 118):** `mods/konchelga_radio/tools/editor_adapter.py`
  (`validate`/`plan`: лимиты и структура ZIP, PNG 768×768, треки; детерминированные игровые имена, хеши,
  `trackid` и проверка коллизий по staging v0.47.0; 29 тестов, `session.py tests` 271 OK). Контракт и CLI —
  [`docs/EDITOR_ADAPTER.md`](docs/EDITOR_ADAPTER.md).
- [x] **Адаптер SIX Radio Editor — ступень 2 и Electron-мост (сессия 120):** `mods/konchelga_radio/tools/editor_build.py`
  (сборка слоя из N станций или бандла `six.radio.project/1`: AWC Opus 256k/20 мс −10.3 LUFS или оригинал, кэш
  AWC, объекты `music_common`/`sounds_common`, `BankSizes`, ZMT, иконка 768×768 → 512×512 PNG, 13 локалей,
  гейты fail-closed, установка в профили `vodka`/`custom` с бэкапом вне `mods_dir` и откатом); адаптер
  `editor_adapter.py` расширен (`validate-project`/`plan-project`, `nameLocales`, `keepOriginalLoudness`, пины
  `trackid`, `WheelPosition`); мост `ui/six-radio-editor/{bridge-core.cjs,preload.cjs,desktop.cjs}` (sandboxed
  `window.sixBridge`, валидируемые IPC, `target_busy`, отмена, `iconFromUrl` с SSRF-проверками). Тесты: адаптер 50,
  сборщик 17, `session.py tests` 309 OK (skipped 56), node 12/12; изолированный smoke install/upgrade/rollback/
  uninstall настоящим vicerpf — PASS; VODKA и игра не трогались.
- [x] **SIX Radio Editor — renderer подключён к `window.sixBridge` (сессия 123):** `src/bridge.ts`, вкладка
  **Release** (`src/Release.tsx`: цель VODKA/custom, Check/Build/Verify/Install/Rollback/Cancel, лог `six:event`,
  пины `trackid`, чекбокс «оригинал»), `projectBundle` (`six.radio.project/1`), модалки «Translations & loudness»
  (13 локалей) и «Icon from URL» (768×768 PNG). Проверено: tsc 0 ошибок, `npm run build` OK, node 12/12, бандл
  прогнан `editor_build.py plan --project` → `ok: true`. GUI-прогон Electron — за владельцем.
- [x] **Прогоны 62–63 + лечение дублей (сессии 121–123):** причина доказана, хуки v0.14.0 (ранний коммит истории на
  входе `state5_eval`, opt-out `KONCHELGA_NO_FIX=1`) подтверждены прогоном 63 (`CLOSED VALID`): `fix_commit` 11/11
  вели к следующему по TL треку, дублей 0 (D81 закрыт, `evidence/run63/ANALYSIS.md`).
- [x] **SIX Radio Editor — готовый Windows EXE:** `ui/six-radio-editor/release/SIX-Radio-Editor.exe` (portable, окно
  Electron, не браузер; сессия 124 — 82 682 701 Б, sha256 `ef7b19cf…091d`), конфиг моста
  `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json`; см. `ui/README.md`.
- [x] **SIX Radio Editor — доработки UI (сессия 124):** RU/EN (`src/i18n.tsx`, 253 ключа, переключатель в настройках);
  «Мои радиостанции» = «Станции проекта» + read-only «В игре · базовый слой v0.47.0» (POSHLAYA MOLLY, MOBLAND) из
  `mods/konchelga_radio/editor_library.json` через `sixBridge.library()` (тест `test_editor_library.py`); плейлист —
  клик выделяет, `Del` удаляет с «Вернуть», `Esc` снимает выделение; «Собрать мод» → сразу Release (экспорт ZIP
  исходников и вкладка «Сборки» удалены); Release — чекбоксы «В сборке» (Chaos FM-демо по умолчанию выключена),
  предупреждение о колесе 27+, локализованные issues, `jobId` в `sessionStorage`, пины в `localStorage`, сброс job
  перед новой сборкой. Проверено: tsc 0, `npm run build`, node 15/15, `session.py tests` 312 OK, изолированный
  Playwright-смоук Electron-окна (реальный `plan` 2 станций с пинами, EN/RU) и смоук упакованного `win-unpacked`.
  Осталось: GUI-прогон Build/Install/Rollback владельцем; правка базовых станций (read-only, нужен `replace` в сборщике).
- [ ] **Дальше:** свои джинглы/перебивки (по желанию); перенос AWC из временного хоста `flash_fm.rpf` в финальный
  собственный `.rpf` пак; покрытие `VOICE_WATCH`; A2 (D66) при рецидиве; другие лаунчеры (профили целей).

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Полная картина](docs/RADIO_FULL_PICTURE.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты — см. `.gitignore`). Исключение —
   ассеты владельца в `mods/konchelga_radio/assets/` (AWC/opus/mp3 и иконки): модовый `.gitignore`
   осознанно возвращает их (`!assets/`, `!assets/**`), они лежат в git; остальные `*.awc` и
   игровые файлы игнорируются.
3. **Временные материалы** (архивы от внешнего ИИ, черновики) можно коммитить на время работы; после
   интеграции они удаляются, в репозитории остаются только код, финальные ассеты и документация.
4. **Каждая сессия** обновляет `PROJECT_STATE.md` (снимок «сейчас») и `CHANGELOG.md` (запись о сессии).
5. **Только нативный путь.** Звук — через аудиодвижок игры (world emitter, `audRadioStation`,
   AWC/audio-config). Внешние плееры, WASAPI-имитации и сторонние рантаймы радио исключены.
6. **Не выдавать гипотезу за факт.** «Проверено запуском» и «прочитано в коде» — разными словами;
   неизвестное помечается как неизвестное.
7. **work/ не копится.** В `work/` держим только рабочий набор: текущая сессия + её активный
   staging, ОДИН rollback-бэкап (staging + его сессия), активная проба, патченный vicerpf и
   RE-проект, пока его задача открыта. Всё отработанное (старые staging, старые сессии, prior/,
   старые бэкапы, downloads, prep, извлечённые файлы) удаляется в конце каждой сессии через
   `tools/work_hygiene.py` (сначала dry-run, затем удаление; в среде WorkBuddy `--apply` заменяется
   удалением того же списка через PowerShell/.NET — см. примечание про safe-delete shim в
   `docs/WORK_HYGIENE.md`, факт сессии 112). Архивный бэкап остаётся один.
   Папку игры, VODKA, git и assets/ не трогаем. Подробно — docs/WORK_HYGIENE.md.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN)
├─ PROJECT_STATE.md       текущее состояние: проверено / прочитано / гипотезы / дальше
├─ CHANGELOG.md           история сессий и прогонов
├─ docs/
│  ├─ TOOLS.md            каталог инструментов GTA VI
│  ├─ GAME_ENVIRONMENT.md игра, лаунчер VODKA, слои, папки модов
│  ├─ MODDING_NOTES.md    RPF9, загрузчики, аудио/AWC, текстуры, PSIN
│  ├─ RADIO_RESEARCH.md   как устроено радио GTA VI и нативный путь
│  ├─ RADIO_PRIOR_ART.md  обзор чужих радио-модов GTA VI (кто что сделал, что взять)
│  ├─ KONCHELGA_ROADMAP.md стены, реестр опровергнутого, страховка от кругов
│  ├─ RADIO_FULL_PICTURE.md полная картина по радио через v0.47.0 / сессию 117 (§15–§17): перебивки, треки, названия, эфир, 2-я станция, лимиты
│  ├─ EDITOR_ADAPTER.md   адаптер и сборка SIX Radio Editor: six.radio.source/1 и six.radio.project/1, идентификаторы, коллизии, editor_build.py, Electron-мост (ступени 1–2)
│  └─ ROADMAP.md          будущие моды: пропсы, одежда, машины, город
├─ tools/                 общие скрипты (fetch-tools.ps1, аудит AWC/банков/цепочек)
├─ ui/
│  ├─ README.md           SIX Radio Editor: статус, происхождение, сборка
│  └─ six-radio-editor/   набросок интерфейса редактора станций 0.1.0 (React/Vite + Electron, ZIP-манифест six.radio.source/1)
├─ mods/
│  ├─ README.md           список модов
│  └─ konchelga_radio/    ★ мод «POSHLAYA MOLLY» (нативная радиостанция)
│     ├─ tools/           генератор, сборки, гейты, session.py, тесты
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.12.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.41.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты (сессия 118: 271 OK, 0 fail/error, skipped=56 исторические; нужен Python 3.10 с capstone)
# v0.47.0 установлен (session 117 CLOSED, прогон 61 разобран); prepare нужен только для новой сборки NN:
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\session<NN>\staging-vX.Y.Z --probe work\probe\konchelga_probe_vX.Y.Z.dll
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
