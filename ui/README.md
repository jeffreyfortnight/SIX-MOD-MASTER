# UI · SIX Radio Editor

Редактор пользовательских радиостанций **SIX Radio Editor 0.2.0** (Electron, встроенный сборщик слоя).
Раздача самодостаточна: одна папка **`SIX RADIO EDITOR`**, репозиторий `SIX MOD MASTER` не нужен.
Подробности — [`six-radio-editor/README.md`](six-radio-editor/README.md), контракт —
[`docs/EDITOR_ADAPTER.md`](../docs/EDITOR_ADAPTER.md).

## Сборка

`six-radio-editor/release-dist/` (вне git; `build-windows.cmd`): `SIX RADIO EDITOR\SIX Radio Editor.exe`,
`SIX-Radio-Editor-win-x64.zip`, `SIX-Radio-Editor-Setup.exe` (NSIS, без подписи), `SHA256.txt` — пересобраны
26.12.2026 (сессия 128: ZIP `f214584e…0c24`, Setup `4c6850f1…cbeb3`, EXE `a0b2449f…24d0`; в сессии 129
обновлён только `build-resources/runtime`). В
`resources/runtime/`: 12 Python-модулей сборщика, **чистый сток 1.0.2** (30 файлов, `class-14` 141, колесо
24), **`vicerpf` v0.13.0**, `editor_library.json` (24 стоковые станции), `assets/stock-icons/` (24 иконки
256×256), `runtime-manifest.json`.

## Что умеет

- Мастер первого запуска **CONNECT SIX RADIO EDITOR**: 5 шагов (VODKA, игра, Python + Pillow,
  ffmpeg/ffprobe, список имён), live-проверка без записи конфига, установка в 1 клик.
- «Мои радиостанции»: станции проекта (иконка, музыка, порядок на колесе, 13 локалей, громкость;
  «В сборке: X из Y», «Редактировать», «В сборке/Не в сборке», «Выше/Ниже», «Удалить»);
  «Импортировать станции…» — не-стоковые станции из локальных сборок/папок (пакеты VODKA, свои
  сборки, бэкапы) с готовыми AWC без перекодирования; 24 стоковые станции GTA VI — справочный список.
- «Редактор»: плейлист (drag, выделение + `Del`, «Вернуть», поиск, сортировка); импортированные треки
  играют через `awc-preview` (AWC → Ogg Opus).
- Release: «Собрать слой», «Установить в цель», «Проверить (план)», «Проверить установленное»,
  «Откатить»; слой собирается с нуля на чистом стоке из отмеченных станций (0 станций → `project_empty`);
  порядок станций = позиция на колесе.
- RU/EN, свой фон; «Диск и временные файлы» — 8 позиций, чистится только временное.

## Данные и проверка

`<home>` = `%LOCALAPPDATA%\SIX Radio Editor` (или `SIX_EDITOR_HOME`): `bridge-config.json`, `profile/`
(Chromium + станции), `staging-builds/`, `cache/` (+ `preview/` Ogg Opus), `downloads/`, `tools/`,
`state/` (+ `imported-awc/` — готовые AWC импорта), `backups/`.

Проверено (сессия 129): `test_editor_build` 19 OK, bridge 30/30, `session.py tests` 203 OK
(skipped=56), `prepare:runtime`, `repo_guard` PASS, `editor_build install` → `ALL_PASS`
(`0.48.360030440` установлен); ранее — `tsc` 0, build, NSIS, смоук EXE, сборка из GUI владельцем
(установка падала: окно Проводника, `os error 5`).
**Не проверено:** игровой пилот ступени 3, GUI импорта/прослушивания, колесо > 27.

## Разработка

React 19 + Vite + Tailwind, Electron 36, electron-builder 26; сборка — `build-windows.cmd`, подробности — в
`six-radio-editor/README.md`.
