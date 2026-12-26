# CHANGELOG

История сессий и прогонов (свежие записи сверху). Сессии 1–128 — в [CHANGELOG_ARCHIVE.md](CHANGELOG_ARCHIVE.md).
Снимок «сейчас» — [PROJECT_STATE.md](PROJECT_STATE.md).

## Сессия 129 (26.12.2026) — краш на загрузке в слое `0.48.360022722`: class-16 не выровнен на 4 байта (старая проблема сессий 37/39), исправлено — `0.48.360030440` установлен и проверен; причина сбоя `vicerpf mod install` — окно Проводника; понятные ошибки установки

- **Задача владельца:** сборка из GUI упала на установке (`RESULT: INSTALL — FAILED`,
  `vicerpf mod install failed (python_failed)`); владелец попросил собрать и установить мод самому —
  проверит в игре. Слой `0.48.360022722` (37 файлов, 5 AWC KONCHELGA) уже был собран из GUI на чистом
  стоке; падали обе попытки установки — 00:10Z `0.48.360021000` и 00:27Z `0.48.360022722`
  (журнал: `install_failed_vicerpf rc=1`).
- **Причина сбоя:** повтор `vicerpf mod install` напрямую — `rc=1` за 32 с и `error: moving
  ...\mods\vicerpf\packages\Konchelga FM native demo aside: access refused (os error 5)`: папку
  старого пакета (`0.48.359212013`) держало окно Проводника «unreal_project» (вкладки в подпапках
  пакета; 17 directory-handle pid 10736, найдены перечислением системных хендлов через
  `NtQuerySystemInformation`). Окно закрыто → установка прошла; игра, VODKA-лаунчер и редактор не
  перезапускались, файлы игры не трогались.
- **Установлено (`editor_build.py install`, как в GUI):** `0.48.359212013` → **`0.48.360022722`**
  (`Konchelga FM native demo`, 36 файлов): бэкап прежнего пакета вне `mods_dir`
  (`backups/…/20261226_004000_af1d83_0.48.360022722/package`, откат доступен), `vicerpf mod install`
  rc=0, read-back `verify` — **ALL_PASS** (3 мета-бинаря байт-в-байт, 5 AWC по sha256/joaat, 13 локалей,
  ZMT 25 станций = сток 24 + KONCHELGA, иконка `radio_konchelga.png`; папка игры и loader не
  изменились). На диске: `audio.rpf` 28 579 303 920 Б, `data.rpf` 486 401 520 Б, `ttdb_ui.ttpf`
  845 316 608 Б; журнал `install_start` 00:40:00Z → `install_done_verified` 00:41:04Z. Ожидание в игре:
  **25 станций на колесе**, KONCHELGA music-only с 5 треками, PM/MOBLAND отсутствуют.
- **Диагностика установки (`editor_build.py`):** `_vicerpf_failure_summary` берёт последнюю строку
  `error:` из вывода vicerpf, ставит код (`target_locked` при `access refused`/`os error 5/32` +
  подсказка закрыть окна Проводника в папке модов; иначе `vicerpf_failed`), пишет `code`/`reason` в
  журнал, в отчёт — `code`, `error` с причиной, `hint`; мост и Release показывают `error (code)`.
  Новый тест `test_vicerpf_failure_summary_reports_reason_code_and_lock_hint`. `build-resources/runtime`
  обновлён (`prepare:runtime`); `release-dist/` не пересобирался (EXE занят запущенным редактором;
  артефакты — сессии 128, следующий `build-windows.cmd` подхватит диагностику).
- **Краш на экране загрузки в мир (первый пилот ступени 3):** владелец запустил игру с
  `0.48.360022722` — `0xC0000005` (`larp-image+0x133af93`, read `0x16dd00004`, `r12=0xb2000000`,
  12 с, `frame 154`; `VODKA\logs\launcher.log`, дамп в `VODKA\7952987A\temp`). **Это старая проблема
  из сессий 37/39** (`CHANGELOG_ARCHIVE.md`, `evidence/SESSION42_RESEARCH.md` §2.1): парсер `class-16`
  (`0xF3D620`) округляет указатель вверх до 4 байт `(ptr+7)&~3`; у всех стоковых `class-16` смещение
  data `% 4 == 0`, а на чистом стоке `data_len % 4 == 3` — сборщик ступени 3 приклеил `class-16`
  KONCHELGA (`0x14F52D80`) по смещению `0x6d157f` (mod 4 = 3), парсер прочитал счётчик пар на 1 байт
  раньше (`+0x179`) → `0xB2000000` вместо `1` → цикл в незамапленную память. В старом рабочем
  `0.48.359212013` (`data_len % 4 == 0`) все 146 `class-16` были выровнены.
- **Исправление (`editor_build.py`, `patch_music_common`):** добавляемая область данных выравнивается
  нулевым паддингом до границы 4 байт (на чистом стоке `pad_head=1` после последнего стокового
  объекта `0x35F4387B`); все новые объекты (размеры кратны 4) снова лежат по `off % 4 == 0`, как на
  проверенной базе v0.47.0. Read-back: для «поглотившего» паддинг объекта допускаются только нулевые
  байты паддинга; новые проверки — смещение каждого `class-16` `% 4 == 0`, счётчик `+0x178 == 1`, и
  глобально «все `class-16` выровнены»; в отчёт добавлены `music_common.class16_align` и
  `stations[].data_off`. Тест `test_build_import_rebuild` проверяет выравнивание и счётчик.
- **Пересборка и установка:** проект KONCHELGA (5 треков) восстановлен из staging GUI через
  `import-layer` (те же identity: `0x14F52D80`, `konchelga`, streams, trackid 1003/1005/1006/1008/1010;
  AWC переиспользованы без перекодирования — `imported_reuse`), собран `0.48.360030440` (36 файлов,
  `data_len 7 149 336`, `class16_align.pad_head=1`, station off `0x6d1580` mod 4 = 0; 34 из 36 файлов
  байт-в-байт как у `0.48.360022722`, отличия — `music_common` +1 байт и PNG иконки после
  нормализации). Откат на `0.48.359212013` (`rollback_done` 01:06:26Z), затем установка
  `0.48.360030440` (бэкап прежнего пакета `backups/…/20261226_010636_1f2814_0.48.360030440/package`,
  точка отката = рабочий `0.48.359212013`). Read-back `verify` — **`ALL_PASS`** (3 мета-бинаря, 5 AWC,
  13 локалей, ZMT 25, иконка). `install` CLI с `--work-dir` внутри репо прервался на уборке temp
  (`safe-delete` >50 файлов); состояние доведено read-only `verify_installed` + `install_done_verified`
  (журнал 01:08:56Z), цель повторно не переписывалась.
- **Проверено запуском:** `test_stage3_stock.py` — 17 OK (вкл. новые проверки выравнивания);
  `test_editor_build.py` — 19 OK; `node --test bridge-core.test.cjs` — 30/30; `session.py tests`
  (Python 3.10) — **Ran 203 tests, OK (skipped=56)**; `prepare:runtime` — OK; `tools/repo_guard.py` — PASS;
  установка и read-back — `ALL_PASS` (см. выше). **В игре `0.48.360030440` ещё не проверялся** —
  повторный запуск за владельцем; пересборка `release-dist` — после подтверждения.


