# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Слой v0.46.0 установлен — READY к прогону 60 (сессия 116, игра после установки не запускалась)**
([`run60/PROTOCOL.md`](mods/konchelga_radio/evidence/run60/PROTOCOL.md),
[`build-v0.46.0.json`](mods/konchelga_radio/evidence/run60/build-v0.46.0.json),
[`post-install-verify.json`](mods/konchelga_radio/evidence/run60/post-install-verify.json)):
- **3 трека в порядке TL:** 1 «Буду твоим пёсиком» (budu, `trackid 1003`) → 2 «Райские цветы» (rayskiye,
  `trackid 1005`) → 3 **«Beamer Boy»** (`beamer_boy`, `trackid 1006`, AWC 6 195 696 Б, Opus CBR 256k/20 мс
  9006×640 Б, 180.094 с, −10.3 LUFS, банк ID **4992 = 0x1380**).
- **Циклический порядок и «живой эфир» (O1):** `flags_byte 2→3` в нашем `class-16` (`+0x184`): бит 1 —
  случайный первый трек при пустой истории, бит 0 — штатный последовательный путь `0x245E880`
  (`list[(i+1) % 3]` по кольцу истории, **без `track_select`**). Ожидается: вход на любой трек → строго
  1→2→3→1, после здорового `kill(7)` новый трек приходит без длинной тишины.
- **Теги исполнителя разведены:** у каждого трека свой class-7 объект (`0x2EEBD017` / `0xE53E38CB` /
  `0x95E3B5A7`, текст «POSHLAYA MOLLY») — тег-фильтр (сравнивает указатели) не отклоняет наши треки.
- **Гейты:** 16 новых тестов OK, `session.py tests` 224 OK (после гигиены skipped=56 — исторические),
  `prerun_verify --profile v46` PASS на staging и на извлечённых из VODKA файлах, негативы v45/v46 FAIL,
  `vicerpf mod check` 34 files / 0 errors / 4 известных warning, `probe_offset_audit` 89/89, Rust 34/34,
  post-install read-back **`ALL_PASS: true`** (установленный `audio.rpf` SHA `f5960d59…5cac6`).
- **Ждёт прогона 60 (владелец, по факту):** все 3 трека, порядок 1→2→3→1, HUD «Beamer Boy» / `POSHLAYA MOLLY`,
  без перебивок, программа 100 % music. **Откат:** `work/session113/staging-v0.45.0` + проба v0.41.0.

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
- [ ] **Прогон 60 (v0.46.0, владелец, по факту):** все 3 трека; вход на любой трек → строгий цикл 1→2→3→1;
  после здорового `kill(7)` новый поток без длинной тишины; HUD «Beamer Boy» / `POSHLAYA MOLLY`; без
  перебивок. Протокол — [`run60/PROTOCOL.md`](mods/konchelga_radio/evidence/run60/PROTOCOL.md).
- [ ] **Плейлисты N > 2 — «живой эфир» с циклическим порядком плейлиста (принцип владельца):** точка входа
  любая (не обязательно первая песня и не обязательно с начала трека), но порядок дальше строго по плейлисту
  («после №4 идёт №5»). Механика найдена (`0x245E880`, `0x1140970`, `0xF3D4F0`, `0x1BE0D70`, `0x245F090`) —
  план в `docs/KONCHELGA_ROADMAP.md`; зависит от RE O1 и пилота 3–4 трека.
- [ ] **Вторая станция → прогон 61:** проверить рост UI-таблицы колеса (сейчас `atArray` 25/25, запас 0) и
  счётчик станций class-14 (байт, до 255); свой музыкальный` program` повторяем нашей схемой class-30/31.
- [ ] Свои джинглы/перебивки (по желанию владельца — сейчас стоковые перебивки убраны); перенос AWC из
  временного хоста `flash_fm.rpf` в финальный собственный пак; адаптер SIX Radio Editor (UI-работу можно
  начинать сейчас, «сборка мода» в редакторе — после RE O1, пилота N=3–4 и второй станции); покрытие
  `VOICE_WATCH`; A2 (D66) при рецидиве.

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
│  ├─ RADIO_FULL_PICTURE.md полная картина по радио через v0.46.0 / сессию 116 (§15–§16): перебивки, треки, названия, эфир, лимиты
│  └─ ROADMAP.md          будущие моды: пропсы, одежда, машины, город
├─ tools/                 общие скрипты (fetch-tools.ps1, аудит AWC/банков/цепочек)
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
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты (сессия 116: 224 OK, 0 fail/error; после гигиены skipped=56 — исторические, тесты v0.46.0 — 0 skip; нужен Python 3.10 с capstone)
# v0.46.0 установлен (session 116 READY, ждёт прогона 60); prepare нужен только для новой сборки NN:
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
