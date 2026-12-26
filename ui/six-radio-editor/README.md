# SIX RADIO EDITOR · 0.2.0

Автономный редактор пользовательских радиостанций для GTA VI с окном Windows (Electron, не браузер) и встроенным сборщиком слоя. **Самодостаточная папка `SIX RADIO EDITOR`**: программе не нужен репозиторий `SIX MOD MASTER`, Node.js, npm или системный `vicerpf` — всё для сборки уже лежит внутри папки программы.

## Что нового: ступень 3 «полный контроль над модом» (сессия 128, 26.12.2026)

- **Чистая стоковая база:** вместо v0.47.0 (PM + MOBLAND) в runtime встроен чистый сток GTA VI — `base-layer` 1.0.2 (30 стоковых файлов, `class-14` 141, колесо 24), `editor_library.json` — 24 стоковые станции (справочный список, без треков) и их иконки 256×256 в `assets/stock-icons/`.
- **Сборка с нуля:** каждая сборка стартует с чистого стока, поэтому снятые с сборки и удалённые станции не оставляют следов; 0 отмеченных станций → отказ `project_empty`. `class-16` станции синтезируется без PM-шаблона (`build_station_class16`).
- **Импорт готовых сборок:** «Мои радиостанции» → «Импортировать станции…» — редактор находит локальные папки (пакеты VODKA `mods/vicerpf/packages`, свои прошлые сборки, бэкапы) или папку по выбору; не-стоковые станции добавляются в проект как обычные (имя + 13 локалей, иконка, треки), готовые AWC копируются в `<home>/state/imported-awc` и переиспользуются без перекодирования (`retarget_awc`: cid/sid + MK_TRACKID, Opus-байты не трогаются; ffmpeg для них не нужен).
- **UI «Мои радиостанции»:** счётчик «В сборке: X из Y», перемещение станций (порядок = порядок на колесе), бейдж «импорт», диалог импорта (кандидаты / «Указать папку…» / итог и предупреждения); импортированные треки играют в «Редакторе» через `awc-preview` (AWC → Ogg Opus, кэш `cache/preview`).
- **Проверено (сессии 128–129):** `session.py tests` — 203 OK (skipped=56), `test_stage3_stock.py` — 17 тестов, `test_editor_build.py` — 19 OK, bridge — 30/30, `tsc` — 0, `npm run build` — OK, `prepare:runtime` — OK, `repo_guard` — PASS. `release-dist/` пересобран 26.12.2026 в сессии 128 (ZIP `f214584e…0c24`, Setup `4c6850f1…cbeb3`, EXE `a0b2449f…24d0`, `SHA256.txt`); в сессии 129 обновлён только `build-resources/runtime`.
- **Сессия 129 — `0.48.360030440` (сток 1.0.2 + KONCHELGA, 5 треков):** `0.48.360022722` упал в игре на загрузке в мир (`0x133af93`, `0xb2000000`) — `class-16` не выровнен на 4 байта (старая проблема сессий 37/39, чистый сток `data_len % 4 == 3`); исправлено паддингом и read-back-проверками. Слой пересобран и установлен (`ALL_PASS`), откат — `0.48.359212013`. Ошибка установки (`os error 5` — окно Проводника) теперь даёт код `target_locked` и `hint`. **Игровой пилот — за владельцем.**

## Пересборка 0.2.0 (сессия 126, 25.12.2026)

- Компактный **Release** (крупные «Собрать слой» / «Установить в цель», вторичное — в `details`), быстрые действия станций («В сборке», «Редактировать», «Удалить»), свой фон в «Настройках»; `build-windows.cmd` исправлен (`--config.directories.output=release-dist`, `RELEASE_DIR`).
- Владелец проверил в игре третью станцию (KONCHELGA в слое `0.48.359212013` = v0.47.0 + 1 станция, всего 27 на колесе) — работает; логи не снимались.

## Что получает пользователь

Папка `ui/six-radio-editor/release-dist/` (в `.gitignore`, собирается локально) после `build-windows.cmd` или `npm run pack:dist`:

- `SIX RADIO EDITOR\` — готовая распакованная папка; запуск — `SIX Radio Editor.exe`. Внутри `resources\runtime\`:
  - `tools\` — `editor_build.py` и всё замыкание локальных Python-модулей (12 модулей, нужен pip-пакет Pillow);
  - `base-layer\` — чистый стоковый базовый слой **1.0.2** (`vicerpf-mod.json`, 30 стоковых файлов: `music_common`, `sounds_common`, `BankSizes`, ZMT 24, 13 локалей; без AWC/PNG и без PM/MOBLAND/KONCHELGA);
  - `vicerpf\` — официальный релиз **`vicerpf` v0.13.0** (`0x000NULL/vicerpf`, zip проверен по SHA-256 `9ba3f8a6…9df28`), `LICENSE`, `THIRD_PARTY_NOTICES.md`, `VERSION.txt`;
  - `editor_library.json`, `assets\stock-icons\` (24 иконки 256×256), `runtime-manifest.json`.
- `SIX-Radio-Editor-win-x64.zip` — тот же контент одним архивом с **единственным корнем `SIX RADIO EDITOR/`**.
- `SIX-Radio-Editor-Setup.exe` — установщик NSIS (выбор папки, ярлыки, деинсталлятор). Без подписи кода — SmartScreen покажет предупреждение («Подробнее» → «Выполнить в любом случае»).

## Первый запуск: CONNECT SIX RADIO EDITOR

Пока в `<home>/bridge-config.json` не записано `setupDone: true`, открывается мастер **CONNECT SIX RADIO EDITOR** (заголовок намеренно одинаковый в RU и EN). Игра и плеер при этом не рендерятся. «Проверить и сохранить» или «Продолжить» ставят `setupDone: true`; повторно мастер открывается из **Настройки → Папки и подключение** (или кнопкой «Назад»/«Продолжить» в режиме редактирования).

Мастер из 5 шагов (пункт «SIX MOD MASTER folder» удалён в принципе — репозиторий не нужен):

1. **Папка VODKA** — автоопределение; принимается `...\VODKA` и `...\VODKA\mods` (нормализуется в корень `VODKA`). Ошибка — только отсутствие папки VODKA/лаунчера; нет `mods/rpf` или `vicerpf_mods.dll` — **предупреждение (`warnings: ["loader"]`)**, `ready` остаётся `true`. «Установить загрузчик» (`vicerpf mod loader` официального `vicerpf`, SHA-256, только при закрытой игре).
2. **Папка игры** — автоопределение; папка или путь к `game_scarlett_master.exe`. Игра **только читается**.
3. **Python 3.10+ и Pillow** — автоопределение + проверка импорта `PIL` (обязателен для обложек/иконок). «Установить в 1 клик»: Python **3.12.10** с `python.org` (SHA-256 `67b5635e…2b328b95fb`) per-user в `<home>/tools/python` (системный Python не трогается) + Pillow. Пустое поле = автоопределение.
4. **ffmpeg и ffprobe** — автоопределение (`PATH`, `C:\ffmpeg\bin`, `<home>/tools/ffmpeg/bin`, `SIX_FFMPEG`/`SIX_FFPROBE`). «Установить в 1 клик»: `ffmpeg-release-essentials.zip` с `gyan.dev`, сверка SHA-256 с `.sha256`, распаковка только `ffmpeg.exe`/`ffprobe.exe` в `<home>/tools/ffmpeg/bin` (`zip-extract.cjs`: CRC32, zip-slip).
5. **Список имён (`names.txt`)** — автоопределение (`SIX_VICERPF_NAMES`/`VICERPF_NAMES`, `%LOCALAPPDATA%\vicerpf\names.txt`). «Создать список имён»: `vicerpf names build <папка> --exe <exe> --names <файл> --json` → `<home>/tools/names.txt` (нужен `editor_build.py` для конвертации ZMT и сверки меток по хэшам: `_canon_label_map` + `joaat`).

Проверки идут «на лету» по **текущему тексту полей** (`bridge.checkSetup(draft)`, debounce ~320 мс, защита от гонок) **без записи `bridge-config.json`** — отсюда живой статус шагов и отсутствие ложных ошибок VODKA/игры. Встроенные компоненты (`tools`, `base-layer`, `vicerpf`) показаны отдельным баннером; мастер всё равно открывается при первом запуске (`setupDone !== true`).

## Чистый старт нового пользователя (никакой «Династии» и лишней иконки)

- `app.setPath("userData", path.join(bridgeHome, "profile"))` вызывается в `desktop.cjs` до lock и `whenReady()` (`bridgeHome` = `SIX_EDITOR_HOME` или `%LOCALAPPDATA%\SIX Radio Editor`); старая `%APPDATA%\SIX Radio Editor` не используется.
- На мастере Setup и при пустой библиотеке `<Player>` не рендерится (`.studio.no-player` → `--foot: 0px`).
- Пустой «Редактор» (`.onboard`) — «Пока нет радиостанций» и кнопки «Новая станция» / «Открыть ZIP» / «Импортировать станции…» без декоративной иконки и названия. Демо-ресурсы (`albums.jpg`, `art0..5.jpg`, `chaos.jpg`, `demo0..5.mp3`) удалены из репозитория.

## Куда что пишется и чистка диска (Настройки → Диск и временные файлы)

Корень данных — `<home>` = `SIX_EDITOR_HOME` или `%LOCALAPPDATA%\SIX Radio Editor`:

| Подпапка / файл | Что там | Чистка кнопкой «Очистить временные файлы» |
|---|---|---|
| `bridge-config.json` | сохранённые пути подключения, флаг `setupDone`, `pythonPath`/`ffmpegDir`/`namesFile` | **не удаляется** |
| `profile/` | профиль Electron: IndexedDB (`six-v1` — станции, музыка, обложки), `localStorage` (язык `sixLang`, пины `sixPins`, настройки) + внутренние кэши Chromium | станции/музыка/настройки **не удаляются** — чистятся только кэши Chromium (Cache/Code Cache/GPUCache/Dawn/Graphite) и `clearWebCache()` |
| `staging-builds/` | промежуточные `build-*`/`eb_stage_*` и папки заданий сборки до установки | чистятся, **кроме папок активных заданий** |
| `cache/` | кэш перекодированного аудио (AWC) и Ogg Opus для прослушивания импортированных треков (`preview/`) | чистится целиком (треки перекодируются/декодируются заново) |
| `downloads/` | скачанные установщики/архивы Python и ffmpeg | чистятся (сам архив удаляется сразу после успешной установки) |
| `tools/` | установленные в 1 клик Python/ffmpeg и созданный `names.txt` | **не удаляется** (иначе инструменты пришлось бы ставить заново) |
| `state/` | журнал установленного мода (`installed-*`, манифесты установки) и `imported-awc/` — готовые AWC импортированных станций | **не удаляется** — нужны для «Проверить установленное», отката и импортированных треков |
| `backups/` | резервные копии файлов лаунчера для **Rollback** | **не удаляется никогда** автоматикой |

Также чистятся временные папки `%TEMP%\six-plan-*` / `six-build-*` и `zmt_eb_*`. Временные файлы `zmt_eb_*` в `%TEMP%` могут оставаться только при аварийном убийстве процесса — кнопка забирает их. При запущенном задании сборки/установки или действии установки в мастере чистка отказывает с кодом `task_running`. `totalBytes` считается без двойного учёта подпапок; в UI каждый блок помечен бейджем «ЧИСТИТСЯ» / «НЕ УДАЛЯЕТСЯ» и путём.

## Какие внешние инструменты используются (и обновление до последних)

1. **`vicerpf` CLI — v0.13.0 официальный** (`0x000NULL/vicerpf`, встроен в `resources/runtime/vicerpf/`): `extract`/`pack`/`convert`/`zmt`/`mod check` и др. При смене версии обновить пин `VICERPF_VERSION`/`VICERPF_ZIP_SHA256` в `scripts/prepare-runtime.mjs` (сверяется с живым `SHA256SUMS`). Свой кэш `%LOCALAPPDATA%\vicerpf\index` (~1 ГБ) редактор не трогает.
2. **Загрузчик модов `vicerpf_mods.dll`** (`0x000NULL/vicerpf-modloader`, на 25.12.2026 `v0.2.6`) — ставится через `vicerpf mod loader` того же встроенного v0.13.0 (только при закрытой игре); требует поддержки Native mods в VODKA.
3. **Python 3.10+ + Pillow (`PIL`)** — запускает `editor_build.py` (в 1 клик — в `<home>/tools/python`).
4. **ffmpeg / ffprobe** — Opus-перекодирование и длительность (в 1 клик — в `<home>/tools/ffmpeg/bin`; импортированным AWC не нужны).
5. **Системные утилиты Windows** (`tasklist`; файловые операции Node). Сторонние распаковщики ZIP не нужны — `zip-extract.cjs` (CRC32, zip-slip).
6. **VISE (`letilav0/VISE`, на 25.12.2026 `v0.9.10`)** — **не используется и не встраивается**: скриптовый расширитель Luau/`.asi` для хуков/проб в игре (стоит в VODKA владельца).

Переменные окружения, которые мост передаёт в дочерний Python (`configEnv()` из `bridge-config.json` + явный `env` вызова имеет приоритет): `SIX_EDITOR_HOME`, `SIX_GAME_DIR`, `SIX_VODKA_MODS`, `SIX_VICERPF`, `SIX_BASE_STAGING`, `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES` (и `VICERPF_NAMES`), `SIX_EDITOR_CACHE_DIR`/`SIX_EDITOR_STATE_DIR`/`SIX_EDITOR_BACKUP_DIR`, `SIX_IMPORTED_AWC_DIR`, `SIX_EDITOR_PREVIEW_DIR`. `cwd` дочернего Python — `<home>` (чтобы относительные пути и временные папки не писались в репозиторий и не зависели от места запуска).

## Разработка и пересборка дистрибутива

Требования: Node.js 22 LTS, npm, Python 3.10+ с Pillow (для self-check `prepare:runtime`), чистый стоковый базовый слой 1.0.2 в `work/base-layer-stock` и 24 иконки в `work/stock-icons` (собирает `mods/konchelga_radio/tools/stock_base_layer.py`; или путь в `SIX_BASE_STAGING`). Перед командами в окружении WorkBuddy обязательно снять `ELECTRON_RUN_AS_NODE` и `NODE_OPTIONS` (иначе Electron стартует как Node, а safe-delete shim ломает удаление временных папок). В `build-windows.cmd` эти переменные сбрасываются сам.

```powershell
# В PowerShell (или build-windows.cmd):
Remove-Item Env:ELECTRON_RUN_AS_NODE, Env:NODE_OPTIONS -ErrorAction SilentlyContinue
cd "C:\unreal_project\SIX MOD MASTER\ui\six-radio-editor"
npm ci
npm run prepare:runtime   # build-resources/runtime: tools closure + clean stock base-layer 1.0.2 + 24 stock icons + vicerpf 0.13.0 + self-check
npm test --if-present     # или: node --test bridge-core.test.cjs
npx tsc --noEmit
npm run build             # vite single-file dist/index.html
npx electron-builder --win --x64 --config.directories.output=release-dist
$env:RELEASE_DIR = (Resolve-Path release-dist).Path
node scripts/pack-dist.mjs  # -> release-dist/SIX RADIO EDITOR/, SIX-Radio-Editor-win-x64.zip, SIX-Radio-Editor-Setup.exe, SHA256.txt
```

Эти же команды выполняет `build-windows.cmd`. Если `release-dist/win-unpacked/resources/app.asar` занят фоновым процессом (Windows не даёт удалить/переименовать), можно задать другое имя папки через `--config.directories.output=<папка>` и `RELEASE_DIR`.

Ручной запуск для разработки: `npm run dev` (только браузерное превью UI, без моста) или `npm run build` → `npx electron desktop.cjs` (`SIX_EDITOR_HOME` задать во временную папку, чтобы не трогать профиль владельца).

## Проверено (сессии 125–128)

- `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (single-file `dist/index.html`); RU/EN — паритет
  ключей проверяет `tools/repo_guard.py`; `node --test bridge-core.test.cjs` — **30/30 PASS**
  (сессия 128: библиотека стока + 3 новых метода импорта/preview); `session.py tests` — 202 OK
  (Python 3.10, сессия 128); `test_vicerpf013` — 18 OK (официальный vicerpf v0.13.0).
- NSIS Setup (`/S /D=<папка>`) и деинсталлятор (`/S`): rc=0, после удаления ярлыков/ключей/папок не остаётся.
- Playwright-смоук упакованного EXE 0.2.0 (изолированный `SIX_EDITOR_HOME` в `%TEMP%`) — **`SMOKE_ALL_OK`**:
  мастер из 5 зелёных шагов, `SIX MOD MASTER` нигде в UI, 0 переполнений на 1500×960 и 980×680, live-проверка
  не пишет конфиг, пустой «Редактор» без плеера/иконки/названия, 8 строк диска и чистка, RU/EN, повторный
  запуск без мастера.
- **Проверено владельцем (сессия 126):** сборка и установка из GUI пройдены — слой `0.48.359212013`
  (v0.47.0 + KONCHELGA), третья станция работает в игре (всего 27 на колесе; логи не снимались).
  **Не проверено вживую:** EXE сессии 128 вручную не запускался (импорт/сборка/прослушивание в GUI);
  однокликовый `install_python` в реальную сеть (проверен код-ревью, SHA-256 пин сверен с `python.org`);
  колесо > 27; игровой пилот ступени 3 — за владельцем (`docs/KONCHELGA_ROADMAP.md`).
