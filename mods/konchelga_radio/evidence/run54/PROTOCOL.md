# Прогон 54 · ПРОТОКОЛ (сессия 108, READY)

> **Статус (23.12.2026):** подготовлен сессией 108; игра **не запускалась**, `prepare` выполнен
> (READY). **Единственная переменная прогона:** проба v0.39.0 → **v0.40.0** (A1: `blk_st`/ring/
> `stop_branch`; A2: D63 deref + `vw_*` + `v_writer`; read-only) и хуки v0.11.0 → **v0.12.0**
> (22-й read-only detour21 `v_writer` на `FUN_140035c50`, холодный путь). Слой dbg-TL1
> (`c7d21510…5d19`) не менялся. **v0.41.0 не ставится** (D45/D58); PLAN B отложен до прогона 100.
>
> **Перед разбором:** все A2-числа прошлых прогонов (run52/53: `v=0x7fffffff`, `r1=32768`,
> `r2=-32768`, `limit=2147483649`, `g1/gate_*`) — **артефакт D63** (проба читала BSS без deref) и
> снимаются; `handle`/`s4_gate` в run54 — первые валидные значения A2.

## 1. Что установлено

| Компонент | Значение |
|---|---|
| Мод | `Konchelga FM native demo` `0.40.0`, 21 файл; стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`, `audio.rpf c7d21510…5d19`, в нашем TL только наш трек) |
| Хуки | **v0.12.0** `44783a5d…df3a` (22 read-only; новый `detour21 v_writer` на `FUN_140035c50` `0x35C50`, 4 арг., пролог 21 Б: `66 81 fa ff 02 77 21 0f b7 c2 66 f0 ff 8c 41 08 1e 00 00 75 13`; пишет `Local\KonchelgaVWriterBridge.v1`), arity **22/22 PASS** |
| Проба | **v0.40.0** `c7b3ec42…44ef` (**33/33** Rust: 28 + 4 синтетических шага 3 + `synthetic_vwriter_entry_and_handle_summary`), `radio81.py` schema **`run54-radio81/6`** (**148 OK / 4 skip**) |
| Аудит offset’ов | `probe_offset_audit.py` → **PASS** (89 проверок, 0 FAIL; `work/session108/offset_audit.txt`) — гейт анти-INVALID D59–D63 |
| Гейты | `prerun_verify.py --profile dbg-tl1` → **PASS** (22/22 прологов, `arity_errors=[]`, калибровка `stream_ready=8`), `arity_check.py` → **22/22 PASS**; `work/session108/{prerun_dbg_tl1.json,hook_arity_callsites.json}` |

## 2. Что нового в логах (читать перед разбором)

- **`decseek`** (каждый тик 220 мс на watched декодер; сохранены все поля v0.39.0, добавлены):
  - `ring_cap` (`u32[dec+0x10c]`), `ring_fill` (`i32[*(u64*)(dec+0x138)+8]`), `ring_free = cap - fill`;
  - `blkq=q0/q1` (`u32[base+0x9AE8C74]/[+0x9AE8C84]`), `free_xapu` (`u32[base+0x9AE8C6C]` — свободные
    XApu-слоты; 0 → диспетчер blkq встанет);
  - `len_ok` = `seek0 in 1..=640` (`FUN_144e64710`: `bytes-2 < 0x281`; лимит XApu-слота `0x280`);
  - **`stop_branch`** — производное от прочитанных полей: какая ветка `return 0` помпы
    `FUN_144e641f0` сработала бы сейчас (порядок дизассемблера, сверено с `0x4e64221..0x4e643a2`):
    `gate_b8` → `gate_c0`/`consume` (`blk_st==1`) → `blk_st` (`∉{0,1}`) → `eof`/`skip_page`
    (`seek0==0`) → `seek_unknown` (указатель пакета нечитаем) → `space` (`ring_free <= 2*d4`) →
    `vta8_custom` (`vtable+0xa8 != 0x4E64710`) → **`vta8_len`** (`seek0 > 640`) → `pass`
    (помпа должна поставить запрос и выставить `blk_st=1`).
- **`handle`** (наш дек, каждый тик): **D63 исправлен** — `dev=*(u64*)(base+0xA924088)`,
  `mgr=dev+0x1660`, `limit=u32[dev+0x1548]`; `v/w/b/r1/r2/ep/gate_ok/g2` теперь настоящие.
  Добавлены поля v-writer’а: `vw_total` (всего записей в бридже), `vw_hits` (записей с нашим `h`),
  и последняя запись для нашего `h`: `vw_p3`, `vw_p4`, `vw_r1b`, `vw_r1a`, `vw_v`, `vw_w`,
  `vw_caller`, `vw_age_ms` (`?` если для нашего `h` записей не было — значения не выдумываются).
- **`v_writer`** (one-shot на каждую новую запись бриджа, **все** `h`, включая стоковые):
  `seq`, `h`, `param_3`, `param_4`, `r1_before`, `r1_after`, `v`, `w`, `caller` (RVA вызывающего
  `FUN_140035c00`), `mgr`, `t_ms`. Это единственный ненулевой писатель `v` (A2_VINIT §3).
- **`s4_gate`/`state_trace`**: `gate_mgr/limit/v/w/r1/r2/ep/g1/g2` — тоже через deref (D63).
- `cache` и `ring`/`voice` — без изменений (v0.39.0).

## 3. Сценарий для владельца

1. **2–3 запуска** по ~60–90 с на **POSHLAYA MOLLY** (наша станция; контроль — стоковые голоса
   в том же логе: `v_writer`/`handle`/`decseek` по стоковым `h`/декодерам; отдельный 2-мин
   stock-smoke не нужен — `detour21` холодный, но **smoke-условие**: если в запуске 1 нет ни одной
   строки `v_writer` и в `hooks.log` `v_writer=0/0`, стоп и разбор до запуска 2).
   Зафиксировать секунды нашего трека/тишины, перебивки, краши; закрыть игру, отчитаться.
2. После последнего закрытия: `session.py finish --closed --id 108`, затем
   `python mods\konchelga_radio\tools\radio81.py <logs> --out work\session108\radio81.json`
   (schema `run54-radio81/6`), вердикт по таблице §5.

## 4. Fail-fast после запуска 1 (агент, без новых запусков)

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log, C:\unreal_project\VODKA\logs\konchelga-probe.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "version=0.40.0" | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tdecseek\t' | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\thandle\t' | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tv_writer\t' | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "hook 21 v_writer|v_writer=" | Select-Object -First 3
```

