# SIX RADIO EDITOR · 0.2.0

Автономный редактор пользовательских радиостанций для GTA VI с окном Windows (Electron, не браузер) и встроенным сборщиком слоя. **Самодостаточная папка `SIX RADIO EDITOR`**: программе не нужен репозиторий `SIX MOD MASTER`, Node.js, npm или системный `vicerpf` — всё для сборки уже лежит внутри папки программы.

## Пересборка 0.2.0 (сессия 126, 25.12.2026)

- Компактный **Release**: крупные «Собрать слой» и «Установить в цель», «Игра и лаунчер закрыты» включено по умолчанию, вторичные действия и параметры — в сворачиваемых `details`.
- В «Моих радиостанциях» у станций проекта — быстрые действия «В сборке»/«Не в сборке», «Редактировать», «Удалить» (с подтверждением); базовый слой v0.47.0 (POSHLAYA MOLLY, MOBLAND) остаётся read-only с пояснением.
- Фон по умолчанию — тёмный градиент; `public/zaun.jpg` удалён; в «Настройках» — «Добавить/Сменить фон» (PNG/JPEG/WebP → JPEG ≤1920 px, `localStorage.sixBackground`) и «Убрать фон».
- `build-windows.cmd` исправлен: `npx electron-builder --win --x64 --config.directories.output=release-dist` → `RELEASE_DIR` для `pack-dist.mjs` (раньше невалидные `dir nsis` ломали сборку, а старый EXE оставался прежним).
- Пересобранный EXE: sha256 `14584e9194114e36bd31bbf0e9c45d835ca580bfb65835d20d897cf8d21fc8f8` (202 700 800 Б); ZIP `97a20e8d…94d8cc`, Setup `aa2dd6f3…e071d` — см. `release-dist/SHA256.txt` и `ui/README.md`.
- Владелец проверил в игре третью станцию (KONCHELGA в слое `0.48.359212013` = v0.47.0 + 1 станция, всего 27 на колесе) — работает; логи не снимались. План «Полный контроль над модом» — `docs/KONCHELGA_ROADMAP.md` (сессия 126).

## Что получает пользователь

Папка `ui/six-radio-editor/release-dist/` (в `.gitignore`, собирается локально) после `build-windows.cmd` или `npm run pack:dist`:

- `SIX RADIO EDITOR\` — готовая распакованная папка; запуск — `SIX Radio Editor.exe`. Внутри `resources\runtime\`:
  - `tools\` — `editor_build.py` и всё замыкание локальных Python-модулей (20 файлов, нужен pip-пакет Pillow);
  - `base-layer\` — проверенный базовый слой **v0.47.0** (`vicerpf-mod.json`, POSHLAYA MOLLY и MOBLAND);
  - `vicerpf\` — официальный релиз **`vicerpf` v0.13.0** (`0x000NULL/vicerpf`, zip проверен по SHA-256 `9ba3f8a6…9df28`), `LICENSE`, `THIRD_PARTY_NOTICES.md`, `VERSION.txt`;
  - `editor_library.json`, `assets\icons\`, `evidence\build-v0330.json`, `runtime-manifest.json`.
- `SIX-Radio-Editor-win-x64.zip` — тот же контент одним архивом с **единственным корнем `SIX RADIO EDITOR/`** (удобно переслать: распаковал в любое место → запустил `SIX Radio Editor.exe`).
- `SIX-Radio-Editor-Setup.exe` — установщик NSIS (не «oneClick»: пользователь выбирает папку установки, ярлыки на рабочем столе и в меню «Пуск», деинсталлятор в «Установке и удалении программ»). Без цифровой подписи кода — SmartScreen покажет предупреждение («Подробнее» → «Выполнить в любом случае»).

## Первый запуск: CONNECT SIX RADIO EDITOR

Пока в `<home>/bridge-config.json` не записано `setupDone: true`, открывается мастер **CONNECT SIX RADIO EDITOR** (заголовок намеренно одинаковый в RU и EN). Игра и плеер при этом не рендерятся. «Проверить и сохранить» или «Продолжить» ставят `setupDone: true`; повторно мастер открывается из **Настройки → Папки и подключение** (или кнопкой «Назад»/«Продолжить» в режиме редактирования).

Мастер из 5 шагов (пункт «SIX MOD MASTER folder» удалён в принципе — репозиторий не нужен):

1. **Папка VODKA** — автоопределение; принимается и путь `...\VODKA`, и `...\VODKA\mods` (нормализуется в корень `VODKA`). Ошибкой считается только отсутствие папки VODKA/лаунчера; отсутствие `mods/rpf` или `vicerpf_mods.dll` — **предупреждение (`warnings: ["loader"]`), а не ошибка**, `ready` остаётся `true` (при сборке `mods/rpf` создаётся; загрузчик ставится кнопкой «Установить загрузчик» — `vicerpf mod loader --mods ... --exe ... --layer vodka --yes --json` официального `vicerpf`, который скачивает свежий `vicerpf_mods.dll` из `0x000NULL/vicerpf-modloader` и проверяет SHA-256; работает только при закрытой игре).
2. **Папка игры** — автоопределение; принимается папка или прямой путь к `game_scarlett_master.exe` (нормализуется до папки). Игра **только читается**, программа туда никогда не пишет.
3. **Python 3.10+ и Pillow** — автоопределение в PATH и стандартных местах + проверка импорта `PIL` (Pillow — обязательная скрытая зависимость обложек/иконок). Кнопка «Установить в 1 клик» скачивает Python **3.12.10** с `python.org` (SHA-256 зафиксирован: `67b5635e…2b328b95fb`) и ставит per-user в `<home>/tools/python` (`InstallAllUsers=0 TargetDir=...`, существующие Python пользователя не трогаются), затем ставит туда Pillow. Пустое поле = автоопределение (путь показан в placeholder).
4. **ffmpeg и ffprobe** — автоопределение (`PATH`, `C:\ffmpeg\bin`, `<home>/tools/ffmpeg/bin`, `SIX_FFMPEG`/`SIX_FFPROBE`). Кнопка «Установить в 1 клик» скачивает `ffmpeg-release-essentials.zip` с `gyan.dev`, сверяет SHA-256 с опубликованным `.sha256` и распаковывает **только** `ffmpeg.exe` и `ffprobe.exe` в `<home>/tools/ffmpeg/bin` (чистый Node-распаковщик `zip-extract.cjs` с проверкой CRC32 и защитой от zip-slip; архив после установки удаляется).
5. **Список имён (`names.txt`)** — автоопределение (`SIX_VICERPF_NAMES`/`VICERPF_NAMES`, `%LOCALAPPDATA%\vicerpf\names.txt` и др.). Кнопка «Создать список имён» запускает `vicerpf names build <папка> --exe <игровой exe> --names <файл> --json` в выбранной папке (или `<home>/tools` по умолчанию) → `<home>/tools/names.txt`. Встроенный `vicerpf` v0.13.0 пишет в `.zldbmt` JSON названия лейблов, а `editor_build.py` через `_canon_label_map` + `joaat` сравнивает по хэшам и TOC.

Проверки идут «на лету» по **текущему тексту полей ввода** (`bridge.checkSetup(draft)` с debounce ~320 мс и защитой от гонок), **без записи `bridge-config.json`**. Раньше в инпутах показывались автоопределённые пути, а проверялся старый сохранённый `bridge-config.json` — отсюда ложные ошибки VODKA/игры на скриншотах владельца. Встроенные компоненты (`tools`, `base-layer`, `vicerpf`) показаны отдельным баннером; если они на месте, мастер всё равно открывается при первом запуске (`setupDone !== true`).

## Чистый старт нового пользователя (никакой «Династии» и лишней иконки)

- `app.setPath("userData", path.join(bridgeHome, "profile"))` вызывается в `desktop.cjs` до single-instance lock и `whenReady()` (`bridgeHome` = `SIX_EDITOR_HOME` или `%LOCALAPPDATA%\SIX Radio Editor`). Раньше Chromium/IndexedDB жил в `%APPDATA%\SIX Radio Editor` и оттуда «приезжала» музыка прежних запусков («Династия»). Старая папка `%APPDATA%\SIX Radio Editor` теперь не используется и может быть удалена вручную.
- На мастере Setup и при пустой библиотеке нижний `<Player>` не рендерится (`.studio.no-player` ставит `--foot: 0px`), воспроизведение ставится на паузу.
- Пустой «Редактор» (`.onboard`) — текст «Пока нет радиостанций» и кнопки «Новая станция» / «Открыть ZIP» **без декоративной иконки радиостанции и без названия станции**. Старые демо-ресурсы (`public/albums.jpg`, `art0..5.jpg`, `chaos.jpg`, `demo0..5.mp3`) удалены из репозитория.

## Куда что пишется и чистка диска (Настройки → Диск и временные файлы)

Корень данных — `<home>` = `SIX_EDITOR_HOME` или `%LOCALAPPDATA%\SIX Radio Editor`:

| Подпапка / файл | Что там | Чистка кнопкой «Очистить временные файлы» |
|---|---|---|
| `bridge-config.json` | сохранённые пути подключения, флаг `setupDone`, `pythonPath`/`ffmpegDir`/`namesFile` | **не удаляется** |
| `profile/` | профиль Electron: IndexedDB (`six-v1` — станции, музыка, обложки), `localStorage` (язык `sixLang`, пины `sixPins`, настройки) + внутренние кэши Chromium | станции/музыка/настройки **не удаляются** — чистятся только кэши Chromium (Cache/Code Cache/GPUCache/Dawn/Graphite) и `clearWebCache()` |
| `staging-builds/` | промежуточные `build-*`/`eb_stage_*` и папки заданий сборки до установки | чистятся, **кроме папок активных заданий** |
| `cache/` | кэш перекодированного аудио (AWC) | чистится целиком (треки перекодируются заново при следующей сборке) |
| `downloads/` | скачанные установщики/архивы Python и ffmpeg | чистятся (сам архив удаляется сразу после успешной установки) |
| `tools/` | установленные в 1 клик Python/ffmpeg и созданный `names.txt` | **не удаляется** (иначе инструменты пришлось бы ставить заново) |
| `state/` | журнал установленного мода (`installed-*`, манифесты установки) | **не удаляется** — нужен для «Проверить установленное» и отката |
| `backups/` | резервные копии файлов лаунчера для **Rollback** | **не удаляется никогда** автоматикой |

Также чистятся временные папки `%TEMP%\six-plan-*` / `six-build-*` и `zmt_eb_*`. Временные файлы `zmt_eb_*` в `%TEMP%` могут оставаться только при аварийном убийстве процесса — кнопка забирает их. При запущенном задании сборки/установки или действии установки в мастере чистка отказывает с кодом `task_running`. `totalBytes` считается без двойного учёта подпапок; в UI каждый блок помечен бейджем «ЧИСТИТСЯ» / «НЕ УДАЛЯЕТСЯ» и путём.

## Какие внешние инструменты используются (и обновление до последних)

1. **`vicerpf` CLI — v0.13.0 официальный** (`https://github.com/0x000NULL/vicerpf`, встроен в `resources/runtime/vicerpf/`). Используется для `extract`/`pack`/`convert`/`zmt`/`mod check` и др. Обновление на последнюю версию выполнено в сессии 125 (раньше тянулся старый dev-билд из `work/vicerpf-src`). При смене версии обновить пин `VICERPF_VERSION`/`VICERPF_ZIP_SHA256` в `scripts/prepare-runtime.mjs` (скрипт дополнительно сверяет пин с живым `SHA256SUMS` релиза и падает при расхождении). Имейте в виду: `vicerpf` при индексации игры может создать свой общий кэш `%LOCALAPPDATA%\vicerpf\index` (~1 ГБ) — это кэш самого vicerpf, редактор его не трогает.
2. **Загрузчик модов игры `vicerpf_mods.dll`** (репозиторий `0x000NULL/vicerpf-modloader`, на 25.12.2026 последний `v0.2.6`) — ставится в игру/VODKA через `vicerpf mod loader`, не через копирование чужих DLL вручную. Требует включённой поддержки модов/Native mods в VODKA. Пара `vicerpf` ↔ `vicerpf_mods.dll` должна быть совместимой — поэтому используется `mod loader` из того же встроенного `vicerpf` v0.13.0.
3. **Python 3.10+ + Pillow (`PIL`)** — запускает `editor_build.py`. Ставится в 1 клик внутрь `<home>/tools/python` (изолированно, не трогает системный Python).
4. **ffmpeg / ffprobe** — перекодирование музыки в Opus и чтение длительности. В 1 клик — в `<home>/tools/ffmpeg/bin`. Кодеки/форматы входа зависят от сборки ffmpeg essentials.
5. **Системные утилиты Windows** (`tasklist` для проверки, что игра закрыта; обычные файловые операции WinAPI/Node). Никаких сторонних утилит распаковки ZIP не требуется — распаковка встроена в `zip-extract.cjs` (CRC32, zip-slip, только выбранные файлы).
6. **VISE (`https://github.com/letilav0/VISE`, на 25.12.2026 последний `v0.9.10`)** — **не используется сборщиком радио и НЕ встраивается в редактор**. Это скриптовый расширитель для Luau/`.asi` в слое VODKA (`vise_core.dll` / `xinput1_4.dll`); он нужен для работы хуков и проб внутри игры при прогонах радио (в VODKA владельца VISE уже стоит и обновляется через **VODKA launcher → Mods → VISE** или его `Install-VISE.cmd`). Обновлять VISE отдельно от мастера не нужно — достаточно следить за ним в лаунчере VODKA.