## Сессия 126 (25.12.2026) — SIX Radio Editor: компактный Release, быстрые действия станций, свой фон, пересборка EXE 0.2.0; третья станция подтверждена в игре; план «Полный контроль над модом»

- **Заявки владельца:** упростить Release (заметные «Собрать слой»/«Установить в цель», вторичное — в `details`, галочка «Игра и лаунчер закрыты» по умолчанию), управление своими станциями в списке, убрать `zaun.jpg` и дать выбрать свой фон, обновить EXE в `release-dist` (старый файл не обновился), объяснить сборку без POSHLAYA MOLLY и MOBLAND. Затем владелец подтвердил, что третья радиостанция работает в игре, и попросил: план полного контроля над модом (отключать/удалять одну или две из трёх, править существующие станции, добавлять/убирать треки, менять иконку) и обновление страницы GitHub.
- **Release (`src/Release.tsx`, `src/index.css`):** компактная вёрстка; `closed` по умолчанию `true`; крупные основные кнопки «Собрать слой» и «Установить в цель»; «Проверить (план)», «Проверить установленное», «Откатить», параметры сборки и техдетали — в сворачиваемых `details`; поправлены padding/gap/font кнопок `.rel-actions`.
- **«Мои радиостанции» (`src/App.tsx`, `src/i18n.tsx`):** у станций проекта быстрые действия «В сборке»/«Не в сборке», «Редактировать», «Удалить» (с подтверждением); станции проекта и read-only базовый слой v0.47.0 (POSHLAYA MOLLY, MOBLAND) с пояснением, что они входят в базовый слой; RU/EN-ключи добавлены.
- **Фон (`src/App.tsx`, `src/index.css`):** `public/zaun.jpg` удалён; по умолчанию тёмный градиент; в «Настройках» — «Добавить/Сменить фон» (PNG/JPEG/WebP → JPEG до 1920 px, качество 0.85, проверка `data:image/...`, `localStorage.sixBackground`, тост при переполнении) и «Убрать фон»; `--bg-image` на `.hero:before`/`.library`.
- **Сборка и EXE:** причина старой ошибки — `build-windows.cmd` вызывал невалидную команду `npx electron-builder --win --x64 dir nsis`; скрипт переведён на `--config.directories.output=release-dist` + `RELEASE_DIR` для `scripts/pack-dist.mjs`, обновлены echo-пути и `README`. Залоченные старым `WorkBuddyAI-app.exe` handles на `app.asar` закрыты; `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` пересобран (202 700 800 Б, sha256 `14584e9194114e36bd31bbf0e9c45d835ca580bfb65835d20d897cf8d21fc8f8`), обновлены `SIX-Radio-Editor-win-x64.zip` (189 138 919 Б, sha256 `97a20e8d95e823bb539a312c49da4f9988ad92f153e825d246aeefc62094d8cc`), `SIX-Radio-Editor-Setup.exe` (151 091 878 Б, sha256 `aa2dd6f3fab98975d38841a013f5008c77d0c87818139f0a3d193b932afe071d`) и `SHA256.txt`. В новом `resources/app.asar` есть `sixBackground`, «Добавить фон», `entry-actions`, `rel-actions`, нет `zaun.jpg`.
- **Проверено:** `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK; `node --test bridge-core.test.cjs` — 27/27; ручная проверка в браузере (Release, станции, удаление, фон). Новый EXE вручную после пересборки не запускался. Владелец проверил в игре третью станцию: установленный слой `0.48.359212013` (база v0.47.0 [PM, MOBLAND] + KONCHELGA) работает, всего 27 станций на колесе; логи не снимались.
- **План «Полный контроль над модом»:** записан в `docs/KONCHELGA_ROADMAP.md` (сессия 126) и `docs/EDITOR_ADAPTER.md`: чистая стоковая база вместо v0.47.0, шаблон `class-16` без `0xEC536D31`, импорт PM/MOBLAND/KONCHELGA в редактируемый проект, сборка «с нуля» только из выбранных станций (отключение/удаление/правка треков и иконки без остатков), UI одного списка станций, проверки и игровой пилот.
- **Не сделано / ограничения:** правка и удаление базовых станций (PM/MOBLAND read-only) — ступень 3; чистая сборка без них не реализована; колесо > 27 не проверено; подписи кода нет.

## Сессия 125 (25.12.2026) — SIX Radio Editor 0.2.0: самодостаточная папка `SIX RADIO EDITOR`, мастер `CONNECT SIX RADIO EDITOR` без `SIX MOD MASTER`, авто-детект и установка в 1 клик, чистый профиль без «Династии», чистка временных файлов в «Настройках»

- **Заявка владельца (со скриншотами мастера и плеера с «Династией»):** мастер должен появляться при первом запуске у
  владельца и у каждого нового пользователя; убрать пункт 1 «SIX MOD MASTER folder» (программа называется SIX RADIO
  EDITOR и при распространении всё нужное должно быть в одноимённой папке); почему VODKA и папка игры с ошибками, хотя
  папки и `game_scarlett_master.exe` на месте; Python, ffmpeg/ffprobe и список имён — автоопределение + кнопка установки
  в 1 клик, у п.6 кнопка «Обзор…» съехала за рамку; у нового пользователя никакой музыки/«Династии», «Редактор» после
  подключения — без иконки и названия станции; что ещё используется кроме `vicerpf` и обновиться по ссылкам
  `0x000NULL/vicerpf` и `letilav0/VISE`; кнопка в настройках для очистки всех временных файлов и понятная схема «что где
  пишется»; ответ «что ещё упускаю».
- **Одна папка `SIX RADIO EDITOR` и версия 0.2.0:** добавлен `scripts/prepare-runtime.mjs` (20 `.py` модулей замыкания
  `editor_build.py` в `tools/`, проверенный staging v0.47.0 в `base-layer/`, **официальный `vicerpf` v0.13.0** в `vicerpf/`
  — zip SHA-256 `9ba3f8a6313f943589366c3df5107cd8bef8e7ff44d7a54f8a5495ea0129df28` сверен с пином и живым `SHA256SUMS`,
  `LICENSE`/`THIRD_PARTY_NOTICES.md`/`VERSION.txt`, `editor_library.json`, `assets/icons/`, `evidence/build-v0330.json`,
  `runtime-manifest.json` + self-check импорта `editor_build` из чужого cwd). `electron-builder.yml` → `version: 0.2.0`,
  `extraResources` в `runtime`, `files` с `zip-extract.cjs`, `signAndEditExecutable: true` (иконка/метаданные в EXE, без
  сертификата подписи кода нет), цели `dir` + `nsis` (`oneClick: false`, выбор папки, `artifactName` `SIX-Radio-Editor-Setup.exe`).
  Новый `scripts/pack-dist.mjs` делает `SIX RADIO EDITOR/` и ZIP через `System32\tar.exe` с **единственным корнем
  `SIX RADIO EDITOR`**, считает `SHA256.txt`; поддерживает `RELEASE_DIR` (обход залоченного старого `app.asar`). Старый
  portable `release/SIX-Radio-Editor.exe` и его tracked `release/SHA256.txt` / `.icon-ico` удалены; `build-windows.cmd`
  переписан под полный цикл и сбрасывает `ELECTRON_RUN_AS_NODE`/`NODE_OPTIONS`. Папка `SIX MOD MASTER` редактору для работы
  больше не нужна ни на старте, ни в сборке.
- **Python-инструменты без репозитория (`editor_adapter.py`, `editor_build.py`, тесты):** env-переопределения
  `SIX_BASE_STAGING`, `SIX_VICERPF`, `SIX_GAME_DIR`, `SIX_VODKA_MODS`, `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES`,
  `SIX_EDITOR_HOME`/cache/state/backup; дефолты ищут встроенный `<runtime>/base-layer` и `<runtime>/vicerpf/vicerpf.exe`
  (папка `MOD` = родитель `tools`, то есть `<runtime>`); vicerpf names через `VICERPF_NAMES`; совместимость с `vicerpf`
  v0.13.0 (label names в JSON `.zldbmt` → `_canon_label_map` + `joaat`; `in_table_order` TOC). Поиск `vicerpf.exe` больше
  не предполагает `work/probe` как расположение папки бинарника.
- **Мост (`bridge-core.cjs`, `desktop.cjs`, `preload.cjs`, `src/bridge.ts`):**
  - `SETUP_KEYS` = `vodkaDir, gameDir, pythonPath, ffmpegDir, namesFile, baseStaging, vicerpfPath` (**`repoDir` удалён**,
    его передача отклоняется `invalid_payload`; в старом конфиге читается как legacy и не сохраняется).
  - `setup()` / `checkSetup(draft)` / `saveSetup(payload)`: live-проверка ровно переданных значений без записи файла;
    нормализация `...\VODKA\mods` → `...\VODKA`, пути `game_scarlett_master.exe` → его папка, пути `ffmpeg.exe` → его папка;
    `vodkaOk` = наличие лаунчера или `mods` (не требует заранее созданного `mods\rpf` и `vicerpf_mods.dll` — последний идёт в
    `warnings: ["loader"]`, `ready` остаётся `true`); проверка `Pillow` у Python (код `pillow` в `missing`); `setupDone`
    читается/сохраняется в `bridge-config.json` (UTF-8 без BOM, прежний `toolsDir` сохраняется). `configEnv()` пробрасывает
    `SIX_*` в дочерний Python (`cwd` = `<home>`, явный `env` вызова важнее `configEnv()`).
  - `setupAction` (single-flight, события `setup-action-start`/`setup-progress`/`setup-action-end`): `install_python`
    (Python 3.12.10 с `python.org`, пин SHA-256 `67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb`, тихая
    установка `InstallAllUsers=0 TargetDir=<home>/tools/python` + Pillow), `install_ffmpeg` (`gyan.dev` zip, сверка с
    `.sha256`, распаковка только `ffmpeg.exe`+`ffprobe.exe` в `<home>/tools/ffmpeg/bin`, удаление архива), `build_names`
    (`vicerpf names build ... --json`), `install_loader` (`vicerpf mod loader ... --layer vodka --yes --json` при
    закрытой игре). До прогонов найден и исправлен критический баг: локальный путь назначения ошибочно передавался как URL
    в `_downloadToFile` — исправлено на `PYTHON_INSTALL_URL` и `FFMPEG_ZIP_URL`.
  - `zip-extract.cjs` — новый чистый Node-распаковщик ZIP (только plain-basename файлы, выбранные предикатом, проверка
    CRC32 включая чистый JS-фолбэк если `zlib.crc32` нет, защита от zip-slip, лимиты размера) — никаких внешних утилит.
  - `storageInfo()` / `cleanupTemp()` и каналы `six:storage-info`/`six:cleanup-temp`, плюс `six:open-path` (внутри `<home>`,
    без исполняемых расширений) и `six:pick-folder` с `defaultPath`. `cleanupTemp` отказывает при активных job/setup-действиях
    (`task_running`), не трогает симлинки и не удаляет станции/музыку/настройки/`tools`/`state`/`backups`; `totalBytes`
    считается без повторного учёта подпапок внутри `home`.
  - Изоляция профиля: `app.setPath("userData", path.join(bridgeHome, "profile"))` до single-instance lock и `whenReady()`.
    Chromium/IndexedDB больше не делятся со старым `%APPDATA%\SIX Radio Editor` (источником «Династии»); старая папка
    остаётся нетронутой и может быть удалена владельцем вручную.
- **UI (`Setup.tsx` новый, `StoragePanel.tsx` новый, `App.tsx`, `Release.tsx`, `i18n.tsx`, `index.css`):**
  мастер на 5 шагов (без карточки репозитория и без упоминаний `SIX MOD MASTER`), заголовок **«CONNECT SIX RADIO EDITOR»**
  в обеих локалях, переключатель RU/EN прямо в шапке мастера, зелёный баннер встроенных компонентов (`tools`, базовый слой
  v0.47.0, `vicerpf` v0.13.0), `draft` из отчёта, live-проверка с debounce 320 мс и защитой от гонок, кнопки «Обзор…» внутри
  `.setup-field` и кнопки «Установить»/«Создать»/«Установить загрузчик» с хинтами «Пустое поле = автоопределение»,
  блокирующий первый показ по `setupDone !== true` (`setupBlocking` инициализируется синхронно, чтобы не мелькал плеер),
  «Назад» доступна только после `setupDone`. В «Настройках» — кнопка «Папки и подключение» и `<StoragePanel>` (8 строк,
  метки «ЧИСТИТСЯ»/«НЕ УДАЛЯЕТСЯ», размеры, открытие папки, путь к `bridge-config.json`, «Очистить временные файлы»).
  Плеер `<Player>` скрыт при мастере или пустой библиотеке (`--foot: 0px`), пауза при открытии мастера. `.onboard` очищен
  от декоративной иконки `<Radio>` и названия станции. Из `public/` удалены `albums.jpg`, `chaos.jpg`, `art0..5.jpg`,
  `demo0..5.mp3` (в git застейджена их выгрузка). В CSS исправлены съехавшая кнопка «Обзор…» (`minmax(0,1fr)`, `flex-wrap`,
  `min-width: 0`) и усечение подсказок `small` многоточием (глобальный `white-space: nowrap` перекрыт). Паритет RU/EN —
  **352 ключа**.
- **Внешние инструменты и VISE:** для работы нужны встроенный `vicerpf` v0.13.0 CLI, игровой загрузчик `vicerpf_mods.dll`
  (репозиторий `0x000NULL/vicerpf-modloader`, последний релиз на дату сессии `v0.2.6` — ставится `vicerpf mod loader`,
  совместим с v0.13.0, плюс включённая поддержка Native модов в VODKA), Python 3.10+ с Pillow, ffmpeg/ffprobe и системный
  `tasklist` Windows. **VISE** (`letilav0/VISE`, последний `v0.9.10`) сборщиком радио не вызывается и в редактор не
  упаковывается — это Luau/`.asi` скриптовый расширитель в слое VODKA для хуков/проб во время игровых прогонов; его
  обновление выполняется через VODKA launcher (Mods → VISE) или `Install-VISE.cmd`.
- **Проверено (игра и VODKA не менялись, игра не запускалась):** `tsc --noEmit` 0; `npm run build` OK (`dist/index.html`
  2 236.67 КБ); `node --test bridge-core.test.cjs` **27/27 PASS**; `session.py tests` **313 OK** (`skipped=56`);
  `test_vicerpf013` **18 OK**. Сборка в `release-dist` (`electron-builder --win dir nsis --config.directories.output=release-dist`
  + `RELEASE_DIR` `pack:dist`). `release-dist/`:
  - `SIX RADIO EDITOR/SIX Radio Editor.exe` sha256 `ddecaeb89707d1e929ec02b9d7a209c1ba792a41e05d8bd76abbe8c1474019c5`;
  - `SIX-Radio-Editor-win-x64.zip` (~181,1 МБ, корень внутри архива — только `SIX RADIO EDITOR`) sha256
    `61f55c831134c26e70302e702df6fb96a00dd1d3e59ebe1962cd9ad247f44274`;
  - `SIX-Radio-Editor-Setup.exe` (~144,6 МБ) sha256 `d895d1e988cc745760462b73158271d1e94e6e6c3bbce77fa131628c6e418308`.
  NSIS Setup тестирован реально: `/S /D=<temp>` → rc=0, EXE и весь `resources/runtime` в выбранной папке, затем деинсталлятор
  `/S` → rc=0, ярлыка на рабочем столе и записи `HKCU\...\Uninstall` не осталось. Playwright-смоук упакованного EXE
  (`work/session125/smoke-packaged.cjs`) на 3 изолированных профилях в `%TEMP%` → **`SMOKE_ALL_OK`** (5 зелёных шагов,
  `CONNECT SIX RADIO EDITOR`, нет `SIX MOD MASTER` в UI, 0 переполнений/nowrap-подсказок на 1500×960 и 980×680, live-проверка
  не пишет конфиг, `VODKA\mods` и `.exe` дают зелёный шаг, после сохранения пустой «Редактор» без иконки/названия/плеера и
  без «Династии», 8 строк диска в настройках, RU/EN, чистка удаляет мусор в `cache` и сохраняет `backups`; повтор с тем же HOME
  не показывает мастер; новый HOME снова показывает мастер без музыки). Скриншоты — `work/session125/smoke-*.png`.
- **Не сделано / ограничения:** GUI Build/Install/Rollback на закрытой игре — за владельцем; режим `replace` базовых станций
  не реализован (POSHLAYA MOLLY/MOBLAND read-only); колесо 27+ проверено только предупреждением; подписи кода нет (SmartScreen);
  авто-ротации `staging-builds` по расписанию нет (есть ручная безопасная чистка в настройках); старый залоченный
  `release/win-unpacked/resources/app.asar` можно удалить после перезагрузки; старый `%APPDATA%\SIX Radio Editor` удаляется
  вручную; `names.txt` нужно пересоздавать кнопкой после больших обновлений билда игры.
- **Документы:** `PROJECT_STATE.md`, `README.md`, `ui/README.md`, `ui/six-radio-editor/README.md`, `docs/EDITOR_ADAPTER.md`,
  `docs/KONCHELGA_ROADMAP.md`, `docs/RADIO_FULL_PICTURE.md`, `mods/konchelga_radio/README.md`, память.

## Сессия 124 (25.12.2026) — доработки SIX Radio Editor по заявке владельца: выделение трека + Del + «Вернуть», RU/EN, базовый слой в «Моих радиостанциях», «Собрать мод» → Release, проверка пайплайна

- **Заявка владельца (5 пунктов):** (1) клик по треку выделяет его, `Del` удаляет из плейлиста (+ честный список
  UX-замечаний); (2) «Мои станции» → «Мои радиостанции», переключатель языка RU/EN в настройках (два языка);
  (3) в «Моих радиостанциях» не видно MOBLAND и POSHLAYA MOLLY; (4) «Собрать мод» сразу открывает Release, экспорт
  ZIP исходников и его описание не нужны; (5) проверить весь пайплайн (станция → музыка → порядок → сборка; сборка
  сразу из двух станций; потом третья). Игра/VODKA/слой v0.47.0 не трогались.
- **Плейлист:** клик по строке (в т.ч. по названию) только выделяет трек — `.row.picked` (бирюзовая рамка) + подсказка
  `Del` в шапке плейлиста; `Del` удаляет выделенный трек и показывает тост «Трек удалён из плейлиста · Вернуть»
  (отмена возвращает трек на прежнее место, 8 с); `Esc` снимает выделение; `Del`/`Esc` игнорируются в полях ввода,
  при открытом диалоге и для скрытого фильтром трека. Сопутствующее изменение: одиночный клик по названию больше не
  запускает воспроизведение (играют кнопка ▶ и двойной клик) — иначе выделение для удаления сразу включало бы плеер.
- **Два языка (RU/EN):** `src/i18n.tsx` — словари ru/en (253 ключа: редактор, плеер, Release, ошибки
  `projectBundle`, подсказки issue-кодов, человекочитаемые названия 13 локалей, `tracksWord`/`stationsWord` с
  формами мн. числа), `I18nProvider/useI18n`, выбор языка в модалке «Настройки» → `localStorage.sixLang` (по
  умолчанию `ru`), `document.documentElement.lang`; переведены `App.tsx`, `Player.tsx`, `Release.tsx`, `studio.ts`;
  модалки — на типизированных ключах `ModalKind` (раньше ветвление шло по русскому тексту заголовка).
- **«Мои радиостанции» + базовый слой:** вкладка переименована; раздел показывает «Станции проекта» (редактируемые,
  IndexedDB) и «В игре · базовый слой v0.47.0» — **POSHLAYA MOLLY** (`0xEC536D31`, `radio_konchelga_fm`, колесо
  24000) и **MOBLAND** (`0x657C50D8`, `radio_mobland`, колесо 25000) с иконками, числом треков и названиями; клик
  открывает карточку (хэш, метка, позиция, треки: название/исполнитель/длительность/trackid, пояснение). Источник —
  новый `mods/konchelga_radio/editor_library.json` (`six.radio.library/1`: `base_layer` с `name/version/staging/
  wheel_total=26/wheel_proven_total=26`, иконки `assets/icons/icon-*.png`, треки) + `tools/test_editor_library.py`
  (3 теста: схема/PNG 512×512, идентичность `resolve_station`, сверка со staging v0.47.0 — class-14, class-16
  `wheel_pos`, TL class-17, метки `{trackid}S/A` 13 локалей). **Базовые станции пока read-only:** сборщик
  ступени 2 умеет только добавлять новые станции поверх базового слоя; правка базовых — отдельная большая задача
  (roadmap).
- **Мост:** `bridge-core.cjs` → `library()` (читает `editor_library.json` рядом с resolved `toolsDir`, иконки
  inline data URL, защита от path traversal и битых полей, без запуска Python), канал `six:library` в `desktop.cjs`
  и `preload.cjs`, типы `BaseLayer/BaseStation`, `SixBridge.library?` в `src/bridge.ts`; node-тесты 12 → **15**
  (валидный манифест + traversal/битые треки; fail-closed при отсутствующем/битом манифесте и пустом toolsDir;
  реальный `editor_library.json` → POSHLAYA MOLLY + MOBLAND с data-URL иконками).
- **«Собрать мод» и Release:** кнопка в редакторе сразу переключает на вкладку Release (без промежуточной модалки);
  модалка «Собрать мод», экспорт ZIP исходников одной станции (`pack`, `Build`), вкладка «Сборки» и кнопка
  «Project bundle» удалены (импорт «Открыть ZIP» одной станции сохранён). Release на RU/EN: карточка «Проект» —
  «Уже в игре (базовый слой)» и «Добавятся из проекта» с чекбоксом «В сборке» у каждой станции (демо Chaos FM по
  умолчанию не входит; порядок = порядок библиотеки и задаёт `wheel_pos`); подсказки проблем станции (нет
  имени/иконки/треков; имя занято базовой станцией — клиентская проверка, Python перепроверяет); предупреждение
  «В игре будет 27+ станций (26 в базовом слое + N новых)…» при превышении проверенных 26; пояснение, что слой
  всегда собирается заново из базового слоя + отмеченных станций (снятые в слой не попадут).
- **Пайплайн — найдено и исправлено:** (а) состояние Release (`jobId`/`staging`) терялось при переключении вкладок
  (Release размонтируется) → jobId в `sessionStorage` (`sixReleaseJob`, пометка «сборка из этой сессии редактора»),
  пины в `localStorage` (`sixPins`), профиль/версия — `sixProfile`/`sixVersion`; (б) новая сборка забывает прошлый
  job до старта — устаревший staging нельзя установить после неудачной сборки; (в) `issues ?? warnings` теряли
  warnings при пустом `issues` → списки объединяются и дедуплицируются, известные коды локализованы
  (`wheel_capacity_unproven`, `original_loudness`, `station_slug_dedup`, `station_taken`, `station_hash_taken`,
  `class14_limit`, `project_empty`, `project_dup_station_id`, `trackid_pin_taken`), сырой текст — в `title`;
  (г) свежий профиль больше не создаёт демо-станцию Chaos FM (пустая библиотека + онбординг: «Новая станция» /
  «Загрузить демо-станцию Chaos FM» / «Открыть ZIP»); у старых профилей станция `id=chaos` помечается `demo` и
  исключается из сборки до явного включения; (д) после успешных Install/Rollback обновляется строка «Установлено»;
  (е) `restore()` сохраняет `nameLocales`/`keepOriginalLoudness`; (ж) `index.css`: `.row.picked`, `.selhint`/`kbd`,
  `.badge`, `.lib-section/.lib-note/.lib-empty/.onboard`, `.entry.base`, `dialog.wide`, `.base-head/.base-tracks`,
  `.rel-sub/.rel-station.pick`, `.toast-act`, фикс `.onboard .pair .primary` (перекрывался `.pair button`).
- **Проверено (без игры/VODKA):** `npx tsc --noEmit` 0 ошибок; `npm run build` OK (single-file `dist/index.html`
  2.19 МБ); `node --test bridge-core.test.cjs` **15/15**; `session.py tests` **312 OK** (`skipped=56`);
  изолированный Playwright-смоук настоящего Electron-окна (`work/session124/ui_smoke.cjs`, `--user-data-dir` +
  APPDATA/LOCALAPPDATA/SIX_EDITOR_HOME в `work/session124`, профиль владельца не затрагивается; скриншоты
  `work/session124/shots/`): онбординг → «Мои радиостанции» с POSHLAYA MOLLY и MOBLAND (иконки, карточка) → новая
  станция «Night Drive FM» (иконка 512 PNG → 768, 3 демо-mp3) → клик по строке выделяет, `Del` удаляет (2 трека),
  «Вернуть» возвращает на место → `Del` в поиске игнорируется → «Собрать мод» открывает Release без модалки →
  **реальный `plan` через мост и Python**: `ok`, `trackid 1013/1014/1018`, `wheel 26000`, предупреждение
  `wheel_capacity_unproven` по-русски → вторая станция «Second FM» → `plan` обеих станций сразу (`Second FM` 26000 /
  `Night Drive FM` 27000, 6 треков) и **пины первого плана переиспользованы** (1013/1014/1018) → чекбокс «В сборке»
  меняет итог (28 → 27 станций) → EN/RU (вкладки, настройки, библиотека) → 0 ошибок консоли. Упакованная сборка:
  `release/SIX-Radio-Editor.exe` пересобран — portable x64 **82 682 701 Б**, sha256
  `ef7b19cf87d86dd9c5420d81e06507f649d00d3e305de29e4f0335dffe07091d` (`release/SHA256.txt`; `release/win-unpacked/`
  синхронизирован побайтно), Playwright-смоук упакованного `release/win-unpacked/SIX Radio Editor.exe`: окно
  «SIX RADIO EDITOR», 3 вкладки, `window.sixBridge.library()`, POSHLAYA MOLLY и MOBLAND с data-URL иконками — PASS.
  **Не проверено:** реальные Build/Install/Rollback из GUI (закрытая игра, за владельцем); правка базовых станций.
- **Документы:** `ui/README.md`, `ui/six-radio-editor/README.md`, `docs/EDITOR_ADAPTER.md`, `PROJECT_STATE.md`,
  `docs/KONCHELGA_ROADMAP.md`, `docs/RADIO_FULL_PICTURE.md` §21, `README.md`, `mods/konchelga_radio/README.md`.

## Сессия 123 · прогон 63 (25.12.2026) — прогон 63 `CLOSED VALID`: **дубли побеждены**, лечение v0.14.0 подтверждено запуском; SIX Radio Editor собран портативным Windows EXE

- **Прогон 63 закрыт владельцем** (`work/session123/session.json`: `state=CLOSED`, `archive_unchanged=true`,
  `audio.rpf` `54db809d…3ef6` — слой v0.47.0 не менялся). Хуки v0.14.0: шапка `# konchelga runtime hooks v0.14.0
  session 123 …`, 26/26 `ok(0)`, `# fix early_commit=1 (KONCHELGA_NO_FIX opt-out) commit=0x7ff8e6553e70
  lock=0x7ff8e4e24b40 unlock=0x7ff8e9bbdab0 scope=OUR_STATION|MOBLAND_STATION only, type==1, cat==0x2BE42A81, …`;
  проба v0.42.0 (`attach pid=0.42.0`); c208 2/2; VISE `loaded=2, failed=0`; запись `6 344→471 047` мс (464.7 с),
  361 804 строки. Итоговой строки `# summary fix_early_commit` в логе нет (лог обрывается на закрытии игры, как и
  в run 62) — срабатывания считаны по строкам `fix_commit`: **11**. Разбор: `evidence/run63/ANALYSIS.md`,
  `summary.json` (40 529 Б), `scripts/run63_metrics.py` (копия run 62 + разбор `fix_commit` → секция `fix_commits`).
