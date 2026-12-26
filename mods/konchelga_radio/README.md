# Konchelga Radio — POSHLAYA MOLLY и MOBLAND (нативный мод)

Мод добавляет **новые радиостанции** в радиоколесо GTA VI, не заменяя стоковые: **POSHLAYA MOLLY**
(`konchelga_fm`, `0xEC536D31`, 3 трека) и **MOBLAND** (`radio_mobland`, `0x657C50D8`, 3 трека). Только
нативный путь: объекты audio-config (`music_common`/`sounds_common`), наши AWC-банки, метки в локалях,
иконки в `ttdb_ui.ttpf`, записи в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация станций в колесе, имена, иконки, треки в списке | **Проверено запуском** (прогоны 24–61; колесо 26/26 после второй станции) |
| Наш трек звучит нативно и доигрывает до конца (196.341 с) | **Проверено запуском** (run 55, 3 проигрывания; data-рычаг D67: Opus CBR 320 Б ≤ 640 Б) |
| Своя music-only программа и громкость стока | **Проверено запуском** (run 57–63: 100 % music, −10.3 LUFS, `AWC_DEFECT.md`) |
| D72/D73/D26: второй трек, чистые переходы, названия в HUD | **Проверено запуском** (run 59, v0.45.0: rayskiye 138.5 с, HUD-названия) |
| Живой вход + циклический плейлист (`flags_byte=3`) | **Проверено запуском** (run 60: 3 трека, `0x245E880` без `track_select`, стойла после `kill(7)` нет) |
| Дубли побеждены (ранний коммит истории `0x1733E70`, хуки v0.14.0) | **Проверено запуском** (run 63 `CLOSED VALID`: 11/11 `fix_commit`, дублей 0, `kill(2)=0`) |
| Вторая станция MOBLAND (3 трека, иконка, ZMT 26, `class-14` 143) | **Проверено запуском** (run 61: колесо 26/26; run 62–63: полные окна треков) |
| Сборка из GUI SIX Radio Editor (`0.48.359212013`: база v0.47.0 + KONCHELGA) | **Проверено владельцем** (сессия 126: третья станция в игре, 27 на колесе; логи не снимались) |
| Ступень 3: чистый сток, сборка с нуля, импорт сборок, прослушивание AWC | **Реализовано и проверено офлайн** (сессия 128: 202 теста OK, `test_stage3_stock.py`, импорт v0.47.0 → сборка 38 файлов, `mod check` 0 ошибок); **в игре не проверялось** |
| Колесо > 27 станций, игровой пилот ступени 3 | **Не проверено** (пилот — за владельцем, план — `docs/KONCHELGA_ROADMAP.md`) |

Разборы: [`evidence/run63/ANALYSIS.md`](evidence/run63/ANALYSIS.md), [`run62/ANALYSIS.md`](evidence/run62/ANALYSIS.md),
[`run61/ANALYSIS.md`](evidence/run61/ANALYSIS.md), [`run60/ANALYSIS.md`](evidence/run60/ANALYSIS.md),
[`run59/ANALYSIS.md`](evidence/run59/ANALYSIS.md); индекс — [`evidence/README.md`](evidence/README.md).

## Что установлено сейчас

- В VODKA — слой **`0.48.359212013`** (41 файл), собранный владельцем из SIX Radio Editor: база v0.47.0
  (POSHLAYA MOLLY + MOBLAND) + своя станция KONCHELGA. `audio.rpf` SHA
  `b6a4028268b86a20ed99c2ecefde59ae204f92108d6e161b79defb5d6d24153c`; `session.py check` → `STATUS: OK`.
- **Чистый стоковый базовый слой 1.0.2** (`work/base-layer-stock`, 30 файлов; собирает
  `tools/stock_base_layer.py` из игры только на чтение) — вход сборщика редактора с сессии 128:
  стоковые `music_common`/`sounds_common`/`BankSizes`, ZMT 24 записи, 13 локалей JSON; `class-14` 141,
  колесо 24 (1000…23000), `trackid` 1703, `table1` 4990; **без AWC/PNG и без объектов
  PM/MOBLAND/KONCHELGA**. `editor_library.json` — 24 стоковые станции для справки, иконки 256×256 в
  `work/stock-icons`. Сборка каждый раз идёт с нуля на этом стоке: `class-16` синтезируется
  (`build_station_class16`), импортированные треки (`awcRef`) переиспользуют готовые AWC
  (`retarget_awc`, без перекодирования). Импорт локальных сборок: `editor_build.py import-layer`,
  `list-import-candidates`, `awc-preview`; готовые AWC — в `<home>/state/imported-awc`.
