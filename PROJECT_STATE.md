# Состояние проекта

Обновлено: **18.12.2026** (сессия 12).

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
      к тегу v0.7.52, файл `mods/custom-radio/src/radio.rs`): исправлены баги, найденные владельцем
      в игре 18.12.2026:
      1. машина, оставленная заведённой с радио на нашей станции, звучит на пешем ходу из точки
         выхода с затуханием по расстоянию (полная до 3 м, тишина с 25 м);
      2. выключенное в машине радио больше не «воскресает» при выходе (`foot_station` сбрасывается,
         при выходе с выключенным радио станция останавливается);
      3. на пешем ходу в наушниках «ВЫКЛЮЧИТЬ» и переход на стоковую станцию останавливают нашу станцию;
         выбор нашей станции в колесе на ходу сам включает режим наушников и не сбрасывается при посадке
         в машину.
- [x] **Сессия 5:** устранён обрыв звука сразу после выхода из заведённой машины. Причина — патч
      сессии 4 перечитывал флаг радио машины уже на пешем ходу; теперь состояние фиксируется в момент
      выхода, эмиттер после выхода не опрашивается, любая смена станции сбрасывает точку затухания,
      а 1.2 с после выхода игнорируется ложный «выкл» из `GetPlayerRadioStation`.
- [x] Патч пересобран (Rust stable MSVC, `cargo build --release --manifest-path mods/custom-radio/Cargo.toml`),
      `cargo test` — 44/44 OK; установлен в `VODKA\mods\custom_radio.dll` (SHA-256 `681bc7de…d668f`);
      предыдущая версия патча — `work/backup/custom_radio-v0.7.52-onfoot-v1.dll`, оригинал релиза —
      `work/backup/custom_radio-v0.7.52-release.dll`.
- [x] `VODKA\custom-radios\stations.ini`: `play_on_foot` оставлен в `0` (штатное значение) — с патчем
      на ходу без наушников радио идёт из машины/приёмников, наушники включаются выбором станции в колесе
      на ходу или RB + D-Pad Down.

### Нативный звук — новое направление (сессия 6)
- [x] Владелец уточнил требование: нужна **не имитация**, а нативное воспроизведение игровым аудиодвижком;
      bbc-mods с его WASAPI-плеером для этой цели не годится.