- **Отчёт владельца ↔ логи** (сдвиг часов владельца относительно хуков ≈76 с: последняя строка `471 047` мс ↔
  закрытие на 6:35): MOBLAND — foggy с первой секунды, слышал ~35 с (окно `45 813`–`113 985`, 68.17 с; настроился в
  середине) → **lust_for_life** (`113 860`–`413 953`, 300.093 с ≈ полная 300.141), затем в фоне starburster до
  закрытия; PM (переключение ≈2:00) — rayskiye ~38 с остатка (окно `95 219`–`233 922`, 138.703 с ≈ полная 138.513) →
  **beamer_boy** (`233 735`–`413 860`, 180.125 с ≈ полная 180.094, кончился на 5:38 у владельца = «5:35») →
  **budu_tvoim_pesikom** (`413 828`–`471 047`, 57.2 с до закрытия в 6:35). Вывод владельца: «Мы победили дубли.
  Картина выглядит идеальной».
- **Исполнение лечения (проверено запуском):** 11/11 `fix_commit` (PM 6, MOB 5): `state=5 type=1 f3ab=0
  cat_h=0x2be42a81 p310!=0→0`, `ringT` голова→стартовавший трек, затем `seq_pick` через 15–265 мс при свежей голове
  выбрал `list[(i+1)%3]` TL — **`successor_ok 11/11`, дублей 0** (run 62: 10 из 16). Двойного коммита нет: у MOB 3
  поздних вызова `0x1733E70` (`caller=0x1270e6`) уже с `p310=0` → no-op; `commit_caller_by_cat.effective`:
  `2be42a81` = 11 × `0xb27246bf` (наш фикс) + 25 × `0x1270e6` (сток с той же категорией), `d74f5bb8`/`b90d8504` —
  по 1 × `0x126f94`. `kill(7)` 10 (PM 6, MOB 4), `kill(2)`=0, `track_select` наших = 0, `weighted_list` 10 (музыка).
  Стартовые короткие окна 4.9/2.8/2.9 с и первый слот foggy 68.2 с — штатная перестройка потоков движка при
  тюнинге (не дубли; в run 62 тоже было 4.9 с); после стабилизации все треки полной длины. **D81 закрыт.**
