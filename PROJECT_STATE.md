# Состояние проекта

Обновлено: **18.12.2026** (сессия 3).

## Сделано и проверено

### Репозиторий и документация
- [x] Репозиторий опубликован: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (публичный, ветка `main`).
- [x] Структура монорепозитория: `docs/`, `tools/`, `mods/`, `work/` (gitignored).
- [x] Правила: игра только для чтения; файлы игры не коммитим; рабочие ассеты пушим временно и вычищаем
      после интеграции; в git не пушим чужую музыку/обложки из паков (`.gitignore`: аудио и иконки паков,
      кроме нашей стартовой `konchelga-fm`).
- [x] `README.md`, `AI_CONTEXT.md` (EN), `PROJECT_STATE.md`, `CHANGELOG.md`, `docs/TOOLS.md`,
      `docs/GAME_ENVIRONMENT.md`, `docs/MODDING_NOTES.md`, `docs/RADIO_RESEARCH.md`, `docs/ROADMAP.md`.
- [x] `tools/fetch-tools.ps1` (vicerpf v0.4.0, SHA-256), `tools/install-bbc-runtime.ps1` (bbc-mods v0.7.52,
      только плагин `custom_radio`, SHA-256 по `catalog.json`, `-DryRun`, `-Uninstall`).
- [x] Индекс имён vicerpf построен (1 255 039 записей, 95.3 % с именами).

### Konchelga Radio (`mods/konchelga radio/`)
- [x] Студия: Python stdlib HTTP + UI v2 (интегрирована 18.12.2026 из `new-chat.zip` внешнего ИИ):
      шаги Оформление → Плейлист → Сборка и игра, поиск станций/треков, панель готовности, автосохранение,
      очередь загрузки с отменой, плеер, горячие клавиши, демо-режим. Дубли убраны (одна кнопка
      «Новая станция»; при пустом списке скрыта — CTA только форма пустого состояния).
- [x] Автотесты API: `studio/tests/test_api.py` — 13/13 OK (Python 3.13 и 3.10).
- [x] Браузерный сквозной тест UI v2 (Edge headless + CDP) — 29/29 PASS, 0 ошибок консоли; демо-режим
      проверен отдельно.
- [x] Стартовая `packs/konchelga-fm/`: иконка + 2 наших синтезированных демо-трека (Neon Drift, Midnight
      Coast); собрана и установлена в `VODKA\custom-radios\Konchelga FM\`.
- [x] `packs/poshlaya-molly/` (станция владельца): 2 трека (Райские цветы, Буду твоим пёсиком) + иконка;
      **собрана и установлена** в `VODKA\custom-radios\POSHLAYA MOLLY\` (2 OGG + `icon.png`).
      Дубликаты исходных mp3 без префикса (точные копии) убраны из пака в `work/duplicates/`.
      Сама музыка и обложка в публичный git не пушатся (`.gitignore`), в git — только `station.json`.
- [x] **Первый запуск в игре (18.12.2026, 01:37–01:44) — рантайм работает:**
      `bbc-loader.log` — загружены `bbc_mods.dll` и `mods\custom_radio.dll` (v0.2.6);
      `custom-radio.log` — иконка `Konchelga FM` загружена, зарегистрировано 2 нативных станции,
      выбор станции в колесе, `now playing [Konchelga Studio - Neon Drift (demo)]`;
      на скриншоте владельца в радиоколесе «РАДИО ПО ЗАПРОСУ» есть **KONCHELGA FM** с нашей иконкой.
- [x] **Причина тишины найдена:** игрок был пешком, а `play_on_foot = 0` по умолчанию (в логе для Spotify:
      `playing while it must be paused (radio off / on foot)`; в исходнике `radio.rs` звук на пешем ходу
      идёт только при `play_on_foot`). В `VODKA\custom-radios\stations.ini` выставлено `play_on_foot = 1`
      (Headphones mode). В машине радио играет и при `0`.
- [x] Выяснено, что `bbc_mods.dll` — хост со встроенными модулями (даже если установлен только
      `custom_radio.dll`): Undress / Character Swap / Wardrobe (вкл), Classic Mode (выкл), First Person
      (выкл), VISF / Intimacy (выкл, без паков), пункт Mod Settings в меню паузы. Отключаются в `mods.ini`.

## Не проверено (честно)

- Звук станций **в машине** после включения `play_on_foot = 1` (и вторая станция POSHLAYA MOLLY) — ещё не
  прослушаны в игре; следующий запуск должен это показать.
- Собственный рантайм `konchelga_radio.dll` — не реализован (план в `mods/konchelga radio/runtime/README.md`).

## Следующие шаги

1. Запустить игру, сесть в машину, выбрать KONCHELGA FM и POSHLAYA MOLLY — проверить звук (или пешком с
   `play_on_foot = 1` / RB + D-Pad Down).
2. Если звука нет и в машине — смотреть `VODKA\logs\custom-radio.log` (нет ли ошибок декодера/вывода),
   проверить `custom-radios\radio-output.txt`, громкость в Mod Settings → Custom Radio.
3. Решить, оставлять ли встроенные модули `bbc_mods.dll` (Undress/Wardrobe/Character Swap включены) или
   отключить в `mods.ini` (`undress.on = 0`).
4. Рантайм M0–M1: прототип на VISE/ViceHook SDK — чтение `g_RadioStationManager`, регистрация пустой
   станции с иконкой.

## Открытые вопросы к владельцу

- Результат теста звука в машине (и пешком).
- Нужно ли выкладывать музыку владельца (Пошлая Молли) в публичный репозиторий? Сейчас нет (авторские
  права, риск DMCA); в git только метаданные `station.json`.
- NVIDIA Overlay (Alt+F1) в игре не работает: по логам NVIDIA оверлей сидит в режиме захвата рабочего стола
  (`Starting DT`, `fullscreen check: 0 0 0 0 0`) и не подключается к игре внутри `vodka.exe`. Рабочие
  варианты: Win+PrtScn, Win+Alt+PrtScn (Game Bar), фоторежим VODKA (PNG в `screenshots`), OBS.

## Окружение (кратко)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.7.7.
- В VODKA установлены: Custom Radio runtime (bbc-mods v0.7.52) + станции «Konchelga FM», «POSHLAYA MOLLY».
- Python 3.13 (WorkBuddy) / 3.10 (системный, с PIL 11.3), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`).