Переменные окружения, которые мост передаёт в дочерний Python (`configEnv()` из `bridge-config.json` + явный `env` вызова имеет приоритет): `SIX_EDITOR_HOME`, `SIX_GAME_DIR`, `SIX_VODKA_MODS`, `SIX_VICERPF`, `SIX_BASE_STAGING`, `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES` (и `VICERPF_NAMES`), `SIX_EDITOR_CACHE_DIR`/`SIX_EDITOR_STATE_DIR`/`SIX_EDITOR_BACKUP_DIR`. `cwd` дочернего Python — `<home>` (чтобы относительные пути и временные папки не писались в репозиторий и не зависели от места запуска).

## Разработка и пересборка дистрибутива

Требования машины разработчика: Node.js 22 LTS, npm, Python 3.10+ с Pillow (для self-check `prepare:runtime`), staging `work/session117/staging-v0.47.0` (базовый слой v0.47.0). Перед командами в окружении WorkBuddy обязательно снять `ELECTRON_RUN_AS_NODE` и `NODE_OPTIONS` (иначе Electron стартует как Node, а safe-delete shim ломает удаление временных папок). В `build-windows.cmd` эти переменные сбрасываются сам.

```powershell
# В PowerShell (или build-windows.cmd):
Remove-Item Env:ELECTRON_RUN_AS_NODE, Env:NODE_OPTIONS -ErrorAction SilentlyContinue
cd "C:\unreal_project\SIX MOD MASTER\ui\six-radio-editor"
npm ci
npm run prepare:runtime   # build-resources/runtime: tools closure + base-layer v0.47.0 + официальный vicerpf 0.13.0 + SHA-проверка + self-check
npm test --if-present     # или: node --test bridge-core.test.cjs
npx tsc --noEmit
npm run build             # vite single-file dist/index.html
npx electron-builder --win --x64 --config.directories.output=release-dist
$env:RELEASE_DIR = (Resolve-Path release-dist).Path
node scripts/pack-dist.mjs  # -> release-dist/SIX RADIO EDITOR/, SIX-Radio-Editor-win-x64.zip, SIX-Radio-Editor-Setup.exe, SHA256.txt
```

