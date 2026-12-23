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
- Слой: `C:\unreal_project\VODKA\vodka.exe` — **VODKA 0.9.0-rc.1** (GPL-3.0, форк `larp`, автор skuza; обновилась в ходе прогона 34): трансляция Xbox-сборки на Windows/D3D12, DLSS/FSR/генерация кадров.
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
| VISE | плагины `.asi` в `C:\unreal_project\VODKA\plugins\`; свои секции в лаунчере VODKA (лоадер, плагины, скрипты) | README VODKA |

### Что сейчас установлено в VODKA (23.12.2026, сессия 104: run 52 READY)

- **VISE v0.8.0** (платформа модов): `C:\unreal_project\VODKA\vise_core.dll`, `ViceHook.dll`, прокси
  `xinput1_4.dll` (VISE). Трейсер выключен (`vise.ini`: `[tracer] enabled=false`), опциональные
  плагины — в `plugins\.disabled`.
- **Наши read-only плагины VISE** — `konchelga_runtime_hooks.asi` **v0.12.0** (`44783a5d…df3a`,
  **22 хука**, включая `detour20 voice_start FUN_14007fc70` + бридж `Local\KonchelgaVoiceBridge.v1`
  и `detour21 v_writer FUN_140035c50` + бридж `Local\KonchelgaVWriterBridge.v1`)
  и `konchelga_c208_hook.asi` v0.1.0 (`68cb67ce…`, конструкторы class-208 `0x11746D0`/`0x807D40`).
  Для run54 оба **активны** в `VODKA\plugins`.
- **vicerpf mod loader** `C:\unreal_project\VODKA\mods\vicerpf_mods.dll` v0.1.1 (`0d09b392…`, active)
  и read-only probe `C:\unreal_project\VODKA\mods\konchelga_probe.dll` — **v0.40.0** (`c7b3ec42…44ef`,
  33/33 Rust-тестов), активна для run54; исходник/сборка — `mods/konchelga_radio/probe/` и
  `work/probe/konchelga_probe_v0.40.0.dll`.
- **Наш нативный мод** «Konchelga FM native demo» **v0.40.0** (21 файл) в
  `VODKA\mods\vicerpf\packages\` и развёрнутые архивы `VODKA\mods\rpf\{audio.rpf, data.rpf,
  data\ttdb\ui\ttdb_ui.ttpf}`; для run54 установлен стейджинг **dbg-TL1** (`audio.rpf` SHA
  `c7d21510…5d19`: в нашем TL только наш трек, сток не тронут; `vicerpf mod list` → `0.40.0`;
  исходный `work/session92/staging-v0.40.0` не менялся).
- **Старые не нативные компоненты удалены** 18.12.2026 по требованию владельца: сторонний рантайм
  Custom Radio (bbc-mods), `custom-radios\`, `mods.ini`, WASAPI-плеер и студия пакетов. В репозитории
  и VODKA их больше нет; путь только нативный (аудиодвижок игры).

## Полезные команды

```powershell
# посмотреть архив (нужен vicerpf в tools\bin, см. tools\fetch-tools.ps1)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe info C:\unreal_project\jeff_alpha_project\audio.rpf

# список имён (строится один раз, ~8 минут по всей игре; результат — names.txt в data-папке vicerpf)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe names build C:\unreal_project\jeff_alpha_project

# что-то достать — только в work\ (в git не попадёт)
tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe extract C:\unreal_project\jeff_alpha_project\common.rpf -p data/version.txt -o work\extract
```
