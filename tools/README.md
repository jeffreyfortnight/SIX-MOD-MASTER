# Инструменты (локальные)

Бинарники сторонних инструментов в git не хранятся (`tools/bin/` в `.gitignore`) — только скрипты
установки и документация.

## Что есть

| Файл | Назначение |
|---|---|
| `fetch-tools.ps1` | Скачивает **vicerpf v0.4.0** (Windows x64) в `tools/bin/vicerpf/`, сверяет SHA-256 (`6a3161df…86fa`) |
| `install-bbc-runtime.ps1` | Ставит сторонний рантайм **Custom Radio** (bbc-mods v0.7.52, GPL-3.0) в `C:\unreal_project\VODKA`: `xinput1_4.dll`, `bbc_mods.dll`, `mods\custom_radio.dll`, `mods.ini` (`custom_radio.on = 1`), доки в `custom-radios\`. Каждый файл сверяется по SHA-256 из `catalog.json` релиза. `-DryRun`, `-Uninstall` |
| `bin/` | Сюда ставятся инструменты (в git не попадает) |

## Рантайм Custom Radio (bbc-mods)

```powershell
powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1 -DryRun   # проверка
powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1           # установка в VODKA
powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1 -Uninstall # снять DLL (станции остаются)
```

Ставится **только** модуль `custom_radio` (остальные модули bbc-mods — chainsaw, vi_body, intimacy и т.д. —
не ставятся). Архив релиза скачивается в `work/downloads/` (в git не попадает).
Источник: <https://github.com/fxceless/bbc-mods/releases/tag/v0.7.52>.

## Установка vicerpf

```powershell
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

После установки:

```powershell
$vp = "tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe"
& $vp info C:\unreal_project\jeff_alpha_project\audio.rpf
& $vp ls   C:\unreal_project\jeff_alpha_project\audio.rpf | Select-Object -First 20
& $vp names stats C:\unreal_project\jeff_alpha_project
```

Список имён (`names.txt`) хранится не в репозитории, а в `%LOCALAPPDATA%\vicerpf\names.txt` и строится
один раз командой `names build` (~12 минут по всей игре, ~30 МБ).

## Что добавить дальше (по мере надобности)

- `fetch-tools.ps1 -Tool sixng` — экспорт моделей/карты (SixNG v0.50.3, GPL-3.0).
- `fetch-tools.ps1 -Tool gta6x` — клонировать `gta6-explorer` для радио-каталога.
- Проверять SHA-256 у каждого релиза; не запускать подозрительные «OpenIV»/«PC port» установщики.
