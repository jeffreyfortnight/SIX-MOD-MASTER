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
  - `C:\unreal_project\VODKA\bbc_mods.dll` (2 257 920 Б) — хост Mod Settings;
  - `C:\unreal_project\VODKA\mods\custom_radio.dll` (5 123 584 Б) — плагин Custom Radio;
  - `C:\unreal_project\VODKA\mods.ini` — создан: `custom_radio.on = 1` (другие модули bbc-mods не ставились);
  - `C:\unreal_project\VODKA\custom-radios\` — доки bbc-mods + папка станции.
- **Станция «Konchelga FM»**: `C:\unreal_project\VODKA\custom-radios\Konchelga FM\` —
  `01 - Konchelga Studio - Neon Drift (demo).ogg`, `02 - Konchelga Studio - Midnight Coast (demo).ogg`,
  `icon.png` (собрана из `mods\konchelga radio\packs\konchelga-fm\`).
- **В игре ещё не запускалось**: загрузка рантайма VODKA и появление станции в радиоколесе не проверены.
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