- **SIX Radio Editor — собран Windows EXE (окно, не браузер):** после проверок (tsc 0 ошибок, `npm run build` OK,
  node 12/12, бандл→`editor_build plan ok:true`) выполнен `npx electron-builder --win --x64` (в окружении WorkBuddy
  сняты `ELECTRON_RUN_AS_NODE`/`NODE_OPTIONS`, иначе shim ломает удаление локалей и EXE запускается как Node):
  **`ui/six-radio-editor/release/SIX-Radio-Editor.exe`** — portable x64, 93 028 608 Б, sha256
  `8863693459938bd5e10ea704f48da7d8a18c0a99a5b932b559fe408e567bbbe1` (`release/SHA256.txt` обновлён; portable exe,
  `win-unpacked/` и `builder-debug.yml` добавлены в `.gitignore`). Смоук: и portable EXE, и
  `release/win-unpacked/SIX Radio Editor.exe` открывают окно «SIX RADIO EDITOR» (`Responding=True`, 5 процессов
  main/renderer/GPU), закрытие чистое. Конфиг моста для EXE: `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json`
  (`toolsDir=C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio\tools`, `pythonPath=…\Python310\python.exe`);
  проверено из чужого cwd (`C:\Windows\Temp`): `info` → `toolsReady=true, pythonReady=true`, `targets` → `ok`,
  installed `Konchelga FM native demo 0.47.0`, `game_running=false`, base staging v0.47.0. Реальные
  Build/Install/Rollback из GUI в сессии не запускались.
