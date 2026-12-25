# UI · SIX Radio Editor

Исходники интерфейса редактора пользовательских радиостанций **SIX Radio Editor 0.1.0** —
набросок, добавленный в репозиторий сессией 118 (25.12.2026) для ближайшей работы.

## Как открыть редактор (окно Windows, НЕ браузер)

- **Готовый файл (сессия 124, собран и проверен):** `six-radio-editor\release\SIX-Radio-Editor.exe` — портативный
  x64, 82 682 701 Б, sha256 `ef7b19cf87d86dd9c5420d81e06507f649d00d3e305de29e4f0335dffe07091d` → **просто двойной
  клик**: открывается отдельное окно Windows «SIX RADIO EDITOR» (Electron/Chromium, `sandbox: true`,
  `contextIsolation: true`, без адресной строки и вкладок браузера). Portable EXE сам распаковывается во временную
  папку и запускается; в git не входит (`.gitignore`), пересобирается `build-windows.cmd` или
  `npx electron-builder --win --x64` (в окружении WorkBuddy перед сборкой снять `ELECTRON_RUN_AS_NODE` и
  `NODE_OPTIONS`; если старый `release\win-unpacked\resources\app.asar` занят процессом — собрать с
  `--config.directories.output=release-new` и заменить файлы, см. `CHANGELOG.md`, сессия 124).
- **Запасной вариант — распакованная сборка:** `six-radio-editor\release\win-unpacked\SIX Radio Editor.exe`
  (тот же Electron и тот же `app.asar` побайтно; запускается без распаковки; в `.gitignore`).
- **Для разработки:** `cd ui\six-radio-editor` → `npm ci` → `npm run build` → `npx electron desktop.cjs`.
  В обычном браузере (`npm run dev` / `vite preview`) вкладка Release показывает баннер «Приложение не запущено как
  окно Windows», а данные базового слоя недоступны — там только предпросмотр редактора.
- **Конфиг моста для EXE:** `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json` (создан в сессии 123):
  `{"toolsDir": "C:\\unreal_project\\SIX MOD MASTER\\mods\\konchelga_radio\\tools",
  "pythonPath": "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe"}` — чтобы EXE находил
  `editor_build.py`, `editor_library.json` (базовый слой) и Python 3.10 из любого места запуска. Альтернативы:
  переменные `SIX_KONCHELGA_TOOLS_DIR` / `SIX_PYTHON` или запуск из папки репозитория (поиск
  `mods\konchelga_radio\tools` вверх по дереву).
- **Сценарий работы:** 1) «Новая станция» → имя, иконка (файл / перетаскивание / URL → 768×768 PNG), музыка
  (перетаскивание / выбор файлов), порядок — перетаскиванием; клик по строке выделяет трек, `Del` удаляет его из
  плейлиста (с отменой «Вернуть», 8 с), `Esc` снимает выделение; названия и исполнители — `···`; имена по 13 локалям
  и «Сохранять исходную громкость» — `···` → «Названия и громкость». 2) «Собрать мод» сразу открывает вкладку
  **Release**: карточка «Проект» показывает «Уже в игре (базовый слой)» (POSHLAYA MOLLY, MOBLAND) и «Добавятся из
  проекта» с чекбоксом «В сборке» у каждой станции (Chaos FM-демо по умолчанию не входит; порядок списка = порядок
  сборки и `wheel_pos`). 3) Цель VODKA (или «Своя папка») → «Проверить (план)» (read-only) → «Собрать слой»
  (Opus/AWC, объекты, иконка 768→512, локали, гейты; минуты, лог — ниже) → галочка «Игра и лаунчер закрыты» →
  «Установить в цель» → «Проверить установленное» / «Откатить». `jobId` сборки переживает переключение вкладок (но
  не перезапуск редактора), пины `trackid` хранятся в `localStorage` и переиспользуются между сборками.
  4) Настройки (шестерёнка): анимация и язык интерфейса **Русский / English** (`localStorage.sixLang`, по умолчанию
  `ru`).