- [x] Владелец подчеркнул, что цель мода — **новые станции**, а не замена существующих станций/треков.
- [x] Установлен `vicerpf_mods.dll` v0.1.1 в `VODKA\mods` (SHA-256 `0d09b392…310ea69`).
- [x] Временный тест с заменой 20 треков Flash FM проведён инструментом и **полностью откатан**:
      в игровых архивах нашего демо нет (`good_4_u.awc` снова 169.597 с, `mods/rpf/audio.rpf` отсутствует).
      Демо-треки остаются только в нашей собственной станции `custom-radios\Konchelga FM\`.
- [x] Исследовано: `_0x20B11317` в `radiostationmetadata.zmt` = `joaat("radio_<имя>")`; метки станций
      лежат в `global.zldbmt.json` под тем же хешем; 8-байтовый `_0xC458D70E` не разрешается name list.
      `radioschedule.zmt` содержит 79–80 элементов с неразобранными ID `_0x6098A50E` — связь с станцией
      пока не найдена (главный блокер для новой станции).
- [x] Сессия 7: подготовлены `mods/konchelga radio/external-native-radio/BRIEF_FOR_EXTERNAL_AI.md` и
      `assets/` (наши Opus-демо + иконка) — задание внешнему ИИ по новой нативной станции.
- [x] Сессия 8: по прямому требованию владельца была добавлена **временная** папка `game-assets/` с
      игровыми файлами; в сессии 9 она удалена из git, локальная копия осталась в `work/konchelga-native/`.
- [x] Сессия 9: интегрирован ответ внешнего ИИ в `mods/konchelga radio/native/` (исследование, шаблоны,
      инструмент и отчёт). ИИ не смог собрать установимую станцию: нет writer'а audio-config и доказательства
      монтирования нового AWC-пака. Нами исправлен баг name64 в инструменте, self-test проходит;
      уточнены хеш иконки и ограничение Vault-проверки; запущенный analyze подтвердил 5/80 сопоставлений ID.
- [x] Сессия 10: подготовлен временный набор `game-assets-round2/` с raw-участком audio-config из `audio.rpf`,
      54 МБ carve-нутым blob'ом и экспортом графа RadioSim для второго раунда внешнего ИИ. RadioSim собран
      и запущен локально; игровая папка не изменена. Папка подлежит удалению после интеграции ответа.
- [x] Сессия 11: интегрирован второй ответ внешнего ИИ (`native/AUTHORING.md`, `AUTHORING_TEST_PLAN.md`
      с гейтами G0–G10, `konchelga.json`, `tools/native_author.py`, `tools/test_native_author.py`,
      `evidence/g0-corpus.json`, `evidence/authoring-real-base-probe.json`): append-writer графа
      audio-config (schema 86/166) и read-back. Проверено: тесты 5/5 OK; probe на реальных
      `music_common.dat86.rel` / `sounds_common.dat166.rel` (только чтение, синтетический AWC) — PASS
      read-back, все старые объекты байт-в-байт. Временный `game-assets-round2/` удалён из git.
- [x] Сессия 12: демо-станция KONCHELGA FM на двух треках владельца («Буду твоим пёсиком», «Райские
      цветы»): `native/tools/make_awc.py` собирает streamed music AWC (flags 0xFF250001) из нашего Ogg
      Opus; банки `budu_tvoim_pesikom.awc` (stream `0x1da1805c`, 196.341 с) и `rayskiye_tsvety.awc`
      (`0x177c8c51`, 138.513 с) в `native/audio/` (gitignored). Round-trip `vicerpf convert` — PCM
      совпадает. `native_author.py build`/`readback` — PASS (music +7 объектов, sounds +4). Новый пак
      `core.radiostation.konchelga_fm.rpf` (2 AWC, шаблонные записи удалены) — `verify --deep` 0 проблем.
      Мод «Konchelga FM native demo» (вариант A: rebuilt `music_common`/`sounds_common` + новый пак, без
      packlist) установлен в `VODKA\mods`: `VODKA\mods\rpf\audio.rpf` 28.55 ГБ, `verify` 0 проблем,
      config и пак в архиве совпадают с нашими. Подготовлен вариант B (+строка в `config/packlist_rel.txt`),
      `mod check` 0 ошибок, не установлен. Найдено: стоковые радио-банки есть в BankSizes.

## Не проверено (честно)

- Запуск игры с пересобранным `audio.rpf` и новым паком (негативный контроль A гейта G6) **не выполнялся**:
  не доказано, что игра открывает новый пак, видит станцию в радиоколесе и играет её нативно.
  Заменять существующие станции/треки больше не планируется.
- G4 (сверка стоковых станций вторым читателем), G7 (BankSizes: стоковые радио-банки в таблице есть,
  наши — нет), G8 (радиоколесо/метка/иконка), G9 (воспроизведение), G10 (снятие/повторяемость) не выполнены.
- Пересобранный патч bbc-mods (сессия 5) в игре проверен владельцем: затухание есть, но звук воспринимается
  как «в голове» — это доказало, что WASAPI-плеер не даёт нативного звучания. Патч остаётся временным
  обходом для bbc-mods, не финальным трактом.
- Собственный рантайм `konchelga_radio.dll` — не реализован (план в `mods/konchelga radio/runtime/README.md`).

## Следующие шаги

1. Владельцу запустить игру с установленным модом (вариант A): проверить, что игра стартует, затем посмотреть
   `vicerpf --layer vodka mod reads` / `VODKA\mods\vicerpf_mods.log` — читает ли игра пересобранный
   `audio.rpf` и открывает ли новый пак (G6, негативный контроль A).
2. Если пак не открывается — установить вариант B (добавлена строка `Core.RadioStation.konchelga_fm` в
   `config/packlist_rel.txt`) и повторить проверку логов (G6, положительный опыт B).
3. G7: добавить записи BankSizes для новых банков (по образцу стоковых радио-банков в
   `core.metadata.rpf/85428c98e5b4a8a6`) и проверить чтение банков.
4. G8: запись в `radiostationmetadata.zmt` (шаблон `native/templates/radiostationmetadata.zmt.patch.json`),
   метка `KONCHELGA FM` в `global.zldbmt.json`, иконка `radio_konchelga_fm` в `ttdb_ui.ttpf`; затем G9 —
   нативное воспроизведение в игре.
5. Встроенные модули `bbc_mods.dll` (Undress/Wardrobe/Character Swap) можно отключить в `mods.ini`;
   на финальном нативном тракте bbc-mods уже не нужен.

## Открытые вопросы к владельцу

- Нужна ли иконка станции сразу или сначала достаточно текстовой метки с временной иконкой?
- NVIDIA Overlay (Alt+F1) в игре не работает (оверлей в desktop-режиме, к `vodka.exe` не цепляется);
  альтернативы: Win+PrtScn, Win+Alt+PrtScn (Game Bar), фоторежим VODKA, OBS.

## Окружение (кратко)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.7.7.
- В VODKA: Custom Radio runtime (bbc-mods v0.7.52) с **нашим патчем** `custom_radio.dll`; станции
  «Konchelga FM» и «POSHLAYA MOLLY» в `custom-radios\`; `stations.ini`: `play_on_foot = 0`.
- В `VODKA\mods`: загрузчик `vicerpf_mods.dll` v0.1.1 и установленный мод «Konchelga FM native demo»
  v0.1.0 (вариант A) — пересобранный `VODKA\mods\rpf\audio.rpf` (28.55 ГБ) с нашими config-ресурсами
  и новым паком `sfx/core.radiostation.konchelga_fm.rpf`. Снятие: `vicerpf --exe <exe> --layer vodka
  mod uninstall C:\unreal_project\jeff_alpha_project "Konchelga FM native demo" --mods C:\unreal_project\VODKA\mods`.
- Рабочие сборки/исходники: `work/konchelga-native/` (`demo/opus`, `demo-mod`, `demo-mod-b`, `build`,
  `newpack`), `work/tools-src/mkpack` (Rust-хелпер на `vicerpf-core` для сборки нового пака).
- Python 3.13 (WorkBuddy) / 3.10 (системный, с PIL 11.3), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`),
  Rust 1.98 (stable MSVC).
