# UI · SIX Radio Editor

Исходники интерфейса редактора пользовательских радиостанций **SIX Radio Editor 0.1.0** —
набросок, добавленный в репозиторий сессией 118 (25.12.2026) для ближайшей работы.

## Как открыть редактор (окно Windows, НЕ браузер)

- **Готовый файл (сессия 123, собран и проверен):** `six-radio-editor\release\SIX-Radio-Editor.exe` — портативный
  x64, 93 028 608 Б, sha256 `8863693459938bd5e10ea704f48da7d8a18c0a99a5b932b559fe408e567bbbe1` → **просто двойной
  клик**: открывается отдельное окно Windows «SIX RADIO EDITOR» (Electron/Chromium, `sandbox: true`,
  `contextIsolation: true`, без адресной строки и вкладок браузера). Portable EXE сам распаковывается во временную
  папку и запускается; в git не входит (`.gitignore`), пересобирается `build-windows.cmd` или
  `npx electron-builder --win --x64`.
- **Запасной вариант — распакованная сборка:** `six-radio-editor\release\win-unpacked\SIX Radio Editor.exe`
  (тот же Electron, запускается без распаковки; в `.gitignore`).
- **Для разработки:** `cd ui\six-radio-editor` → `npm ci` → `npm run build` → `npx electron desktop.cjs`.
  В обычном браузере (`npm run dev` / `vite preview`) вкладка Release показывает баннер «Desktop bridge is not
  available» — там доступен только локальный экспорт; всё, что собирает/устанавливает слой, работает только в
  окне Electron.
- **Конфиг моста для EXE:** `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json` (создан в сессии 123):
  `{"toolsDir": "C:\\unreal_project\\SIX MOD MASTER\\mods\\konchelga_radio\\tools",
  "pythonPath": "C:\\Users\\ItcyP\\AppData\\Local\\Programs\\Python\\Python310\\python.exe"}` — чтобы EXE находил
  `editor_build.py` и Python 3.10 из любого места запуска (проверено из `C:\Windows\Temp`: `info` → `toolsReady=true,
  pythonReady=true`; `targets` → `ok`, установлен Konchelga FM native demo 0.47.0, `game_running=false`, база
  staging v0.47.0). Альтернативы: переменные `SIX_KONCHELGA_TOOLS_DIR` / `SIX_PYTHON` или запуск из папки
  репозитория (поиск `mods\konchelga_radio\tools` вверх по дереву).
- **Как пользоваться (вкладка Release):** 1) «Refresh target» — проверить цель VODKA (или Custom folder);
  2) «The game is closed» — галочка (обязательна для Install/Rollback); 3) **Check (plan)** — read-only проверка
  проекта и план (`trackid`, `wheel_pos`, коллизии); 4) **Build layer** — сборка слоя (Opus/AWC, объекты, иконка
  768→512, локали, гейты; минуты, прогресс идёт в лог ниже); 5) **Install to target** — установка с бэкапом и
  read-back (нужен jobId успешной сборки в этой сессии редактора); 6) **Verify installed** / **Rollback** — проверка
  и откат. Имена по 13 локалям и чекбокс «Keep original loudness» — в меню станции `··· → Translations & loudness`.
- **Что НЕ проверено вживую:** реальные Build/Install/Rollback из GUI (в сессии 123 проверены tsc/vite/сборка EXE,
  запуск окна и `info`/`targets` из моста; установка слоя из редактора требует закрытой игры и запускается
  владельцем). Старые подписи наброска — на русском, новый блок Release/модалки — на английском (перевод — отдельный
  шаг).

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
  install|rollback|cancel|icon-from-url`, события `six:event`). Сборка слоя — `mods/konchelga_radio/tools/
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
  (все станции проекта, `project.json` + `stations/<k>/…`). Кнопка «Собрать мод» по-прежнему экспортирует
  исходники одной станции (`six.radio.source/1`) и ведёт на вкладку Release.
  **Проверено:** `npx tsc --noEmit` — 0 ошибок; `npm run build` — OK (single-file `dist/index.html` 2.15 МБ);
  `node --test bridge-core.test.cjs` — 12/12; ZIP по структуре `projectBundle` прогнан `editor_build.py plan
  --project` → `ok: true` (1 станция/1 трек, `trackid 1013`, `nameLocales` приняты, `keepOriginalLoudness` →
  `original_loudness`, `pins` получены). **GUI-запуск Electron и реальные build/install из интерфейса в сессии
  123 не выполнялись** (VODKA/игра не трогались; для установки нужен закрытый клиент и готовность владельца).
  Язык: новый блок Release/модалки — английский; полный перевод существующих русских подписей наброска
  (`App.tsx`, `Player.tsx`) — отдельным шагом (ответ владельца: интерфейс — английский).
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
6. **Языки:** интерфейс — английский; в игре 13 локалей (включая English и Russian): имя станции — базовое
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
2. **Renderer — сделано в сессии 123** (см. «Статус» выше): `src/bridge.ts`, `src/Release.tsx`, `projectBundle`
   и модалки локалей/иконки из URL. **Осталось по UI:** (а) GUI-проверка Electron-приложения владельцем
   (`npx electron desktop.cjs` или portable EXE): Release → Check → Build → Install → Rollback на закрытой игре;
   (б) перевести существующие русские подписи наброска на английский (ответ владельца — интерфейс английский);
   (в) опционально: редактор пинов `trackid`, прогресс-бар сборки по строкам `six:event`.
3. **Свой `.rpf` пак** вместо временного хоста `flash_fm.rpf` (`AWC_HOST`/`TABLE1_PREFIX`) — отдельным шагом.
4. **Другие лаунчеры:** профили целей кроме `vodka`/`custom` (нужны их правила загрузки модов); слой
   лаунчер-агностичный (RPF-дельта + манифест).
