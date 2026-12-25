# Инструменты (локальные)

Бинарники сторонних инструментов в git не хранятся (`tools/bin/` в `.gitignore`) — только скрипты
установки, защита репозитория и документация.

## Что есть

| Файл | Назначение |
|---|---|
| `repo_guard.py` | анти-регресс-страж репозитория: запрещённые файлы/пути, лимиты размеров документов, мёртвые ссылки и упоминания удалённых скриптов, замыкание импортов `editor_build.py`, паритет RU/EN, зависимости UI. Запускается офлайн на любом клоне; входит в CI |
| `test_repo_guard.py` | unit-тесты стража (`python -m unittest discover -s tools -p "test_*.py"`) |
| `fetch-tools.ps1` | Скачивает официальный **vicerpf v0.13.0** (Windows x64) в `tools/bin/vicerpf/vicerpf.exe`, сверяет SHA-256 (`9ba3f8a6…9df28`) |
| `work_hygiene.py` | гигиена `work/` (dry-run по умолчанию, `--apply`; см. `docs/WORK_HYGIENE.md`) |
| `mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch` | патч vicerpf: поддержка `.patch.json` и сортировки TOC (патченный бинарник — `work/vicerpf-src/target/release/vicerpf.exe`) |
| `bin/` | Сюда ставятся сторонние бинарники (в git не попадает) |

Инструменты самого мода (сборки слоёв, гейты, `session.py`, адаптер и сборщик редактора, тесты) — в
`mods/konchelga_radio/tools/`; их описание — в `mods/konchelga_radio/README.md`.

## Установка vicerpf

```powershell
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

После установки:

```powershell
$vp = "tools\bin\vicerpf\vicerpf.exe"
& $vp info C:\unreal_project\jeff_alpha_project\audio.rpf
& $vp ls   C:\unreal_project\jeff_alpha_project\audio.rpf | Select-Object -First 20
& $vp names stats C:\unreal_project\jeff_alpha_project
```

Список имён (`names.txt`) хранится не в репозитории, а в data-папке vicerpf
(`%LOCALAPPDATA%\vicerpf\names.txt`) и строится один раз командой `names build` (также кнопкой в
мастере SIX Radio Editor).

## Проверка репозитория

```powershell
python tools/repo_guard.py
python -m unittest discover -s tools -p "test_*.py" -v
```

Те же команды (плюс тесты мода, аудит offset'ов пробы, Rust-тесты пробы, тесты моста и сборку UI)
выполняет CI `.github/workflows/ci.yml` на каждый push и pull request.

## Что добавить дальше (по мере надобности)

- `fetch-tools.ps1 -Tool sixng` — экспорт моделей/карты (SixNG v0.50.3, GPL-3.0).
- `fetch-tools.ps1 -Tool gta6x` — клонировать `gta6-explorer` для радио-каталога.
- Проверять SHA-256 у каждого релиза; не запускать подозрительные «OpenIV»/«PC port» установщики.
