# SIX Radio Editor → Konchelga Radio: адаптер манифеста (ступень 1)

Обновлено: 2026-12-25 (сессия 118). Исходники редактора — [`ui/six-radio-editor/`](../ui/six-radio-editor/README.md),
код адаптера — [`mods/konchelga_radio/tools/editor_adapter.py`](../mods/konchelga_radio/tools/editor_adapter.py),
тесты — [`mods/konchelga_radio/tools/test_editor_adapter.py`](../mods/konchelga_radio/tools/test_editor_adapter.py).

## Статус

| Ступень | Что | Статус |
|---|---|---|
| **1. Валидация + план идентификаторов + коллизии** | `validate` и `plan`: строгая проверка ZIP/манифеста/иконки/треков и лимитов редактора; детерминированные игровые имена, хеши и `trackid`; проверка каждого идентификатора на коллизии по текущему staging-слою (сток + наши станции) | **Сделано (сессия 118), офлайн, read-only.** 29 тестов; `session.py tests` — 271 OK / skipped 56 |
| **2. Генерация слоя** | AWC (Opus CBR 256k / 20 мс, 640 Б, −10.3 LUFS, `MK_TRACKID`), объекты `music_common`/`sounds_common`, `BankSizes`, `radiostationmetadata.zmt`, иконка в `ttdb_ui.ttpf`, метки 13 локалей, staging + установка с бэкапом/откатом | **Не начата.** После прогона 61 и переноса AWC из временного хоста `flash_fm.rpf` в собственный `.rpf` пак (сейчас `container`/`table1 name` в плане указывают на хост `flash_fm` — как у станций №1/№2) |

Адаптер ничего не пишет в игровую папку, в VODKA и в staging; единственная запись — `--json PATH`.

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

Не проверяется на ступени 1 (нужен разбор больших бинарников): ключ иконки `name64` против `ttdb_ui.ttpf`/ZMT,
`cid` AWC против существующих AWC, `class-14`/`BankSizes` свободные индексы — это ступень 2.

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

## Дальше (ступень 2)

Требования владельца (сессия 119, 25.12.2026; сводка — `ui/README.md` «Ответы владельца»): проект — несколько
станций (любое количество; добавил позже — пересборка), установка из редактора с профилями лаунчеров (сейчас
VODKA `mods\rpf`), иконка из любой картинки, нормализация громкости под сток по умолчанию + чекбокс «оставить
оригинал» с предупреждением, имя станции — базовое + переводы по 13 локалям (интерфейс английский), плейлист —
перетаскиванием, по умолчанию музыкальная программа без перебивок.

1. Мульти-станционный проект: план идентификаторов для N станций (список ZIP/папок), кэш готовых AWC
   (пересборка при добавлении станции не перекодирует старое); проверить ёмкость колеса на 3-й станции
   (`WheelPosition` +1000; поле 16-битное или 32-битное — пока не доказано).
2. Конвейер аудио: ffmpeg → Opus CBR 256k / 20 мс (пакеты ровно 640 Б) → нормализация −10.3 LUFS / TP ≤ −1.0 dBTP
   (по умолчанию; при снятом чекбоксе — оригинал + предупреждение) → `make_awc.py` с `MK_TRACKID`
   (см. `prep_mobland_audio.py`, `make_awc.py`).
3. Генерализация сборщика: объекты `music_common`/`sounds_common`, `BankSizes`, ZMT, иконка (любая картинка →
   768×768 PNG), метки 13 локалей (базовое имя + переводы) из плана (`format_identity`) — по образцу
   `build_v0470.py`; профиль `prerun_verify` и негативные тесты.
4. Перенос AWC из временного хоста `flash_fm.rpf` в собственный `.rpf` пак (сейчас `container`/`table1 name`
   в плане указывают на хост `flash_fm` — как у станций №1/№2) — отдельным шагом; тогда же меняются
   `AWC_HOST`/`TABLE1_PREFIX`.
5. Связка с редактором (Electron): узкий preload/contextBridge + валидируемые IPC-команды, показ логов
   проверки и статуса установки; установка — профили целей (VODKA `mods\rpf`; сам слой лаунчер-агностичный:
   RPF-дельта + манифест); успех не отмечать по одному факту создания ZIP.
