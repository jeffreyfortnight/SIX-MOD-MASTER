# Konchelga Radio (нативный мод)

Мод добавляет **новую радиостанцию** (POSHLAYA MOLLY, внутреннее имя KONCHELGA FM, `0xEC536D31`) в
радиоколесо GTA VI, не заменяя стоковые станции. Только нативный путь: объекты audio-config
(`music_common`/`sounds_common`), наш AWC-пак `core.radiostation.konchelga_fm.rpf`, метки в локалях,
иконка в `ttdb_ui.ttpf`, запись в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация в радиоколесе: 142 станции, `UI[24] match=true`, имя и иконка | **Проверено запуском** (v0.11.0; v0.12.0 B с пробой `0x00217FAF`) |
| Class-13 на `+0x1A8` на окне выбора станции | **Проверено запуском** (v0.11.0; v0.12.0 B, t=40 с) |
| Class-208 (`+0x030/+0x038`), чтения AWC, **звук в игре** | **Нет.** Прогон B (sound-set class-2) зарегистрировался, но class-208 не создались, чтений AWC 0. Установлен кандидат C (v0.13.0: music B + sounds по стоковой sref-конвенции); прогон ещё не выполнялся |
| Read-only хук VISE на конструкторы class-208 | Работает; для нашей станции конструкторы не вызывались |

## Структура

- `tools/` — `native_author.py` (writer графа audio-config), `build_c.py` (офлайн-сборка кандидата C),
  `build_ab.py` (архивный A/B Round 13), `test_native_author.py`, `make_awc.py`, `fix_registration.py`,
  `decode_registry.py`.
- `vise/` — `konchelga_c208_hook.c` (read-only хук конструкторов class-208), `konchelga_tracer_ctl.c`, SDK.
- `probe/` — read-only диагностика (`konchelga_diag.rs`, `konchelga_stream_diag.rs`, `konchelga_probe.rs`).
- `runtime/` — нативный runtime-register и планы запусков.
- `evidence/` — JSON-доказательства сессий (`build-c-offline.json` — сессия 35).
- `assets/` — временные ассеты владельца для `build_c.py` (`audio/*.awc`, `icons/*.png`, `demo/*`).
- `templates/`, `round3-result/`, `station.json`, `konchelga.json`.

## Текущий шаг

Кандидат C (v0.13.0) установлен в VODKA (патченный CLI, слой vodka), проба `4728cf60…` с
`STATION_LIST_ID = 0x00217FAF` установлена, логи очищены. Сценарий прогона и откат описаны в
`PROJECT_STATE.md` (сессия 35): Flash FM 20 с → POSHLAYA MOLLY 45 с → Flash FM 20 с; мерить class-208
на `+0x030/+0x038`, чтения AWC (pack-rel ≥ `0x9000`), слышимость. Откат — на v0.11.0 из
`work/session33/backup/konchelga-native-v11-package`.
