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
| **Наша цепочка entry 0** (свой class-8 `0x852BF263` → sref 198193 → leaf `0x3A80D69F` → наш банк) | **Провайдер создаётся, полного звучания нет.** С v0.37.0 ключ `0x4309e344` в таблице контейнеров (`keys[4990]`), `leaf.bank=0x137e`; v0.39.0 — 10 секционных маркеров; v0.40.0 — BankSizes `size=loaded=4325856`. Прогон 44: наш трек слышен **~10 с**, затем тишина и фолбэк на 2 PHONES; прогон 47 зап.3: **~10–15 с**; прогон 48 зап.2: **5 с** → 10 с тишины → 2 PHONES; leafwatch зафиксировал замирание `u120`/`slot16` без 4 условий листа (H-BLOCK не подтверждается); прогон 49 зап.2: **1 с** → 10 с тишины, `s1`/`u120` замерли через 250 мс при валидных wave-полях, `state_set caller=0x4ddafd9` |
| Причина обрыва (сессия 97, прогон 46 разобран) | Инициатор релиза найден: `FUN_14042e750 → FUN_144dda430` → хвостовой `jmp` в `(*vtable+0x50)(p,1)` при `(p+0xFE & 3)==3` (state 3 ставят `FUN_144ddab50`/`FUN_144de2690`); цепочка «листья → контейнер → родитель» — в один тик. Наш провайдер удаляется **не по EOF** (85.56 / 111.47 из 196.341 с), 2 PHONES и Flash FM — по EOF; звук пропадает раньше смерти (~1 с против 10.5/12.3 с). **H-BLOCK численно не подтверждается.** В зап.1 дека нашего трека застряла в `state=4` (рецидив A2). Разбор — `evidence/run46/ANALYSIS.md`, `evidence/run46/RE/{BUNDLE_ANATOMY,RELEASE_CHAIN}.md` |
| Откат v0.35.0 после краша v0.36.0 | **Проверено запуском:** 1 запуск ~3 мин, контроль 2 PHONES с валидным провайдером; наш дек state 5 с пустым провайдером (прогон 35). Краш v0.36.0 (D45) больше не воспроизводится |

Подробности — [`evidence/run34/ANALYSIS.md`](evidence/run34/ANALYSIS.md),
[`evidence/run35/ANALYSIS.md`](evidence/run35/ANALYSIS.md),
[`evidence/run35/CRASH.md`](evidence/run35/CRASH.md),
[`evidence/run44/ANALYSIS.md`](evidence/run44/ANALYSIS.md),
[`evidence/run44/RE/`](evidence/run44/RE/), [`evidence/run45/ANALYSIS.md`](evidence/run45/ANALYSIS.md),
[`evidence/run46/RE/BUNDLE_ANATOMY.md`](evidence/run46/RE/BUNDLE_ANATOMY.md),
[`evidence/run46/PROTOCOL.md`](evidence/run46/PROTOCOL.md),
[`evidence/run48/ANALYSIS.md`](evidence/run48/ANALYSIS.md),
[`evidence/run48/PROTOCOL.md`](evidence/run48/PROTOCOL.md),
[`evidence/run49/ANALYSIS.md`](evidence/run49/ANALYSIS.md),
[`evidence/run49/PROTOCOL.md`](evidence/run49/PROTOCOL.md),
[`evidence/run49/RE/`](evidence/run49/RE/),
[`evidence/run50/PROTOCOL.md`](evidence/run50/PROTOCOL.md),
[`evidence/run50/RE/`](evidence/run50/RE/),
[`evidence/run47/ANALYSIS.md`](evidence/run47/ANALYSIS.md)
и корневой [`PROJECT_STATE.md`](../../PROJECT_STATE.md).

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
  `check_owner_audio.py`, `chain_audit.py`, `chain_diff.py`), анализ прогонов (`radio72.py`…`radio81.py`,
  `audit71.py`, `audit_run26.py`, `timeline70.py`, `control71.py`), `session.py` (жизненный цикл прогона),
  `patches/` (патч vicerpf), тесты `test_*.py`.
- `vise/` — `konchelga_runtime_hooks.c` **v0.10.0** (20 read-only хуков: регистрация/категория/
  плейлист, `stream_pick`, `stream_setup`, kill/eval/duration/position, `kill_fields`/`idreg`,
  `release_eval v2` (watch по id/pool/slot/prov_ptr), `state_wr` на `0x11B0BC0`,
  `bundle_dtor` на `FUN_140018350` — caller + до 12 code-кандидатов из стека, и **новый
  `detour19 state_set`** на `FUN_144de1600` — old/new state + caller RVA; `1ad9caca…`,
  **установлен в сессии 99 для прогона 48**),
  `konchelga_c208_hook.c` (class-208), `build-runtime-hooks.cmd`, `sdk/`.
- `probe/` — `konchelga_stream_diag.rs` **v0.33.0** (read-only: станция/плейлист, дек/провайдер,
  store1/store2, карта `BankSizes`, `s4_gate`/`state_trace`/`trigger`/`readpath`, дамп бандла
  `bundle`/`bundle_child`/`bundle_wave`/`bundle_raw` (гейтится), отдельный leaf-watch поток
  220 мс с `t_abs`: `parent/cont/leaf` + `slot16` по `h21c`/`h12e` (с v0.33.0 — декод `s0..s3`)
  и новая строка `wave` с полями из `run49/RE/WAVE_FIELDS.md`; окно 1200 с,
  2-секундные PERIODIC-тики). `a3ae0312…44895e7`, 20/20 Rust-тестов.
