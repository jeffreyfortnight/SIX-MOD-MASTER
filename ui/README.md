# UI · SIX Radio Editor

Исходники интерфейса редактора пользовательских радиостанций **SIX Radio Editor 0.1.0** —
набросок, добавленный в репозиторий сессией 118 (25.12.2026) для ближайшей работы.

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
- **Статус:** только UI/локальный экспорт ZIP. Установки в игру, адаптера, валидатора манифеста и
  генерации игровых данных здесь ещё нет — это отдельные задачи (см. `PROJECT_STATE.md`,
  `docs/KONCHELGA_ROADMAP.md`).
- **Сборка (Windows x64):** `npm ci` → `npm run build` → `npx electron desktop.cjs` (или
  `build-windows.cmd` для portable EXE). Готовый `release/SIX-Radio-Editor.exe` в git **не входит**
  (в папке лежат только `release/SHA256.txt` и `release/.icon-ico/icon.ico`); `node_modules/` и
  `dist/` игнорируются корневым `.gitignore`.
- **Демо-ассеты:** треки синтезированы `prepare.mjs` (собственные), тематическая графика
  (`chaos.jpg`, `albums.jpg`, `zaun.jpg`, `dust.jpg`, `ink.png`, `art*.jpg`) — из исходного
  наброска; перед публичным распространением проверить права на неё (примечание в
  `six-radio-editor/README.md`).

## Что дальше

1. **Адаптер `station.json` (`six.radio.source/1`)** — ступень 1 уже в репозитории:
   [`mods/konchelga_radio/tools/editor_adapter.py`](../mods/konchelga_radio/tools/editor_adapter.py)
   (`validate`/`plan`: строгая валидация манифеста/иконки/треков и лимитов, детерминированные игровые
   идентификаторы — хеш станции, `name64`, `trackid`, ключи меток, ID банков/контейнеров — и проверка их
   уникальности против стока и наших станций). Контракт и CLI — [`docs/EDITOR_ADAPTER.md`](../docs/EDITOR_ADAPTER.md).
2. **Генерация слоя** (AWC/объекты/`BankSizes`/ZMT/иконка/13 локалей → staging) — ступень 2, после прогона 61
   и переноса AWC из временного хоста `flash_fm.rpf` в собственный `.rpf` пак.
3. Связка Electron ↔ адаптер — только через узкий preload/contextBridge и валидируемые IPC-команды
   (Node не включать в renderer); прогресс/логи проверки показывать отдельно, успех не отмечать по
   одному факту создания ZIP.