**Критерии PASS (все обязательны):** все 4 лога свежие; `vise.log` `loaded=2`; в `hooks.log`
22/22 `status=ok(0)` и `# konchelga runtime hooks v0.12.0`; `version=0.40.0`; есть `ring`
(`dec_ok=1`), `cache` (`song=4990`, не `wave_not_found`), `decseek` с `stop_branch=` и
`ring_free=` (число, не `?`), `handle` с `dev=`/`vw_total=`; `v_writer`-строки есть (или
`v_writer=N/N` в stats > 0 — иначе стоп, detour21 не сработал); крашей нет.
Если `decseek`/`handle` пустые или `stop_branch` отсутствует — стоп, не жечь запуски 2–3.

## 5. Решающая таблица run54 (корни A1 / A2)

| Наблюдение | Вывод |
|---|---|
| `decseek`: `stop_branch=vta8_len` (`seek0>640`, `len_ok=0`) при `gate_b8=1`, `blk_st=0`, `ring_free>2*d4`; до обрыва — `pass`/`space` | A1 = **гейт размера пакета `FUN_144e64710`** (`len ≤ 640`), подтверждён рантаймом (A1_TRANSFER §6) → причина в данных (VBR-пакеты нашего AWC > 640 Б): data-рычаг — перекодировать ≤ 640 Б (CBR 128k/20 мс = 320 Б), оформить `AWC_DEFECT.md`; v0.41.0 — только по решению владельца |
| `decseek`: `stop_branch=space` держится (fill не падает, `ring_free<=3840`) | A1 = ring не осушается (consume `FUN_144e64b10`/`FUN_144e64570` не забирает) → RE consume-ветки |
| `decseek`: `stop_branch=gate_c0` держится (`blk_st=1`, `gate≠5`) | A1 = результат XApu не приходит (`FUN_144eaa840`) → RE доставки результата |
| `decseek`: `blk_st` застрял `∉{0,1}` | A1 = **активный блок не сбрасывается** (`FUN_144e64570`/`vtable+0xa0`) → RE этой ветки |
| `decseek`: `stop_branch=eof` (`blk_cnt>=blk_lim`) | A1 = EOF-ветка `FUN_144e65070` (переключение буфера/конец трека) → RE `0x4E65070` |
| `handle`: `gate_ok=0` из-за `w&0x7fff==0x7fff` (сентинель) и/или `r2=-1` | A2 = хендл освобождён `FUN_14006ff90` (sweep `FUN_144ecea30` при `r2=0 && r1=0` три визита) → условие удержания |
| `handle`: `gate_ok=0` из-за `v>limit`; `v_writer` даёт запись для нашего `h` (`param_4=v`, `caller`) | A2 = дедлайн взведён вызывающим `caller` (RVA из строки) → трассировать caller до data-поля (A2_VINIT §3) |
| `handle`: `gate_ok=1`, но `state=4` не растёт | A2 = гейт пройден, промоушен 4→5 не срабатывает → RE ветки после гейта (`FUN_140127220`: `state==6`?/ветка `vtbl+0x20`) |
| `v_writer`: для нашего `h` вызовов нет (`vw_hits=0`, `v=0`, `w≠0xffff`), у стоковых — есть | A2 = `v` не взводится (r1 не падает в 0 / нет сообщения-дедлайна `FUN_14007d440`/`FUN_140c40d90`) → путь state 3→4 / stream_setup |
| `v_writer`: для нашего `h` есть запись с `param_4=0x80000001` (или иным сентинелем) | A2 = **caller кормит сентинель** → трассировать `caller` до data-поля |
| `v_writer`: строк нет вообще (0/0 в stats) | инструментальный отказ detour21 → стоп, разбор хука (не вывод о A2) |

Калибровка прежняя: `state 5 ≠ звук`; эталон — слышимый сток в том же прогоне; молчащий
контроль/сломанные хуки → `INVALID`, выводов о переменной нет.

## 6. Обратимость

- `session.py finish --closed --id 108`; откат на `work/session92/staging-v0.40.0`:
  `session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0`;
  бинарники хуков/пробы — `work/session104/backup/` (v0.11.0, v0.39.0) и `work/session108/`.