- **Документы:** `evidence/run63/ANALYSIS.md` (новый), `evidence/run63/summary.json`, `evidence/run63/scripts/
  run63_metrics.py`, `evidence/README.md`, `PROJECT_STATE.md`, `docs/KONCHELGA_ROADMAP.md` (D81 ✅), `docs/
  RADIO_FULL_PICTURE.md` §20.6, `ui/README.md` (запуск EXE), `README.md`, `mods/konchelga_radio/README.md`.

## Сессия 123 (25.12.2026) — прогон 62 CLOSED VALID: причина дублей доказана; хуки v0.14.0 (ранний коммит истории `0x1733E70` на входе `state5_eval` — лечение дублей); `session 123 READY` к прогону 63

- **Прогон 62 закрыт владельцем** (`work/session122/session.json`: `state=CLOSED`, `closed=15:38:20+02:00`,
  `archive_unchanged=true`, `audio.rpf` `54db809d…3ef6`): хуки v0.13.0 26/26 `ok(0)`, проба v0.42.0, c208 2/2,
  VISE `loaded=2, failed=0`; запись хуков 5 844 → 1 263 219 мс (20:57), 550 487 строк, 26 типов строк.
  Разбор: `evidence/run62/ANALYSIS.md`, `summary.json` (43 721 Б), `scripts/run62_metrics.py` (в сессии 123 исправлен
  фильтр коммитов по станции — черновик считал 0 для PM/MOB, добавлена секция `fix_replay`).
