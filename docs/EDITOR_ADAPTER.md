# SIX Radio Editor → Konchelga Radio: адаптер и сборка слоя (ступени 1–3)

Обновлено: 2026-12-26 (сессия 128; ступень 3 — раздел «Ступень 3» ниже). Исходники редактора — [`ui/six-radio-editor/`](../ui/six-radio-editor/README.md),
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
| **1. Валидация + план идентификаторов + коллизии** | `validate` и `plan`: строгая проверка ZIP/манифеста/иконки/треков и лимитов редактора; детерминированные игровые имена, хеши и `trackid`; проверка каждого идентификатора на коллизии по текущему staging-слою (сток + наши станции) | **Сделано (сессия 118), офлайн, read-only.** 29 тестов (в сессии 120 расширены до **50**: `nameLocales`, `keepOriginalLoudness`, проектный бандл, план N станций, пины); входит в `session.py tests` (**184 OK** / skipped 56 на сессию 127) |
| **2. Генерация слоя** | Мульти-станционный проект (`six.radio.project/1`), AWC (Opus CBR 256k / 20 мс, 640 Б, −10.3 LUFS / TP ≤ −1.0 dBTP по умолчанию или оригинал по флагу), объекты `music_common`/`sounds_common`, `BankSizes`, `radiostationmetadata.zmt`, иконка в `ttdb_ui.ttpf` (768×768 → 512×512), метки 13 локалей, staging + установка с бэкапом/откатом | **Сделано (сессия 120), офлайн.** `editor_build.py`: `plan`/`build`/`verify`/`install`/`rollback`/`targets`; 17 тестов (вкл. интеграционный build+rebuild с кэшем AWC); изолированный smoke install → upgrade → rollback → uninstall — PASS. VODKA и игра не трогались |
| **3. Чистый сток, импорт, сборка с нуля (сессия 128)** | `stock_base_layer.py` (чистый сток 1.0.2 + 24-станционная библиотека), `build_station_class16` без PM-шаблона, `awcRef`-треки и `retarget_awc`, `import-layer`/`list-import-candidates`/`awc-preview`, мост и UI импорта/порядка станций | **Сделано, офлайн-тесты зелёные** (`test_stage3_stock.py` — 17, всего 202 OK / skipped 56, bridge 30/30, tsc/build/runtime OK; импорт v0.47.0 → сборка 38 файлов, `mod check` 0 ошибок). **Игровой пилот — за владельцем** |
| **Electron-мост** | `bridge-core.cjs` (pure Node, валидация всех IPC-полезных нагрузок, задания, блокировка цели, отмена, SSRF-проверки), `preload.cjs` (sandbox, `window.sixBridge`), `desktop.cjs` (IPC `six:*`) | **Сделано (сессия 120) на уровне main-процесса.** `node --test bridge-core.test.cjs` — **12/12**; реальный smoke `info`/`targets`/`plan` — ок. **Renderer подключён в сессии 123** (`src/bridge.ts`, `src/Release.tsx`, `src/studio.ts` `projectBundle`): вкладка Release — цель (VODKA / custom), Check (plan), Build layer, Verify installed, Install to target, Rollback, Cancel, событийный лог `six:event`, пины `trackid`, чекбокс «оригинал»; в станции — 13 локалей имени, иконка из URL (SSRF-фильтр моста); tsc 0 ошибок, `vite build` OK, бандл `six.radio.project/1` из рендерера проверен `editor_build.py plan` (`ok: true`). GUI-прогон Electron — за владельцем |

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

