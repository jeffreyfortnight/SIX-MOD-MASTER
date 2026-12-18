# Состояние проекта

Обновлено: **18.12.2026** (сессия 4).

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
      шаги Оформление → Плейлист → Сборка и игра, поиск, готовность, автосохранение, очередь загрузки,
      плеер, горячие клавиши, демо-режим. Дубли убраны (одна кнопка «Новая станция»).
- [x] Автотесты API: `studio/tests/test_api.py` — 13/13 OK; браузерный e2e UI v2 — 29/29 PASS.
- [x] Станции: `konchelga-fm` (наша иконка + 2 синтезированных демо-трека) и `poshlaya-molly`
      (2 трека владельца + иконка; музыка/обложка в git не пушатся) — обе собраны и установлены в
      `VODKA\custom-radios\` (2 OGG + `icon.png`).
- [x] Рантайм Custom Radio (bbc-mods v0.7.52, только плагин `custom_radio.dll` v0.2.6) установлен в VODKA;
      проверен в игре 18.12.2026: загружается, станции в радиоколесе с иконками и названиями, музыка играет
      в машине (подтверждено владельцем).
- [x] **Патч плагина Custom Radio** (`runtime/patches/bbc-custom-radio-onfoot.patch`, GPL-3.0-or-later,
      к тегу v0.7.52, файл `mods/custom-radio/src/radio.rs`): исправлены три бага, найденные владельцем
      в игре 18.12.2026:
      1. машина, оставленная заведённой с радио на нашей станции, теперь звучит на пешем ходу из точки
         выхода с затуханием по расстоянию (раньше при `play_on_foot=1` радио звучало «в голове»);
      2. выключенное в машине радио больше не «воскресает» при выходе (`foot_station` сбрасывается,
         при выходе с выключенным радио станция останавливается);
      3. на пешем ходу в наушниках «ВЫКЛЮЧИТЬ» и переход на стоковую станцию останавливают нашу станцию;
         выбор нашей станции в колесе на ходу сам включает режим наушников и не сбрасывается при посадке
         в машину.
- [x] Патч собран (Rust stable MSVC, `cargo build --release --manifest-path mods/custom-radio/Cargo.toml`),
      `cargo test` — 44/44 OK; установлен в `VODKA\mods\custom_radio.dll` (SHA-256 `655e9dbc…3bd8e8`);
      оригинал релиза сохранён в `work/backup/custom_radio-v0.7.52-release.dll`.
- [x] `VODKA\custom-radios\stations.ini`: `play_on_foot` возвращён в `0` (штатное значение) — с патчем
      на ходу без наушников радио идёт из машины/приёмников, наушники включаются выбором станции в колесе
      на ходу или RB + D-Pad Down.

## Не проверено (честно)

- **Патч плагина в игре ещё не проверялся** — собран, юнит-тесты проходят; нужен запуск игры владельцем
  (сценарии 1–3 из его сообщения).
- Собственный рантайм `konchelga_radio.dll` — не реализован (план в `mods/konchelga radio/runtime/README.md`).

## Следующие шаги

1. Владельцу: запустить игру и проверить три сценария (выход из заведённой машины; выключение радио в
   машине и выход; наушники на ходу — вкл/выкл/стоковая станция). Если что-то не так — `custom-radio.log`.
2. Если патч работает — отметить в `runtime/README.md` и `patches/README.md` как проверенный в игре.
3. Решить, оставлять ли встроенные модули `bbc_mods.dll` (Undress/Wardrobe/Character Swap включены) или
   отключить в `mods.ini` (`undress.on = 0`).
4. Рантайм M0–M1: прототип на VISE/ViceHook SDK — чтение `g_RadioStationManager`, регистрация пустой
   станции с иконкой.

## Открытые вопросы к владельцу

- Результат проверки патча в игре (три сценария).
- NVIDIA Overlay (Alt+F1) в игре не работает (оверлей в desktop-режиме, к `vodka.exe` не цепляется);
  альтернативы: Win+PrtScn, Win+Alt+PrtScn (Game Bar), фоторежим VODKA, OBS.

## Окружение (кратко)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.7.7.
- В VODKA: Custom Radio runtime (bbc-mods v0.7.52) с **нашим патчем** `custom_radio.dll`; станции
  «Konchelga FM» и «POSHLAYA MOLLY» в `custom-radios\`; `stations.ini`: `play_on_foot = 0`.
- Python 3.13 (WorkBuddy) / 3.10 (системный, с PIL 11.3), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`),
  Rust 1.98 (stable MSVC).
