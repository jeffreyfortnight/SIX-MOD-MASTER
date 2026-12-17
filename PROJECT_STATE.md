# Состояние проекта

Обновлено: **18.12.2026** (сессия 1).

## Сделано и проверено

### Репозиторий и документация
- [x] Репозиторий опубликован: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (публичный, ветка `main`;
      коммиты `d5ab83e`, `a5bf7c5`). Внешний ИИ может открыть ссылку без авторизации.
- [x] Структура монорепозитория: `docs/`, `tools/`, `mods/`, `work/` (gitignored).
- [x] `README.md`, `AI_CONTEXT.md` (EN, бриф для внешнего ИИ), `PROJECT_STATE.md`, `CHANGELOG.md`.
- [x] `docs/TOOLS.md` — каталог инструментов GTA VI, версии/лицензии/звёзды сверены через GitHub API 17.12.2026.
- [x] `docs/GAME_ENVIRONMENT.md` — игра, VODKA, папки модов (проверено `ls` и конфигом лаунчера).
- [x] `docs/MODDING_NOTES.md` — RPF9, загрузчики, аудио, текстуры (по докам инструментов).
- [x] `docs/RADIO_RESEARCH.md` — исследование радио по своей копии игры (vicerpf v0.4.0).
- [x] `docs/ROADMAP.md` — пропсы, одежда, машины, город с трафиком и пешеходами.
- [x] `tools/fetch-tools.ps1` — скачивает vicerpf v0.4.0 с проверкой SHA-256 (проверено запуском).
- [x] Индекс имён vicerpf построен: 1 255 039 записей, 1 196 503 с именами (95.3 %); `names.txt` — в
      `%LOCALAPPDATA%\vicerpf\names.txt` (в репозиторий не входит).

### Konchelga Radio (`mods/konchelga radio/`)
- [x] Студия: Python stdlib HTTP-сервер + веб-интерфейс (RU): станции, drag & drop музыки (файлы/папки),
      drag & drop картинки станции, порядок треков (drag и ↑/↓), правка названий/исполнителей,
      предпросмотр-плеер, выбор формата сборки (OGG/OPUS/MP3), сборка, установка, скачивание zip.
- [x] `core/`: `store.py` (паки `packs/<slug>/station.json`), `audio.py` (ffprobe/ffmpeg), `images.py`
      (Pillow/ffmpeg → `icon.png` 512×512), `builder.py` (пакет `dist/<slug>/` + zip + `playlist.m3u8`).
- [x] `runtime/install.py`: установка в `C:\unreal_project\VODKA\custom-radios\<Станция>\`, `--status`,
      `--dry-run`, `--uninstall`; определяет, установлен ли рантайм Custom Radio (bbc-mods).
- [x] Стартовая станция `packs/konchelga-fm/` (сгенерированная нами иконка, без музыки).
- [x] Автотесты API: `studio/tests/test_api.py` — **13/13 OK** (временные папки, реальные packs/ и VODKA не трогаются).
- [x] Браузерный сквозной тест (Edge headless + CDP, скрипт вне репозитория): **13/13 PASS**, 0 ошибок
      консоли: создание станции, drop двух WAV, drop PNG, reorder, правка исполнителя, сборка,
      воспроизведение (currentTime растёт), установка + честное предупреждение, статус «установлена».
- [x] Найден и исправлен баг HTTP keep-alive (непрочитанное тело POST → 501 на следующем запросе) —
      сервер теперь «дочитывает» тело перед ответом.
- [x] `Konchelga Radio.cmd` проверен запуском (системный Python 3.10; сервер поднялся, `/api/state` ответил).

## Не проверено (честно)

- **Звучание станции в игре** — не запускали. Мост раскладывает файлы в `VODKA\custom-radios\`, но
  читает их только сторонний рантайм Custom Radio (bbc-mods), которого в VODKA сейчас нет.
- Собственный рантайм `konchelga_radio.dll` — не реализован (план в `mods/konchelga radio/runtime/README.md`).

## Следующие шаги

1. Решить, ставим ли в VODKA сторонний Custom Radio (bbc-mods) для быстрой проверки звучания наших
   станций в игре (и какую версию/откуда — только официальный релиз + SHA-256).
2. Запустить игру с установленной станцией и проверить радиоколесо (скриншот + лог).
3. Рантайм M0–M1: прототип на VISE/ViceHook SDK — чтение `g_RadioStationManager`, регистрация пустой
   станции с иконкой.
4. Поиск иконок/меток станций в texture stores и языковых таблицах; сопоставить 24 записи
   `radiostationmetadata.zmt` с 78 паками.

## Открытые вопросы к владельцу

- Ставим ли сторонний Custom Radio (bbc-mods) в VODKA, или ждём свой рантайм и пока проверяем только
  файловую часть?
- Лимит на размер музыки в git (репозиторий публичный; большие FLAC лучше не коммитить или использовать LFS)?
- Название репозитория/видимость: создан публичный `jeffreyfortnight/SIX-MOD-MASTER` (чтобы внешний ИИ
  мог открыть ссылку). Если нужен другой — переименуем.

## Окружение (кратко)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.7.7.
- Моды VODKA: `C:\unreal_project\VODKA\mods` (пока нет), `custom-radios` (пока нет).
- Python 3.13 (WorkBuddy) / 3.10 / 3.15, Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`), Pillow 13.
