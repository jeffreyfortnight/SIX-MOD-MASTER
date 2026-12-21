# Konchelga Radio — POSHLAYA MOLLY (нативный мод)

Мод добавляет **новую радиостанцию** POSHLAYA MOLLY (внутреннее имя `konchelga_fm`, хеш станции
`0xEC536D31`) в радиоколесо GTA VI, не заменяя стоковые станции. Только нативный путь: объекты
audio-config (`music_common`/`sounds_common`), наш AWC-пак, метки в локалях, иконка в `ttdb_ui.ttpf`,
запись в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация в радиоколесе (142 станции), имя POSHLAYA MOLLY, иконка, 2 трека в списке | **Проверено запуском** |
| AWC-формат: наши AWC звучат нативно (подмена стокового банка Flash FM, прогон 4) | **Проверено запуском** |
| Планировщик, class-32 (type=1), class-208 (голос), state-машина, kill(7) | **Проверено запуском** (прогоны 13–24) |
| Стоковый entry 1 «2 PHONES» звучит на нашей станции (в т.ч. мировой звук) | **Проверено запуском** (прогоны 24, 27–31, 34 зап. 1) |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → good_4_u) | **Проверено запуском** (прогон 27) |
| **Наша цепочка entry 0** (свой class-8 `0x852BF263` → sref 198193 → leaf `0x3A80D69F` → наш банк) | **Не звучит.** Прогоны 28–29, 31–35: state 5 (прогон 34 зап. 1 — ~116 с; прогон 35 — 147 сэмплов) или state 1, провайдер пуст (`prov_ok=0(empty)`), в памяти `leaf.bank=0xffffffff` (у стока `0x9de`/`0xfdf`) |
| Причина отказа | `leaf.bank` не разрешается: наш ключ `0x4309e344` отсутствует в таблице контейнеров (`keys[4990]` + карта `key→id`, прогоны 34–35). Краш v0.36.0 (D45) вскрыл формат: таблица = `joaat(имя)` по списку имён pre-index таблицы 1 `sounds_common` (`[count][offsets][strings]`, в файле блок закодирован, кодек не найден); имени нашего контейнера в 4990 стоковых нет. Прогон 36 (сессия 84, READY) дампит декодированный блок имён из памяти в `VODKA\logs\konchelga_names.bin` |
| Откат v0.35.0 после краша v0.36.0 | **Проверено запуском:** 1 запуск ~3 мин, контроль 2 PHONES с валидным провайдером; наш дек state 5 с пустым провайдером (прогон 35) |

Подробности — [`evidence/run34/ANALYSIS.md`](evidence/run34/ANALYSIS.md),
[`evidence/run35/ANALYSIS.md`](evidence/run35/ANALYSIS.md),
[`evidence/run35/CRASH.md`](evidence/run35/CRASH.md),
[`evidence/run36/PROTOCOL.md`](evidence/run36/PROTOCOL.md),
[`evidence/run31/ANALYSIS.md`](evidence/run31/ANALYSIS.md) и корневой [`PROJECT_STATE.md`](../../PROJECT_STATE.md).

## Цепочка звука (что известно)

```
TL 0x0F1BFFD1 row 98219 → ext[98219] (0x29C9079D, 4) → class-15 (наш)
  class-15 +0x0C → ext 98214 (0x852BF263, 2) → class-8 «Буду твоим пёсиком» (25 Б, 196341 мс)
    class-8 +0x15 = 198193 → sref[198193] = (0x3A80D69F, 2) → leaf (class-12, 21 Б)
      leaf +0x02 container = joaat("<pack>/<bank>")  (v0.33.0: 0xCD340973 konchelga_fm; v0.35.0: 0x4309E344 flash_fm)
      leaf +0x06 wave      = joaat("<bank>")          (0xD7082B91)
      leaf +0x0D/+0x11     = строки 177187/177188 → общие class-17 defs 0xB301223E / 0x20E07DFF
```

- Провайдер создаётся по `id` class-15: `0x4E66270(id)` → `{hash, offset, flags}` → `0x149E6E0` →
  `0x16BB6C0(offset, engine, desc)` → `0x45F6E0` (class-8 voice factory). При `station+0x61c == -1`
  `0x80EBB0` пропускает `0x245BA80` → state 5 без провайдера (тишина, часы 1:1, kill(7)).
