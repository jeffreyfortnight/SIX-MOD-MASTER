# UI · SIX Radio Editor

Редактор пользовательских радиостанций **SIX Radio Editor 0.2.0** (Electron, встроенный сборщик слоя).
Раздача самодостаточна: одна папка **`SIX RADIO EDITOR`**, репозиторий `SIX MOD MASTER` не нужен.
Подробности — [`six-radio-editor/README.md`](six-radio-editor/README.md), контракт —
[`docs/EDITOR_ADAPTER.md`](../docs/EDITOR_ADAPTER.md).

## Готовая сборка (0.2.0, пересобрано 25.12.2026, сессия 126)

Лежит в `six-radio-editor/release-dist/` (игнорируется git, пересобирается `build-windows.cmd`):

- **`SIX RADIO EDITOR/SIX Radio Editor.exe`** — запуск двойным кликом; sha256
  `14584e9194114e36bd31bbf0e9c45d835ca580bfb65835d20d897cf8d21fc8f8` (202 700 800 Б).
- **`SIX-Radio-Editor-win-x64.zip`** (~180 МБ) — для передачи другому человеку: единственный корень
  `SIX RADIO EDITOR/`, внутри `resources/runtime/` (12 Python-модулей замыкания сборщика, базовый слой
  **v0.47.0**, официальный **`vicerpf` v0.13.0** с `LICENSE`/notices, `editor_library.json`, иконки,
  `runtime-manifest.json`); sha256 `97a20e8d95e823bb539a312c49da4f9988ad92f153e825d246aeefc62094d8cc`.
- **`SIX-Radio-Editor-Setup.exe`** (~144 МБ) — установщик NSIS (выбор папки, ярлыки, деинсталлятор);
  подписи кода нет (SmartScreen → «Подробнее → Выполнить в любом случае»); sha256
  `aa2dd6f3fab98975d38841a013f5008c77d0c87818139f0a3d193b932afe071d`.

## Что умеет

- Мастер первого запуска **CONNECT SIX RADIO EDITOR**: 5 шагов (VODKA, игра, Python + Pillow,
  ffmpeg/ffprobe, список имён), live-проверка без записи конфига, автоопределение и установка в 1 клик.
- «Мои радиостанции»: свои станции (иконка, музыка, порядок, названия по 13 локалям, громкость) и
  read-only карточки базового слоя v0.47.0 (POSHLAYA MOLLY, MOBLAND).
- Release: «Собрать слой», «Установить в цель», «Проверить (план)», «Проверить установленное»,
  «Откатить»; слой всегда собирается заново из базового слоя + отмеченных станций.
- RU/EN, свой фон редактора в настройках; блок «Диск и временные файлы» показывает 8 позиций и чистит
  только временное (staging без активных задач, `cache/`, `downloads/`, `%TEMP%`, кэши Chromium).

## Данные и проверка

`<home>` = `%LOCALAPPDATA%\SIX Radio Editor` (или `SIX_EDITOR_HOME`): `bridge-config.json`, `profile/`
(Chromium + станции), `staging-builds/`, `cache/`, `downloads/`, `tools/`, `state/`, `backups/`.

Проверено: `tsc --noEmit` 0, `npm run build` OK, `node --test bridge-core.test.cjs` 27/27, RU/EN 371 ключ,
`session.py tests` 184 OK, NSIS `/S /D=` + деинсталляция rc=0, Playwright-смоук EXE на 3
изолированных профилях (`SMOKE_ALL_OK`), установка из GUI владельцем (слой `0.48.359212013`, третья
станция в игре, 27 на колесе). Не проверено: EXE сессии 126 вручную не запускался; колесо > 27;
правка/отключение базовых станций (ступень 3, план — `docs/KONCHELGA_ROADMAP.md`).

## Разработка

React 19 + Vite + Tailwind, Electron 36, electron-builder 26; сборка — `build-windows.cmd`, команды и
устройство — в `six-radio-editor/README.md`.
