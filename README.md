# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас (сессия 127, 25.12.2026)

**Порядок и защита от регресса (сессия 127).** Из репозитория убраны мёртвые скрипты, дубликаты,
логи и аудио-бинарники; документы сокращены до рабочих размеров, старая история сессий 1–122
вынесена в [`CHANGELOG_ARCHIVE.md`](CHANGELOG_ARCHIVE.md) (читать по необходимости, не на старте).
Добавлены `tools/repo_guard.py` (запрещённые файлы, лимиты размеров документов, мёртвые ссылки,
замыкание импортов `editor_build.py`, паритет RU/EN, зависимости UI) и CI
`.github/workflows/ci.yml` (страж, Python- и Rust-тесты, аудит offset'ов пробы, тесты моста, `tsc`,
Vite-сборка). Правила для агента — [`AI_CONTEXT.md`](AI_CONTEXT.md), снимок — [`PROJECT_STATE.md`](PROJECT_STATE.md).

**Радио в игре — работает.** Две станции мода Konchelga Radio — **POSHLAYA MOLLY** (`0xEC536D31`,
3 трека) и **MOBLAND** (`0x657C50D8`, 3 трека) — играют через нативный аудиодвижок игры. Прогон 63
**CLOSED VALID**: дубли побеждены (хуки v0.14.0, 11/11 `fix_commit` → следующий трек по плейлисту,
дублей 0; в прогоне 62 было 10 из 16). Разборы: [`run63/ANALYSIS.md`](mods/konchelga_radio/evidence/run63/ANALYSIS.md),
[`run62/ANALYSIS.md`](mods/konchelga_radio/evidence/run62/ANALYSIS.md). Базовый слой **v0.47.0**
(`audio.rpf` `54db809d…3ef6`) проверен прогонами 61–63; в сессии 126 владелец собрал и установил из
SIX Radio Editor слой `0.48.359212013` (база v0.47.0 + своя станция KONCHELGA) и подтвердил в игре
третью станцию — 27 станций на колесе (логи не снимались). `session.py check` → `STATUS: OK`.

**SIX Radio Editor 0.2.0** — окно Windows на Electron со встроенным сборщиком слоя. Раздача
самодостаточна: папка **`SIX RADIO EDITOR`** (репозиторий `SIX MOD MASTER` не нужен), внутри
`resources/runtime/` — 12 Python-модулей сборщика, базовый слой v0.47.0, официальный `vicerpf` v0.13.0.
Готовые артефакты — в `ui/six-radio-editor/release-dist/` (не в git): `SIX RADIO EDITOR/SIX Radio
Editor.exe`, `SIX-Radio-Editor-win-x64.zip`, `SIX-Radio-Editor-Setup.exe`, `SHA256.txt`; хэши и
описание — [`ui/README.md`](ui/README.md). Мастер первого запуска **CONNECT SIX RADIO EDITOR** (5
шагов, live-проверка, установка Python/Pillow, ffmpeg и списка имён в 1 клик), «Мои радиостанции» с
read-only карточками базового слоя, плейлист (выделение + `Del` + «Вернуть»), компактный Release
(«Собрать слой» / «Установить в цель» / «Проверить» / «Откатить»), RU/EN, свой фон, панель «Диск и
временные файлы» с безопасной очисткой. Проверено: `tsc` 0, `npm run build` OK, тесты моста 27/27,
RU/EN 371 ключ, NSIS-установка и деинсталляция rc=0, Playwright-смоук упакованного EXE
(`SMOKE_ALL_OK`), установка из GUI владельцем. Не проверено: колесо > 27 станций, правка/отключение
базовых станций.

**План «Полный контроль над модом» (ступень 3)** — в [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md)
(сессия 126): чистая стоковая база вместо v0.47.0, шаблон `class-16` без `0xEC536D31`, импорт
PM/MOBLAND/KONCHELGA в редактируемый проект, сборка только из выбранных станций (отключение/удаление/
правка треков и иконки без остатков), единый список станций в UI, тесты и игровой пилот.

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
- [ ] Полный контроль над модом (ступень 3): чистая база, правка/отключение базовых станций, колесо > 27.
- [ ] Свой `.rpf` пак вместо временного хоста `flash_fm.rpf`; другие лаунчеры (профили целей); подпись кода.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Полная картина](docs/RADIO_FULL_PICTURE.md) ·
[Адаптер и сборщик](docs/EDITOR_ADAPTER.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры и бинарники в git не коммитим.** `.gitignore` исключает `.rpf`, `.awc`, `.opus`,
   `.mp3`, `.m4a`, `.dll`, `.asi`, `.exe`, `.log`, `.zip`, `work/`, `node_modules/`, `dist/`,
   `release-dist/`. Аудио мода (`mods/konchelga_radio/assets/audio/`) — локальное; в git лежат только
   `assets/data/radiostationmetadata.zmt` и `assets/icons/*.png`. Базовый слой v0.47.0 — в
   `work/base-layer-v0.47.0` (локально), в раздачу редактора попадает при сборке.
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
├─ CHANGELOG.md           история сессий (последние) + CHANGELOG_ARCHIVE.md (сессии 1–122)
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
│     ├─ tools/           сборки слоёв, гейты, session.py, editor_adapter/editor_build, тесты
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
