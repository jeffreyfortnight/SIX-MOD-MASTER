# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Run 53 VALID (сессия 107, 23.12.2026; повтор, 3 запуска).** Повтор run 52 (сессия 105,
3 запуска) **VALID: H-DECODE подтверждён, A2-a** (`run52/ANALYSIS.md` §5); первый прогон 52
(сессия 104) **INVALID (D59/D60)**. Первый прогон 53 (сессия 106, v0.38.0) **INVALID (D61/D62)**; повтор (v0.39.0)
**VALID**: все ветки A1 (a)/(b)/(c) опровергнуты — кэш-запись `song=4990` loaded (`state=4`,
`evicted=0`), помпа пишет 1–3 с затем `fill→0`; A2 — хендл не закрепляется (`v=0x7fffffff`,
`r2=-1`, kill(3)). Офлайн-RE: `run53/RE/{A1_LOAD,A2_ISSUER,DATA_XCHECK}.md`; разбор —
`run53/ANALYSIS.md` §5, логи — `run53/logs_repeat/`. Базовый слой **v0.40.0** (`4ba23743…01c4`),
**dbg-TL1** (`c7d21510…5d19`), хуки **v0.11.0** (21 read-only), проба **v0.39.0** `3df7eae7…2714f`
(**28/28** Rust: `cache`/`decseek`/`handle` + всё v0.37.0), Python-тесты **147 OK / 4 skip**.
**Слух: цепочка данных работает, но полного звучания нет** — наш трек слышен 1–15 с, затем тишина.
**Итог RE:** данные валидны (openRAGE v0.9.0: наши AWC декодированы целиком, метаданные
согласованы → дефекта данных нет, v0.41.0 не ставится, D45); **A1** — найден hookable
`voice_start FUN_14007fc70` (`voice+0x60` = декодер, кольцо `decoder+0x100`), мост до `ring` измеряется
в повторе run52: **H-DECODE подтверждён** (`fill→0`/`write=0`/`free=cap` у нас при `fill>0` у контроля, space-гейт исключён → A1_CACHE);
**A2** — `vtbl+0x48 = FUN_14080ea80` (D56), с валидным `gate_mgr` подтверждена **A2-a** (`g1=0` на входе,
`gate_v=0x7fffffff`, `gate_r2=-1`). Протокол run53 и решающая таблица —
[`run53/PROTOCOL.md`](mods/konchelga_radio/evidence/run53/PROTOCOL.md); PLAN B отложен до
прогона 100 ([`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md)). Живой снимок — [`PROJECT_STATE.md`](PROJECT_STATE.md);
история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0): `sref`/`defA`/`defB` переписываются.
- [x] Runtime разрешает `leaf.bank`: 4991-е имя контейнера (v0.37.0) + BankSizes (v0.40.0) дают
  валидного провайдера; `0xffffffff` больше не наблюдается.
- [ ] **Текущая стена — полное звучание «Буду твоим пёсиком»:** A1 (сталл `s1`; найден путь
  `voice_start FUN_14007fc70 → decoder+0x100`, `ring` измеряется в run52) и A2 (ветка
  `FUN_140127220` → `FUN_14080ea80`; `4→5` не происходит, гипотезы A2-a..d — run52).
  Данные валидны (openRAGE v0.9.0); реестр опровергнутого — `docs/KONCHELGA_ROADMAP.md`;
  v0.41.0 не ставится (D45).
- [ ] Добавить второй трек («Райские цветы») в TL и проверить ротацию.
- [ ] Перенести проверенную правку в генератор с тестами; две полные ротации, затухание/возврат, другие станции.
- [ ] Собственные джинглы, реклама, нагрузка и выпуск только после слуховой приёмки.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты — см. `.gitignore`). Исключение —
   ассеты владельца в `mods/konchelga_radio/assets/` (AWC/opus/mp3 и иконки): модовый `.gitignore`
   осознанно возвращает их (`!assets/`, `!assets/**`), они лежат в git; остальные `*.awc` и
   игровые файлы игнорируются.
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
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.11.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.39.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты: 147 OK / 4 skip; Rust 28/28 отдельно
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