- Runtime переписывает поля объектов `sounds_common`: `class-8 +0x15` и `leaf +0x0D/+0x11` →
  `0x100000|row` (store 1, строка row); `leaf.bank` → id (первый номер контейнерного ключа в `tail+4`, 0..4989) или `0xffffffff`.
  `row` — порядковый номер контейнерного ключа при первом появлении в списке релокаций `tail+4`
  (сток: 4990 ключей; `good4u=0x9de`, `2phones=0xfdf`; модель 9/9, прогоны 31–32). Это не store 0
  реестра (D41: store 0 — реестр schema 581). Реестр: 10 сторанов
  `0x764E3A0[i]` (`0x4DDB100`, создаёт `0x58BC4A0`), `0x4E66290`/`0x4E662D0` — доступ к строке
  (группы `0xF8`, `+0x94` count, `+0x98` 10-байтовые строки `{u32 hash; u32 off; u16 flags}`).
  Дописанные нами объекты (offset ≥ `0x922E6F`) переписываются только при наличии их смещений в
  хвостовых массивах релокаций (v0.33.0 добавила 4 записи; см. `tools/radio70.py`).
- `BankSizes` (schema 26, obj `0xdb84788c`, 5957 строк `{key,size,loaded,header,group,flag}`) грузится
  в runtime-карту (`0x1D28790`, корзина `0x190` Б, **8192 корзины** в игре);
  `0x8EADB0(key)` → `header`. В прогоне 31 наш ключ `0x4309e344` в карте найден (`handle 0x1b310`),
  но `leaf.bank` остался `0xffffffff`: `handle` — позиция в SwissTable, не id банка (D37).
- **Таблица контейнеров (прогон 34; формат — краш v0.36.0):** плотный массив `keys[4990]` (`id → ключ`,
  аллокация `0x4e00` = 8 + 4990×4, голова = `sig_first3`) + глобальная карта `(key → id)`; id 0..4989 —
  `sounds_common`, дальше другие ресурсы. `keys[i] = joaat(name_i)` по списку имён pre-index таблицы 1
  `sounds_common`: в памяти `[u32 len][u32 count][u32 offsets[count]][strings]` (`"core…"`), в файле блок
  закодирован. Наш ключ `0x4309e344` = `joaat("core.radiostation.flash_fm/budu_tvoim_pesikom")` — его
  имени в списке из 4990 стоковых имён нет (`keys[4990]=0`). Правка одного `count` (v0.36.0) → краш на
  старте (`0xC0000005` в `joaat`); нужны данные имени и кодек блока (`evidence/run35/CRASH.md`).
  **Важно:** наша станция — отдельная, не копия Flash FM; пакет `core.radiostation.flash_fm.rpf` в
  v0.35.0 — временный хост для нашего AWC, не финальная схема. Стоковые станции и их треки не меняем.

## Структура

- `tools/` — генератор и сборки (`native_author.py`, `make_awc.py`, `author_track_meta.py`,
  `build_v0240.py`…`build_v0310.py`, `build_v0360.py`, `radio70.py`, `build_control.py`), гейты (`prerun_verify.py`,
  `stock_integrity.py`, `arity_check.py`, `sref_range_check.py`, `companion_census.py`,
  `check_owner_audio.py`, `chain_audit.py`, `chain_diff.py`), анализ прогонов (`radio72.py`…`radio80.py`,
  `audit71.py`, `audit_run26.py`, `timeline70.py`, `control71.py`), `session.py` (жизненный цикл прогона),
  `patches/` (патч vicerpf), тесты `test_*.py`.
- `vise/` — `konchelga_runtime_hooks.c` **v0.5.5** (16 read-only хуков: регистрация/категория/плейлист,
  `stream_pick 0x245e150`, `stream_setup 0x11b0a90`, kill/eval/duration/position, `kill_fields`/`idreg`),
  `konchelga_c208_hook.c` (class-208), `build-runtime-hooks.cmd`, `sdk/`.
- `probe/` — `konchelga_stream_diag.rs` **v0.26.1** (read-only: станция/плейлист, дек/провайдер,
  store1/store2, карта `BankSizes`, 10 окон `class-8 + leaf`, стор 0 реестра и поиск ключей, скан памяти
  12 ГиБ; **в v0.26.1** — дамп декодированного блока имён pre-index таблицы 1 в `konchelga_names.bin`
  на тиках 3–5; окно 1200 с).