- **Что НЕ проверено вживую:** реальные Build/Install/Rollback из GUI (в сессии 124 проверены tsc / vite / node /
  312 Python-тестов, изолированный Playwright-смоук Electron-окна с реальным `plan` через мост и Python, сборка EXE
  и смоук упакованного `win-unpacked`; установка слоя из редактора требует закрытой игры и запускается владельцем).
  Базовые станции (POSHLAYA MOLLY, MOBLAND) в «Моих радиостанциях» — read-only: сборщик пока умеет только
  добавлять новые станции поверх базового слоя.

## `six-radio-editor/`

- **Источник:** `C:\unreal_project\UI\arcane-style-radio-builder (2)` (36 файлов, 4,6 МБ), перенесён
  побайтно без изменений (SHA-256 всех 36 файлов совпадают с исходной папкой).
- **Что это:** автономный редактор исходников станций — React 19 + Vite + Tailwind (single-file
  сборка), оболочка Electron (`desktop.cjs`, локальная схема `six://studio/`), генератор демо-ассетов
  `prepare.mjs` (6 синтезированных демо-треков `demo0..5.mp3`, обложки, `icon.png`).
- **Экспорт:** ZIP с корневым `station.json` схемы `six.radio.source/1` (`stationId`, `name`,
  `mode: "add"`, `icon: "icon.png"` 768×768, `tracks[]` с `id/title/artist/durationMs/path/source`,
  аудио без перекодирования в `audio/001.<ext>`). ZIP — промежуточный формат редактора, не формат
  установки Konchelga Radio.
