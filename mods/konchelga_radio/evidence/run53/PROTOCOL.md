# Прогон 53 · ПРОТОКОЛ (сессия 107 CLOSED, повтор VALID)

> **Статус (обновлено 23.12.2026):** первый прогон 53 (сессия 106, 3 запуска, v0.38.0)
> **INVALID для решающей таблицы A1 — инструментальный отказ (D61/D62)**: `cache`-строк 0,
> `decseek` blk_* мусор; хуки/bridge/ring/handle/s4_gate валидны (разбор — `ANALYSIS.md`).
> Исправлено в пробе **v0.39.0** (`3df7eae7…2714f`, 28/28 Rust); повтор подготовлен сессией 107:
> `session.py prepare --closed --id 107 --staging work\session104\staging-dbg-TL1
> --probe work\probe\konchelga_probe_v0.39.0.dll` → **READY** → `session.py finish --closed --id 107` → **CLOSED** (повтор **VALID**, `ANALYSIS.md` §5).
> **Единственная переменная повтора — проба v0.38.0 → v0.39.0 (read-only фикс D61/D62);
> dbg-TL1 и хуки v0.11.0 не менялись. v0.41.0 не ставится (D45/D58); PLAN B отложен до прогона 100.**

## 1. Что установлено

| Компонент | Значение |
|---|---|
| Мод | `Konchelga FM native demo` `0.40.0`, 21 файл; стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`, `audio.rpf c7d21510…5d19`, в нашем TL только наш трек) |
| Хуки | **v0.11.0** `7b539c81…a318` (21 read-only, `detour20 voice_start` + бридж `Local\KonchelgaVoiceBridge.v1`), arity **21/21 PASS**; c208 `68cb67ce…7f24` |
| Проба | **v0.38.0** `f942d444…466e24` (**28/28** Rust; `voice`/`ring`/`gate` v0.37.0 + `cache`/`decseek`/`handle`), `radio81.py` schema `run53-radio81/5` (**147 OK / 4 skip**) |
| Гейты | `prerun_verify --profile dbg-tl1` PASS; `session.py check` → `STATUS: OK` |

## 2. Что нового в логах (читать перед разбором)

- `cache` (каждый тик для нашего `wave`, `song=4990`): `cache = *(u64*)(wave+0xC8)`,
  `count=u16[cache+8]`, `read` (прочитано записей), `free` (свободных слотов), `owns` (наших записей
  с `song=4990`), `loaded` (`state==4`), `evicted` (`state==5` или `state>3 && refcount==0`),
  `blkq=A/B` (`DAT_149ae8c74/84`), `loadq=tail/head` (`DAT_149ab8178/74`), `ours` =
  `{block}:{state}:{refcount}:{data_ptr}` через `;`.
- `decseek` (каждый тик для каждого watched декодера): `act=[dec+0xf4]`, `blk_st/blk_cnt/blk_lim`
  (активный блок `dec + act*0xc + 2`: `+0x20` state, `+0x4c` счётчик, `+0x50` лимит), `seek0`,
  `gate` (`DAT_149ae8c90 + [dec+0x5b58]*0xc`), `gate_b8`, `gate_c0`, `vta8_ok` (`vtable+0xa8 ==
  0x4E64710`), `d10/d18/d4/dc`, `f9`.
- `handle` (каждый тик для нашей деки): `h=u16[deck+0x50]`, `v/w/b` (`mgr+0x608+h*8`),
  `limit`, `r1/r2` (refcount#1 `+0x1e08`, #2 `+0x2408`), `ep` (`+0x2a08`), `free_head`,
  A2-c `d94/d9c/d340/d348/p62a`, `st61c`.

## 3. Сценарий для владельца

1. **1–3 запуска** по ~60–90 с на **POSHLAYA MOLLY** (только наша станция; 2-мин stock-smoke
   `detour20` пройден в первом прогоне 52, хуки не менялись → Flash FM не обязателен).
   Зафиксировать секунды нашего трека/тишины, перебивки/рекламу, краши; закрыть игру, отчитаться.
2. **Контроль внутренний:** наш `song=4990` vs любой стоковый декодер в том же логе (`ring`,
   `cache`, `decseek`), плюс слышимый Flash FM из первого прогона 52.
3. После последнего закрытия: `session.py finish --closed --id 107`, `radio81.py` (schema
   `run53-radio81/5`), вердикт по решающей таблице.

## 4. Fail-fast после запуска 1 (агент, без новых запусков)

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log, C:\unreal_project\VODKA\logs\konchelga-probe.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "version=0.38.0" | Select-Object -First 3
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tcache\t' | Select-Object -First 3
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tdecseek\t' | Select-Object -First 3
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\thandle\t' | Select-Object -First 3
```

**Критерии PASS (все обязательны):** все 4 лога свежие; `vise.log` `loaded=2`; 21/21 `ok(0)`;
`version=0.39.0`; есть строки `ring` (`dec_ok=1`), `cache` (`song=4990`, не `wave_not_found`), `decseek` (`seek0` число, `blk_cnt/blk_lim` не мусор), `handle`;
крашей нет. Если `cache`/`decseek`/`handle` нет — стоп, не жечь запуски 2–3.

## 5. Решающая таблица run53 (корни A1 / A2)

| Наблюдение | Вывод |
|---|---|
| `cache`: наших записей нет / все evict’нуты, `free=0` | A1 = **вытеснение** (kunaiss держит refcount `0x100000`) → правка удержания/регистрации |
| `cache`: записи есть, `state!=4`, `owns>0`, `loaded=0`, данные не грузятся | A1 = **stream-запрос не происходит** (cfg/порядок `song=4990`) |
| `decseek`: `blk_cnt>=blk_lim` / `seek0=0` / `gate_b8!=0` / `vta8_ok=0` сразу | A1 = **seek/block-таблица** или гейт помпы (но D58: данных дефекта нет → рантайм) |
| `handle`: `v=0x7fffffff` всегда, `r2=-1`, писатель `FUN_140035c50` не вызван | A2 = **аллокация не триггерится** → тот же stream-путь, что A1 |
| `handle`: `v` менялся/сбрасывался, `r2` переходил `-1→1→0` | A2 = **освобождение/конкуренция** (`FUN_14006ff90` / sweep `FUN_144ecea30`) → отдельный узел |

Калибровка прежняя: `state 5 ≠ звук`; эталон — слышимый сток в том же прогоне; молчащий
контроль/сломанные хуки → `INVALID`, выводов о переменной нет.

## 6. Обратимость

- `session.py finish --closed --id 107`; откат на `work/session92/staging-v0.40.0`:
  `session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0`;
  бинарники пробы v0.37.0 — `work/probe/` и `work/session105/backup/`.