- `evidence/` — индекс в [`evidence/README.md`](evidence/README.md): `run4`…`run36` (отчёты, JSON,
  протоколы, логи), `session77/`, тематические `SESSION*.md`, `build-v*.json`.
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/*.png`).
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `konchelga.json` — конфиг станции и треков.

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check
python mods\konchelga_radio\tools\session.py tests          # 120 тестов (Python) + 12 (Rust, отдельно)
# перед запуском (игра закрыта):
python mods\konchelga_radio\tools\session.py prepare --closed --id 84 `
  --staging work\session76\staging-v0.35.0 --probe work\probe\konchelga_probe_v0.26.1.dll
# после закрытия игры:
python mods\konchelga_radio\tools\session.py finish --closed
python mods\konchelga_radio\tools\radio78.py work\session84\logs --out work\session84\report.json `
  --sounds work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe
python mods\konchelga_radio\tools\radio80.py work\session84\logs --out work\session84\scan.json `
  --sounds work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe `
  --banksizes work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\85428c98e5b4a8a6
# отдельно скопировать C:\unreal_project\VODKA\logs\konchelga_names.bin в work\session84\
# в конце сессии (после finish и разбора): гигиена work/ — сначала dry-run, затем --apply
python tools\work_hygiene.py --work work --keep work\sessionNN `
  --keep work\probe\konchelga_probe_v0.27.0.dll `
  --rollback work\session76\staging-v0.35.0 --keep-re --keep-vicerpf
python mods\konchelga_radio\tools\session.py check     # STATUS OK
```

`session.py` сам: бэкапит активные бинарники в `work/sessionNN/backup/`, ставит стейджинг
(`vicerpf mod install`), **включает загрузчик** (если он оказался `.disabled`), включает пробу и хуки,
уносит старые логи в `prior/`, пишет `session.json`; `finish` — снимает диагностику (в `.disabled`),
копирует логи в `work/sessionNN/logs/` и сверяет SHA слоя. Без `--closed` команды не выполняются.

`session.py prepare` плодит `backup/` в каждой сессии: после `finish` оставляем рабочий `backup/`
текущей сессии и **один** архивный rollback (`work/session76/staging-v0.35.0` + сессия 76);
всё остальное в `work/` (старые сессии, superseded staging, `prior/`, старые DLL/test-exe,
`downloads/`, `prep/`, извлечённые файлы) удаляется инструментом гигиены в конце каждой сессии.
Подробности и таблица keep/delete — [`docs/WORK_HYGIENE.md`](../../docs/WORK_HYGIENE.md).
Авто-prune внутри `session.py` пока не делаем, чтобы не рисковать жизненным циклом прогона.

Сборка пробы и хуков:

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o work\probe\konchelga_probe_v0.26.1.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0261.exe
& work\probe\probe_tests_v0261.exe   # 12/12
mods\konchelga_radio\vise\build-runtime-hooks.cmd
```

## Установленные версии и откат

- Текущая (прогон 36, сессия 84, `READY`): **v0.35.0** (`work/session76/staging-v0.35.0`, `audio.rpf`
  SHA `6ebe15a9…`) + проба v0.26.1 (`6811950e…5295`) + хуки v0.5.5; `mod list` → `0.35.0`.
  **v0.36.0** (`work/session82/staging-v0.36.0`) — `count` pre-index таблицы 1 4990 → 4991 без данных —
  **крашит старт** (`0xC0000005` в `joaat`), не использовать (см. `evidence/run35/CRASH.md`).
- До неё проверенная: v0.33.0 (`work/session70/staging-v0.33.0`, SHA `25c5d563…`).
- Откат: `session.py prepare --closed --staging work\session76\staging-v0.35.0 --no-hooks`.
- Снять мод полностью: `vicerpf.exe mod uninstall "Konchelga FM native demo" --mods "C:/unreal_project/VODKA/mods" --layer vodka`,
  плагины из `VODKA\plugins` убрать в `VODKA\plugins\.disabled`, пробу — в `.disabled`.
- Резервы: `work/session82/backup/`, `work/session78/backup/`, `work/session73/backup/vicerpf_mods.dll.disabled`,
  `work/session70/backup/konchelga_probe-v0.20.0-42a4dc5a.dll`.

## Правила контента и прогонов

- Названия наших треков/станции — только латиница (ASCII): `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY`.
- Стоковые станции не трогаем; контроль в каждом прогоне — Flash FM (и entry 1 «2 PHONES»). Молчащий
  контроль → прогон `INVALID (control failed)`, выводов о переменной нет.
- Гейты перед прогоном: `prerun_verify.py`, `stock_integrity.py`, `vicerpf mod check`,
  `vicerpf verify --deep` на собранном архиве, сверка SHA развёрнутого слоя.
- Хуки только read-only; никаких per-station per-tick detour'ов; новые detour'ы на функции >4 аргументов
  — только после проверки арности и 2-минутного stock-smoke.
- Менять одну переменную за раз; гипотезы, не подтверждённые запуском, не считать фактами.
