# Инструменты для GTA VI — каталог (проверено 2026-12-17)

Данные сверены через GitHub API и README проектов 17.12.2026. Звёзды и версии меняются — при
использовании проверяйте свежий релиз и SHA-256. Полный список сообщества:
[awesome-gta6-reverse-engineering](https://github.com/Ahmet-Dedeler/awesome-gta6-reverse-engineering) (1245★).

## Коротко: что брать под задачу

| Задача | Инструмент | Почему |
|---|---|---|
| Разобрать RPF9, достать/заменить файл, собрать мод-архив | **vicerpf** v0.4.0 | GUI + CLI + Rust/Python-библиотека + MCP; читает и **пишет** RPF9, есть загрузчик `vicerpf_mods.dll` |
| Быстро посмотреть архив, видео Bink, аудио, карту | **PercyStar** v1.8.0 | Скоростной просмотрщик RPF9, AWC-плеер, мировая карта |
| 3D-модели, персонажи, карта, анимации → glTF/Blender | **SixNG** v0.50.3 | Лучший экспорт моделей/текстур (включая BCPack), риг, анимации, стриминг карты |
| Радио: каталог станций, плейлисты, исследование аудио-конфигов | **gta6-explorer** (`gta6x`) | Единственный инструмент с экспортом радио-библиотек и разбором audio-config |
| Свой мод в игре: загрузчик плагинов/скриптов | **VISE** v0.7.1 / **ViceHook** v0.14.0 | Оба работают под VODKA; VISE — C++/Luau + UI-кит, ViceHook — `.asi` + Lua 5.4 |
| Свой мод как набор данных (текстуры/звуки/текст/карты) | **vicerpf mod** + `vicerpf_mods.dll` v0.1.1 | Пересборка архивов без изменения установки игры; у нас загрузчик установлен в `VODKA\mods` 18.12.2026 (SHA-256 `0d09b392…310ea69`) |
| Запуск игры | **VODKA** 0.9.0-rc.1 (у нас) | Наш текущий слой + лаунчер |

---

## 1. Архивы RPF9 и просмотр ассетов

| Проект | Версия (дата) | Лицензия | ★ | Что умеет | Ограничения |
|---|---|---|---|---|---|
| [vicerpf](https://github.com/0x000NULL/vicerpf) | v0.4.0 (17.12) | MIT | 22 | GUI «в стиле OpenIV» + CLI + Rust crate + Python wheel + MCP-сервер. Расшифровка таблиц (ключи из своего `game_scarlett_master.exe`), `ls/cat/extract/find/search/grep/diff/replace/add/repack/verify`. Конвертация: PSIN/RBF0→XML, текстовые таблицы→JSON, текстуры→PNG/DDS, AWC→Ogg Opus/WAV, модели→glTF. Моды: `mod pack/install/check/list/uninstall/zip/live`, `.patch.json`. | Протестирован только на Xbox Series 1.0.2.1; пересобранные архивы игра берёт только через мод-загрузчик; модели только на экспорт |
| [SixNG](https://github.com/holdmysocks/SixNG) | v0.50.3 (17.12) | GPL-3.0 | 203 | Извлекатель ассетов (CLI + GUI): индекс RPF9, поиск, модели→glTF, текстуры BC1–BC7 (в т.ч. BCPack), стриминг карты, ригованные персонажи, анимации в GLB, физика ткани/волос. | Только извлечение (не пишет в игру); индекс `levels.rpf` строится ~3 мин |
| [PercyStar](https://github.com/rpatty-dev/PercyStar) | v1.8.0 (07.12) | не указана | 134 | Быстрый RPF9-просмотрщик: Bink2-видео, ADAT Opus, мировая карта, 3D-стриминг, AWC-плеер, PSIN XML, конфиги машин, CLI-сборка карты в GLB/PNG. | Лицензия не указана (осторожно с переиспользованием кода) |
| [Percy6Stars](https://github.com/Ahmet-Dedeler/Percy6Stars) | v1.14.1 | не указана | 53 | Кроссплатформенный форк PercyStar (macOS/Linux). | — |
| [gta6-explorer](https://github.com/HolyRoses/gta6-explorer) (`gta6x`) | без релизов (16.12) | MIT | 28 | Python-only (stdlib), read-only: RPF9, текстуры, AWC, **радио-библиотеки и плейлисты**, PSIN-схемы, шейдеры, анимации, каталоги/HTML-браузер. | Запуск из git, только чтение |
| [rpf9-explorer](https://github.com/breadbbbb/rpf9-explorer) | v1.4 | не указана | 126 | C#-браузер архивов: превью моделей/текстур/аудио/видео, экспорт. | Лицензия не указана |
| [OpenVI](https://github.com/TheoBIET/OpenVI) | v0.31.0 | GPL-3.0 | 101 | Tauri-проводник на `sixng-core`/`bcpack-rs`, 3D-вьюер мира, редактор аутфитов. | Ранняя разработка |
| [6stars](https://github.com/meetox80/6stars) / [HussNuss/6stars](https://github.com/HussNuss/6stars) | — | нет | 47 / 7 | Движок просмотра мира прямо из RPF9 (macOS Metal; форк с D3D12). | Без лицензии, эксперимент |
| [6to5m](https://github.com/DesignWithTommy/6to5m) | — | GPL-3.0 | 24 | Конвертер GTA VI → GTA V / FiveM (карта, машины, оружие, педы), CLI + MCP. | Только конвертация |

## 2. Аудио и радио

| Инструмент | Что даёт | Проверенные факты |
|---|---|---|
| **vicerpf** `convert`/`mod` | AWC → Ogg Opus (PCM → WAV); замена аудио-потоков; добавление нового звука в pack | Музыкальные потоки (радио-песни, стемы) принимают `.opus`; замена WAV → Opus 48 кГц; новый звук `new_<name>.<ext>` только в streamed-паках; новый звук заиграет, только если метаданные звука его называют |
| **gta6-explorer** `radio`/`awc`/`music` | Экспорт радиостанций и плейлистов (M3U8, CUE, главы), каталог песен/станций, просмотр audio-config и TRACKID | `python3 -m gta6x radio --list`; `--config-links` привязывает записи конфига к банкам; «station membership» официально не подтверждён |
| **OpenRAGE** | AWC: воспроизведение, экспорт Ogg Opus, замена из WAV; **read-only инспектор/плеер RPF9** — независимая проверка AWC/metadata | Модуль `or-media` — AGPL-3.0-only. Проверено в сессии 104 (v0.9.0): наш банк (контейнерный ключ `0x4309E344`, wave `0xD7082B91`, хост-пак `core.radiostation.flash_fm`) декодирован целиком — 196.341 с / 0 обрывов, RMS совпадает с исходными opus (9 блоков 48 кГц), метаданные `sounds_common`/`BankSizes` согласованы → дефекта данных нет (D58). Статусы — `mods/konchelga_radio/evidence/run52/RE/AWC_VALIDATION.md`, `run50/OPENRAGE_CHECK.md`; игровые данные в git не коммитить |

## 3. Рантаймы (слои Xbox → Windows) и лаунчеры

| Проект | Версия | Лицензия | ★ | Заметки |
|---|---|---|---|---|
| [VODKA](https://github.com/skuza-oss/vodka) | v0.7.7 (17.12) | GPL-3.0 | 13 216 | **Наш слой.** Форк `larp`: D3D12-трансляция, DLSS/FSR/FG, лаунчер, папка `mods` рядом с `vodka.exe`, секция VISE, `LARP_MODS_DIR` |
| [ProjectReCity](https://github.com/pixl27/ProjectReCity) | — | GPL-3.0 | 280 | Статическая рекомпиляция Xbox-сборки под Windows |
| VIctory и форки (VIctory-NVIDIA и др.), darner | — | — | — | Другие слои; большинство инструментов (vicerpf, ViceHook, VISE) работают и под ними |
| [Classy](https://github.com/Keel62155/Classy) / [ViceLauncher](https://github.com/LuckyHead11/ViceLauncher) / [SixM](https://github.com/PlaySixM/launcher) | — | GPL-3.0 / Apache-2.0 / MPL-2.0 | 498 / 349 / 329 | Альтернативные лаунчеры; мы используем VODKA Launcher |

## 4. Скрипт-хуки и фреймворки модов

| Проект | Версия | Лицензия | ★ | Что даёт |
|---|---|---|---|---|
| [VISE](https://github.com/letilav0/VISE) | v0.7.1 (17.12) | MIT | 326 | VI Script Extender: `.asi` C/C++ плагины и Luau-скрипты с горячей перезагрузкой, 6 829 проверенных нативов 1.0.2.1, UI-кит, Phone App API, DX12-оверлей, встроенный трейнер. Работает под larp, VODKA, ReVIctory, Darner |
| [ViceHook](https://github.com/0x000NULL/vicehook) | v0.14.0 (17.12) | MIT | 117 | ScriptHookV-стиль: загрузчик `.asi`, Lua 5.4 моды, ViceMenu (F4), нативная консоль, трейсер вызовов, SDK спавна. `install.bat` сам находит папки модов слоёв |
| [Keystone](https://github.com/dazacode/keystone) | v0.2.0 | Apache-2.0 | 3 | Единый `mods`-фреймворк с `mod.json` для ScriptHook VI и нативных DLL/ASI |
| [VIper](https://github.com/viper-community/viper) | v0.3.12 | GPL-3.0 | 61 | Rust-фреймворк + менеджер модов |
| [Kerosene](https://github.com/ACDevkit/Kerosene) | v0.13.1-alpha | MIT | 735 | Открытый трейнер на ViceHook (спавн, оружие, транспорт) |
| [Menyoo DX12](https://github.com/joeplenty/menyoo-dx12) | v4.3.1 | MIT | 511 | Трейнер/оверлей + кооп |
| [Modmee Character Editor](https://github.com/Modmee/modmee-character-editor) | v0.38.5 | GPL-3.0 | 179 | Пример VISE-мода: редактор персонажа в игре |
| [VI-Emotes](https://github.com/skicarver522/VI-Emotes) | — | — | 251 | Пример VISE-мода: колесо эмоций |

## 5. Сохранения

- [gta6-save-editor](https://github.com/0x000NULL/gta6-save-editor) (MIT) — браузерный редактор сейвов истории.
- [save-garage](https://github.com/NotHGM/save-garage) (GPL-3.0, 743★) — редактор сейвов PS5/PC.

## 6. Осторожно

- В README vicerpf прямо предупреждает: рядом с настоящими инструментами появляются репозитории-подделки
  с именами **OpenIV** и «PC port», которые ведут на установщики. Не запускать.
- Скачиваем только релизы с официальных GitHub-страниц (или зеркал, указанных автором) и сверяем SHA-256.
- `.dll`/`.asi`-моды получают полный доступ к ПК — ставим только проверенные.

## 7. Как мы храним инструменты

Бинарники в git не коммитим. `tools/fetch-tools.ps1` скачивает нужную версию в `tools/bin/<tool>/`
(папка в `.gitignore`). Сейчас скрипт умеет ставить **vicerpf v0.4.0** (Windows x64) с проверкой SHA-256.

**Наш патченный vicerpf** (`work/vicerpf-src/target/release/vicerpf.exe`, патч
`mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch`): поддерживает `.patch.json` и
сортировку TOC при пересборке архивов. Полезные команды для прогонов:
`mod install <game> <staging> --mods <mods> --layer vodka`, `mod list --mods <mods> --layer vodka`,
`mod check`, `mod reads <game> --mods <mods> --layer vodka` (какие изменённые записи реально читала
игра в последнем запуске, по логу загрузчика), `verify --deep <archive>`.