Реестр читается из staging-слоя (по умолчанию `work/base-layer-v0.47.0` = сток + POSHLAYA MOLLY + MOBLAND;
другой — `--staging`):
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
& $py mods\konchelga_radio\tools\editor_adapter.py validate station.zip --deep --json validate.json
& $py mods\konchelga_radio\tools\editor_adapter.py plan station.zip --json plan.json
# другой слой для проверки коллизий:
& $py mods\konchelga_radio\tools\editor_adapter.py plan station.zip --staging D:\layer\staging-vX.Y.Z
```

Коды возврата: `0` — ок; `1` — ошибки валидации или коллизии; `2` — использование / ввод-вывод /
реестр staging недоступен. `plan` при ошибках валидации ничего не планирует и возвращает `1`.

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

CLI: `targets | plan | build | verify | install | rollback | import-layer | list-import-candidates | awc-preview`; stdout — только финальный JSON, прогресс — в stderr.
Коды возврата: `0` — ок; `1` — ошибка валидации/коллизии/гейта/установки/read-back; `2` — использование/окружение/
отказ небезопасной операции.

### `build` — что делает

Вход: один или несколько источников (`sources...` или `--project PATH`), база `--staging` (по умолчанию
`work/base-layer-stock` = **чистый сток** 1.0.2; в пакете — `<runtime>/base-layer`), `--out` (новая папка, должна не
существовать), `--cache-dir`, `--imported-awc-dir`, `--pins`, `--keep-original-loudness`, `--version`.

1. **Аудио:** ffmpeg декодирует в 48 кГц стерео float WAV (`-vn`) → EBU R128 замер → цикл нормализации
   (gain + look-ahead лимитер) до −10.3 LUFS ±0.3 и TP ≤ −1.0 dBTP, не более 12 итераций, fail-closed; при
   `keepOriginalLoudness` — без нормализации, с предупреждением → Opus CBR 256 kbps / 20 мс (пакеты ровно 640 Б)
   → `make_awc.py` (`MK_TRACKID` = trackid, 7-точечная стоковая сетка меток). Кэш AWC на диске по ключу содержимого
   (исходный файл + параметры + stream + trackid + версия конвейера): добавление/перестановка треков не
   перекодирует неизменные.
2. **`music_common` (схема 86):** `class-14` +4*K ссылок (u8 счётчик ≤ 255); на трек — объекты tag (class-7),
   title (class-12), track (class-15), RTT, RTB; на станцию — **чистый** прямой треклист class-17 стоковой формы
   (`b[1]=0x04`, размер `0x4C+4*N`, N+1 reloc) и **синтезированный** 408-байтный class-16 (`build_station_class16`,
   без PM-шаблона: 19 слотов → TL, пары `(178, 10485)`, `flags_byte=3`, `+0x18` → music-only class-30).
   Music-only class-30/31 добавляется на чистый сток (на базе с ним — переиспользуется). Все стоковые объекты и
   строки ext побайтно те же. Добавляемая область данных выравнивается нулевым паддингом до 4 байт (на чистом
   стоке `data_len % 4 == 3` → 1 байт): `class-16` обязан лежать по `data off % 4 == 0`, иначе парсер `0xF3D620`
   читает счётчик пар как `0xB2000000` (краш `0x133af93`, сессии 39/129); read-back проверяет `off % 4 == 0`,
   `+0x178 == 1` и «все `class-16` выровнены», в отчёте — `class16_align` и `stations[].data_off`.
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
- Ненулевой код `vicerpf mod install`: `_vicerpf_failure_summary` берёт последнюю строку `error:` из вывода
  vicerpf, ставит отчёту `code` (`target_locked` при `access refused`/`os error 5|32` — папку старого пакета
  или архив держит другое приложение, например окно Проводника; иначе `vicerpf_failed`), `error` с причиной и
  `hint` (что закрыть); `code`/`reason` пишутся в журнал (`install_failed_vicerpf`).
- **Фикс дублей (сессия 130, `profile="vodka"`):** `custom_station_hashes(staging)` = не-стоковые class-16
  staging → `deploy_duplicate_fix_hooks(VODKA, hashes)`: копирует `konchelga_runtime_hooks.asi`
  (`SIX_HOOKS_ASI` → `<runtime>/hooks/` → dev) в `VODKA\plugins\`, убирает `.disabled`-копию, пишет
  `VODKA\konchelga_runtime_hooks.scope.txt` и сверяет sha/scope; ошибки `hooks_no_plugin_dir`/
  `hooks_vise_inactive`/`hooks_binary_missing`/`hooks_deploy_verify_failed` останавливают установку до
  цели; отчёт/state — `duplicate_fix`, журнал `install_failed_hooks`; `custom` → `skipped_non_vodka`.
- `rollback` переустанавливает сохранённый предыдущий пакет (или `vicerpf mod uninstall`, если до этого пакета не
  было) и проверяет установленные архивы против него.
- `verify` — read-only read-back установленного архива против ожидаемого staging/пакета; `targets` — read-only
  статус профиля/окружения (инструменты, Python, игра запущена, наличие базы, доступен ли откат).

### Ступень 3 (сессия 128): чистый сток, `awcRef`, импорт, preview

- **Чистый сток `base_staging`.** `stock_base_layer.py` (standalone, не входит в замыкание `editor_build.py`): читает
  игру только на чтение и кэширует стоковые бинарники в `work/stock-base` (SHA-256 закреплены: music_common
  `2400fd0e…` 11 030 779 Б, sounds_common `6ee6638a…` 15 574 463 Б, BankSizes `bacbfd62…` 399 540 Б, ZMT
  `4205b874…` 1808 Б), конвертит 13 локалей `global`/`trackid` официальным `vicerpf convert` в JSON с ключами
  `0xXXXXXXXX`, собирает `work/base-layer-stock` (пакет `Konchelga FM native demo` `1.0.2`, ровно 30 файлов;
  `class-14` 141, колесо 24, ZMT 24, `trackid` 1703, `table1` 4990; **без AWC/PNG и без объектов
  PM/MOBLAND/KONCHELGA**) и `editor_library.json` (24 стоковые станции: `id stock-<hash>`, `hash`=`label`=`0x…`,
  `name`/`name_ru`, `wheel_pos`, `tracks: []`, `icon assets/stock-icons/<name64>.png`; иконки 256×256 —
  `work/stock-icons` → `<runtime>/assets/stock-icons`). `verify_stock_layer` — fail-closed проверка (состав, SHA,
  запрет `.awc/.png/.zldbmt`, запрет кастомных хэшей, сверка библиотеки); `--verify-only`, `--library-only`.
- **Сборка с нуля.** `DEFAULT_STAGING = SIX_BASE_STAGING → <runtime>/base-layer → work/base-layer-stock`
  (v0.47.0 не используется). Снятые/удалённые станции не оставляют следов: слой каждый раз собирается на чистом
  стоке; 0 станций → `project_empty` до касания цели. Порядок станций проекта = `WheelPosition`
  (`max(< 99000) + 1000·k`); предупреждение `wheel_capacity_unproven` — когда станций на колесе > 27.
- **`awcRef`-треки.** В `six.radio.source/1` трек может иметь `awcRef` (64 hex SHA-256 готового AWC) и
  `path audio/NNN.awc` (файл в ZIP необязателен; если есть — сверяется по SHA). `editor_adapter.validate` это
  принимает; `build_layer` берёт AWC из `<imported-awc-dir>/<sha>.awc` или из ZIP и вызывает `retarget_awc`
  (патч cid/sid + `MK_TRACKID`, Opus-байты не меняются, полные `check_awc_gates` заново) + `retarget_cached_awc`
  (кэш `cache/awc`); ffmpeg для таких треков не нужен. Нет AWC → `imported_awc_missing`.
- **Импорт и прослушивание.** `import_layer_stations(layer_dir, stock_staging, store_dir)` — read-only для
  источника: не-стоковые class-16 (выше стока по `class-14`), имя и 13 локалей, иконка PNG, треки (заголовок /
  исполнитель / trackid из RTT / длительность из AWC-гейтов), AWC → `<store>/<sha256>.awc`;
  `list_import_candidates` — пакеты VODKA, сборки редактора, бэкапы; `preview_imported_awc(awc_ref)` — AWC →
  Ogg Opus (`_ogg_page`/`_ogg_crc`, `awc_to_ogg_opus`, кэш `cache/preview/<sha>.opus`).
- **Мост.** `listImportCandidates(limit)`, `importLayerStations({layerDir})` (абсолютный путь, запрет перекрытия
  layer / store / стока), `awcPreview({awcRef})` (ответ — `dataBase64`, путь проверяется на нахождение в
  `cache/preview` и имя `<sha>.opus`); `_resolveBaseStaging` отвергает v0.47.0; `library()` отдаёт data-URL
  стоковых иконок (`work/stock-icons` в dev-клоне, `<runtime>/assets/stock-icons` в пакете).
- **UI.** «Мои радиостанции»: счётчик «В сборке: X из Y», перемещение станций, бейдж «импорт», диалог импорта
  (кандидаты/папка/итог, RU/EN); 24 стоковые станции — справочные карточки (без треков); `projectBundle` кладёт
  `awcRef`-треки без аудиофайлов; `Player` играет импортированные треки через `awcPreview` (Blob, кэш в памяти).

## Electron-мост

- `bridge-core.cjs` — чистый Node (без Electron): класс `Bridge` с методами `info/targets/status/plan/build/verify/
  install/rollback/cancel/cancelAll/iconFromUrl/library`, события через `setEventSink` (`job`-события). Каждая полезная
  нагрузка IPC проверяется по белому списку ключей и типов (лишние ключи → `invalid_payload`); `install` принимает
  только `jobId` ранее собранной и проверенной сборки и заново сверяет SHA манифеста; цель блокируется на время
  операции (`activeTargets` → `target_busy`); есть таймауты и отмена (kill дерева процессов); `iconFromUrl` — только
  http/https, запрет приватных/локальных адресов и редиректов на них, лимит размера, проверка сигнатуры изображения.
  `library()` (сессия 124; с сессии 128 — стоковые иконки из `assets/stock-icons/`, поиск также в `work/stock-icons`
  dev-клона) — read-only библиотека базового слоя: читает `<mods>/konchelga_radio/editor_library.json` рядом с
  resolved `toolsDir` (схема `six.radio.library/1`), иконки станций отдаёт data-URL (PNG/JPEG/WebP, ≤ 4 МБ, только
  внутри папки мода/пакета, path traversal отбрасывается), битые/неполные треки и станции пропускает,
  Python не запускает; при отсутствии/поломке манифеста возвращает `ok:false` с кодом `library_not_found`/
  `library_invalid`/`tools_not_found` и `base_layer:null`.
- `preload.cjs` — sandboxed preload (`contextIsolation: true`, `sandbox: true`, `nodeIntegration: false`), отдаёт
  `window.sixBridge`: `isDesktop`, `info`, `targets`, `status`, `plan`, `build`, `verify`, `install`, `rollback`,
  `cancel`, `iconFromUrl`, `library`, `onEvent(cb) → unsubscribe` (актуальный полный список методов мастера подключения
  и диска в сессии 125 — в подразделе «Мост сессии 125» ниже). Никакого `fs`/`child_process` в renderer.
- `desktop.cjs` — IPC-каналы `six:info|targets|status|plan|build|verify|install|rollback|cancel|icon-from-url|library`
  и события `six:event`; всё сводится в `Bridge`.
- **Renderer (сессии 123–124):** `src/bridge.ts` — типизированный клиент `window.sixBridge` (`getBridge()` → `null` в
  браузере); `src/Release.tsx` — вкладка **Release**: цель `vodka`/`custom` + `targets`-статус, опции (громкость,
  пины `trackid`, версия), `Check (plan)`/`Build layer`/`Verify installed`/`Install to target`/`Rollback`/`Cancel`
  (установка/откат требуют «Игра и лаунчер закрыты» → `closedConfirmed: true`), таблица плана, `issues/warnings`
  (известные коды локализованы), сырой JSON и лог `six:event`; `jobId` в `sessionStorage`, пины в
  `localStorage.sixPins`, профиль/версия — `sixProfile`/`sixVersion`. `src/studio.ts`: `LOCALES` (13),
  `nameLocales`, `keepOriginalLoudness`, `isIncluded`, `projectBundle` → ZIP `six.radio.project/1` (`project.json`,
  `stations/<k>/station.json`, `icon.png` 768×768, `audio/NNN.<ext>`; с сессии 128 треки с `awcRef` идут без
  аудиофайлов). `src/App.tsx`: RU/EN (`src/i18n.tsx`, `localStorage.sixLang`), «Мои радиостанции», плейлист
  (выделение + `Del` + «Вернуть», `Esc`), модалки станции (13 локалей, иконка из URL через `iconFromUrl`), «Собрать
  мод» → Release. `editor_library.json` (схема `six.radio.library/1`): с сессии 128 `base_layer {name, version,
  staging, wheel_total: 24, wheel_proven_total: 27, stations[{id, hash, name, name_ru, label, wheel_pos, icon,
  tracks: []}]}` (24 стоковые станции; `test_editor_library.py` сверяет со стоком). **Ограничение:** сборщик умеет
  только добавлять станции проекта (`mode: "add"`) на чистый сток; `replace`-режима для стоковых станций нет
  (стоковые станции не редактируются по правилам проекта). `tsc` 0, `vite build` OK, бандл из рендерера проверен
  `editor_build.py plan` (`ok: true`).

## Мост сессии 125 (0.2.0, самодостаточная раздача `SIX RADIO EDITOR`)

- **Самодостаточность:** `editor_adapter.py` и `editor_build.py` больше не жёстко привязаны к репозиторию:
  `DEFAULT_STAGING` = `SIX_BASE_STAGING` → `<runtime>/base-layer` → `work/base-layer-stock` (с сессии 128);
  `DEFAULT_VICERPF` = `SIX_VICERPF` → `<runtime>/vicerpf/vicerpf.exe` → dev-билд; `SIX_GAME_DIR`, `SIX_VODKA_MODS`,
  `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES`/`VICERPF_NAMES`, `SIX_EDITOR_HOME`, `SIX_EDITOR_CACHE_DIR`/
  `SIX_EDITOR_STATE_DIR`/`SIX_EDITOR_BACKUP_DIR`. В пакете `MOD` = `<папка>/resources/runtime` (`tools/`, `base-layer/`,
  `vicerpf/`, `hooks/`, `editor_library.json`, `assets/stock-icons/`, `runtime-manifest.json`;
  `prepare-runtime.mjs` проверяет чистый сток 1.0.2 (30 файлов) и копирует 24 иконки + хуки v0.15.0).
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

## Проверено (сессия 128, офлайн)

- **Python:** `session.py tests` (Python 3.10) — **202 OK (skipped=56)**: `test_editor_adapter.py` переведён на
  чистый сток (1003/1005/1006/1008…, колесо 24000/25000, 141 станция / 1 703 `trackid` / 4 990 `table1`, первые
  свободные 1003/1005/…, «Flash FM» → `station_taken`); `test_editor_build.py` (143 `class-14`, ZMT 26, `pins`
  1003/1005/1006, AWC-гейты на своём энкодере); `test_editor_library.py` (24 стоковые станции, 141 `class-14`,
  иконки 256×256, метки en/ru); новый `test_stage3_stock.py` — **17 OK** (верификация/порча стока, отклонение
  библиотеки с PM, синтез `class-16`, якоря стока, канонические метки, отказы импорта, кандидаты, retarget/Ogg/
  preview, round-trip build → import → rebuild с кэшем).
- **CLI-проверки вручную:** `import-layer` на `work/base-layer-v0.47.0` → PM + MOBLAND, 6 треков, 43.7 МБ AWC;
  `awc-preview` → Ogg Opus 6.3 МБ; `list-import-candidates` → установленный пакет VODKA `0.48.359212013` и бэкапы;
  `build --project` из импортированного проекта → 38 файлов, `vicerpf mod check` 0 ошибок, треки 1003–1012.
- **JS/сборка:** `node --test bridge-core.test.cjs` — **30/30**; `npx tsc --noEmit` — 0; `npm run build` — OK;
  `npm run prepare:runtime` — OK (self-check: 12 модулей, сток 1.0.2, `stockWheel 24`, `stockProven 27`);
  `verify_stock_layer` на `build-resources/runtime/base-layer` — OK (30 файлов, 141, 24 иконки).
- **Ранее (сессии 118–127):** 184 OK; golden-хеши MOBLAND; изолированный smoke install → upgrade → rollback →
  uninstall (сессия 120); Playwright-смоук EXE 0.2.0 `SMOKE_ALL_OK` (сессия 125); сборка и установка из GUI
  владельцем — слой `0.48.359212013`, 27 на колесе (сессия 126, без логов).
- **Не проверено:** GUI сессии 128 (диалог импорта, сборка на чистом стоке, прослушивание `awc-preview`);
  `release-dist` не пересобирался; игровой пилот ступени 3; колесо > 27.

## Дальше (после сессии 128)

1. **Игровой пилот ступени 3 (владелец):** пересобрать `SIX RADIO EDITOR` (`build-windows.cmd`); импортировать
   установленный пакет VODKA `Konchelga FM native demo`, снять PM/MOBLAND, собрать и установить слой (24 стоковых +
   KONCHELGA = 25 на колесе); затем правка трека/иконки и возврат PM/MOBLAND импортом. План — `docs/KONCHELGA_ROADMAP.md`.
2. **Чистка диска:** ручная кнопка готова (сессия 125); при желании — авто-лимит по возрасту/размеру `staging-builds`.
3. **Подпись кода и лицензии:** Authenticode для EXE/NSIS; права на фоновые текстуры.
4. **Свой `.rpf` пак** вместо временного хоста `flash_fm.rpf`; **другие лаунчеры** (профили целей кроме `vodka`/`custom`);
   **колесо > 27** (игровой прогон).
