# Changelog

## 2026-12-18 — сессия 1: фундамент репозитория + Konchelga Radio

### Добавлено
- Структура монорепозитория и документация: `README.md`, `AI_CONTEXT.md`, `docs/TOOLS.md`,
  `docs/GAME_ENVIRONMENT.md`, `docs/MODDING_NOTES.md`, `docs/RADIO_RESEARCH.md`, `docs/ROADMAP.md`,
  `mods/README.md`, `tools/README.md`.
- `tools/fetch-tools.ps1` — установка vicerpf v0.4.0 с проверкой SHA-256.
- Мод **Konchelga Radio** (`mods/konchelga radio/`):
  - студия `studio/` (локальный сервер + веб-интерфейс: станции, drag & drop музыки и картинки,
    порядок треков, плеер, сборка, установка);
  - ядро `core/` (хранение паков, ffprobe/ffmpeg, иконки 512×512, сборка пакетов и zip);
  - `runtime/install.py` — установка в `VODKA\custom-radios`, статус, dry-run, удаление;
  - стартовая станция `packs/konchelga-fm/`;
  - тесты `studio/tests/test_api.py` (13 тестов).
- Исследование радио по своей копии игры: 78 паков `core.radiostation.*`, `radiostationmetadata.zmt`
  (24 записи), `radioschedule.zmt` (14.5 МБ).

### Исправлено
- HTTP keep-alive: сервер не дочитывал тело POST без JSON (`/install`, `/uninstall`) → следующий
  запрос на соединении получал 501; добавлено `_drain_body()` перед ответом.
- Веб-интерфейс: несовпадение id элементов (kebab-case) и ключей в JS; id `color-swatches` → `swatches`.
- `Konchelga Radio.cmd`: на машине сломан `py -3` (указывает на несуществующий Python 3.14) — лаунчер
  теперь сначала проверяет `python` из PATH (реальный запуск + версия ≥ 3.10), потом `py -3`.

### Проверено
- `python studio/tests/test_api.py` — 13/13 OK.
- Браузерный сквозной тест Edge headless + CDP — 13/13 PASS.
- `tools/fetch-tools.ps1` — скачивание, SHA-256 OK, `vicerpf --version` → 0.4.0.
- vicerpf: `names build` (1 255 039 записей, 95.3 % имён), конвертация `radiostationmetadata.zmt` и
  `radioschedule.zmt` в XML.
