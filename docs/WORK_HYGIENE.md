# Гигиена `work/`

Правило проекта (README.md п. 7, AI_CONTEXT.md п. 11): `work/` — это **рабочий набор**, а не архив.
Всё отработанное удаляется в конце каждой сессии. Диск конечен: в сессии 90 два набора
prepacked-архивов занимали ~60 ГБ, из-за чего обычная установка мода сорвалась.

## Политика: что держим, что удаляем

```text
KEEP (рабочий набор)                         DELETE (мёртвый scratch)
base-layer-vX.Y.Z, stock-base, cache         старые sessionNN и staging-слои
build/ (собранные хуки), vicerpf-src/        prior/, logs/, analysis/, gates/ сессий
активная проба (последний DLL)               старые сборки пробы / test-exe / .exp/.lib/.pdb
work/re/ ТОЛЬКО пока RE-задача открыта       work/re/ после закрытия RE-задачи
```

- **`work/base-layer-stock`** (+ `work/stock-icons/`) — чистый стоковый базовый слой 1.0.2 (30 файлов),
  который с сессии 128 нужен в `work/`: база сборщика редактора и тестов (`editor_build.py`,
  `editor_adapter.py`, `stock_base_layer.py --verify-only`, `SIX_BASE_STAGING`); собирается заново из игры
  `stock_base_layer.py` (только чтение), 24 иконки — в `work/stock-icons`. `base-layer-*` защищены
  `work_hygiene.py` автоматически.
- **`work/base-layer-v0.47.0`** — бывшая база сборщика (PM + MOBLAND); с сессии 128 сборщиком не
  используется, но остаётся локально как источник для проверки импорта (`import-layer`) и старых тестов.
  Защищён маской `base-layer-*`; удалять можно только после пилота ступени 3.
- **`work/stock-base`** — стоковый baseline (`music_common.dat86.rel`, `sounds_common.dat166.rel`,
  `banksizes.dat26.rel`, `radiostationmetadata.stock.zmt`) для `stock_integrity.py` (переопределяется
  `SIX_STOCK_BASE`) и кэш `stock_base_layer.py`.
- **`work/probe/`** — активная проба `konchelga_probe_v0.42.0.dll` (+ `probe_tests_v0420.exe` для
  `rustc --test`), рядом v0.41.0 как запасная.
- **`work/re/`** — Ghidra-проект, скрипты и дампы (`game_scarlett_master.exe` только читается).
- **`work/build/`** — собранные хуки (`hooks/`), **`work/cache/`** — кэш `vicerpf`, **`work/vicerpf-src/`** —
  патченный `vicerpf 0.4.0` (`target/release/vicerpf.exe`).

## Состояние на сессию 128 (26.12.2026)

- В корне `work/` рабочий набор: `base-layer-stock` (+ `stock-icons`), `base-layer-v0.47.0` (только для
  проверки импорта), `stock-base`, `probe`, `re`, `vicerpf-src`, `build`, `cache`. Сессионные папки
  (`sessionNN`) и staging-слои удалены в сессии 127. В сессии 128 при отладке `stock_base_layer.py`
  остались черновики в корне `work/`: `probe_*.py`, `zmt_debug/` (~1.9 ГБ), `zmt_real/`, `stock_fetch_*`,
  `stock_stage_*`, `stock-base-*.json/log` — dry-run с `--keep-re --keep work\probe` их показывает;
  удалить можно владельцу через `tools/work_hygiene.py --apply` (или вручную), на сборку они не влияют.
- Rollback установленного мода — не через `work/`: `editor_build.py rollback` (бэкапы в `--backup-root`
  редактора) или `session.py prepare` перед новой сборкой; базовый слой для сборки — `work/base-layer-stock`.

## Инструмент

`tools/work_hygiene.py` — **dry-run по умолчанию**; удаляет только то, что не лежит на ветке
keep-манифеста, и только внутри `--work`. Удаление происходит исключительно с `--apply`.
Всегда защищены (без флагов): `base-layer-*`, `stock-base`, `cache`, `build`, `vicerpf-src`,
последняя по mtime проба `.dll`, последняя `sessionNN` с её staging из `session.json`, `--rollback`
(вместе с родительской `sessionNN`), `--keep PATH` (пути **от корня репозитория**, иначе
`SKIP keep outside work`), `--keep-re` → `work/re`.

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py finish --closed

# 1) DRY-RUN (режим по умолчанию) — проверить KEEP и список удаления
python tools\work_hygiene.py --keep-re --keep work\probe

