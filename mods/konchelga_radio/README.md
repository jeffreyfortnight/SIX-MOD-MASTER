# Konchelga Radio (нативный мод)

Мод добавляет **новую радиостанцию** (POSHLAYA MOLLY, внутреннее имя KONCHELGA FM, `0xEC536D31`) в
радиоколесо GTA VI, не заменяя стоковые станции. Только нативный путь: объекты audio-config
(`music_common`/`sounds_common`), наш AWC-пак `core.radiostation.konchelga_fm.rpf`, метки в локалях,
иконка в `ttdb_ui.ttpf`, запись в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация в радиоколесе: 142 станции, `UI[24] match=true`, имя «POSHLAYA MOLLY», иконка | **Проверено запуском** (v0.11.0–v0.24.0) |
| Выбор станции, категория music, перечисление треков (2 трека) | **Проверено запуском** (v0.22.0+, `byte1=0x04` снял исключение item'а) |
| AWC-формат: наши AWC звучат нативно в подмене Flash FM (прогон 4) | **Проверено запуском** |
| `stream_pick` type=1: планировщик, class-32, часы, чередование треков | **Проверено запуском** (прогоны 13–14) |
| class-208 (голосовой поток), **звук на нашей станции** | **НЕТ.** Прогоны 6–14: звука нет; class-208 не создаётся (`+0x14=1`, только class-32) |
| Причина (сессия 50, офлайн-RE) | class-208 даёт только ветка 4 тика `0x2199c0` (type=3); ей нужен второй type-1 объект с `w44=0x0000` из немузыкальной категории; у нас `category_select` 460/460 — только музыка. См. `evidence/SESSION50_STATIC_RE.md` |

## Структура

- `tools/` — `native_author.py` (writer графа audio-config, `patch-v0190`/`patch-v0220`),
  `make_awc.py` (Ogg Opus → стоковый музыкальный AWC), `author_track_meta.py` (class-19 `RTT_/RTB_`),
  `build_v0240.py` (v0.24.0: имя волны = имя банка), `prerun_verify.py` (обязательный гейт перед
  прогоном), `decode_registry.py`, `test_native_author.py`, `patches/` (патч vicerpf).
- `vise/` — `konchelga_runtime_hooks.c` v0.3.1 (9 read-only хуков: 7 регистрация/категория/плейлист
  + `stream_pick 0x245e150` + `stream_setup 0x11b0a90`), `konchelga_c208_hook.c` (конструкторы
  class-208), `build-runtime-hooks.cmd`, SDK VISE.
- `probe/` — `konchelga_stream_diag.rs` (read-only проба: `STATION_LIST_ID = 0x00217FAE`, дампы
  станции/плейлиста, окно 480 с).
- `evidence/` — отчёты и логи: `run8`–`run14` (логи + `ANALYSIS.md` + `setup/`), `run*-result.json`,
  `SESSION42_RESEARCH.md` (статический RE class-16/категорий/плейлистов), `SESSION50_STATIC_RE.md`
  (ветки тика `0x2199c0`, гейт class-208), `playlist-population-re.json`, `track-meta-report.json`,
  `station-graph-compare.json`, `substitution-result.json`, `schedule-linkage.json`,
  `sref-name-hash-convention.json`, `registry-decode.json`, `class17-wave-def-reverse.json`.
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/*.png`).
- `konchelga.json` — конфиг станции и треков.

## Текущий шаг (сессия 50)

Прогон 14 (v0.24.0: имя волны = имя банка, хуки v0.3.1): 1 fps устранён, **звука нет**.
Статический разбор: class-208 создаёт только ветка 4 (`0x4eddac0` → type=3 → пул case 3 →
`0x11746d0`); она требует двух type-1 объектов и у «программных» станций (наш class-16 — клон
Flash FM) `[первый+0x3a4]==0`, `[второй+0x3a3]==0`, т.е. entry с `w44=0x0000` из категории с
`byte+0x18 & 1 == 0` (например `0x68dcf72c`). У нас `category_select` (`0x1cb250`) всегда даёт
музыку `0x2be42a81` (`w44=0x0101`), `program_select` — всегда default `0x002000b2`. Дальше:
офлайн доразбор `0x1cb910`/`0x1cb9c0`/class-30 `0x230acf1d`; при необходимости — один короткий
прогон 15 с холодными хуками `0x1cb250`/`0x1cb630` (по согласованию с владельцем).

Установлено в VODKA: мод v0.24.0, `vicerpf_mods.dll` v0.1.1, хуки v0.3.1 (`bed7f59b…bb9ab5`),
c208-hook v0.1.0, проба `29e4eae6…775e50f`. Откат: `work/konchelga-native/staging-v0.22.0`
(до смены имени волны), `staging-v0.18.0` + probe v0.18.