- **Статус:** UI/локальный экспорт ZIP + **main-процесс моста (сессия 120)**: `bridge-core.cjs` (чистый Node:
  валидация IPC-нагрузок, задания сборки/установки, блокировка цели, отмена, `iconFromUrl` с SSRF-проверками),
  `preload.cjs` (sandboxed `window.sixBridge`), `desktop.cjs` (каналы `six:info|targets|status|plan|build|verify|
  install|rollback|cancel|icon-from-url|library`, события `six:event`). Сборка слоя — `mods/konchelga_radio/tools/
  editor_build.py` (ступень 2, см. `docs/EDITOR_ADAPTER.md`), валидация/план — `editor_adapter.py`.
  **Renderer подключён к `window.sixBridge` (сессия 123):** `src/bridge.ts` (типизированный клиент, в браузере
  `null`), `src/Release.tsx` — вкладка **Release** (англ. подписи): цель `VODKA (mods/rpf)` / `Custom folder`,
  статус цели (`installed`, `rollback available`, `game running`, база staging, tools/Python), опции (глобальный
  чекбокс «keep original loudness» с предупреждением, переиспользование `trackid`-пинов из последнего
  `plan`/`build`, необязательная версия слоя), кнопки **Check (plan) / Build layer / Verify installed / Install
  to target / Rollback / Cancel job** (установка/откат требуют галочку «The game is closed»), таблица плана
  (станции, `trackid`, `hash`, `wheel_pos`), issues/warnings, сырой JSON-отчёт, живой лог `six:event`.
  В станции — модалка **«Translations & loudness»** (13 локалей имени + чекбокс «Keep original loudness»),
  **«Icon from URL»** (через `iconFromUrl` моста, SSRF-фильтр; любая картинка → 768×768 PNG). `src/studio.ts`:
  `LOCALES`, `Station.nameLocales` / `keepOriginalLoudness`, `projectBundle(stations)` → ZIP `six.radio.project/1`
  (все станции проекта, `project.json` + `stations/<k>/…`).
  **Сессия 124 — доработки по заявке владельца** (подробно — `CHANGELOG.md`): вкладка «Мои радиостанции» с двумя
  разделами — «Станции проекта» (редактируемые) и «В игре · базовый слой v0.47.0» (POSHLAYA MOLLY, MOBLAND; иконки,
  треки, карточка станции с хэшем/меткой/`wheel_pos`/`trackid`; read-only) из нового
  `mods/konchelga_radio/editor_library.json` через `window.sixBridge.library()` (мост `bridge-core.cjs → library()`,
  канал `six:library`, иконки data-URL, path traversal отсекается); плейлист — клик выделяет строку, `Del` удаляет
  и предлагает «Вернуть», `Esc` снимает выделение, одиночный клик по названию больше не запускает плеер
  (▶ / двойной клик); «Собрать мод» сразу открывает Release, вкладка «Сборки» и экспорт ZIP исходников удалены;
  два языка RU/EN (`src/i18n.tsx`, 253 ключа, `tracksWord`/`stationsWord`, переключатель в «Настройках»,
  `localStorage.sixLang`, по умолчанию `ru`) — переведены `App.tsx`, `Player.tsx`, `Release.tsx`, `studio.ts`;
  Release: чекбоксы «В сборке» у станций (Chaos FM-демо по умолчанию выключена; свежий профиль — пустая библиотека
  и онбординг «Новая станция» / «Загрузить демо-станцию Chaos FM» / «Открыть ZIP»), «Уже в игре (базовый слой)» /
  «Добавятся из проекта», подсказки проблем станции, предупреждение о колесе («27+ станций»), локализованные
  issue-коды (`issues` + `warnings` объединяются), `jobId` в `sessionStorage` (переживает переключение вкладок),
  пины/профиль/версия в `localStorage`, новая сборка сбрасывает прошлый job, после Install/Rollback обновляется
  «Установлено».
  **Проверено:** `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (single-file `dist/index.html` 2.19 МБ);
  `node --test bridge-core.test.cjs` — 15/15; `session.py tests` — 312 OK (`skipped=56`); изолированный
  Playwright-смоук Electron-окна (`work/session124/ui_smoke.cjs`: онбординг → POSHLAYA MOLLY/MOBLAND → станция
  «Night Drive FM» → выделение + `Del` + «Вернуть» → Release → реальный `plan` через мост и Python `ok`, trackid
  1013/1014/1018, wheel 26000, `wheel_capacity_unproven` → вторая станция «Second FM» → `plan` двух станций сразу
  (26000/27000) с переиспользованием пинов → чекбокс «В сборке» 28→27 → EN/RU; 0 ошибок консоли); смоук
  упакованного `release\win-unpacked\SIX Radio Editor.exe` (3 вкладки, `sixBridge.library()`, базовые станции с
  иконками). **GUI-прогон Build/Install/Rollback из интерфейса не выполнялся** (VODKA/игра не трогались; нужен
  закрытый клиент и готовность владельца). Базовые станции в библиотеке пока read-only (сборщик только добавляет
  новые станции поверх базового слоя).
- **Сборка (Windows x64):** `npm ci` → `npm run build` → `npx electron desktop.cjs` (или
  `build-windows.cmd` для portable EXE). Готовый `release/SIX-Radio-Editor.exe` в git **не входит**
  (в папке лежат только `release/SHA256.txt` и `release/.icon-ico/icon.ico`); `node_modules/` и
  `dist/` игнорируются корневым `.gitignore`.
- **Демо-ассеты:** треки синтезированы `prepare.mjs` (собственные), тематическая графика
  (`chaos.jpg`, `albums.jpg`, `zaun.jpg`, `dust.jpg`, `ink.png`, `art*.jpg`) — из исходного
  наброска; перед публичным распространением проверить права на неё (примечание в
  `six-radio-editor/README.md`).

## Ответы владельца на вопросы по UI (сессия 119, 25.12.2026)

Владелец ответил на вопросы после run 61 (подробнее — `CHANGELOG.md`, сессия 119):

1. **Станции:** несколько в одном проекте, любое количество; добавил станцию позже — мод пересобирается
   (проект = все станции, сборка общая, готовые AWC переиспользуются).
2. **Установка:** «Установить в игру» из редактора; сейчас цель — VODKA (`mods\rpf`), в будущем — разные
   лаунчеры, поэтому установка — отдельный шаг с профилями целей (VODKA + универсальный слой/выбор папки).
3. **Плеер:** в наброске уже есть (`Player.tsx`), треки слушаются в интерфейсе; порядок виден нумерацией
   сверху вниз и задаётся перетаскиванием до сборки. Отдельный «прослушиватель порядка» не нужен.
4. **Иконка:** любая картинка (файл, перетаскивание в область иконки, вставка/ссылка) → редактор приводит к
   квадрату 768×768 PNG; в игре текстура BC7 sRGB (иконка MOBLAND 512×512 работает), рекомендуем ≥ 256×256.
5. **Громкость:** по умолчанию нормализация под сток (−10.3 LUFS, TP ≤ −1.0 dBTP); при сборке — чекбокс
   «оставить громкость оригинала» с предупреждением, что трек может быть тише/громче стока.
   Форматы и лимиты наброска (mp3/wav/flac/ogg/m4a/opus/aac, ≤ 500 МБ, ≤ 5000 треков) остаются.
6. **Языки:** интерфейс — английский (в сессии 124 владелец попросил **два языка — RU и EN** с переключателем в
   настройках; сделано, по умолчанию `ru`); в игре 13 локалей (включая English и Russian): имя станции — базовое
   + необязательные переводы по локалям (в игре показывается имя локали игрока, иначе базовое).
7. **Плейлист:** порядок — перетаскиванием; дополнительных полей (паузы, дубли и т.п.) владелец не просил.
8. **Перебивки:** по умолчанию — музыкальная программа без перебивок, переходы как в run 61.

## Что дальше

1. **Ступени 1–2 сделаны (сессия 120).** Адаптер `six.radio.source/1` / `six.radio.project/1` —
   [`mods/konchelga_radio/tools/editor_adapter.py`](../mods/konchelga_radio/tools/editor_adapter.py)
   (`validate`/`plan`/`validate-project`/`plan-project`: валидация, детерминированные идентификаторы, коллизии,
   `nameLocales`, `keepOriginalLoudness`, пины `trackid`, `WheelPosition`); сборщик слоя —
   [`mods/konchelga_radio/tools/editor_build.py`](../mods/konchelga_radio/tools/editor_build.py)
   (`targets`/`plan`/`build`/`verify`/`install`/`rollback`: AWC Opus 256k/20 мс −10.3 LUFS или оригинал, объекты
   `music_common`/`sounds_common`, `BankSizes`, ZMT, иконка 768→512 PNG, 13 локалей, гейты, бэкап/откат).
   Контракт, CLI и результаты проверок — [`docs/EDITOR_ADAPTER.md`](../docs/EDITOR_ADAPTER.md).
2. **Renderer — сессии 123–124** (см. «Статус» выше): `src/bridge.ts`, `src/Release.tsx`, `projectBundle`,
   модалки локалей/иконки из URL, библиотека с базовым слоем, выделение + `Del` + «Вернуть», RU/EN. **Осталось по
   UI:** (а) GUI-проверка владельцем (`release\SIX-Radio-Editor.exe`): Release → «Проверить (план)» → «Собрать
   слой» → «Установить в цель» → «Откатить» на закрытой игре; (б) **правка базовых станций** (POSHLAYA MOLLY,
   MOBLAND): нужен режим «replace» в сборщике (сейчас только «add» поверх базового слоя); (в) автоматическая
   чистка старых `staging-builds` в `%LOCALAPPDATA%\SIX Radio Editor`; (г) опционально: редактор пинов
   `trackid`, прогресс-бар сборки по строкам `six:event`, перетаскивание станций в Release для смены порядка.
3. **Свой `.rpf` пак** вместо временного хоста `flash_fm.rpf` (`AWC_HOST`/`TABLE1_PREFIX`) — отдельным шагом.
4. **Другие лаунчеры:** профили целей кроме `vodka`/`custom` (нужны их правила загрузки модов); слой
   лаунчер-агностичный (RPF-дельта + манифест).
