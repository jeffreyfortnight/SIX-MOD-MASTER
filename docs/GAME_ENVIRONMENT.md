# Игровое окружение

Проверено 17.12.2026 на машине владельца.

## Игра

- Папка: `C:\unreal_project\jeff_alpha_project` — **только чтение**, ничего не создаём и не меняем.
- Сборка: GTA VI, **Xbox Series, build 1.0.2.1** (кодовое имя платформы Scarlett, движок RAGE 9, архивы **RPF9**).
- Исполняемый файл: `game_scarlett_master.exe` (120 МБ), `MicrosoftGame.Config`, `appxmanifest.xml`, GDK-библиотеки Xbox (`Bink2Scarlett.dll`, `XCurl.dll`, `XboxBvhBuilder.dll`, `libHttpClient.GDK.dll`, `amd_fidelityfx_*`), `gameos.xvd`.

### Архивы (RPF9)

| Файл | Размер | Назначение |
|---|---|---|
| `audio.rpf` | 27 ГБ | 103 вложенных `.rpf` с аудио-паками (музыка, SFX, радио) |
| `levels.rpf` | 71 ГБ | мир, модели, карты, вложенные архивы |
| `movies.rpf` | 8.3 ГБ | Bink-видео |
| `navmeshes.rpf` | 6.3 ГБ | навигационные сетки |
| `packs.rpf` | 4.5 ГБ | паки контента |
| `anim.rpf` | 4.2 ГБ | анимации |
| `data.rpf` | 460 МБ | данные, текстовые таблицы (`american_final.rpf` и др.) |
| `shaders.rpf` | 393 МБ | шейдеры |
| `textures.rpf` | 184 МБ | текстуры (в т.ч. UI, `pausemenu_textures.ztd`) |
| `common.rpf` | 6.4 МБ | общие данные (`data/version.txt` и др.) |
| `script.rpf` | 4.2 МБ | скрипты |
| `appdata0.rpf` | 9 КБ | служебный |

### Папки

- `pack/` (~30 ГБ): `core_bvh4`, `core_licenses`, `core_restofworld`, `core_restofworld001`, `shared_minigame000`, `shared_minigame000_bvh4`, `story000`, `story000_bvh4`, `story000_restofworld`.
- `data/` (~57 ГБ): `ttdb/` — texture stores (`.ttpf`), откуда игра рисует многие текстуры (в т.ч. UI).
- `bindings.ini` — раскладка управления, которую использует слой.

## Лаунчер и слой

- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe` (GUI, WebView2).
- Слой: `C:\unreal_project\VODKA\vodka.exe` — **VODKA v0.7.7** (GPL-3.0, форк `larp`, автор skuza): трансляция Xbox-сборки на Windows/D3D12, DLSS/FSR/генерация кадров.
- Портативный режим: рядом лежит `vodka-portable.txt`.
- Конфиг лаунчера: `C:\unreal_project\VODKA\launcher-config.json` (`paths.gameDir` = `C:\unreal_project\jeff_alpha_project`, `paths.larpExe` = `...\vodka.exe`).
- Лог: `C:\unreal_project\VODKA\logs\launcher.log`.
- Данные рантайма: `%LOCALAPPDATA%\app.skuza.vodka` (сейчас только `instance/*.lock`).
- **Лаунчеры и слои обновляются и могут меняться** (VODKA, larp, VIctory и форки, darner, ReCity). Пути и версии — конфигурация, а не константы.

### Куда ставятся моды

| Что | Куда | Источник |
|---|---|---|
| Нативные моды VODKA (`.dll`, `.asi`) | `C:\unreal_project\VODKA\mods` (папка рядом с `vodka.exe`; создать, если нет) | README VODKA, раздел Mods |
| Доп. папка модов | переменная `LARP_MODS_DIR` | README VODKA |
| Моды vicerpf (`vicerpf_mods.dll`) | `--layer vodka` + `--mods <папка>` (по умолчанию VODKA берёт `LARP_MODS_DIR`, иначе папку рядом с `vodka.exe`) | vicerpf docs/REFERENCE.md |
| VISE | своя секция в лаунчере VODKA (лоадер, плагины, скрипты) | README VODKA |
| Custom Radio (bbc-mods) | `C:\unreal_project\VODKA\custom-radios\` (папки станций + `stations.ini`) | README bbc-mods |
| Наш `konchelga radio` (мост) | туда же: `C:\unreal_project\VODKA\custom-radios\<Станция>\` | этот репозиторий |

### Что сейчас установлено в VODKA (18.12.2026)

- **Custom Radio runtime** (сторонний мод bbc-mods v0.7.52, GPL-3.0, установлен `tools/install-bbc-runtime.ps1`,
  SHA-256 сверен с `catalog.json` релиза):
  - `C:\unreal_project\VODKA\xinput1_4.dll` (145 408 Б) — универсальный загрузчик DLL;
  - `C:\unreal_project\VODKA\bbc_mods.dll` (2 257 920 Б) — хост Mod Settings и встроенных модулей;
  - `C:\unreal_project\VODKA\mods\custom_radio.dll` (5 106 176 Б) — плагин Custom Radio (v0.2.6), **наш патч**
    от 18.12.2026, сессия 5 (SHA-256 `681bc7de…d668f`); оригинал релиза v0.7.52 (`9a077721…672362`) — в
    `work\backup\custom_radio-v0.7.52-release.dll`, предыдущая версия патча — в
    `work\backup\custom_radio-v0.7.52-onfoot-v1.dll`. Патч и сборка — `mods\konchelga radio\runtime\patches\`;
  - `C:\unreal_project\VODKA\mods.ini` — `custom_radio.on = 1`;
  - `C:\unreal_project\VODKA\custom-radios\` — `stations.ini` (создан модом при первом запуске;
    `play_on_foot = 0` — штатное значение), доки bbc-mods, пустая папка-пример `My Custom Station`,
    папки станций.
  - Мод при первом запуске создал также `VODKA\character-swap.ini`, `VODKA\intimacy-keys.ini` и логи
    `VODKA\logs\bbc-loader.log`, `bbc-mods.log`, `custom-radio.log`, `character-swap.log`, `undress-log.txt`.
- **Станции в `custom-radios\`**:
  - `Konchelga FM\` — 2 наших демо-трека (OGG) + `icon.png`;
  - `POSHLAYA MOLLY\` — 2 трека (OGG, собранные из `packs\poshlaya-molly\*.mp3`) + `icon.png`.
- **Проверено в игре 18.12.2026 (запуск 01:37–01:44):**
  - `bbc-loader.log`: загружены `bbc_mods.dll` и `mods\custom_radio.dll`;
  - `custom-radio.log`: иконка `Konchelga FM` загружена, зарегистрировано 2 нативных станции, выбор станции
    в колесе, `now playing [Konchelga Studio - Neon Drift (demo)]`;
  - на скриншоте владельца: в радиоколесе «РАДИО ПО ЗАПРОСУ» есть **KONCHELGA FM** с нашей иконкой.
  - **Звука не было, потому что игрок был пешком** (`play_on_foot = 0` по умолчанию; в логе для Spotify:
    `playing while it must be paused (radio off / on foot)`). В машине радио играет; с нашим патчом при
    выходе из заведённой машины звук продолжается из точки выхода и затухает с расстоянием.
    `play_on_foot = 0` оставлено штатным; Headphones mode включается в колесе на пешем ходу.
- **Побочные модули `bbc_mods.dll`** (он грузит их сам, даже если установлен только `custom_radio.dll`):
  Undress / Character Swap / Wardrobe (`undress: on = true`), Classic Mode (выключен), First Person
  (выключен), VISF/Intimacy (выключен, без паков). Отключаются в `mods.ini` (например, `undress.on = 0`).
- Снять DLL рантайма (станции останутся): `tools\install-bbc-runtime.ps1 -Uninstall`.

## Полезные команды

```powershell
# посмотреть архив (нужен vicerpf в tools\bin, см. tools\fetch-tools.ps1)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe info C:\unreal_project\jeff_alpha_project\audio.rpf

# список имён (строится один раз, ~8 минут по всей игре; результат — names.txt в data-папке vicerpf)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe names build C:\unreal_project\jeff_alpha_project

# что-то достать — только в work\ (в git не попадёт)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe extract C:\unreal_project\jeff_alpha_project\common.rpf -p data/version.txt -o work\extract
```