- **Слух владельца ↔ логи:** MOBLAND foggy (40 203) → повторный предвыбор foggy (40 235, `ringT=0x034a3480`) →
  окно foggy 128 282–320 250 → lust 320 219–620 391 → starburster 620 360–885 235 → foggy 885 203–1 077 110;
  PM: владелец включил на окне 853 719 (beamer, предвыбор 853 750 `ringT=0x8f405242` снова beamer → второй beamer
  в 1 033 813–1 213 953, слышан на ~16:00) → budu 1 213 922 (слышан на ~19:00). Всего **10 дублей предвыбора из
  16** `type=1` окон (PM 7/9 сплошной цепочкой beamer с 40 172; MOB 3/7, третий — запланированный lust 1 077 141,
  не прозвучал до закрытия). Служебные окна `type=3` (`93154780`/`93164f00`/`931543a0`) исключены.
- **Причина (декомпилы + логи):** `0x11B0BD0` (`stream_setup`) ставит `+0x2F0 cat`, `+0x2F8 track`,
  `+0x3AB = 0x245B170(cat)` (whitelist 15 категорий; `0x2BE42A81` ∉ → 0), `+0x308 = FUN_140BB1340(…)`,
  `+0x310 = FUN_140D6AE60(*station, cat, …, track)` (узлы отложенной истории). `FUN_140127220` (состояние 4) зовёт
  `FUN_1411B0BC0(stream, 5)` (хук `state_wr`, caller `0x1272D8`) и синхронно — виртуальный `state5_eval 0x126F60`
  (в логах `state5_*` в `+0 мс` после `4→5`). `0x126F60` под замком `0x4B40(stream+0x2D0)` коммитит `0x1733E70`
  сразу только при `+0x3AB==1` (`caller=0x126F94`), иначе — в поздней ветке `f94==2 && *(*station+0x61C)==stream+0x9C
  && провайдер(+0x340)` (`caller=0x1270E6`); `0x1733E70` → `0x1733F00` → `0x1733F70` → `0x245B0F0` → `0x1733FB0`
  переносит узел в голову кольца, `+0x308/+0x310=0`. У нас все коммиты — поздние: PM 4 вызова/3 с узлом (переносы
  `946 360` `8f405242→2852675a`, `1 213 922` `→29c9079d`), MOB 15/5 (`71 094` `034a3480→61c25322`, `320 219`
  `→727bc545`, `620 360` `→034a3480`, `885 203` `→61c25322`; `128 282` без смены). Предвыбор `0x245E880`
  (`flags_byte=3`: `ring[head]` → `list[(i+1)%N]`) идёт через 16–265 мс после `4→5` и читает старую голову.
  Контроль стока (`commit_caller_by_cat.effective`): `b90d8504`/`d74f5bb8`/`df102503` → `0x126f94` (немедленно),
  `2be42a81`/`d4f555bd`/`949f37d0`/`68dcf72c`/`aca2a0c4` → `0x1270e6` (поздно).
