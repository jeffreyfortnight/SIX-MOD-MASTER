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
| Выдача голоса нашей цепочке (entry 0: наш class-15 → class-8 → leaf → банк good_4_u) | **НЕТ (стена 11).** Прогон 26 (v0.31.0, class-8 побайтно = good_4_u; проба v0.20.0): store1 покрывает наш offset (MATCH25), реестр ок, но `0x245BA80` снова ret 2 → провайдер не создан (D33/D34 опровергнуты). Новое: runtime-блок переписывает стоковые объекты (class-8 `+0x15` → `0x100000\|row`, leaf `+2` → runtime-id), наши дописанные — нет (H-REL). Установлен **контроль alias 0.32.0** (`ext[98214].hash` → `0x124EE6F9`), прогон 27 |
| Причина (офлайн-RE) | `0x245BA80` ветки 1–3 проходят; ветка 4 — создание провайдера для нашего class-8. `0x16BB6C0` получает **offset** class-8 в data `sounds_common`, `0x16BBBB0` ищет его в store1 (`0x4DD3390`), затем `0x45F6E0` (class 8). Доказанный механизм «state 5 без провайдера»: при `station+0x61c == -1` `0x80EBB0` не вызывает `0x245BA80`. См. `evidence/run26/ANALYSIS.md`, `SESSION68_PROVIDER_RE.md` |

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

## Текущий шаг (сессия 67)

- **Стена 11 (звук).** Прогон 24 (валидный, v0.28.0 + хуки v0.5.3): сток звучит; на POSHLAYA MOLLY
  **entry 1 (2 PHONES) играет слышимо**; **entry 0 (наша цепочка) — 209× kill(2), handle 0xffff**.
- **Сессия 67 (офлайн):** `0x4E66270`/`0x149E6E0`/пять веток ret 2 разобраны
  (`evidence/SESSION67_ID_VALIDATION.md`, `SESSION67_ROWID_RE.md`); цензус строк —
  `evidence/sref-range-check.json` (sref 198193/198194 — вне стокового блока и таблицы; ext
  98212..98222 — дописаны, счётчик 98223; счётчики увеличены); инструменты `tools/sref_range_check.py`,
  `tools/arity_check.py` (`evidence/hook-arity-callsites.json`), гейт дополнен таблицей арности и
  профилем `v30`.
- **Хуки v0.5.5** (`16254200…2755`, 16 хуков): в существующий kill-detour добавлены `kill_fields` /
  `kill_hex` (reason 2/7, наша станция и Flash FM) + read-only проба реестра id (`idreg_ours`,
  `idreg_ref97082`). Бэкап v0.5.3 — `work/session67/backup/`.
- **v0.30.0** (`tools/build_v0300.py`, `evidence/build-v0300.json`): v0.28.0 + одна правка —
  `class-8 0x852BF263 +0x15..+0x18`: 198193 → **177968** (sref-строка стокового good_4_u; меняются
  3 байта из 4); sounds `f550ba49…`, music `64bafd6c…` без изменений. Гейт `--profile v30` PASS,
  `stock_integrity.py` PASS, `verify --deep` 0 problems; установлено (`mod list` 0.30.0).
- **Дальше — прогон 25** (`evidence/run25/PROTOCOL.md`): контроль Flash FM 60 с → POSHLAYA MOLLY
  2,5 мин → Flash FM 30 с. Исходы и откат — в протоколе.
- **Прогон 25 (20.12, v0.30.0 + хуки v0.5.5): ВАЛИДЕН, entry 0 снова без звука** (`evidence/run25/ANALYSIS.md`,
  `run25-result.json`): контроль ок (Flash FM, 2 PHONES слышим); реестр id в порядке (H-ID1/H-R2
  опровергнута); стоковая sref-строка 177968 не лечит (H-ID2/H-R1 не подтверждена); срабатывает ветка 4
  `0x245BA80` — провайдер не создаётся в `0x149E6E0` для нашего class-8 (hash 0x852BF263, offset 0x922E6F).
  Первая выборка (st61c=-1) прошла state 5 без провайдера (f94=0, p340 пуст) и отыграла 169.591 с в тишине.
