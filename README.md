# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас (сессия 128, 26.12.2026)

**Радио в игре — работает (без изменений).** Две станции мода Konchelga Radio — **POSHLAYA MOLLY**
(`0xEC536D31`, 3 трека) и **MOBLAND** (`0x657C50D8`, 3 трека) — играют через нативный аудиодвижок игры.
Прогон 63 **CLOSED VALID**: дубли побеждены (хуки v0.14.0, 11/11 `fix_commit`, дублей 0; D81 закрыт).
В сессии 126 владелец собрал и установил из SIX Radio Editor слой `0.48.359212013` (старая база v0.47.0
+ своя станция KONCHELGA) — третья станция в игре, 27 на колесе (логи не снимались).
`session.py check` → `STATUS: OK`. Правила для агента — [`AI_CONTEXT.md`](AI_CONTEXT.md), снимок —
[`PROJECT_STATE.md`](PROJECT_STATE.md).

**Ступень 3 «полный контроль над модом» — реализовано и проверено офлайн (сессия 128), игрового пилота
ещё не было; игра и VODKA не трогались:**
- **Чистый сток вместо v0.47.0:** `stock_base_layer.py` собирает из игры (только чтение)
  `work/base-layer-stock` — 30 стоковых файлов (`class-14` 141, колесо 24, ZMT 24), без AWC/PNG и без
  PM/MOBLAND/KONCHELGA; `editor_library.json` — 24 стоковые станции (справочный список, иконки 256×256).
- **Сборка с нуля:** каждая сборка стартует с чистого стока, поэтому снятые и удалённые станции не
  оставляют следов; `class-16` синтезируется без PM-шаблона; 0 станций → `project_empty`.
- **Импорт готовых сборок:** `import-layer` / `list-import-candidates` / `awc-preview`; в редакторе —
  «Импортировать станции…» (пакеты VODKA, свои сборки, бэкапы, выбор папки); готовые AWC копируются в
  `<home>/state/imported-awc` и переиспользуются без перекодирования (`retarget_awc`); импортированные
  треки играют в «Редакторе» (AWC → Ogg Opus).
- **UI:** «Мои радиостанции» — «В сборке: X из Y», порядок станций = порядок на колесе, бейдж «импорт»,
  диалог импорта; Release собирает слой из отмеченных станций на чистом стоке; RU/EN.
- **Проверено:** `session.py tests` — 202 OK (skipped=56; новый `test_stage3_stock.py` — 17 тестов),
  bridge 30/30, `tsc` 0, `npm run build` OK, `prepare:runtime` OK (сток 1.0.2 проверен), `repo_guard`
  PASS; импорт `work/base-layer-v0.47.0` → сборка импортированного проекта — 38 файлов, `vicerpf mod
  check` 0 ошибок. **Не проверено:** GUI нового EXE и `release-dist` (пересобрать `build-windows.cmd`),
  игровой пилот ступени 3, колесо > 27.

**SIX Radio Editor 0.2.0** — окно Windows на Electron со встроенным сборщиком слоя. Раздача
самодостаточна: папка **`SIX RADIO EDITOR`** (репозиторий не нужен), в `resources/runtime/` — 12
Python-модулей сборщика, **чистый сток 1.0.2** (30 файлов), официальный `vicerpf` v0.13.0, 24 стоковые
иконки 256×256. Сборка — `build-windows.cmd` → `ui/six-radio-editor/release-dist/` (не в git). Мастер
**CONNECT SIX RADIO EDITOR**, «Мои радиостанции» + импорт, плейлист, Release, RU/EN, свой фон, «Диск и
временные файлы». Подробности — [`ui/README.md`](ui/README.md),
[`docs/EDITOR_ADAPTER.md`](docs/EDITOR_ADAPTER.md), [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md).

**Следующий шаг — игровой пилот ступени 3 (владелец):** пересобрать `SIX RADIO EDITOR`, в «Моих
радиостанциях» → «Импортировать станции…» выбрать установленный пакет VODKA `Konchelga FM native demo`
(PM, MOBLAND, KONCHELGA), снять PM и MOBLAND, собрать слой и установить; в игре 24 стоковых + KONCHELGA
= 25 на колесе, лишних станций нет.

## ROADMAP · POSHLAYA MOLLY