- **Хуки v0.14.0 (сессия 123, первый намеренный write-путь; opt-out `KONCHELGA_NO_FIX=1`):** в `detour13` до
  оригинала для `OUR_STATION` (`0xEC536D31`) / `MOBLAND_STATION` (`0x657C50D8`) при `state==5`, `type==1`
  (`stream+0x90`), `cat_h==0x2BE42A81`, `f3ab==0`, `(+0x308|+0x310)!=0` — вызов `0x1733E70(stream)` под замком
  `0x4B40(stream+0x2D0)` … `0x4D9DAB0(stream+0x2D0)` (та же операция, что немедленная ветка `+0x3AB==1`; оригинал
  после нас видит `p310==0` → поздняя ветка no-op). Сток, Flash FM и `type=3` не трогаются. Логи: шапка
  `# fix early_commit=%d …`, строка `fix_commit` (obj/station/state/type/f3ab/p308/p310 до→после/cat_h/trk_h/
  ringT до→после/f94/d9c/st61c/out00/f88/d350), `# summary fix_early_commit enabled=%d commits=%llu`. Сборка:
  `work/build/hooks/konchelga_runtime_hooks.asi` 214 016 Б, sha256 `fc59bed25f8792ca3a1c62a18e67ecf831a5cf7ad21f447afb7f57345846116a`
  (`/W4 /WX` чисто; маркеры `v0.14.0`, `fix early_commit=`, `fix_commit`, `cat==0x2BE42A81`, `KONCHELGA_NO_FIX`
  проверены). `prerun_verify --profile v47` (источник) → `rc=0`, `PASS: true`, 26/26 прологов, `arity_errors: []`
  (`work/session123/gates/prerun_v47_v0140.json`).
- **Офлайн-реплей run 62 (`summary.json` `fix_replay`):** после раннего коммита стартовавшего трека `0x245E880`
  берёт `list[(i+1)%3]` TL → дублей **0/16** (PM 0/9: beamer→budu→rayskiye; MOB 0/7: foggy→lust→starburster→foggy).
- **Установка и подготовка прогона 63:** `VODKA\plugins\.disabled\konchelga_runtime_hooks.asi` = v0.14.0 (затем
  `prepare` сделал активным); `session.py prepare --closed --id 123 --probe work/probe/konchelga_probe_v0.42.0.dll`
  (без `--staging`; слой v0.47.0 не менялся) → `work/session123/session.json` `state=READY`, hooks `fc59bed2…116a`,
  probe `7626b598…19ce3`, c208 `68cb67ce…7f24`; `session.py check` → `STATUS: OK`. Логи run 62 уехали в
  `work/session123/prior/`; бэкап — `work/session123/backup/` (v0.14.0+c208+probe; v0.13.0 — в
  `work/session122/backup/`). Протокол run 63 — `evidence/run63/PROTOCOL.md` (короткий сценарий: один чистый
  переход на MOBLAND, по желанию PM; решающая таблица; откат `KONCHELGA_NO_FIX=1` или v0.13.0).
- **Документы:** `evidence/run62/ANALYSIS.md` (новый), `evidence/run63/PROTOCOL.md` (новый), `evidence/README.md`
  (+3 строки), `docs/RADIO_FULL_PICTURE.md` §20, `docs/KONCHELGA_ROADMAP.md` D81, `PROJECT_STATE.md` (снимок).