- `evidence/` — индекс в [`evidence/README.md`](evidence/README.md): `run4`…`run49` (отчёты, JSON,
  протоколы, логи), `session77/`, тематические `SESSION*.md`, `build-v*.json`.
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/*.png`).
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `konchelga.json` — конфиг станции и треков.

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check
python mods\konchelga_radio\tools\session.py tests          # 129 тестов (Python) + 14 (Rust, отдельно)
# перед запуском (игра закрыта); хуки v0.9.0 копируются в VODKA\plugins вручную из work\build\hooks:
python mods\konchelga_radio\tools\session.py prepare --closed --id 97 `
  --probe work\probe\konchelga_probe_v0.31.0.dll
# после закрытия игры:
python mods\konchelga_radio\tools\session.py finish --closed --id 97
python mods\konchelga_radio\tools\radio78.py work\session97\logs --out work\session97\report.json `
  --sounds work\session92\staging-v0.40.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe
python mods\konchelga_radio\tools\radio80.py work\session97\logs --out work\session97\scan.json `
  --sounds work\session92\staging-v0.40.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe `
  --banksizes work\session92\staging-v0.40.0\audio.rpf\core.metadata.rpf\85428c98e5b4a8a6
# в конце сессии (после finish и разбора): гигиена work/ — сначала dry-run, затем --apply
python tools\work_hygiene.py --keep work\session97 --keep work\session96 --keep work\session95 `
  --keep work\jdk --keep work\probe\konchelga_probe_v0.31.0.dll --keep-re --keep-vicerpf
python mods\konchelga_radio\tools\session.py check     # STATUS OK
```

`session.py` сам: бэкапит активные бинарники в `work/sessionNN/backup/`, ставит стейджинг
(`vicerpf mod install`), **включает загрузчик** (если он оказался `.disabled`), включает пробу и хуки,
уносит старые логи в `prior/`, пишет `session.json`; `finish` — снимает диагностику (в `.disabled`),
копирует логи в `work/sessionNN/logs/` и сверяет SHA слоя. Без `--closed` команды не выполняются.

`session.py prepare` плодит `backup/` в каждой сессии: после `finish` оставляем рабочий `backup/`
текущей сессии и **один** архивный rollback (`work/session92/staging-v0.40.0` + бинарники
`work/session96/rollback/`); всё остальное в `work/` (старые сессии, superseded staging, `prior/`,
старые DLL/test-exe, `downloads/`, `prep/`, извлечённые файлы) удаляется инструментом гигиены
в конце каждой сессии. V0.6.0/v0.5.5 в `work/session94-95/rollback/` не удаляем.
Подробности и таблица keep/delete — [`docs/WORK_HYGIENE.md`](../../docs/WORK_HYGIENE.md).
Авто-prune внутри `session.py` пока не делаем, чтобы не рисковать жизненным циклом прогона.

Сборка пробы и хуков:

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o work\probe\konchelga_probe_v0.31.0.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0310.exe
& work\probe\probe_tests_v0310.exe   # 14/14
mods\konchelga_radio\vise\build-runtime-hooks.cmd
copy work\build\hooks\konchelga_runtime_hooks.asi C:\unreal_project\VODKA\plugins\
```

## Установленные версии и откат

- Текущая (прогон 46 CLOSED, сессия 97): **v0.40.0** (слой не менялся, `audio.rpf`
  SHA `4ba23743…`, AWC budu `0398e53e…`, BankSizes `41d70fc4…`) + проба **v0.31.0**
  (`0cc02784…85719f`) + хуки **v0.9.0** (`7ffdd1a8…abc0a94`) + c208 (`68cb67ce…`); `mod list` → `0.40.0`.
  Откат хуков: `work/session97/rollback/konchelga_runtime_hooks-v0.8.0.asi` (`12b1fe2b…db4cd0`).
  V0.41.0 **не ставится** (нет `AWC_DEFECT.md`, D45).
- **v0.36.0** (`count` pre-index таблицы 1 4990 → 4991 без данных) — **крашит старт 6/6**
  (`0xC0000005` в `joaat`), не использовать (`evidence/run35/CRASH.md`, D45).
- Откат: `session.py prepare --closed --staging work\session92\staging-v0.40.0 --no-hooks`;
  бинарники v0.7.0 — `work/session96/rollback/konchelga_runtime_hooks-v0.7.0.asi`,
  v0.6.0/v0.5.5 — в `work/session95/rollback/`, `work/session94/rollback/`.
- Снять мод полностью: `vicerpf.exe mod uninstall "Konchelga FM native demo" --mods "C:/unreal_project/VODKA/mods" --layer vodka`,
  плагины из `VODKA\plugins` убрать в `VODKA\plugins\.disabled`, пробу — в `.disabled`.
- Резервы: только `work/session96/backup/`, `work/session95/rollback/`, `work/session94/rollback/`
  (остальные убраны гигиеной `work/`).

## Правила контента и прогонов

- Названия наших треков/станции — только латиница (ASCII): `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY`.
- Стоковые станции не трогаем; контроль в каждом прогоне — Flash FM (и entry 1 «2 PHONES»). Молчащий
  контроль → прогон `INVALID (control failed)`, выводов о переменной нет.
- Гейты перед прогоном: `prerun_verify.py`, `stock_integrity.py`, `vicerpf mod check`,
  `vicerpf verify --deep` на собранном архиве, сверка SHA развёрнутого слоя.
- Хуки только read-only; никаких per-station per-tick detour'ов; новые detour'ы на функции >4 аргументов
  — только после проверки арности и 2-минутного stock-smoke.
- Менять одну переменную за раз; гипотезы, не подтверждённые запуском, не считать фактами.
