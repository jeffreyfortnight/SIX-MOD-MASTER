# Konchelga Radio

Мод добавляет **новую радиостанцию** (не заменяя стоковые) строго **нативным путём** — через
аудиодвижок игры: объекты audio-config (`music_common`/`sounds_common`), наш AWC-пак
`core.radiostation.konchelga_fm.rpf`, метки в локалях, иконка в `ttdb_ui.ttpf` и запись в
`radiostationmetadata.zmt`. Внешние плееры, WASAPI-имитации и сторонние рантаймы радио не
используются и удалены из проекта.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация станции в радиоколесе: 142 станции, `UI[24] match=true`, имя и иконка | **Проверено запуском** (v0.11.0, сессия 32) |
| Дескриптор станции class-16 видимой стоковой формы (100 Б, `0xACBC6409`), реальный class-21 `0xEAECC0F3`, категория `0x2BE42A81` | **Проверено запуском** (v0.11.0) |
| Class-13 на `+0x1A8` появляется на окно выбора станции | **Проверено запуском** (v0.11.0) |
| Class-208 stream/voice объекты (`+0x030/+0x038`), чтение данных AWC, **звук в игре** | **Нет.** Гипотеза «форма дескриптора — гейт» опровергнута; гейт между class-13 и созданием class-208 |
| Read-only хук VISE на конструкторы class-208 | Работает (164 события, стоковые объекты захвачены); для нашей станции конструкторы не вызывались |

## Структура

```
mods/konchelga radio/
├─ README.md              этот файл
├─ native/                нативный путь: авторство, инструменты, probe, VISE-плагин, evidence
│  ├─ README.md           статус и быстрый локальный запуск
│  ├─ AUTHORING.md        writer графа audio-config (schema 86/166)
│  ├─ RESEARCH.md         проверенные факты и гипотезы
│  ├─ tools/              native_author.py, test_native_author.py, make_awc.py, fix_registration.py, decode_registry.py
│  ├─ probe/              read-only probe (konchelga_diag.rs, konchelga_stream_diag.rs, konchelga_probe.rs)
│  ├─ vise/               konchelga_c208_hook.c, konchelga_tracer_ctl.c, SDK
│  ├─ runtime/            нативный runtime-register (konchelga_native_register.rs) и планы запусков
│  ├─ evidence/           JSON-доказательства сессий
│  ├─ round3-result/      результат раунда 3 внешнего ИИ (отчёт, workbench, патчи)
│  ├─ station.json / konchelga.json / templates/
└─ external-native-radio/
   ├─ BRIEF_FOR_EXTERNAL_AI.md  бриф для внешнего ИИ
   ├─ assets/                   наши Opus-демо и иконка
   └─ round4…round12/           временные бандлы для ревьюера (удаляются после ревью)
```

## Что проверено и что дальше

Полная история проверок, офлайн- и запуск-фактов — в [`../../PROJECT_STATE.md`](../../PROJECT_STATE.md)
и [`../../CHANGELOG.md`](../../CHANGELOG.md). Последний отчёт для ревьюера —
[`external-native-radio/round12/REPORT_FOR_REVIEWER.md`](external-native-radio/round12/REPORT_FOR_REVIEWER.md).

Следующий шаг (Path A, офлайн): сравнить цепочку дескриптора стоковой Flash FM (class-21 →
class-98/89/79/68/28/23, class-56/3/31, sound-set tracklist class-2) с нашей видимой формой и
найти недостающую зависимость между class-13 и созданием class-208. Новый номерной прогон — только
с согласия владельца и с одной переменной.