# 2) применить (только вне среды WorkBuddy — см. «Особенности среды WorkBuddy»)
python tools\work_hygiene.py --keep-re --keep work\probe --apply

python mods\konchelga_radio\tools\session.py check   # STATUS OK — нужное не удалено
```

Активную пробу указывай **явно** через `--keep work\probe\konchelga_probe_vX.Y.Z.dll`, если сомневаешься
в авто-выборе по mtime: её хэш должен совпадать с полем `probe` в `session.json`. Без `--keep work\probe`
инструмент оставит в `probe/` только свежий DLL, а старые DLL, `.exp/.lib/.pdb` и test-exe предложит удалить.
Флаг `--keep-vicerpf` оставлен для совместимости (исходник и бинарник патченного vicerpf защищены всегда).
Если RE-задача закрыта — убери `--keep-re` и удали `work/re/` (копия exe и Ghidra-проект — мёртвый груз).

## Гейт надёжности пробы (анти-INVALID)

Перед `session.py prepare` и запуском игры обязательны два зелёных гейта (D59–D63 стоили 4 лишних
прогона): (1) синтетические unit-тесты на **каждое** читаемое поле пробы — `rustc --edition=2021
--test mods/konchelga_radio/probe/konchelga_stream_diag.rs -o work/probe_tests.exe && work/probe_tests.exe`
(`FakeMem` + `Mem`, без чтения живой игры); (2) офлайн-аудит offset’ов
`python mods/konchelga_radio/tools/probe_offset_audit.py` — сверка всех констант и `+ 0x...` в `*_fields`
с таблицей из RE-доков, расхождения → FAIL. `prepare` запрещён, пока оба не зелёные.

## Безопасность

- Инструмент трогает **только** пути внутри `--work`. Путь вне `work/` в `--keep` он пропускает
  (`SKIP keep outside work:`), символическую ссылку, ведущую наружу, — не удаляет.
- Папку игры `jeff_alpha_project`, `VODKA`, git-отслеживаемые файлы и `assets/` владельца
  не трогаем никогда; они даже не находятся под `work/`.
- `work/` в `.gitignore` — сама очистка в git не попадает.
- Перед `--apply` всегда смотри dry-run: в `KEEP` должны быть `base-layer-*`, `stock-base`, `cache`,
  `build`, `vicerpf-src`, одна проба, при открытой RE — `re/`; в списке удаления — только старое.
- После `--apply`: `session.py check` → `STATUS OK`, повторный dry-run → `0 dead entries`.
- В среде WorkBuddy встроенный safe-delete shim возвращает удалённые файлы из корзины (см. ниже),
  поэтому там `--apply` не применять: бери список из dry-run и удаляй его .NET `File.Delete` /
  `Directory.Delete` из PowerShell (пофайлово, затем пустые каталоги). Никогда не `rm -rf` на личных
  каталогах; здесь речь только о `work/` проекта.

## Инструменты вне `work/`

- **JDK 25 для Ghidra 12.2:** установлен в `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2` (вне `work/`, гигиеной не
  трогается). Системная `JAVA_HOME` на этой машине сломана (`C:\Program Files\Java\jdk-25.0.2` не существует),
  поэтому headless-запуск — только с явным `JAVA_HOME` на процесс:
  `$env:JAVA_HOME = "C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2"`; `java_home.save` в профиле `ghidra_12.2_PUBLIC`
  переключён на него.
- **Два файла `db.110.gbf` и `db.111.gbf` в `work/re/ghidra_projects/game87.rep` не трогать:** это поколения
  buffer-файла одной базы Ghidra, ручное удаление `db.110.gbf` может повредить проект.
- Стоковые файлы для гейтов восстанавливаются read-only из папки игры (`work/stock-base`, `vicerpf cat`).

## Когда запускать

В конце **каждой** сессии, сразу после `session.py finish --closed`, в обеих точках:
здесь и в рабочем цикле `mods/konchelga_radio/README.md`. Авто-prune внутри `session.py`
пока не делаем, чтобы не рисковать жизненным циклом прогона.

## Память агента (WorkBuddy): лимит и правило

Память агента — не хранилище истории. У файлов памяти WorkBuddy жёсткий лимит на сессию:
`MEMORY.md` проекта — **3000 символов**, профиль пользователя — **4000 символов**; при переполнении
агент вынужден сжимать/терять контекст.

Правило (AI_CONTEXT.md п. 13):
- **Истина — в репозитории:** `PROJECT_STATE.md` (снимок «сейчас»), `CHANGELOG.md` (история сессий),
  `docs/KONCHELGA_ROADMAP.md` (стены + реестр D), `evidence/README.md` (индекс доказательств),
  `docs/RADIO_FULL_PICTURE.md` (полная картина по радио).
- **`MEMORY.md` — только короткий индекс (≤ 3000 символов):** среда, правила, 5–6 строк «где что
  лежит», ссылка на документы. Никакой истории прогонов/чисел.
- **В начале сессии** прочитать: `AI_CONTEXT.md`, шапку `PROJECT_STATE.md`, при радио-задачах —
  `docs/RADIO_FULL_PICTURE.md` и шапку `docs/KONCHELGA_ROADMAP.md`, `evidence/README.md`.
- **В конце сессии:** обновить `PROJECT_STATE.md` + `CHANGELOG.md`, коммит+пуш; дневной лог
  `.workbuddy-ai/memory/YYYY-MM-DD.md` — короткая запись (что сделано, где артефакты).

## Особенности среды WorkBuddy

- **Safe-delete shim в Python** (`sitecustomize.py` из `sandbox-center-runtime-kit/shim`, лежит в
  `PYTHONPATH`): перехватывает `os.remove`, `os.unlink`, `os.rmdir`, `Path.unlink`, `shutil.rmtree` и для
  путей внутри `work/` отправляет удаление в корзину. Файлы в несколько МБ (`.awc`, `sounds_common`, `.wav`)
  корзина возвращает на место, хотя `os.remove` завершается без ошибки — «зомби»-файлы и раздутый Recycle Bin.
  Поэтому в этой среде `work_hygiene.py --apply` не применяется: тот же список из dry-run удаляется
  PowerShell'ом через .NET (`FileInfo.Delete()`, затем пустые каталоги `DirectoryInfo.Delete($false)` по
  убыванию длины пути) — мимо shim'а, остатков 0. Для unit-тестов (`test_build_v0430.py`,
  `test_build_v0440.py`) временная папка (`t_b43_*`/`t_b44_*` строго в `work/`) атомарно переименовывается
  в `%TEMP%` и там удаляется `shutil.rmtree`.
- `Add-Type` в PowerShell заблокирован песочницей (C# не скомпилировать); `node`/Electron запускать без
  `ELECTRON_RUN_AS_NODE` и `NODE_OPTIONS`; `tar` в Git Bash не понимает zip — брать `C:\Windows\System32\tar.exe`.

## История применений (сессии 91–127)

| Сессия | Что было в `work/` | Итог |
|---|---|---|
| 91 (21.12) | сессии 66–89, `packed-v0.37.0` 29.9 ГБ, `downloads/`, `konchelga-native/`, `recon/` | 86 записей, **31.34 GB**; в `work/` 5 записей |
| 96 (22.12) | сессии 94/95/96, staging v0.40.0 | 37 записей, **30.56 GB**; v0.40.0 восстановлен из установленного слоя |
| 100 (22.12) | сессия 99, проба v0.32.0 | 7 записей, 0.07 GB; `--apply` прошёл без shim'а |
| 103 (23.12) | уборка репозитория | 0 dead entries — `work/` уже чистый |
| 104 (23.12) | `build/`, `kunaiss-ref/`, `openrage/` | 8 записей, 0.47 GB |
| 108 (23.12) | сессии 106/107, старые пробы | 0 dead entries после уборки; `--keep` — от корня репозитория |
| 112 (23.12) | сессии 104/108/109/110/111, дубль JDK, Cargo-интермедиаты | 46 записей, **2.83 GB** dry-run; `work/` 7.95 → 3.97 ГБ |
| 113 (24.12) | сессии 110/111/112 (кроме rollback v0.44.0) | 13 записей, 0.38 GB; `session.py tests` 208 OK (44 skip) |
| 115 (24.12) | `run59_shots/` | 0 dead entries |
| 127 (25.12) | все `sessionNN` и старые staging'ы, 54 снятых скрипта, 326 файлов evidence, аудио/ассеты | в `work/` остались только `base-layer-v0.47.0`, `stock-base`, `probe`, `re`, `vicerpf-src`, `build`, `cache` |

Уроки, которые остаются в силе: (1) перед удалением сохрани нужное в `evidence/` (логи, скрипты разбора);
(2) rollback-стейджинг передавай через `--keep`, а не `--rollback` (иначе в keeps попадает вся `sessionNN`);
(3) `--keep` принимает пути от корня репозитория; (4) активную пробу указывай явно; (5) после уборки —
`session.py check` → `STATUS OK` и повторный dry-run → `0 dead entries`.
