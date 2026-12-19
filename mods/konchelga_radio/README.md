# Konchelga Radio (нативный мод)

Мод добавляет **новую радиостанцию** (POSHLAYA MOLLY, внутреннее имя KONCHELGA FM, `0xEC536D31`) в
радиоколесо GTA VI, не заменяя стоковые станции. Только нативный путь: объекты audio-config
(`music_common`/`sounds_common`), наш AWC-пак `core.radiostation.konchelga_fm.rpf`, метки в локалях,
иконка в `ttdb_ui.ttpf`, запись в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация в радиоколесе: 142 станции, `UI[24] match=true`, имя и иконка | **Проверено запуском** (v0.11.0; v0.12.0 B и v0.13.0 C с пробой `0x00217FAF`) |
| Class-13 на `+0x1A8` на окне выбора станции | **Проверено запуском** (v0.11.0; B t=40 с; C t=34–58 с) |
| Class-208 (`+0x030/+0x038`), чтения AWC, **звук в игре** | **Звук на нашей станции пошёл (запуск 6):** class-16 = клон Flash FM (47 refs) → class-208 на `+0x030`, нативный звук, но стоковый «LAZY» из переиспользованных стоковых треклистов. Запуск 7 (наши слоты → наш class-2-set треклист) — тишина: стоковые музыкальные треклисты это class-17 **прямые массивы**, а не class-2 set. **v0.18.0: прямой треклист (84 Б), class-2 set удалён, STATION_LIST_ID 0x00217FAE, проба пересобрана; ждёт прогон 8** |
| Substitution-тест: все 72 музыкальных банка Flash FM заменены нашими AWC | **Прогон 1 (v0.2.0) — тишина** (не обновлён `BankSizes`); **прогон 2 (v0.3.0) — болтовня/перебивки зазвучали, музыка молчит** → AWC из `make_awc.py` не играет. `make_awc.py` переписан под стоковый музыкальный AWC. **Прогон 3 — краш загрузки** (наш class-16 + добавленные class-19: движок читает dword на 1 байт за class-16). Исправлено 16 нулевыми байтами паддинга; **v0.14.0-fixed + v0.4.0 переустановлены, ждут прогон 4** (`evidence/substitution-result.json`) |
| Read-only хук VISE на конструкторы class-208 | Работает; для нашей станции конструкторы не вызывались |

## Структура

- `tools/` — `native_author.py` (writer графа audio-config), `build_c.py` (офлайн-сборка кандидата C),
  `test_native_author.py`, `make_awc.py`, `decode_registry.py`, `native_radio.py`,
  `track_meta_report.py` (отчёт по class-19 метаданным треков), `author_track_meta.py` (офлайн-прототип
  добавления `RTT_`/`RTB_`, не установлен).
- `vise/` — `konchelga_c208_hook.c` (read-only хук конструкторов class-208), `konchelga_tracer_ctl.c`, SDK.
- `probe/` — `konchelga_stream_diag.rs` (read-only проба, константа `STATION_LIST_ID = 0x00217FAF`).
- `evidence/` — JSON-доказательства и планы (`build-c-offline.json`, `session36-c-run-result.json`,
  `NEXT_DIAGNOSTIC.md`, `run-c/` — логи прогона C, `SESSION35_CANDIDATE_C.md`,
  `playlist-population-re.json`, `track-meta-report.json`, `track-meta-prep-report.json`,
  `substitution-result.json`, `substitution-tracks.json`, `run-sub/` — логи substitution-теста).
- `assets/` — временные ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/*.png`; `demo/*`).
- `research/` — выжимки и отчёты раундов 4–13; `templates/`, `round3-result/`, `konchelga.json`.

## Текущий шаг

Сессия 37: (1) substitution-тест: прогон 1 (v0.2.0) — тишина (не обновлён `BankSizes`); прогон 2
(v0.3.0) — перебивки/болтовня зазвучали, музыка молчит → AWC из `make_awc.py` не играет. `make_awc.py`
переписан под стоковый музыкальный AWC (тег `0xBD` маркеров, stream1 `cid|0x20000000`, header end
`0x48`); `author_track_meta.py` дополнен `RTDJ_`. Прогон 3 дал краш загрузки: движок читает dword на
1 байт за нашим 100-байтным class-16, и там оказался класс добавленного class-19 (`0x13` → count
`0x13000000`). Откат выполнен, исправлено 16 нулевыми байтами паддинга; переустановлены станция
**v0.14.0-fixed** (`music_common` sha `bc4c1e80…`) и substitution **v0.4.0**; ждут прогон 4:
Flash FM ~30 с, затем POSHLAYA MOLLY ~30 с. После — откат substitution-мода; откат на v0.11.0 при
необходимости — `work/session33/backup/konchelga-native-v11-package`.