- **Бывший базовый слой v0.47.0** (`work/base-layer-v0.47.0`, 38 файлов манифеста, локально) — сборщиком
  с сессии 128 **не используется** (только как источник для проверки импорта PM/MOBLAND):
  - станция №1 **POSHLAYA MOLLY** (`0xEC536D31`, `WheelPosition` 24000, TL `0x0F1BFFD1`, `flags_byte=3`):
    budu `1003` (196.341 с) → rayskiye `1005` (138.513 с) → beamer_boy `1006` (180.094 с);
  - станция №2 **MOBLAND** (`0x657C50D8`, `WheelPosition` 25000, TL `0x45E3F4FD`, `flags_byte=3`):
    Starburster — Fontaines D.C. `1008` (264.824 с) → The Foggy Dew `1010` (191.913 с) → Lust For Life
    (The Prodigy Remix) `1012` (300.141 с); банки 4993–4995 (`0x1381`–`0x1383`);
  - все AWC — Opus CBR 256k/20 мс (640 Б), −10.3 LUFS, TP ≤ −1.0 dBTP, по 7 маркеров бита; теги class-7
    разведены; иконки 512×512 PNG в `ttdb_ui.ttpf`; ZMT 26 записей; `class-14` 143; метки 13 локалей
    (`trackid` 1715). AWC лежат в `flash_fm.rpf` — временный хост, не финальная схема.
- **Диагностика:** хуки `konchelga_runtime_hooks.asi` **v0.14.0** (`fc59bed2…116a`, 26 функций;
  единственный намеренный write-путь — `fix_commit`, opt-out `KONCHELGA_NO_FIX=1`), `konchelga_c208_hook.asi`
  v0.1.0 (`68cb67ce…`), проба **v0.42.0** (`7626b598…19ce3`). После `finish` прогона 63 проба и хуки
  выключены (`.disabled`), loader и VISE активны; включает их `session.py prepare`.
- **Откат:** в редакторе — `backups/` в `<home>` и кнопка «Откатить»; вручную — `session.py prepare
  --closed --id <NN> --staging <staging> --probe <dll>`; снятие мода — `vicerpf mod uninstall "Konchelga
  FM native demo" --mods C:/unreal_project/VODKA/mods --layer vodka`.

## Цепочка звука (что известно)

```
TL 0x0F1BFFD1 → class-15 (наш) → class-8 (25 Б, длительность мс)
  class-8 +0x15 = sref → (leaf hash, type 2) → leaf (21 Б)
    leaf container = joaat("<pack>/<bank>") → ID контейнера (intern_ids по tail+4)
    leaf wave      = joaat("<bank>") → cid AWC = wave & 0x1FFFFFFF
```

- ID контейнеров: `keys[i] = joaat(name_i)` из pre-index таблицы 1 `sounds_common` (в файле блок
  закодирован; `native_author.py` копирует как есть); ID = порядок первого появления ключа в списке
  релокаций `tail+4` (`native_author.intern_ids(native_author.reloc_keys(...))`).
- Релокация полей объектов: `class-8 +0x15`, `leaf +0x0D/+0x11` → `0x100000|row` (store 1), `leaf.bank`
  (смещение +2) → ID контейнера; выполняется только для смещений из `ext_rel` (плюс секция 1
  `sounds_common` для `leaf.bank`).
- `BankSizes` (schema 26, obj `0xdb84788c`, строки `{key,size,loaded,header,group,flag}`) грузится в
  runtime-карту (8192 корзины), lookup `0x8EADB0(key)`.
- Помпа `FUN_144e641f0`: гейт `FUN_144e64710` пропускает пакет **≤ 640 Б** (слот XApu `0x280`); VBR > 640 Б
  вечно стопорит помпу (D65) — лечится Opus CBR 256k/20 мс = 640 Б (`AWC_DEFECT.md`, D67).
- Программа: `class-16 +0x18` → class-30 `0xEB1CEDD0` → class-31 `0x08316417` (1 music entry, cat 178,
  weight 1.0). Пары `(178, 10485)` → стоковый тихий `class-22` `0xE8110925` (D73).
- Плейлист: `flags_byte` (`class-16 +0x184`) = 3: бит 0 → `0xF3D4F0` последовательный `list[(i+1)%N]` в
  `0x245E880`, бит 1 → `0x1BE0D70` случайный первый трек.
- Гонка предвыбора и лечение: `state5_eval 0x126F60` коммитит историю `0x1733E70` поздно (при `f94==2`);
  `seq_pick 0x245E880` читает старую голову кольца. Хуки v0.14.0 вызывают `0x1733E70(stream)` на входе
  `state5_eval` для наших станций, `state==5`, `type==1`, `cat 0x2BE42A81`, `f3ab==0`, `(+0x308|+0x310)!=0`.
- HUD-названия: RTT `trackid` → `joaat("<trackid>S"/"<trackid>A")` в `trackid.zldbmt` (13 локалей).

## Структура