- **Сессия 69:** логи run 26 (в файлах два запуска — хвост run 25 + run 26) сохранены и разобраны
  (`evidence/run26/ANALYSIS.md`): H-P1 опровергнута, v0.31.0 не помогла, 0 kill(2) (eval-путь сбрасывает),
  H-REL (runtime-переписывание стоковых объектов vs наши). Инструменты `audit_run26.py`, `build_control.py`,
  `check_owner_audio.py`, `test_radio69.py`. Установлен контроль **alias 0.32.0** (`evidence/build-v0320-alias.json`,
  music `8e657f47…`), **прогон 27** — `evidence/run27/PROTOCOL.md`.
- **Сессия 68:** A1 — наш class-8 vs good_4_u: 24/25, отличие 1 байт (`+0x0F` duration 169591 vs 169590);
  A2 — спутники: у нас нет `RTDJ_<hash>`, но у 755 из 2 697 стоковых треков он тоже отсутствует (не обязателен);
  B — таблица отказов провайдера (`evidence/SESSION68_PROVIDER_RE.md`), первый аргумент `0x16BB6C0` = offset;
  проба **v0.20.0** (`42a4dc5a…`: store1/провайдер/`p318`); **v0.31.0** = v0.30.0 + 1 байт duration 169590
  (class-8 побайтно = good_4_u; sounds `a35bff48…`), установлена; **прогон 26** — `evidence/run26/PROTOCOL.md`.
- **v0.29.0 подготовлен, НЕ установлен** (`work/konchelga-native/staging-v0.29.0`): наша цепочка
  обратно на наш банк. Установка — после того, как entry 0 начнёт получать голос.
- Аналитика: `evidence/SESSION66_CHAIN_FULL.md`, `SESSION66_STREAM_RE.md`, `SESSION66_MUSIC_HEALTH.md`,
  `SESSION67_ROWID_RE.md`, `SESSION67_ID_VALIDATION.md`, `run24/ANALYSIS.md`, `tools/chain_audit.py`,
  `tools/run_music_health.py`, `tools/stock_integrity.py`, `tools/arity_check.py`, `tools/sref_range_check.py`.

Установлено в VODKA: мод **0.32.0 alias** (диагностика GOOD 4 U; `mod list`; music `8e657f47…`, sounds
`a35bff48…`), `vicerpf_mods.dll` v0.1.1, хуки **v0.5.5** (`16254200…2755`, 16 хуков), c208-hook v0.1.0,
проба **v0.20.0** (`42a4dc5a…`).

## Откат и снятие мода

1. **Откат данных на предыдущую версию:** переустановить staging тем же CLI:
   `vicerpf.exe mod install "C:/unreal_project/jeff_alpha_project" "work/konchelga-native/staging-v0.28.0" --mods "C:/unreal_project/VODKA/mods" --layer vodka`
   (v0.28.0 — последняя проверенная прогоном 24 версия; v0.30.0 — v0.28.0 + 4 байта sref-строки;
   v0.29.0 — подготовлена, наша цепочка на наш банк + FF×16).
2. **Снять мод полностью (чистая игра):** `vicerpf.exe mod uninstall "Konchelga FM native demo" --mods
   "C:/unreal_project/VODKA/mods" --layer vodka`; плагины `VODKA\plugins\konchelga_runtime_hooks.asi` и
   `konchelga_c208_hook.asi` перенести в `VODKA\plugins\.disabled`, `VODKA\mods\konchelga_probe.dll`
   — в `work\session66\backup\`. Логи — `VODKA\*.log`, `VODKA\logs\*`.
3. **Резервные копии хуков/логов:** `work/session67/backup/konchelga_runtime_hooks-v0.5.3.asi`,
   `work/session66/backup/`, `work/session66/vodka-logs-backup/`, `work/session66/vodka-logs-backup-run23/`,
   `work/session66/vodka-logs-backup-run24/`.

## Правила контента

- Названия наших треков/станции — **всегда латиница (ASCII)**: `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY`
  (проверяется ассертом в `tools/author_track_meta.py`).
- Стоковые станции не трогаем; перед прогоном — `python tools/stock_integrity.py` (стоковые объекты
  `music_common`/`sounds_common` не изменены) и `vicerpf verify --deep` на собранном `audio.rpf`.
- Если в прогоне стоковый контроль молчит — прогон `INVALID (control failed)`, выводов о переменной нет.
