# Игровое окружение

Проверено на машине владельца (снимок 17.12.2026, состояние VODKA — сессия 126/127, 25.12.2026).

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

- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe` (GUI, WebView2). Исходящий доступ лаунчера заблокирован правилами брандмауэра Windows `VODKA-Launcher-Block-Out` / `VODKA-Launcher-Block-In` (сессия 117).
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

### Что установлено в VODKA сейчас (после сессий 129–130)

- **VISE** (`letilav0/VISE`): `C:\unreal_project\VODKA\vise_core.dll`, `ViceHook.dll`, прокси
  `xinput1_4.dll`. Трейсер выключен (`vise.ini`: `[tracer] enabled=false`), опциональные плагины — в
  `plugins\.disabled`. Обновляется через VODKA launcher (Mods → VISE) или `Install-VISE.cmd`.
- **Наш нативный мод** «Konchelga FM native demo» **0.48.360030440** (36 файлов) — чистый сток 1.0.2 +
  KONCHELGA (5 треков, `0x14F52D80`), установлен в сессии 129 (read-back `ALL_PASS`; точка отката —
  `0.48.359212013`, база v0.47.0 [POSHLAYA MOLLY, MOBLAND] + KONCHELGA); в
  `VODKA\mods\vicerpf\packages\` и `VODKA\mods\rpf\{audio.rpf, data.rpf, data\ttdb\ui\ttdb_ui.ttpf}`.
  `session.py check` → `STATUS: OK`.
- **vicerpf mod loader** `C:\unreal_project\VODKA\mods\vicerpf_mods.dll` (`0d09b392…`, active).
- **Фикс дублей активен постоянно (сессия 130):** `VODKA\plugins\konchelga_runtime_hooks.asi` **v0.15.0**
  (`4ee6493b…da9d2e`, 26 хуков) + `VODKA\konchelga_runtime_hooks.scope.txt` (`0x14f52d80`); ставится
  `editor_build.py install` на каждой установке в VODKA (fail-closed). `konchelga_c208_hook.asi` v0.1.0
  (`68cb67ce…`) и проба **v0.42.0** (`7626b598…19ce3`) — в `plugins\.disabled\`/disabled, включаются
  только на время прогона (`session.py prepare`). Исходники/сборка — `mods/konchelga_radio/vise/` и
  `mods/konchelga_radio/probe/`, бинарники — `work/probe/` и `work/build/hooks/`.
- **Старые не нативные компоненты удалены** 18.12.2026 по требованию владельца: сторонний рантайм
  Custom Radio (bbc-mods), `custom-radios\`, `mods.ini`, WASAPI-плеер и студия пакетов. В репозитории
  и VODKA их больше нет; путь только нативный (аудиодвижок игры).

## Полезные команды

`vicerpf` **v0.13.0** ставится скриптом `tools/fetch-tools.ps1` в `tools\bin\vicerpf\vicerpf.exe`
(официальный релиз `0x000NULL/vicerpf`, SHA-256 сверяется). Патченный `vicerpf` с поддержкой
`.patch.json` и сортировки TOC — `work\vicerpf-src\target\release\vicerpf.exe`.

```powershell
$vp = "tools\bin\vicerpf\vicerpf.exe"
& $vp info C:\unreal_project\jeff_alpha_project\audio.rpf
& $vp ls   C:\unreal_project\jeff_alpha_project\audio.rpf | Select-Object -First 20

# список имён (строится один раз по всей игре; результат — names.txt в data-папке vicerpf)
& $vp names build C:\unreal_project\jeff_alpha_project --json

# что-то достать — только в work\ (в git не попадёт)
& $vp extract C:\unreal_project\jeff_alpha_project\common.rpf -p data/version.txt -o work\extract
```