- **SIX Radio Editor — renderer к `window.sixBridge` (продолжение UI, сессия 123):** новые
  `ui/six-radio-editor/src/bridge.ts` (типы `SixBridge`/`SixEvent`, `getBridge()` → `null` в браузере, `targetFields`,
  `issueLines`, `toArrayBuffer`), `src/Release.tsx` (вкладка **Release**, англ. подписи): цель `vodka`/`custom` +
  `targets`-статус (установленный мод, `rollback_available`, `game_running`, база staging, tools/Python), глобальный
  чекбокс «keep original loudness» с предупреждением, переиспользование `trackid`-пинов (`pins` из последнего
  `plan`/`build`), необязательная версия слоя, кнопки **Check (plan) / Build layer / Verify installed / Install to
  target / Rollback / Cancel job** (install/rollback только при галочке «The game is closed» → `closedConfirmed:
  true`), таблица плана (станции, `trackid`, `hash`, `wheel_pos`), issues/warnings, сырой JSON-отчёт, живой лог
  событий `six:event` (`log`/`job-start`/`job-end`), экспорт проектного бандла. `src/studio.ts`: `LOCALES` (13),
  `Station.nameLocales` / `Station.keepOriginalLoudness`, `cleanLocales`, `projectBundle(stations)` → ZIP
  `six.radio.project/1` (`project.json` + `stations/<k>/station.json` + `icon.png` 768×768 RGBA + `audio/NNN.<ext>`
  без перекодирования; валидация имени/иконки/треков/форматов/длительности; лимит 5000 треков). `src/App.tsx`:
  4-я вкладка `Release` (иконка `CloudUpload`), модалки станции «Translations & loudness» (13 локалей имени +
  чекбокс оригинала с предупреждением) и «Icon from URL» (`iconFromUrl` моста, байты → `square()` 768×768 PNG),
  «Собрать мод» объясняет разницу ZIP исходников vs Release и ведёт на вкладку. `src/index.css`: блок `.rel-*`,
  `.locales`, `.mono`. **Проверено:** `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (single-file
  `dist/index.html` 2 153.49 КБ / 1 351.21 КБ gzip); `node --test bridge-core.test.cjs` — 12/12; ZIP, собранный по
  точной структуре `projectBundle` (1 станция, `nameLocales` american/russian, `keepOriginalLoudness: true`, демо
  `demo0.mp3`), прогнан `editor_build.py plan --project` (read-only) → `ok: true`, `trackid 1013`, `wheel_pos 26000`,
  предупреждения `original_loudness`/`wheel_capacity_unproven`, `pins` получены. **Не проверено:** GUI-запуск
  Electron и реальные build/install из интерфейса в этой сессии не выполнялись; VODKA и игра не трогались.
  Документы: `ui/README.md`, `docs/EDITOR_ADAPTER.md` (статус и раздел «Renderer (сессия 123)»).

## Сессия 121/122 (25.12.2026) — прогон 62: хуки v0.13.0 (MOBLAND в фильтрах + наблюдатели гонки), проба v0.42.0 (цель `mob` + `mob1..mob3`), `session 122 READY`

- **Слой данных не менялся:** v0.47.0, `audio.rpf` `54db809d…3ef6`; install не запускался (сессия 117 закрыта с
  `archive_unchanged=true`). Игра не запускалась.
- **Хуки `konchelga_runtime_hooks.asi` v0.13.0** (`838f7afcd8ae54320dc4038e871d363c774a745c810c191dad7d549bcd1ca35e`, 217 600 Б,
  собран `build-runtime-hooks.cmd` `/W4 /WX`): `HOOK_COUNT` 22→**26**, всё read-only.
  - MOBLAND `0x657C50D8` + TL `0x45E3F4FD` + треки `0x034A3480`/`0x61C25322`/`0x727BC545` добавлены в фильтры
    (`is_watched_station`: `OUR_STATION`/`FLASH_STATION`/`MOBLAND_STATION`; `detour7/8/9/10/11/12/13/14/15/17`,
    `mark_ours`, `scan_targets` маска `0x20/0x40/0x80/0x100/0x200`).
  - `detour22 resched` (`0x808300`, 4 арг.: station, stream, xmm2, xmm3): поля потока-источника (`s90`,`s54`, `cat`/`trk`,
    `out00`, `f88`, `d350`, `f94`, `d9c`, `f3ab`, `st61c`, `st650`), `list=lc0->lc1`, `newobj`/`newtrk`, `ringT`/`ringS`
    до→после (`hist_lookup` — порт `0xD6AEB0`; `hist_ring_track` — `0x1CC3E0`), caller.
  - `detour23 sched_fire` (`0x807870`, 2 арг.: station, xmm1): `st3a8`, `st3ab`, `st61c/st650/st655`, список потоков
    станции (`streams=[i(obj ty= st= cat= trk=)…]` до 6), `list=lc0->lc1`, `ringT`/`ringS` до→после.
  - `detour24 commit` (`0x1733E70`, 1 арг.: stream): при `+0x308/+0x310 != 0` пишет `T=[stream+0x78]`, `S=*T`, `p308/p310`
    до/после, `cat_h`/`trk_h`, `state`, `f94`, `d9c`, `out00/f88/d350`, `f3ab`, `st61cT/st650T/st61cS/st650S`,
    `histT/histS`, `ringT/ringS` до→после, caller, `ret`; иначе троттлится (`should_log(24)`), no-op путь — два чтения.
  - `detour25 seq_pick` (`0x245E880`, 3 арг.: station, out_pair, cat_ptr_ptr): `cat`/`cat_h` до/после, `flags64f`, `st61c`,
    `st650`, `st3a8`, `list`, `ringT/ringS` до→после, `out0/out1/out2`, `trk_h`, `ret`, caller.
  - Прологи (инструкции целиком, без RIP-relative/call): `0x808300` 14 Б, `0x807870` 16 Б, `0x1733E70` 19 Б, `0x245E880` 16 Б.
  - `prerun_verify.py`: `SIGNATURES` +4 (`resched`, `sched_fire`, `commit`, `seq_pick`); `evidence/hook-arity-callsites.json`
    перегенерирован (26 функций; стековых аргументов в телах нет, `gate_ok=true`: resched 4 арг./2 call-site, sched_fire 2/1,
    commit 1/2, seq_pick 3/3). `prerun_verify --profile v47` → **PASS** (26/26 прологов, `arity_errors: []`,
    калибровка `0x245BA80` ok; `work/session121/gates/prerun_v47_v0130.json`).
- **Проба v0.42.0** (`7626b598ef1d42f2fa5c4bfa5816af482f469145b7235bc7221cebc87a519ce3`, 342 016 Б):
  `MOBLAND_HASH 0x657C50D8`, `MOB_TL_HASH 0x45E3F4FD`, `MOB_TRACK1/2/3_HASH 0x034A3480/0x61C25322/0x727BC545`;
  третья цель `mob` в `leafwatch` (+`emit_handle_row`), `INITIAL`/`PERIODIC` (`mob_ptr=…`, снимки объекта),
  `known_hash_label` (станция, TL, треки, контейнеры, волны `0xF324B741/0x81CC3168/0x2917F141`, листья
  `0xE7003B03/0x188EF379/0xCFBFD04D`); `BANKMAP_KEYS` 11→**14**: `mob1 0xBA0E6C42`, `mob2 0xFEA5F498`, `mob3 0x4A1B5BC6`.
  Новый Rust-тест `v0420_mobland_watch_target_and_bankmap_keys`; `rustc --test` → **35 passed, 0 failed**;
  `probe_offset_audit.py` → **89/89 PASS**.
- **Гейты/тесты:** `session.py tests` (Python 3.10, PIL/capstone) → **`Ran 309 tests … OK (skipped=56)`**, 175 с
  (`work/session121/session_tests.log`; на Python 3.13 без PIL падает импорт `test_editor_build` — не ошибка кода).
- **Установка (сессия 122):** `plugins/.disabled/konchelga_runtime_hooks.asi` заменён на v0.13.0; затем
  `session.py prepare --closed --id 122 --probe work/probe/konchelga_probe_v0.42.0.dll` (без `--staging`) →
  `state=READY`, `version="0.47.0"`, `audio_sha256=54db809d…3ef6`, probe `7626b598…19ce3`, hooks runtime `838f7afc…a35e`,
  c208 `68cb67ce…7f24`, loader `0d09b392…`, VISE `75fbb1ac…`; `session.py check` → `STATUS: OK`. Логи run 61 уехали в
  `work/session122/prior/`, бэкап — `work/session122/backup/` (прежняя проба v0.41.0 + c208 + v0.13.0 .asi).
- **Протокол прогона 62** — `mods/konchelga_radio/evidence/run62/PROTOCOL.md`: владелец слушает PM (все 3 трека +
  переходы), затем MOBLAND полный круг (3 трека), возврат на PM; логи MOBLAND (ожидание `d350` 264.8240/191.9130/300.1410,
  банки `0x1381`–`0x1383`, `bankmap_key mob1..3 found size=loaded=9112064/6603248/10326544`), новые строки гонки
  `sched_fire`/`resched`/`commit`/`seq_pick` с `ringT/ringS` до/после; решающая таблица §4. После закрытия —
  `session.py finish --closed --id 122`, разбор и `evidence/run62/ANALYSIS.md`.
- **Офлайн-разбор гонки (для следующего шага):** `0x245B170(cat)` (→ `stream+0x3AB` в `0x11B0BD0`) — жёсткий whitelist
  **15** хешей категорий (декомпил; class-28 объекты `0xED092F33, 0xFD79E36E, 0x00D9F0A2, 0x41D8A917, 0x4F39F397,
  0x588E8640, 0x6ACDAABE, 0x711FD128, 0x83E676B5, 0xA9C580A5, 0xB90D8504, 0xDF102503, 0xE78CFC33, 0xBE28A96B, 0xD74F5BB8`
  — все есть в `music_common`), нашего `0x2BE42A81` в нём нет; ни одна class-16-пара не ссылается на эти строки напрямую
  (`analyze_whitelist.py`, `analyze_st16.py`). Данные в этой сессии не менялись — сначала миллисекундная цепочка run 62.

