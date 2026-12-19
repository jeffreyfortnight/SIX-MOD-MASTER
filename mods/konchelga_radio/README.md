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
| class-208 (голосовой поток) | **Проверено запуском** (прогоны 16, 18, 19): создаётся на окне немузыки (ветка 4 тика `0x2199c0`), живёт, пока станция включена |
| Звук на нашей станции (стоковый контент) | **Проверено запуском** (прогон 24, валидный, v0.28.0 + хуки v0.5.3): entry 1 (стоковый class-15 row 9437, «2 PHONES») играет слышимо, state 5, kill(7), мировой звук при выходе из машины; перебивки — стоковые Flash FM |
| Выдача голоса нашей цепочке (entry 0: наш class-15 → class-8 → leaf → банк good_4_u) | **НЕТ (стена 11).** Прогон 24: **209× kill(2), handle 0xffff**, в state 5 не доходит; сентинел FF×16 не помог (D25 опровергнут; kill(2)=0 прогона 22 — артефакт сломанного хука v0.5.4, D27) |
| Причина (офлайн-RE) | class-208 даёт только ветка 4 тика `0x2199c0` (type=3); ей нужен второй type-1 объект с `w44=0x0000` из немузыкальной категории (пройдено: прогон 16). Текущий блокер — `0x80EBB0` (2→3) → `0x245BA80` возвращает ≥ 2 для нашей цепочки; см. `evidence/run24/ANALYSIS.md` |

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

## Текущий шаг (сессия 66)

- **Стена 11 (звук).** Прогон 23 — `INVALID (instrumentation)`: хук v0.5.4 `stream_ready 0x245BA80` (реально
  8 аргументов, хук — 1) ломал открытие потока у всех станций; хуки откачены на **v0.5.3** (16 хуков).
  **Прогон 24 (валидный):** сток звучит; на POSHLAYA MOLLY **entry 1 (2 PHONES) играет слышимо**;
  **entry 0 (наша цепочка) — 209× kill(2), handle 0xffff** (в state 5 не доходит). Сентинел FF×16 не помог.
- **Дальше (офлайн, без прогона):** исправленный 8-аргументный хук `stream_ready` (v0.5.5) или дамп пробы
  `+0x2F0..+0x340` — найти ветку ret 2 в `0x245BA80` для нашей цепочки (`edx`, `[r9+0x48]`,
  `0x4E66270(edx)`, провайдер, `[obj+0x318]`, `[obj+0x2F8]`); затем одна правка данных и прогон 25.
- **v0.29.0 подготовлен, НЕ установлен** (`work/konchelga-native/staging-v0.29.0`, `tools/build_v0290.py`,
  гейт `prerun_verify.py --profile v29` PASS): наша цепочка обратно на наш банк. Установка — после того,
  как entry 0 начнёт получать голос.
- Аналитика: `evidence/SESSION66_CHAIN_FULL.md`, `SESSION66_STREAM_RE.md`, `SESSION66_MUSIC_HEALTH.md`,
  `run23/ANALYSIS.md`, `run24/ANALYSIS.md`, `tools/chain_audit.py`, `tools/run_music_health.py`,
  `tools/stock_integrity.py`.

Установлено в VODKA: мод v0.28.0 (`mod list`), `vicerpf_mods.dll` v0.1.1, хуки **v0.5.3**
(`cc65a366…00f05`, 16 хуков), c208-hook v0.1.0, проба `c7601fe4…671dd`.

## Откат и снятие мода

1. **Откат данных на предыдущую версию:** переустановить staging тем же CLI:
   `vicerpf.exe mod install "C:/unreal_project/jeff_alpha_project" "work/konchelga-native/staging-v0.25.0"`
   (v0.25.0 — последняя версия с нашей цепочкой на наш банк; v0.27.0/v0.28.0 — с цепочкой на стоковый
   банк good_4_u; v0.29.0 — подготовлена, наша цепочка на наш банк + FF×16).
2. **Снять мод полностью (чистая игра):** `vicerpf.exe mod uninstall "Konchelga FM native demo" --mods
   "C:/unreal_project/VODKA/mods"`; плагины `VODKA\plugins\konchelga_runtime_hooks.asi` и
   `konchelga_c208_hook.asi` перенести в `VODKA\plugins\.disabled`, `VODKA\mods\konchelga_probe.dll`
   — в `work\session66\backup\`. Логи — `VODKA\*.log`, `VODKA\logs\*`.
3. **Резервные копии хуков/логов:** `work/sessionNN/backup/`, `work/session66/vodka-logs-backup/`,
   `work/session66/vodka-logs-backup-run23/`; ASI v0.5.4 (сломанный хук) — `work/session66/backup/`.

## Правила контента

- Названия наших треков/станции — **всегда латиница (ASCII)**: `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY`
  (проверяется ассертом в `tools/author_track_meta.py`).
- Стоковые станции не трогаем; перед прогоном — `python tools/stock_integrity.py` (стоковые объекты
  `music_common`/`sounds_common` не изменены) и `vicerpf verify --deep` на собранном `audio.rpf`.
- Если в прогоне стоковый контроль молчит — прогон `INVALID (control failed)`, выводов о переменной нет.
