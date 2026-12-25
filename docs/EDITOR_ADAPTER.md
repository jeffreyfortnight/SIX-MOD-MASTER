# SIX Radio Editor → Konchelga Radio: адаптер и сборка слоя (ступени 1–2)

Обновлено: 2026-12-25 (сессия 120). Исходники редактора — [`ui/six-radio-editor/`](../ui/six-radio-editor/README.md),
адаптер (валидация + план, read-only) — [`mods/konchelga_radio/tools/editor_adapter.py`](../mods/konchelga_radio/tools/editor_adapter.py),
сборщик слоя (build/verify/install/rollback) — [`mods/konchelga_radio/tools/editor_build.py`](../mods/konchelga_radio/tools/editor_build.py),
Electron-мост — [`ui/six-radio-editor/bridge-core.cjs`](../ui/six-radio-editor/bridge-core.cjs),
[`preload.cjs`](../ui/six-radio-editor/preload.cjs), [`desktop.cjs`](../ui/six-radio-editor/desktop.cjs),
тесты — [`test_editor_adapter.py`](../mods/konchelga_radio/tools/test_editor_adapter.py),
[`test_editor_build.py`](../mods/konchelga_radio/tools/test_editor_build.py),
[`bridge-core.test.cjs`](../ui/six-radio-editor/bridge-core.test.cjs).

## Статус

| Ступень | Что | Статус |
|---|---|---|
| **1. Валидация + план идентификаторов + коллизии** | `validate` и `plan`: строгая проверка ZIP/манифеста/иконки/треков и лимитов редактора; детерминированные игровые имена, хеши и `trackid`; проверка каждого идентификатора на коллизии по текущему staging-слою (сток + наши станции) | **Сделано (сессия 118), офлайн, read-only.** 29 тестов (в сессии 120 расширены до **50**: `nameLocales`, `keepOriginalLoudness`, проектный бандл, план N станций, пины); `session.py tests` — **309 OK** / skipped 56 |
| **2. Генерация слоя** | Мульти-станционный проект (`six.radio.project/1`), AWC (Opus CBR 256k / 20 мс, 640 Б, −10.3 LUFS / TP ≤ −1.0 dBTP по умолчанию или оригинал по флагу), объекты `music_common`/`sounds_common`, `BankSizes`, `radiostationmetadata.zmt`, иконка в `ttdb_ui.ttpf` (768×768 → 512×512), метки 13 локалей, staging + установка с бэкапом/откатом | **Сделано (сессия 120), офлайн.** `editor_build.py`: `plan`/`build`/`verify`/`install`/`rollback`/`targets`; 17 тестов (вкл. интеграционный build+rebuild с кэшем AWC); изолированный smoke install → upgrade → rollback → uninstall — PASS. VODKA и игра не трогались |
| **3. Electron-мост** | `bridge-core.cjs` (pure Node, валидация всех IPC-полезных нагрузок, задания, блокировка цели, отмена, SSRF-проверки), `preload.cjs` (sandbox, `window.sixBridge`), `desktop.cjs` (IPC `six:*`) | **Сделано (сессия 120) на уровне main-процесса.** `node --test bridge-core.test.cjs` — **12/12**; реальный smoke `info`/`targets`/`plan` — ок. **Renderer подключён в сессии 123** (`src/bridge.ts`, `src/Release.tsx`, `src/studio.ts` `projectBundle`): вкладка Release — цель (VODKA / custom), Check (plan), Build layer, Verify installed, Install to target, Rollback, Cancel, событийный лог `six:event`, пины `trackid`, чекбокс «оригинал»; в станции — 13 локалей имени, иконка из URL (SSRF-фильтр моста); tsc 0 ошибок, `vite build` OK, бандл `six.radio.project/1` из рендерера проверен `editor_build.py plan` (`ok: true`). GUI-прогон Electron — за владельцем |

Адаптер (`editor_adapter.py`) ничего не пишет в игровую папку, в VODKA и в staging; единственная запись — `--json PATH`.
Сборщик пишет только в новый `--out` (staging), кэш AWC (`--cache-dir`), state/journal/backup-корень вне `mods_dir`;
установка/откат требуют `--closed` и не запускают и не убивают процессы.

## Вход: ZIP редактора (`six.radio.source/1`)

Редактор (`ui/six-radio-editor/src/studio.ts` → `pack()`) собирает ZIP:

```
station.json      schema "six.radio.source/1", stationId, name, mode "add", icon "icon.png", tracks[]
icon.png          768×768 PNG (canvas.toDataURL)
audio/NNN.<ext>   треки в порядке воспроизведения; mp3|wav|flac|ogg|m4a|opus|aac, без перекодирования
```

Элемент `tracks[]`: `id`, `title`, `artist`, `durationMs`, `path`, необязательный `source` (исходное имя файла,
не путь). Лимиты взяты из `restore()` редактора и его README: манифест ≤ 2 МБ, иконка ≤ 8 МБ и 768×768,
файл ≤ 500 МБ, треков ≤ 5000, `title` ≤ 120, `artist` ≤ 100, `name` после `trim` ≤ 36.
Необязательные поля ступени 2 — `nameLocales` и `keepOriginalLoudness` (см. «Ступень 2» ниже); без них манифест
валиден как раньше.

### Что проверяет `validate`

- **Архив:** читаемый ZIP (или распакованная папка); без зашифрованных записей, дублей имён, каталогов,
  обратных слэшей; допустимы только `station.json`, `icon.png`, `audio/<цифры>.<ext>`; каждое аудио
  в `audio/` должно быть указано в манифесте, и наоборот; `--deep` потоково читает каждый аудиофайл и
  проверяет CRC/размер.
