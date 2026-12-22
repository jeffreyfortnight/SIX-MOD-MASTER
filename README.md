# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Прогон 45 проведён (сессия 96 CLOSED), caller релиза доказан.** В 3-м запуске владелец слышал
наш трек ~5 с, затем ~10 с тишины и 2 PHONES; в 1–2-м — только 2 PHONES. Контроль (Flash FM / 2 PHONES)
в порядке, краша нет. Объективно: провайдер `0x2bb8` (`pool=5`, `slot=0x33`) создан 65 453 мс,
последний `position()` 83 891 мс = 133.1698 с (остаток ~63.17 с), но `release_eval v2` за 15 мс до
`kill(7)` зафиксировал **`caller=0x18370`** — деструктор `FUN_140018350` → `FUN_144dde700`.
Q2 закрыт: `state_wr` записал 43 перехода `4→5`, все из гейта `FUN_140127220`. Точный триггер
деструктора (EOF/error vs смена станции) неизвестен: `prov_tick` не прочитал реальные поля остатка.
Слой v0.40.0 и сток не тронуты, v0.41.0 **не ставится** без байт-доказательства дефекта.
Разбор: `mods/konchelga_radio/evidence/run45/{RUN45_OBSERVATION.md,ANALYSIS.md}`.

**История — прогон 44** (сессия 95 `CLOSED`, 3 запуска): своя музыка услышана, но только ~10 с.
владелец слышал наш трек «Буду твоим песиком» с первой секунды третьего запуска ~10 с, затем
~10 с тишины и 2 PHONES (~20 с); Flash FM и 2 PHONES — контроль в порядке, краша нет. Логи:
провайдер нашего трека (`0x3756`, `d350=196.3410`, `f88=111.2081`, старт с позиции 137.7575)
прожил 22.2 с и был убит `kill(7)` на позиции 159.9175 (36.4 с раньше конца) — **таблица pool-слота
уже не содержала id**, сырой `p340` остался. Предикат с `f88` здесь ни при чём (D46); `f88` —
только стартовый офсет. Попытки нашей entry в запусках 1–2 и предвыборные деки в `state=4` с
валидным провайдером подтверждают вторую проблему: `g1=1` у нас и у стока, `4→5` у застрявших
дек не происходит, но в запуске 3 переход у нашей декы случился.

**Два UNKNOWN после сессии 95:** (1) кто именно обнулил таблицу pool-слота нашего провайдера —
`release_eval` не поймал наш id (`watch=0` во всех 5247 строках), caller не доказан; (2) что
держит деку в `state=4` — первый гейт проходит (`g1=1`, `v/w/limit` одинаковы со стоком), подозрение
на второй `FUN_1451cca70` после vtable+0x48 или на невызов диспетчера. Разбор:
[`evidence/run44/ANALYSIS.md`](mods/konchelga_radio/evidence/run44/ANALYSIS.md), RE —
`evidence/run44/RE/{DIFF41_43,RELEASE_BLOCK,STATE4_TO_5,PROVIDER_LIFECYCLE,RUN44_DEEP,AWC_FACTS,SEEK_EOF_PATH,RELEASE_INITIATOR,GATE2}.md`, протокол —
`evidence/run44/PROTOCOL.md` / `evidence/run45/PROTOCOL.md`. Слой v0.40.0 и сток не менялись; правка v0.41.0 не ставилась.
Состояние и следующий шаг — [`PROJECT_STATE.md`](PROJECT_STATE.md), история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0): `sref`/`defA`/`defB` переписываются.
- [x] Runtime разрешает `leaf.bank`: 4991-е имя контейнера (v0.37.0) + BankSizes (v0.40.0) дают
  валидного провайдера; `0xffffffff` больше не наблюдается.
- [ ] Добиться полного звучания «Буду твоим пёсиком»: caller релиза найден (`0x18370`), но триггер
  деструктора и поля `remain/done/error` требуют инструментации; v0.41.0 не ставится.
- [ ] Добавить второй трек («Райские цветы») в TL и проверить ротацию.
- [ ] Перенести проверенную правку в генератор с тестами; две полные ротации, затухание/возврат, другие станции.
- [ ] Собственные джинглы, реклама, нагрузка и выпуск только после слуховой приёмки.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты, AWC/opus/mp3 владельца — см. `.gitignore`).
3. **Временные материалы** (архивы от внешнего ИИ, черновики) можно коммитить на время работы; после
   интеграции они удаляются, в репозитории остаются только код, финальные ассеты и документация.
4. **Каждая сессия** обновляет `PROJECT_STATE.md` (снимок «сейчас») и `CHANGELOG.md` (запись о сессии).
5. **Только нативный путь.** Звук — через аудиодвижок игры (world emitter, `audRadioStation`,
   AWC/audio-config). Внешние плееры, WASAPI-имитации и сторонние рантаймы радио исключены.
6. **Не выдавать гипотезу за факт.** «Проверено запуском» и «прочитано в коде» — разными словами;
   неизвестное помечается как неизвестное.
7. **work/ не копится.** В `work/` держим только рабочий набор: текущая сессия + её активный
   staging, ОДИН rollback-бэкап (staging + его сессия), активная проба, патченный vicerpf и
   RE-проект, пока его задача открыта. Всё отработанное (старые staging, старые сессии, prior/,
   старые бэкапы, downloads, prep, извлечённые файлы) удаляется в конце каждой сессии через
   `tools/work_hygiene.py` (сначала dry-run, затем --apply). Архивный бэкап остаётся один.
   Папку игры, VODKA, git и assets/ не трогаем. Подробно — docs/WORK_HYGIENE.md.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN)
├─ PROJECT_STATE.md       текущее состояние: проверено / прочитано / гипотезы / дальше
├─ CHANGELOG.md           история сессий и прогонов
├─ docs/
│  ├─ TOOLS.md            каталог инструментов GTA VI
│  ├─ GAME_ENVIRONMENT.md игра, лаунчер VODKA, слои, папки модов
│  ├─ MODDING_NOTES.md    RPF9, загрузчики, аудио/AWC, текстуры, PSIN
│  ├─ RADIO_RESEARCH.md   как устроено радио GTA VI и нативный путь
│  ├─ RADIO_PRIOR_ART.md  обзор чужих радио-модов GTA VI (кто что сделал, что взять)
│  ├─ KONCHELGA_ROADMAP.md стены, реестр опровергнутого, страховка от кругов
│  └─ ROADMAP.md          будущие моды: пропсы, одежда, машины, город
├─ tools/                 общие скрипты (fetch-tools.ps1, аудит AWC/банков/цепочек)
├─ mods/
│  ├─ README.md           список модов
│  └─ konchelga_radio/    ★ мод «POSHLAYA MOLLY» (нативная радиостанция)
│     ├─ tools/           генератор, сборки, гейты, session.py, тесты
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.8.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.30.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты (129 OK, 2 skip) + Rust 13/13 отдельно
python mods\konchelga_radio\tools\session.py prepare --closed --staging <staging> --probe <dll>   # перед запуском
python mods\konchelga_radio\tools\session.py finish --closed                                      # после закрытия игры
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