Эти же команды выполняет `build-windows.cmd`. Если `release-dist/win-unpacked/resources/app.asar` занят фоновым процессом (Windows не даёт удалить/переименовать), можно задать другое имя папки через `--config.directories.output=<папка>` и `RELEASE_DIR`.

Ручной запуск для разработки: `npm run dev` (только браузерное превью UI, без моста) или `npm run build` → `npx electron desktop.cjs` (`SIX_EDITOR_HOME` задать во временную папку, чтобы не трогать профиль владельца).

## Проверено в сессии 125 (без запуска игры и без изменения VODKA)

- `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (`dist/index.html` 2 236.67 КБ); RU/EN по **352 ключа** (паритет проверен).
- `node --test bridge-core.test.cjs` — **27/27 PASS** (`setup`/`checkSetup`/`saveSetup` без `repoDir`, BOM/legacy-конфиг, `VODKA\mods` и `.exe`-нормализация, `SIX_*` env в Python, CRC32/zip-slip в `zip-extract`, `storageInfo`/`cleanupTemp` с сохранностью сентинелов и `task_running`, мок `install_ffmpeg` с проверкой `.sha256` и защита от битого хэша, гарды `build_names`/`install_loader`).
- `session.py tests` — **313 OK** (`skipped=56`); интеграция с официальным `vicerpf` v0.13.0 (`test_vicerpf013.log`) — **18 OK**.
- NSIS Setup (`/S /D=<временная папка>`) и деинсталлятор (`/S`): коды выхода `0`, программа и `resources/runtime` встают в выбранную папку, после удаления ярлыков, ключей реестра и папок не остаётся.
- Playwright-смоук упакованного `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` (`work/session125/smoke-packaged.cjs`, свежие профили `SIX_EDITOR_HOME` в `%TEMP%` — **PASS, `SMOKE_ALL_OK`**):
  - Run 1 (новый пользователь): заголовок `CONNECT SIX RADIO EDITOR`, 5 зелёных шагов сразу, `setupDone: false`, `ready: true`, `missing: []`, Python 3.10.11 + Pillow, ffmpeg и names автодетектятся; `SIX MOD MASTER` нигде в UI нет; 0 выходов кнопок/полей за рамки и 0 `nowrap`-подсказок при 1500×960 и 980×680; ввод неверного VODKA → красный шаг и `bridge-config.json` не создаётся; ввод `VODKA\mods` + пути к `.exe` → 5 зелёных; после «Сохранить» в «Редакторе» нет нижнего плеера (`<footer>` отсутствует, `--foot: 0px`), нет «Династии», нет иконки/названия станции; «Настройки» → 8 строк диска, EN/RU переключение, кнопка чистки реально удаляет `cache/test-junk.awc` и не трогает `backups/keep-dir/keep-me.bak`; повторное открытие мастера из настроек → «Назад».
  - Run 2 (тот же `SIX_EDITOR_HOME`): повторный запуск сразу открывает редактор без мастера, плеера и музыки.
  - Run 3 (другой новый `SIX_EDITOR_HOME`): снова мастер, ни плеера, ни «Династии».
- **Проверено владельцем (сессия 126):** сборка и установка из GUI пройдены — слой `0.48.359212013` (v0.47.0 + KONCHELGA), третья станция работает в игре (всего 27 на колесе; логи не снимались). **Не проверено вживую:** пересобранный в сессии 126 EXE вручную не запускался; однокликовый `install_python` в реальную сеть (проверен код-ревью и исправлением URL; SHA-256 пин сверен с `python.org`); колесо > 27; правка/отключение базовых станций (POSHLAYA MOLLY, MOBLAND) по-прежнему невозможна: сборщик работает в режиме `add` поверх базового слоя, план ступени 3 — в `docs/KONCHELGA_ROADMAP.md`.
