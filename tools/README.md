# Инструменты (локальные)

Бинарники сторонних инструментов в git не хранятся (`tools/bin/` в `.gitignore`) — только скрипты
установки и документация.

## Что есть

| Файл | Назначение |
|---|---|
| `fetch-tools.ps1` | Скачивает **vicerpf v0.4.0** (Windows x64) в `tools/bin/vicerpf/`, сверяет SHA-256 (`6a3161df…86fa`) |
| `bin/` | Сюда ставятся инструменты (в git не попадает) |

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