- [x] Регистрация станции в радиоколесе, контроль 2 PHONES, class-15/ext-id (alias 0.32.0).
- [x] Релокации хвоста `sounds_common` (v0.33.0), 4991-е имя контейнера (v0.37.0), `BankSizes` (v0.40.0).
- [x] Полное звучание трека (v0.41.0, run 55): A1 снят data-рычагом (D67, Opus CBR 320 Б, `AWC_DEFECT.md`).
- [x] Своя программа music-only (D70, v0.43.0) и громкость стока (D71) — run 57.
- [x] D72/D73/D26 (секция 1 `0x922EC0`, тихий `class-22` `0xE8110925`, `trackid` 1003/1005) — v0.45.0, run 59.
- [x] Живой эфир и циклический плейлист при `flags_byte=3` (RE O1, v0.46.0) — run 60: 3 трека, `0x245E880` без `track_select`.
- [x] Вторая станция MOBLAND (v0.47.0, 3 трека) — run 61: колесо 26/26.
- [x] Дубли побеждены (хуки v0.14.0, ранний коммит истории `0x1733E70`) — run 63 CLOSED VALID, D81 закрыт.
- [x] SIX Radio Editor: ступени 1–2 (адаптер, `editor_build.py`, мост), UI 0.1.0 → 0.2.0, EXE/ZIP/Setup.
- [x] Уборка репозитория, анти-регресс-страж и CI (сессия 127).
- [x] Ступень 3 в коде (сессия 128): чистый сток, сборка с нуля, импорт локальных сборок, прослушивание AWC, UI.
- [ ] Ступень 3 в игре (пилот владельца) и колесо > 27.
- [ ] Свой `.rpf` пак вместо временного хоста `flash_fm.rpf`; другие лаунчеры (профили целей); подпись кода.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Полная картина](docs/RADIO_FULL_PICTURE.md) ·
[Адаптер и сборщик](docs/EDITOR_ADAPTER.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры и бинарники в git не коммитим.** `.gitignore` исключает `.rpf`, `.awc`, `.opus`,
   `.mp3`, `.m4a`, `.dll`, `.asi`, `.exe`, `.log`, `.zip`, `work/`, `node_modules/`, `dist/`,
   `release-dist/`. Аудио мода (`mods/konchelga_radio/assets/audio/`) — локальное; в git лежат только
   `assets/data/radiostationmetadata.zmt` и `assets/icons/*.png`. Чистый стоковый базовый слой 1.0.2 —
   в `work/base-layer-stock` (локально, собирает `stock_base_layer.py`), в раздачу редактора попадает при
   упаковке.
3. **Временные материалы** (черновики, отчёты) можно коммитить на время работы; после интеграции они
   удаляются, в репозитории остаются только код, финальные ассеты и документация.
4. **Каждая сессия** обновляет `PROJECT_STATE.md` (снимок «сейчас») и `CHANGELOG.md` (запись о сессии),
   затем коммит и push.
5. **Только нативный путь.** Звук — через аудиодвижок игры (world emitter, `audRadioStation`,
   AWC/audio-config). Внешние плееры, WASAPI-имитации и сторонние рантаймы радио исключены.
6. **Не выдавать гипотезу за факт.** «Проверено запуском» и «прочитано в коде» — разными словами;
   неизвестное помечается как неизвестное.
7. **Документы не разрастаются.** Лимиты размеров и запрет мёртвых ссылок проверяет
   `python tools/repo_guard.py` (входит в CI). История — в `CHANGELOG.md` (последние сессии) и
   `CHANGELOG_ARCHIVE.md` (архив), не в стартовых документах.
8. **work/ не копится.** Держим рабочий набор (базовый слой, активный staging, один rollback, пробу,
   патченный vicerpf, RE-проект пока задача открыта); чистит `tools/work_hygiene.py` (сначала dry-run;
   см. [`docs/WORK_HYGIENE.md`](docs/WORK_HYGIENE.md)). Папку игры, VODKA, git и `assets/` не трогаем.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN, <= 15 КиБ)
├─ PROJECT_STATE.md       текущее состояние: проверено / прочитано / гипотезы / дальше
├─ CHANGELOG.md           история сессий (последние) + CHANGELOG_ARCHIVE.md (сессии 1–127)
├─ .github/workflows/ci.yml  CI: repo_guard, Python/Rust-тесты, тесты моста, tsc, Vite-сборка
├─ docs/                  ровно 7 документов: TOOLS, GAME_ENVIRONMENT, KONCHELGA_ROADMAP,
│                         RADIO_FULL_PICTURE, EDITOR_ADAPTER, WORK_HYGIENE, ROADMAP
├─ tools/                 repo_guard.py (+ тесты), work_hygiene.py, fetch-tools.ps1
├─ ui/
│  ├─ README.md           SIX Radio Editor: сборка, возможности, проверка
│  └─ six-radio-editor/   React/Vite + Electron, мост, сборщик, упаковка
├─ mods/
│  ├─ README.md           список модов
│  └─ konchelga_radio/    ★ Konchelga Radio (POSHLAYA MOLLY, MOBLAND)
│     ├─ tools/           сборки слоёв, гейты, session.py, editor_adapter/editor_build/stock_base_layer, тесты
│     ├─ vise/            хуки VISE (runtime hooks v0.14.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.42.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов (индекс — evidence/README.md)
│     ├─ assets/          иконки, ZMT; audio/ — локально, не в git
│     └─ templates/       шаблоны (global.zldbmt.json и др.)
└─ work/                  временная папка (в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python tools\repo_guard.py                                # страж репозитория и документов
python mods\konchelga_radio\tools\session.py check        # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests        # Python-тесты (Python 3.10 с Pillow/capstone)
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\... --probe work\probe\...
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md). Инструменты —
[`tools/README.md`](tools/README.md) (`vicerpf` v0.13.0 ставит `tools/fetch-tools.ps1`), каталог
сторонних инструментов — [`docs/TOOLS.md`](docs/TOOLS.md).
