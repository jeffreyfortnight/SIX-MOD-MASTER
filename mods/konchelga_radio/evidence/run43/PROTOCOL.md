# Прогон 43 · адресный фикс f88 в хуках v0.6.0 (сессия 94)

**Одна переменная — хуки v0.6.0** (`konchelga_runtime_hooks.asi`, SHA `af71b115…90a518`).
Слой v0.40.0 (`audio.rpf` `4ba23743…01c4`), BankSizes, AWC, сток, проба v0.28.0 (`6732a310…f5227a`)
не меняются. **Первый write-хук в проекте**: в `detour8` (хук `stream_setup 0x11b0a90`) сразу после
возврата оригинала для `OUR_STATION` (`0xEC536D31`) в `obj+0x88` (`f88`) пишется `0.0`; сток не
затрагивается by construction (проверка станции до записи). Все остальные 15 хуков — read-only.

## Что доказано до прогона (см. `run42/trigger_re.md` + уточнение сессии 94)

- `FUN_1411b13e0` (`0x11B13E0`, vtable-метод деки) копирует `setup+0x28` → `obj+0x88` (`f88`) при
  `stream_setup`; `FUN_1411b0bd0` (`0x11B0BD0`) пишет туда же RTT_. У наших треков `f88` ненулевой и
  разный на каждом setup (`43.3008`, `90.3997`, `137.3651` в прогоне 41), у стока — `0.0000`.
- `position()` (`0x51D3B90`) = `(clock − out00) + f88`.
- `FUN_1415112e0` (вызывается из `FUN_140b18a10` в предикате `state5_eval 0x126F60`) дизассемблирован
  в сессии 94: `out00 + d350 − f88` (+ `f328_1c`). Предикат `FUN_140b18a10(obj) − out00 < position`
  сводится к `d350 − f88 < elapsed + f88`: при `f88=137.3651` истинен **сразу**, при `f88=0` —
  только при `elapsed > d350` (настоящий EOF), как у эталона `2 PHONES`.
- `stream_setup` вызывается из `stream_pick` (`0x245e182`) один раз на трек; `f88` в логах меняется
  только на setup, поэтому обнуление после возврата `orig` в `detour8` живёт до конца трека.

## Изменение (одно)

`mods/konchelga_radio/vise/konchelga_runtime_hooks.c`: блок `f88_fix` после `mark_ours(8, sh8);` в
`detour8` (SEH-защита записи, лог `f88_fix obj=… station=0xec536d31 before=… after=0.0000`), версия
плагина `0.5.5 → 0.6.0`. Сборка `build-runtime-hooks.cmd` (`/W4 /WX`) → 183 296 Б, SHA
`af71b1159ba8e56540a587e34a180a3763cf5d89cac3a546c00475266390a518`.

## Гейты (все зелёные, `work/session94/gates/`)

- Arity-proof `arity_check.py`: 16/16 PASS, `stream_setup` declared=3, стек-аргументов нет.
- `prerun_verify.py --profile v37`: PASS (хуки 16/16, пролог `0x11b0a90` совпал, музыка v0.40.0).
- `stock_integrity.py`: PASS, problems=[]; `chain_audit.py`: PASS (обновлён `evidence/ours-chain.json`
  под v0.40.0); `sref_range_check.py`: наша строка 198193 внутри стокового блока.
- `check_bank_sync.py`: budu AWC 4 325 856 Б `0398e53e…` ↔ BankSizes `size=loaded=4325856` → **SYNC OK**.
- `vicerpf mod check`: 21 файл, 0 ошибок, 3 известных warning; `verify --deep` установленного слоя:
  audio 104 архива / 7285 записей / 0 проблем, data 42 / 23075 / 0 проблем.
- Read-back из `VODKA\mods\rpf\audio.rpf`: `budu_tvoim_pesikom.awc` 4 325 856 Б `0398e53e…`;
  `core.metadata.rpf/85428c98e5b4a8a6` совпал со staging (BankSizes SYNC OK); стоковый
  `good_4_u.awc` из слоя = из стокового `audio.rpf` (`701f8d53…`).
- Кодек round-trip: decode/encode True/True; Python 129 тестов OK (2 skip), Rust 12/12 OK.

## Состояние

- `session.py prepare --closed --id 94 --staging work/session92/staging-v0.40.0
  --probe work/probe/konchelga_probe_v0.28.0.dll` → **READY**: мод 0.40.0, audio SHA
  `4ba23743…01c4`, хуки `af71b115…` (v0.6.0) + `68cb67ce…` (c208), проба `6732a310…`.
- `session.py check` → STATUS OK. Бэкап v0.5.5 — `work/session94/rollback/`.

## Что делает владелец

1. **Первый запуск — stock-smoke (обязателен для первого write-хука):** включить **Flash FM**
   ~1 мин, затем **POSHLAYA MOLLY**; если заиграет **2 PHONES** (стоковая entry 1) — дать ей
   поиграть. Убедиться: сток звучит полноценно, краша нет.
2. Если заиграл **наш трек** («Буду твоим пёсиком» / «Райские цветы») — **слушать до конца
   ротации (~196 с)** или до обрыва, затем закрыть игру.
3. Если нашей entry не выбралось (играет только 2 PHONES) — закрыть игру и повторить запуск
   (выбор entry 0/1 случаен; в 39/42 наша не выбиралась) — **до 3–4 запусков**. В каждом запуске
   включать POSHLAYA MOLLY на ~1 мин.
4. Сообщить: сколько секунд слышна наша музыка (по ощущениям), была ли перебивка/фолбэк, краш.

## Объективный гейт прогона 43

- В `konchelga_runtime_hooks.log` для нашей станции строки
  `f88_fix obj=… station=0xec536d31 before=<N> after=0.0000` (before > 0) и **ни одной** `f88_fix`
  для стоковых станций (Flash FM и т.д.).
- У нашей деки (`d350=196.3410`, wave `0xd7082b91`, провайдер `0x38ba`) в `state5_eval`:
  `f88=0.0000`, `ret=0x0` десятки тиков, `p340=0005000B000038BA` держится; `kill reason=7
  caller=0x4fd405c` — только на EOF (позиция ≈ 196 с), а не на ~1 с.
- Контроль (Flash FM / 2 PHONES) жив; в `probe.log` `readpath` растёт без обрыва.
- **Если при `f88=0` и выбранной entry всё ещё ~1 с — гипотеза f88 неверна: успех не объявлять,
  вернуть на разбор.**

## Откат

```powershell
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 95 `
  --staging "work\session92\staging-v0.40.0" --no-hooks
```
(или вернуть `work\session94\rollback\konchelga_runtime_hooks-v0.5.5.asi` в `VODKA\plugins\.disabled\`
перед prepare).