- `tools/` — `session.py` (жизненный цикл прогона), сборки `build_v0410/430/440/450/460/470.py`,
  генераторы `native_author.py`, `make_awc.py`, `loudness_measure.py`, `codec_recovered.py`, гейты
  `prerun_verify.py` (профили `v44`…`v47`), `stock_integrity.py`, `arity_check.py`,
  `probe_offset_audit.py`, адаптер и сборщик редактора `editor_adapter.py` / `editor_build.py`,
  сборщик чистого стока `stock_base_layer.py` (standalone: `--verify-only`, `--library-only`;
  см. [`docs/EDITOR_ADAPTER.md`](../../docs/EDITOR_ADAPTER.md)), `patches/` (патч vicerpf), тесты
  `test_*.py` (14 файлов: `test_build_v0*`, `test_editor_*`, `test_stage3_stock`, `test_native_author`,
  `test_session`, `test_stock_integrity`, `test_work_hygiene`).
- `vise/` — `konchelga_runtime_hooks.c` v0.14.0 (26 хуков: регистрация/категория/плейлист, `stream_pick`,
  `stream_setup`, kill/eval/duration/position, `release_eval v2`, `state_wr`, `bundle_dtor`, `state_set`,
  `voice_start` + бридж `Local\KonchelgaVoiceBridge.v1`, `v_writer` + `...VWriterBridge.v1`, `resched`,
  `sched_fire`, `commit`, `seq_pick`, `fix_commit`), `konchelga_c208_hook.c`, `build-runtime-hooks.cmd`, `sdk/`.
- `probe/` — `konchelga_stream_diag.rs` v0.42.0 (read-only Rust-проба, 35 тестов; подробности —
  [`probe/README.md`](probe/README.md)).
- `evidence/` — отчёты, протоколы, JSON и архивы логов прогонов; индекс — [`evidence/README.md`](evidence/README.md).
- `assets/` — `data/radiostationmetadata.zmt`, `icons/icon-poshlaya-molly.png`, `icons/icon-mobland.png`;
  `audio/` — локальные ассеты (не в git).
- `templates/global.zldbmt.json`; `editor_library.json` — 24 стоковые станции GTA VI для редактора
  (`six.radio.library/1`, `wheel_total=24`, `wheel_proven_total=27`).

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python tools\repo_guard.py                              # страж репозитория и документов
python mods\konchelga_radio\tools\session.py check      # STATUS OK
python mods\konchelga_radio\tools\session.py tests      # Python 3.10 (Pillow, capstone): 202 теста OK (skipped=56)
python mods\konchelga_radio\tools\probe_offset_audit.py # аудит offset'ов пробы (89 проверок)

# новая сборка/проба (при закрытой игре):
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> `
  --staging work\build\staging-vX.Y.Z --probe work\probe\konchelga_probe_vX.Y.Z.dll
# после запуска игры владельцем и закрытия:
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>

# гигиена work/: сначала dry-run; в WorkBuddy применять проверенный список через PowerShell .NET
python tools\work_hygiene.py --keep work/session<NN> --keep work/base-layer-stock
```

`session.py` бэкапит активные бинарники, ставит staging (`vicerpf mod install`), включает загрузчик,
пробу и хуки, уносит старые логи в `prior/`, пишет `session.json`; `finish` выключает диагностику и
сверяет SHA слоя. Без `--closed` команды не выполняются. Сборка пробы и хуков:

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort -o work\probe\konchelga_probe_v0.42.0.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0420.exe
mods\konchelga_radio\vise\build-runtime-hooks.cmd
```

## Правила контента и прогонов

- Внутренние имена паков/банков — латиница (ASCII); строки HUD в `trackid.zldbmt` — на языке локали.
- Стоковые станции не трогаем. Слушать сток в каждом прогоне не обязательно (решение 24.12.2026);
  валидность — штатный запуск/выход без краша, рабочая инструментация и однозначные данные в логах
  нашей станции + слух владельца.
- **Прогон по факту:** не требовать 10–12 минут и N повторов — останавливаться по факту проверки цели.
- **Принцип эфира владельца:** включение радио подключает к живому эфиру (любой трек, не обязательно с
  начала); для N > 2 порядок плейлиста соблюдается циклически («после №4 идёт №5»).
- Гейты перед прогоном: `prerun_verify.py --profile v47`, `stock_integrity.py`, `vicerpf mod check`,
  `vicerpf verify --deep`, post-install read-back.
- Хуки — read-only, кроме задокументированного `fix_commit` v0.14.0; никаких per-station per-tick
  detour'ов; новые detour'ы на функции >4 аргументов — только после проверки арности и stock-smoke.
- **Никакой линейной дизассембляции `.text` (~99.6 МБ) в Python Capstone** (вешает ОС по RAM/swap).
  Только `bytes.find` + `.pdata` и точечный Ghidra headless `-readOnly -noanalysis` с одним `-postScript`.
- Менять одну переменную за раз (если владелец прямо не поручил объединить независимые правки с
  раздельными маркерами); гипотезы, не подтверждённые запуском, не считать фактами.
- Полная картина — [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md), стены и реестр
  опровергнутого — [`docs/KONCHELGA_ROADMAP.md`](../../docs/KONCHELGA_ROADMAP.md), снимок —
  [`PROJECT_STATE.md`](../../PROJECT_STATE.md).
