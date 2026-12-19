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
| class-208 (голосовой поток), **звук на нашей станции** | **НЕТ (стена 11).** Прогоны 6–15: class-208 не создаётся. Прогон 16: создан на t=239.6 с, жил 0.15 с (переключили). Прогон 17: до окна не хватило ~7 с. Прогон 18: станция играла 7:10, окно открылось на t=458.66 с, class-208 создан (0x293111020) и жил 158 с, но станция переключена через 0.1 с (радиоколесо); в попытке 19:55 — то же (2:15, class-208 жил 53 с). Улика probe: class-32 (type-1) не держит state 5 (handle `0xffff`, state 0/1) |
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

## Текущий шаг (сессия 55)

Прогон 16 пробил стену 10 (class-208 создаётся на окне немузыки). Прогон 17 не дошёл до окна
(~7 с). **Прогон 18:** станция играла 7:10 (seg3) и 2:15 (seg2), звука нет; окно открылось на
t=458.66 с / 163.94 с, class-208 создан и жил 158 с / 53 с, но станция переключена через 0.1–0.3 с
после создания (радиоколесо). Улика probe: наш class-32 (type-1) не держит state 5 — `handle=0xffff`,
state 0↔1, тик 3 раза/с перезапускает `stream_setup` (у Flash FM — state 5). Текущая стена —
**11 (звук)**: следующий шаг — офлайн-RE state-машины class-32 (см. `docs/KONCHELGA_ROADMAP.md`,
`evidence/run18/ANALYSIS.md`).

Установлено в VODKA: мод v0.25.0, `vicerpf_mods.dll` v0.1.1, хуки v0.4.2 (`54747113…f8a`),
c208-hook v0.1.0, проба `c7601fe4…671dd`. Откат: данные — `work/konchelga-native/staging-v0.24.0`;
хуки v0.4.1 — `work/session52/backup/`; проба v0.18 — `work/session52/backup/`.
