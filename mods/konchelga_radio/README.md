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
| class-208 (голосовой поток), **звук на нашей станции** | **НЕТ (стена 11).** Прогоны 6–15: class-208 не создаётся. Прогон 16 (v0.25.0): создан на t=239.6 с (ветка 4 сработала), но прожил 0.15 с — станцию переключили. Прогон 17: станция работала 199 с, `out00` дошёл до 192.68 — до окна конца трека (`199.42`) не хватило ~7 с, class-208 не создавался. Чтений AWC 0 |
| Причина (сессия 50, офлайн-RE) | class-208 даёт только ветка 4 тика `0x2199c0` (type=3); ей нужен второй type-1 объект с `w44=0x0000` из немузыкальной категории; у нас до v0.25.0 `category_select` был только музыка. См. `evidence/SESSION50_STATIC_RE.md`, `evidence/SESSION54_STATIC_NOTES.md` |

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

## Текущий шаг (сессия 54)

Прогон 16 (v0.25.0 + хуки v0.4.1) пробил стену 10: `category_avail` 5/6, на конце первого трека
`weighted_list=3` → `program_select` `0xaca2a0c4` → второй type-1 `w44=0` → ветка 4 → **class-208
создан** (t=239.6 с), но прожил 0.15 с (станция переключена). Прогон 17 (v0.25.0 + хуки v0.4.2 +
буферизованная проба): станция работала 199 с, `out00` 0 → 192.68, до окна конца трека (199.42)
не хватило ~7 с — class-208 не создавался, стена 11 не проверялась. Текущая стена — **11 (звук /
чтение нашего AWC)**: прогон 18 на том же build — держать POSHLAYA MOLLY включённой ≥ 4:30–5:00
после включения (см. `docs/KONCHELGA_ROADMAP.md`).

Установлено в VODKA: мод v0.25.0, `vicerpf_mods.dll` v0.1.1, хуки v0.4.2 (`54747113…f8a`),
c208-hook v0.1.0, проба `c7601fe4…671dd`. Откат: данные — `work/konchelga-native/staging-v0.24.0`;
хуки v0.4.1 — `work/session52/backup/`; проба v0.18 — `work/session52/backup/`.