- **Манифест:** `schema == "six.radio.source/1"`, `mode == "add"`, непустой `stationId` (≤ 128), `icon == "icon.png"`;
  `name` после `trim` 1..36 символов; без управляющих символов.
- **Иконка:** PNG-сигнатура, `IHDR` ровно 768×768; не 8-битный RGB/RGBA — только предупреждение
  (на ступени 2 всё равно конвертируется).
- **Треки:** `id` уникальны и непусты; `title` 1..120, `artist` 1..100; `durationMs` — целое > 0 (не `bool`);
  `path` по маске `audio/<цифры>.<ext>`, уникальны, файл есть, размер 1..500 МБ; `source` (если есть) —
  имя файла, не путь (`/` и `\` запрещены).
- **Предупреждения (не блокируют):** обрезанные пробелы (`trimmed`), одинаковые `title+artist`
  (`dup_title_artist`), одинаковые `source`+размер (`dup_source_size` — то же правило, по которому редактор
  считает треки дублями), суммарное аудио > 512 МБ (`large_station`), формат иконки (`icon_format`).

Коды ошибок и предупреждений — в `Issue.code` (JSON-отчёт `--json`).

## Контракт имён и хешей (`plan`)

Повторяет вручную собранные станции; эталон — MOBLAND из v0.47.0 (проверено golden-тестами: все хеши
`MOB_TRACKS` воспроизводятся формулами).

| Сущность | Имя / формула | Хеш |
|---|---|---|
| `slug` станции | ascii-lowercase из `name`, кириллица транслитерируется, не буквы/цифры → `_`, ≤ 20 символов (по границе слова) | — |
| Станция | `radio_<slug>` | `joaat(label)`; `name64` (MurmurHash3 x64_128 low64, lower-case) = ключ иконки в `ttdb_ui.ttpf` |
| Плейлист (TL) | `<slug>_music_tracklist` | `joaat(label)` |
| `track_slug` | из `title` (≤ 24, по границе слова), пустой → `track_NN`, дубли → `_2`, `_3`… | — |
| Поток (AWC) | `<slug>_<track_slug>` | `wave = joaat(stream)` (cid AWC = младшие 29 бит) |
| Контейнер (хост) | `joaat("core.radiostation.flash_fm/" + stream)` | временный хост `flash_fm.rpf` |
| Имя в table1 | `Core.RadioStation.flash_fm\<stream>` | — |
| Метки трека | `<slug>_track_<track_slug>`, `<slug>_tag_<track_slug>`, `<slug>_sound_<track_slug>` | `track = joaat(track label)`, `tag = joaat(tag label)`, `sound = joaat(sound label)`, `leaf = joaat(sound label + "__wave")` |
| Заголовок / исполнитель | `title_text = title.upper()`, `tag_text = artist.upper()` | `title = joaat(title_text)` |
| RTT / RTB | `RTT_%08X` / `RTB_%08X` от `sound` | `joaat(label)` |
| Ключи меток HUD | `joaat("<trackid>S")`, `joaat("<trackid>A")` | в `trackid.zldbmt` + `global.zldbmt` всех 13 локалей |
| Ключ заголовка / станции | `title` и хеш станции | в `global.zldbmt` всех 13 локалей |

`trackid`: наименьшие свободные номера в диапазоне **1001..15102** (там живут все 854 стоковых `trackid`);
свободен = ключи `S` и `A` отсутствуют и в `trackid.zldbmt`, и в `global.zldbmt` всех 13 локалей
(объединение по локалям, сток + наши). В v0.47.0 занято 860 (854 + 6 наших), первые свободные после
1012 — `1013, 1014, 1018, 1020, 1022, …`; при нехватке — ошибка `trackids`.

### Проверки коллизий (`StagingRegistry`)

Реестр читается из staging-слоя (по умолчанию `work/session117/staging-v0.47.0`; другой — `--staging`):
`music_common` (объекты + `ext`), `sounds_common` (объекты + `sref` + сырые байты), `BankSizes` (сырые байты),
`class-14` (хеши зарегистрированных станций), `table1` (имена контейнеров), JSON меток 13 локалей.

| Идентификатор | Где ищется коллизия | Код ошибки |
|---|---|---|
| Хеш станции | `class-14`, объекты/ext `music_common`, ключи `zldbmt` | `station_taken`, `station_hash_taken`, `station_key_taken` |
| Хеш TL | объекты/ext `music_common` | `tl_hash_taken` |
| `track`, `title`, `tag`, `rtt`, `rtb` | объекты/ext `music_common` | `music_hash_taken` |
| `sound`, `leaf` | объекты `sounds_common`, `sref`, `ext` `music_common` | `sound_hash_taken`, `sound_ext_taken` |
| `container`, `wave` | сырые байты `sounds_common` и `BankSizes` (4 байта LE) | `container_taken`, `wave_taken` |
| Ключ заголовка | ключи `zldbmt` | `title_key_taken` |
| Ключи `S`/`A` | ключи `zldbmt` | `label_key_taken` |
| Имя в table1 | декодированная `table1` `sounds_common` | `table1_taken` |
| Дубли внутри плана | хеши, ключи, `trackid` | `plan_dup_hash`, `plan_dup_key`, `plan_dup_trackid` |

Не проверяется адаптером (ступень 1, read-only): ключ иконки `name64` против `ttdb_ui.ttpf`/ZMT, `cid` AWC против
существующих AWC, `class-14`/`BankSizes` свободные индексы — это проверяют гейты сборщика (`editor_build.py`,
ступень 2: `mod_check`, read-back бинарников, diff дерева, сверка иконок/меток/ZMT).

## CLI

```powershell
$py = "C:\Users\ItcyP\AppData\Local\Programs\Python\Python310\python.exe"
& $py mods\konchelga_radio\tools\editor_adapter.py validate station.zip --deep --json work\session118\validate.json
& $py mods\konchelga_radio\tools\editor_adapter.py plan station.zip --json work\session118\plan.json
# другой слой для проверки коллизий:
& $py mods\konchelga_radio\tools\editor_adapter.py plan station.zip --staging work\sessionNN\staging-vX.Y.Z
```

Коды возврата: `0` — ок; `1` — ошибки валидации или коллизии; `2` — использование / ввод-вывод /
реестр staging недоступен. `plan` при ошибках валидации ничего не планирует и возвращает `1`.

## Проверено в сессии 118

- `test_editor_adapter.py` — **29 тестов OK**: golden-хеши MOBLAND (станция, TL, трек `starburster`: все 9
  хешей + имя table1 + ключи меток), `slugify`/`assign_track_slugs`, аллокация `trackid`, 14 негативных
  кейсов валидации, лимиты, `--deep` CRC, предупреждения, коллизии на синтетическом реестре, реальный
  staging v0.47.0 (13 локалей, 143 станции, 1 715 ключей `trackid`, 4 996 имён table1, `is_trackid_taken`
  для 1003/1005/1006/1008/1010/1012 и свободный 1013), CLI (`validate`/`plan`, коды 0/1/2).
- `session.py tests` — **271 OK** (`skipped=56`, 0 fail/error): 242 прежних + 29 новых.
- Ручная проверка на staging v0.47.0: свежая станция `Night Drive FM` (2 трека) — `plan: OK`, `trackid`
  1013/1014, коллизий 0; копия `MOBLAND` с теми же треками — `plan: FAIL`, 20 коллизий (`station_taken`,
  `tl_hash_taken`, `container_taken`, `wave_taken`, `table1_taken`, `title_key_taken`, `music_hash_taken`,
  `sound_hash_taken` и др.); кириллическое имя `Ночной Драйв` → `radio_nochnoy_drayv`.

## Ступень 2: проект, переводы имён, громкость, пины

Требования владельца (сессия 119, 25.12.2026; сводка — `ui/README.md` «Ответы владельца»): проект — несколько
станций (любое количество; добавил позже — пересборка), установка из редактора с профилями лаунчеров (сейчас
VODKA `mods\rpf`), иконка из любой картинки, нормализация громкости под сток по умолчанию + чекбокс «оставить
оригинал» с предупреждением, имя станции — базовое + переводы по 13 локалям (интерфейс английский), плейлист —
перетаскиванием, по умолчанию музыкальная программа без перебивок.

Манифест `six.radio.source/1` дополнен необязательными полями (отсутствие допустимо, ступень 1 работает как раньше):

- **`nameLocales`** — `{локаль: имя}` для 13 игровых локалей (`american`, `brazilian`, `chinesesimp`, `chinesetrad`,
  `french`, `german`, `italian`, `japanese`, `korean`, `mexican`, `polish`, `russian`, `spanish`). Принимаются
  псевдонимы: `en`/`en-US`/`en-GB`/`english` → `american`, `pt`/`pt-BR` → `brazilian`, `zh`/`zh-CN`/`zh-Hans` →
  `chinesesimp`, `zh-TW`/`zh-HK`/`zh-Hant` → `chinesetrad`, `fr`, `de`, `it`, `ja`, `ko`, `es-MX` → `mexican`,
  `pl`, `ru`, `es` → `spanish` (регистр и `_`/`-` не важны). Имя локали — те же лимиты, что у базового `name`
  (1..36 после `trim`, без управляющих символов); неизвестная локаль → `nameLocales_unknown`, дубль после
  псевдонимов → `nameLocales_dup`. В игре берётся имя локали игрока, иначе базовое `name`; ключ станции в
  `global.zldbmt` один и тот же (хеш станции), меняется только текст.
- **`keepOriginalLoudness`** — `bool` (по умолчанию `false`): `true` отключает нормализацию для всех треков станции
  (в план/сборку пишется предупреждение `keep_original_loudness`). Флаг CLI `--keep-original-loudness` включает его
  для всех станций проекта.

### Проектный бандл (`six.radio.project/1`)

```
project.json      {"schema": "six.radio.project/1", "stations": [{"dir": "stations/1"}, ...],
                   "keepOriginalLoudness": false}
stations/1/station.json, icon.png, audio/NNN.<ext>
stations/2/...
```

ZIP или распакованная папка. `dir` — безопасный относительный путь без `..`/`\`, папки станций не пересекаются;
посторонние файлы вне `project.json` и объявленных папок запрещены (`project_stray_file`). Порядок станций в
`project.json` = порядок в проекте (влияет на `WheelPosition`). Вместо бандла можно передать N отдельных ZIP/папок
станций — план строится по ним в порядке аргументов.

### План N станций (`plan-project` / `plan --project`)

- `track_slug`: `slugify(title, 24)`; если slug пуст (CJK/эмодзи и т.п.) — `trk_<joaat(title) 8hex>`; одинаковые
  slug'и внутри станции получают суффиксы `_2`, `_3`…, причём привязка slug к треку стабильна к перестановке
  плейлиста: при равенстве slug'ов приоритет у меньшего `id` трека редактора (не позиции).
- Заголовочный объект каждого трека — `<slug>_title_<track_slug>` (уникальный на трек, не зависит от совпадения
  названий песен со стоком или между станциями); `title`-ключ в `global.zldbmt` — хеш этого label.
- `WheelPosition` = `max(существующие < 99000) + 1000*k` (Radio Off = 99000, `0x48535026`; поле u32 в `+0x0C`
  class-16); при `class-14 > 255` — ошибка `class14_limit`; больше доказанного лимита колеса (26 станций в UI,
  run 61) — предупреждение `wheel_capacity_unproven`.
- **Пины `trackid`**: `--pins FILE`, где FILE — либо `{stationId: {trackId: trackid}}`, либо JSON предыдущего отчёта
  `plan-project`/`build` (секции `identity`/`project` или `pins`). Пин сохраняет `trackid` неизменного трека между
  пересборками (внутри AWC зашит `MK_TRACKID`); невалидный пин (bool, 0, > 15102, дробный, дубль, чужой трек) —
  ошибка. Новые треки получают наименьшие свободные номера 1001..15102.

## Сборщик слоя (`editor_build.py`, ступень 2)

CLI: `targets | plan | build | verify | install | rollback`; stdout — только финальный JSON, прогресс — в stderr.
Коды возврата: `0` — ок; `1` — ошибка валидации/коллизии/гейта/установки/read-back; `2` — использование/окружение/
отказ небезопасной операции.

### `build` — что делает

Вход: один или несколько источников (`sources...` или `--project PATH`), база `--staging` (по умолчанию
`work/session117/staging-v0.47.0` = сток + POSHLAYA MOLLY + MOBLAND), `--out` (новая папка, должна не существовать),
`--cache-dir`, `--pins`, `--keep-original-loudness`, `--version`.

1. **Аудио:** ffmpeg декодирует в 48 кГц стерео float WAV (`-vn`) → EBU R128 замер → цикл нормализации
   (gain + look-ahead лимитер) до −10.3 LUFS ±0.3 и TP ≤ −1.0 dBTP, не более 12 итераций, fail-closed; при
   `keepOriginalLoudness` — без нормализации, с предупреждением → Opus CBR 256 kbps / 20 мс (пакеты ровно 640 Б)
   → `make_awc.py` (`MK_TRACKID` = trackid, 7-точечная стоковая сетка меток). Кэш AWC на диске по ключу содержимого
   (исходный файл + параметры + stream + trackid + версия конвейера): добавление/перестановка треков не
   перекодирует неизменные.
2. **`music_common` (схема 86):** `class-14` +4*K ссылок (u8 счётчик ≤ 255); на трек — объекты tag (class-7),
   title (class-12), track (class-15), RTT, RTB; на станцию — **чистый** прямой треклист class-17 стоковой формы
   (`b[1]=0x04`, размер `0x4C+4*N`, N+1 reloc — не переразмеренный грязный клон) и class-16, клонированный с
   проверенной музыкальной станции №1 (`0xEC536D31`, 19 слотов → TL, пары `(178, 10485)`, `flags_byte=3`,
   `WheelPosition < 99000`). Все существующие объекты и строки ext побайтно те же.
3. **`sounds_common` (схема 166):** пары class-8 + leaf, строки sref, секция 1 (существующие ID банков не меняются),
   `ext_rel`, имена table1 перекодируются кодеком b43 (round-trip сверяется).
4. **`BankSizes` (схема 26):** строки дописываются в конец объекта, count/offsets сдвигаются.
5. **`radiostationmetadata.zmt`:** существующие элементы сохранены (pack → convert XML → дописать элементы → pack →
   сверка бинарника и XML; неизменённый round-trip проверяется первым).
6. **Иконка:** 768×768 PNG редактора → 512×512 RGBA PNG (Lanczos) в `data/ttdb/ui/ttdb_ui.ttpf/<label>.png`;
   vicerpf кодирует новую BC7-текстуру по `name64(label)`. **768×768 vicerpf отклоняет** («none of 768 x 768
   vicerpf reads to take a new one's form from») — проверено в сессии 120; 512×512 (размер иконок PM/MOBLAND,
   доказанных в run 59–61) принимается и декодируется обратно 512×512.
7. **Метки:** `trackid.zldbmt.json` и `global.zldbmt.json` во всех 13 локалях; ключ станции = имя из
   `nameLocales[локаль]` с откатом на базовое имя; старые ключи не перезаписываются.
8. **Гейты (fail-closed):** внутренний read-back каждого пропатченного бинарника, diff дерева, проверка манифеста,
   `vicerpf mod check` (0 ошибок; каждое предупреждение о новой иконке должно явно содержать `is added as <name64>`).

### `install` / `rollback` / `verify` / `targets`

- Профили: `vodka` (`C:\unreal_project\VODKA\mods`, слой `vodka`) и `custom` (явный `--custom-mods-dir` — другой
  лаунчер или изолированная папка для тестов).
- Требуют `--closed` **и** проверки `tasklist`, что `game_scarlett_master.exe` не запущен; для VODKA — что нет
  сессии `session.py` в состоянии READY.
- Отказы: `mods_dir` пересекается с папкой игры, корнем диска, staging, репозиторием или защищёнными путями `work/`;
  неизвестный профиль; нет точки отката.
- Бэкап текущего установленного пакета — во внешний `--backup-root` **вне** `mods_dir`; постоянный журнал и
  state-файл на цель (переживают перезапуск редактора).
- `vicerpf mod install` (атомарен), затем post-install read-back через vicerpf: `cat`/`convert`/`verify` + сверка
  BC7 с PIL, `mods.json`, `packlist_rel.txt`, AWC побайтно, метки 13 локалей, ZMT, иконки → `ALL_PASS`.
- `rollback` переустанавливает сохранённый предыдущий пакет (или `vicerpf mod uninstall`, если до этого пакета не
  было) и проверяет установленные архивы против него.
- `verify` — read-only read-back установленного архива против ожидаемого staging/пакета; `targets` — read-only
  статус профиля/окружения (инструменты, Python, игра запущена, наличие базы, доступен ли откат).

## Electron-мост

- `bridge-core.cjs` — чистый Node (без Electron): класс `Bridge` с методами `info/targets/status/plan/build/verify/
  install/rollback/cancel/cancelAll/iconFromUrl/library`, события через `setEventSink` (`job`-события). Каждая полезная
  нагрузка IPC проверяется по белому списку ключей и типов (лишние ключи → `invalid_payload`); `install` принимает
  только `jobId` ранее собранной и проверенной сборки и заново сверяет SHA манифеста; цель блокируется на время
  операции (`activeTargets` → `target_busy`); есть таймауты и отмена (kill дерева процессов); `iconFromUrl` — только
  http/https, запрет приватных/локальных адресов и редиректов на них, лимит размера, проверка сигнатуры изображения.
  `library()` (сессия 124) — read-only библиотека базового слоя: читает `<mods>/konchelga_radio/editor_library.json`
  рядом с resolved `toolsDir` (схема `six.radio.library/1`), иконки станций отдаёт data-URL (PNG/JPEG/WebP,
  ≤ 4 МБ, только внутри папки мода, path traversal отбрасывается), битые/неполные треки и станции пропускает,
  Python не запускает; при отсутствии/поломке манифеста возвращает `ok:false` с кодом `library_not_found`/
  `library_invalid`/`tools_not_found` и `base_layer:null`.
- `preload.cjs` — sandboxed preload (`contextIsolation: true`, `sandbox: true`, `nodeIntegration: false`), отдаёт
  `window.sixBridge`: `isDesktop`, `info`, `targets`, `status`, `plan`, `build`, `verify`, `install`, `rollback`,
  `cancel`, `iconFromUrl`, `library`, `onEvent(cb) → unsubscribe` (актуальный полный список методов мастера подключения
  и диска в сессии 125 — в подразделе «Мост сессии 125» ниже). Никакого `fs`/`child_process` в renderer.
- `desktop.cjs` — IPC-каналы `six:info|targets|status|plan|build|verify|install|rollback|cancel|icon-from-url|library`
  и события `six:event`; всё сводится в `Bridge`.
- **Renderer (сессия 123):** `src/bridge.ts` — типизированный клиент `window.sixBridge` (`getBridge()` → `null` в
  обычном браузере, тогда Release показывает баннер и доступен только экспорт проектного бандла); `src/Release.tsx`
  — вкладка **Release** (англ. подписи): выбор цели `vodka`/`custom` + `targets` статус (установленный мод, наличие
  отката, `game_running`, база staging, инструменты/Python), опции (глобальный чекбокс «keep original loudness» с
  предупреждением, переиспользование `trackid`-пинов из последнего `plan`/`build`, необязательная версия слоя),
  действия `Check (plan)` / `Build layer` / `Verify installed` / `Install to target` / `Rollback` / `Cancel job`
  (установка и откат требуют галочку «The game is closed» → `closedConfirmed: true`), таблица плана (станции,
  `trackid`, `hash`, `wheel_pos`), список issues/warnings, сырой JSON-отчёт и живой лог событий `six:event`
  (строки `log`, `job-start`, `job-end`). `src/studio.ts`: `LOCALES` (13), `Station.nameLocales` /
  `Station.keepOriginalLoudness`, `projectBundle(stations)` → ZIP `six.radio.project/1` (`project.json` +
  `stations/<k>/station.json`, `icon.png` 768×768 RGBA, `audio/NNN.<ext>` байт-в-байт) — тот же контракт, что
  принимает `editor_build.py plan/build --project`. `src/App.tsx`: вкладка Release, модалка станции
  «Translations & loudness» (13 локалей + чекбокс оригинала), «Icon from URL» (через `iconFromUrl` моста → 768×768).
  Проверено: `npx tsc --noEmit` — 0 ошибок, `npm run build` — OK (single-file `dist/index.html` 2.15 МБ), `node --test
  bridge-core.test.cjs` — 12/12, ZIP, собранный по структуре `projectBundle`, прогнан `editor_build.py plan --project`
  → `ok: true` (1 станция/1 трек, `trackid 1013`, `nameLocales` приняты, `keepOriginalLoudness` → предупреждение
  `original_loudness`, `pins` получены). GUI-запуск Electron в сессии не выполнялся.
- **Renderer (сессия 124):** два языка RU/EN (`src/i18n.tsx`: 253 ключа, `I18nProvider/useI18n`,
  `tracksWord`/`stationsWord`, `localStorage.sixLang`, по умолчанию `ru`; переключатель — в модалке «Настройки»;
  переведены `App.tsx`, `Player.tsx`, `Release.tsx`, ошибки `projectBundle` в `studio.ts`); вкладка «Мои
  радиостанции» = «Станции проекта» + read-only «В игре · базовый слой v0.47.0» (POSHLAYA MOLLY, MOBLAND из
  `editor_library.json` через `bridge.library()`) с карточкой станции; плейлист — выделение кликом, `Del` удаляет
  с отменой «Вернуть», `Esc` снимает выделение (одиночный клик по названию больше не играет — ▶ / двойной клик);
  «Собрать мод» сразу открывает Release; вкладка «Сборки» и экспорт ZIP исходников (`pack`) удалены. Release:
  «Уже в игре (базовый слой)» / «Добавятся из проекта» с чекбоксом «В сборке» у станции (`isIncluded`: демо
  исключено по умолчанию; порядок = порядок библиотеки → `wheel_pos`); предупреждение о 27+ станциях; подсказка о
  занятом имени базовой станции (клиентски, Python перепроверяет); `issues`+`warnings` объединяются, известные коды
  локализованы; `jobId` в `sessionStorage` (переживает переключение вкладок, но не перезапуск редактора), пины в
  `localStorage.sixPins`, профиль/версия — `sixProfile`/`sixVersion`; новая сборка сбрасывает прошлый job до
  старта; после Install/Rollback обновляется карточка цели. `editor_library.json` (схема `six.radio.library/1`):
  `base_layer {name, version, staging, wheel_total: 26, wheel_proven_total: 26, stations[{id, hash, name, label,
  wheel_pos, icon, tracks[{title, artist, duration_ms, trackid, stream}]}]}`; тест `tools/test_editor_library.py`
  сверяет манифест с `resolve_station` и со staging v0.47.0 (class-14, class-16 `wheel_pos`, TL class-17, метки
  `{trackid}S/A` во всех 13 локалях, иконки 512×512 PNG). **Ограничение:** `editor_build.py` по-прежнему только
  добавляет станции (`mode: "add"`) поверх базового слоя; правка POSHLAYA MOLLY / MOBLAND (режим `replace`)
  не реализована.

## Проверено в сессии 120

- `test_editor_adapter.py` — **50 тестов OK** (+21 к сессии 118): `nameLocales` (псевдонимы, дубли, лимиты,
  неизвестная локаль), `keepOriginalLoudness`, проектный бандл (`project.json`, порядок, безопасность `dir`,
  посторонние файлы), стабильные `track_slug` при перестановке, `WheelPosition`, `class14_limit`,
  `wheel_capacity_unproven`, пины (`pins_from_report`: секции `identity`/`project`/`pins`, отказ bool/0/>15102/дублей).
- `test_editor_build.py` — **17 тестов OK**: нормализация иконки (768→512, RGBA, ошибки), чистый TL, безопасность
  целей/путей, AWC-гейты на реальном staged `budu`, `plan_layer`, интеграционный `BuildIntegrationTests`
  (2 станции / 3 трека → пересборка с перестановкой и новыми треками + пины: попадания/промахи кэша 3/2,
  неизменные AWC байт-в-байт, trackid 1020/1022, порядок TL).
- `bridge-core.test.cjs` — **12/12** (`node --test`): валидация нагрузок и пинов (в т.ч. `__proto__`), полный
  жизненный цикл plan→build→verify→install→rollback на фейковом Python, `target_busy` при параллельной установке
  на ту же цель, отмена, SSRF-отказы `iconFromUrl`.
- `session.py tests` — **309 OK** (`skipped=56`, 0 fail/error): 242 прежних + 29 (сессия 118) + 21 + 17.
- Изолированный smoke установки (`work/session120/smoke_install.py`, профиль `custom`, папки в `work/session120`,
  настоящий `vicerpf` и 2 собранных staging: 2 станции, 4 трека): свежая установка `0.48.359114526` (10 AWC,
  13 локалей, иконки, ZMT) → обновление до `0.48.359114551` (бэкап вне `mods_dir`) → откат restore_package
  (версия `0.48.359114526`, `ALL_PASS`) → повторный откат отказ `no_rollback_point` → установка + откат-удаление
  (`verify_uninstalled` ок). Семь негативных проверок (без `--closed`, `mods_dir` = папка игры/репозиторий,
  неизвестный профиль, нет точки отката) — все отказы с кодом 2. Реальный VODKA-фингерпринт не изменился.
- Реальный smoke моста (Electron main-процесс без окна): `info` → `toolsReady=true, pythonReady=true`,
  `targets` (профиль `custom`) → `game_running=false, base_exists=true`, `plan(null)` → `invalid_payload` без
  создания папок.

## Проверено в сессии 124

- `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (single-file `dist/index.html` 2.19 МБ).
- `node --test bridge-core.test.cjs` — **15/15** (+3: `library()` — валидный манифест с data-URL иконкой, отсев
  path traversal и битых треков без запуска Python; fail-closed при отсутствующем/битом манифесте, чужой схеме и
  пустом `toolsDir`; реальный `editor_library.json` репозитория → POSHLAYA MOLLY + MOBLAND, иконки > 1 КБ).
- `session.py tests` — **312 OK** (`skipped=56`, 0 fail/error): +3 (`test_editor_library.py`).
- Изолированный Playwright-смоук Electron-окна (`work/session124/ui_smoke.cjs`; `--user-data-dir` + APPDATA/
  LOCALAPPDATA/`SIX_EDITOR_HOME` внутри `work/session124`, профиль владельца не затрагивается): онбординг →
  «Мои радиостанции» (POSHLAYA MOLLY, MOBLAND, карточка MOBLAND с треками) → новая станция «Night Drive FM» (иконка
  512 PNG → 768, 3 демо-mp3) → клик по строке выделяет, `Del` удаляет (3→2 трека), тост «Вернуть» возвращает трек на
  прежнее место → `Del` в поле поиска игнорируется → «Собрать мод» открывает Release без модалки → **реальный
  `plan` через мост и Python** (`ok`, `Night Drive FM`: хэш `0x3B0E9731`, колесо `26000`, TL `0x0CBB33D2`, trackid
  `1013/1014/1018`, локализованное предупреждение `wheel_capacity_unproven`) → вторая станция «Second FM» →
  `plan` двух станций сразу (`Second FM` 26000 / `Night Drive FM` 27000, 6 треков) и пины первого плана
  переиспользованы (1013/1014/1018) → чекбокс «В сборке» меняет предупреждение (28 → 27 станций) → переключение
  EN/RU (вкладки, настройки, библиотека) → 0 ошибок консоли. Скриншоты — `work/session124/shots/`.
- Упакованная сборка: `release/SIX-Radio-Editor.exe` (portable x64, 82 682 701 Б, sha256
  `ef7b19cf87d86dd9c5420d81e06507f649d00d3e305de29e4f0335dffe07091d`, `release/SHA256.txt`); Playwright-смоук
  `release/win-unpacked/SIX Radio Editor.exe` — окно «SIX RADIO EDITOR», 3 вкладки, `window.sixBridge.library()`,
  POSHLAYA MOLLY и MOBLAND с иконками (data-URL, `naturalWidth > 0`) — PASS (`work/session124/pkg_smoke.cjs`).
- **Не проверено:** реальные Build/Install/Rollback из GUI; правка базовых станций.

## Мост сессии 125 (0.2.0, самодостаточная раздача `SIX RADIO EDITOR`)

- **Самодостаточность:** `editor_adapter.py` и `editor_build.py` больше не жёстко привязаны к репозиторию:
  `DEFAULT_STAGING` = `SIX_BASE_STAGING` → `<runtime>/base-layer` → `work/session117/staging-v0.47.0`;
  `DEFAULT_VICERPF` = `SIX_VICERPF` → `<runtime>/vicerpf/vicerpf.exe` → dev-билд; `SIX_GAME_DIR`, `SIX_VODKA_MODS`,
  `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES`/`VICERPF_NAMES`, `SIX_EDITOR_HOME`, `SIX_EDITOR_CACHE_DIR`/
  `SIX_EDITOR_STATE_DIR`/`SIX_EDITOR_BACKUP_DIR`. В пакете `MOD` = `<папка>/resources/runtime` (`tools/`, `base-layer/`,
  `vicerpf/`, `editor_library.json`, `assets/icons/`, `evidence/build-v0330.json`, `runtime-manifest.json`).
  Встроен официальный **`vicerpf` v0.13.0** (zip SHA-256 `9ba3f8a6313f943589366c3df5107cd8bef8e7ff44d7a54f8a5495ea0129df28`);
  `editor_build.py` нормализует ключи `.zldbmt` JSON через `_canon_label_map` (поддерживает и имена лейблов из нового
  vicerpf, и `0x…` ключи — сравнение по `joaat` хэшам). Проверено интеграционным прогоном с v0.13.0 (18 OK).
- **`SETUP_KEYS` без `repoDir`:** `["vodkaDir","gameDir","pythonPath","ffmpegDir","namesFile","baseStaging","vicerpfPath"]`.
  Любой `repoDir` во входных данных → `invalid_payload`; при чтении старого конфига ключ игнорируется/вычищается.
  Отчёт `_setupReport(draft)`: поля `vodkaDir` (`ok` = папка лаунчера или `mods` есть; `mods/rpf` и `vicerpf_mods.dll` —
  отдельные булевы, отсутствие loader идёт в `warnings: ["loader"]` и **не** блокирует `ready`), `gameDir` (проверка
  `game_scarlett_master.exe`), `python` (`version`, `pillow`; отсутствие Pillow → код в `missing`), `ffmpeg` (`dir`,
  `ffmpeg.exe`+`ffprobe.exe`), `names` (`path`, `exists`), `baseStaging`, `vicerpf`, `tools`, `bundled`, `ready`,
  `missing`, `warnings`, `setupDone` (`cfg.setupDone === true` — именно этот флаг управляет первым блокирующим
  показом мастера, а не `ready`, чтобы автоопределение на чистой машине всё равно показало мастер).
- **Методы и IPC/preload:** `setup()`, `checkSetup(draft)` (live-проверка переданных полей без записи конфига;
  `VODKA\mods` и `.exe`-путь нормализуются), `saveSetup(payload)` (whitelist ключей, нормализация путей, `setupDone`
  булев, сохранение `toolsDir` из прежнего конфига, запись UTF-8 без BOM, возврат свежего отчёта). Каналы `six:setup`,
  `six:setup-check`, `six:setup-save` (и прежний маршрут через `six:setup` с action — см. `desktop.cjs`/`preload.cjs`),
  `six:setup-action` (`install_python`, `install_ffmpeg`, `build_names`, `install_loader` — single-flight
  `_setupActionRunning`, прогресс/события `setup-action-start`/`setup-progress`/`setup-action-end` через `six:event`).
  `six:storage-info` → `storageInfo()`, `six:cleanup-temp` → `cleanupTemp()` (`{code:"task_running"}` при активных
  заданиях/установках, чистит только перечисленное в `ui/six-radio-editor/README.md` с исключением активных job и
  сенситивных папок, вызывает `clearWebCache()`), `six:open-path` (только внутри `homeDir`, блокировка запуска
  исполняемых расширений), `six:pick-folder` (с `defaultPath`).
- **Однокликовые установки и пины:** Python `3.12.10` (`python.org`, SHA-256
  `67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb`) в `<home>/tools/python` + `pip install Pillow`;
  ffmpeg `ffmpeg-release-essentials.zip` (`gyan.dev`, проверка по живому `.sha256`) → только `ffmpeg.exe` и
  `ffprobe.exe` в `<home>/tools/ffmpeg/bin` через `zip-extract.cjs` (CRC32 + защита от zip-slip); `build_names` →
  `vicerpf names build <dir> --exe <exe> --names <target> --json`; `install_loader` → проверка пути игры и закрытой
  игры → `vicerpf mod loader --mods <VODKA>/mods --exe <exe> --layer vodka --yes --json`. `_downloadToFile` лимитирует
  размер, сверяет SHA-256 (пин или `.sha256`), при несовпадении удаляет файл и кидает ошибку.
- **Изоляция `userData` и чистый профиль:** `desktop.cjs` до lock/`whenReady` делает `app.setPath("userData",
  path.join(bridgeHome, "profile"))` (`bridgeHome` = `SIX_EDITOR_HOME` или `%LOCALAPPDATA%\SIX Radio Editor`).
  Старый `%APPDATA%\SIX Radio Editor` с IndexedDB «Династии» больше не читается. При `showSetup` или отсутствии
  треков `<Player>` не монтируется, `.studio.no-player` ставит `--foot: 0px`.

## Проверено в сессии 125

- `npx tsc --noEmit` 0 ошибок; `npm run build` OK (2 236.67 КБ); RU/EN 352/352 ключа.
- `node --test bridge-core.test.cjs` **27/27 PASS** (см. `ui/six-radio-editor/README.md`).
- `session.py tests` **313 OK** (`skipped=56`, Python 3.10); интеграция `editor_build` с официальным `vicerpf` v0.13.0
  — **18 OK** (`work/session125/test_vicerpf013.log`).
- Playwright-смоук упакованного `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` на изолированных `SIX_EDITOR_HOME`
  в `%TEMP%` (`work/session125/smoke-packaged.cjs`) — **`SMOKE_ALL_OK`** (3 прогона: новый пользователь → повторный с
  тем же HOME → новый HOME). Проверены зелёный 5-шаговый мастер с `CONNECT SIX RADIO EDITOR`, отсутствие `SIX MOD MASTER`
  в UI, отсутствие переполнений и усечённых подсказок на 1500×960 и 980×680, live-отказ на неверном VODKA без записи
  конфига, приём `VODKA\mods` и пути `.exe`, пустой «Редактор» без плеера/иконки/названия/«Династии», 8 строк диска в
  «Настройках», RU/EN, реальное удаление мусора из `cache/` с сохранностью `backups/`. Артефакты `release-dist/`:
  `SIX-Radio-Editor-win-x64.zip` sha256 `61f55c831134c26e70302e702df6fb96a00dd1d3e59ebe1962cd9ad247f44274` (корень в
  архиве — только `SIX RADIO EDITOR`), `SIX-Radio-Editor-Setup.exe` sha256 `d895d1e988cc745760462b73158271d1e94e6e6c3bbce77fa131628c6e418308`
  (проверен реальный тихий `/S /D=...` в темп-папку и `/S` деинсталлятор — оба rc=0, без остатков ярлыков и реестра).
- **Не проверено:** GUI Build/Install/Rollback владельцем; реальный сетевой `install_python` с нуля (пин и путь исправлены
  и проверены статически); колесо 27+ в игре.

## Дальше (после сессии 126)

1. **GUI-прогон владельцем:** базовый сценарий 0.2.0 уже пройден — сборка `0.48.359212013` (v0.47.0 + KONCHELGA)
   установлена, третья станция работает в игре (со слов владельца, логи не снимались; колесо 27). Осталось: чистая
   сборка без PM/Mobland, отключение/удаление станций, правка существующих, Rollback.
2. **Полный контроль над модом (ступень 3):** чистая стоковая база вместо v0.47.0, шаблон `class-16` без
   `0xEC536D31`, импорт PM/MOBLAND/KONCHELGA в редактируемый проект, сборка «с нуля» только из выбранных станций
   (отключение/удаление/правка треков и иконки без остатков). План и приёмка — `docs/KONCHELGA_ROADMAP.md`,
   «SIX Radio Editor — сессия 126».
3. **Чистка диска — ручная кнопка готова (сессия 125):** «Настройки → Очистить временные файлы» чистит staging, кэши и
   временные папки безопасно; при желании позже добавить авто-лимит по возрасту/размеру `staging-builds` (например,
   хранить N последних сборок), не удаляя последний собранный слой, на который ссылается карточка Release.
4. **Подпись кода и лицензии:** Authenticode-сертификат для EXE и NSIS (убрать SmartScreen при передаче другим людям);
   проверить права на фоновые текстуры `dust.jpg`/`ink.png` (`zaun.jpg` удалена; `prepare.mjs` больше не используется в сборке).
5. **Свой `.rpf` пак** вместо временного хоста `flash_fm.rpf` (`AWC_HOST`/`TABLE1_PREFIX`).
6. **Другие лаунчеры:** профили целей кроме `vodka`/`custom`. **Ёмкость колеса > 27:** игровой прогон (27 — три
   станции на базе v0.47.0 — подтверждены владельцем).
