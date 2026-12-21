# Прогон 44 · диагностический: кто освобождает провайдера и кто держит state=4 (сессия 95)

**Одна переменная — инструментация, всё read-only.** Слой v0.40.0 (`audio.rpf` `4ba23743…01c4`, AWC budu
`4325856` Б `0398e53e…`, BankSizes) и сток не меняются. Хуки v0.7.0 (17 хуков, **write-хук f88 откачен** —
D46, плагин снова 100% read-only), проба v0.29.0 (`s4_gate`, `state_trace`).

## Что установлено офлайн (сессия 95, RE — см. `RE/`)

- `RE/DIFF41_43.md` — поля нашей деки vs стоковых в одинаковых фазах (run41/run43): p348, p328/f328_18, d388,
  flag3a0/sect_count, d94, st61c — не различают; главный кандидат A1 — **валидность pool-слота провайдера**.
- `RE/RELEASE_BLOCK.md` — блок `f94==2` в `state5_eval 0x126F60` никого не освобождает; `ret=1` = оба геттера
  `FUN_144da31b0` вернули 0 при сыром `p340=0005000B000038BA` → таблица `[pool 5][slot 11]` уже не содержит
  0x38BA. Слот освобождает `FUN_144dde700(provider, pool)` (0x4DDE700) — вызывается деструкторами провайдеров
  (vtable+0x50). Кандидат (д): `f88` входит в `stream_ready 0x245BA80` через `position(obj)` → стартовый офсет
  провайдера ≈ f88.
- `RE/STATE4_TO_5.md` — диспетчер `0x4FD4020` (hot), гейт `4→5` — `FUN_140127220` (hot): `FUN_1451cca70(h)`
  (таблица голосового менеджера `DAT_14a924088+0x1660`: `v=u32[mgr+0x608+h*8]`, `w=u16[mgr+0x60c+h*8]`,
  `v <= u32[DAT_14a924088+0x1548]`, `(w&0x7fff)!=0x7fff`), `FUN_140279ff0(h)`, vtable+0x48, повторный
  `FUN_1451cca70`, затем `state=5`. Сток проходит 4→5 за 2–4 с; наша дека висит в state=4 без kill(3).
- `RE/PROVIDER_LIFECYCLE.md` — создание (`0x245BA80` → `0x149E6E0` → `0x149E720/750/820` → `0x16BB6C0` →
  `0x4A7AD0` → `0x513CCB0`), готовность `0x8404B0`, освобождение `0x4DDE700`, статусные поля pool-слота.

## Инструментация (B)

| Что | Где | Строки лога |
|---|---|---|
| B1 откат f88-write | `konchelga_runtime_hooks.c` detour8: блок `f88_fix` удалён, версия 0.7.0 | `f88_fix` больше не пишется |
| B2 `state5_delta` | detour13 (`state5_eval`): снапшот до/после orig; лог при `ret!=0`, любом изменении `f94/h340/h348/st61c/state`, и первые 3 eval каждой деки | `state5_delta obj=… station=… ret=… f94=a->b h340=…->… h348=…->… st61c=…->… state=…->… sect=… flag3a0=… d388=… p328=… f328_18=… d350=… out00=… f88=… prov_before=<hex> prov_after=<hex> prov_st=…->… prov_id=… prov_tbl=…->… st650=…->… st655=…->…` |
| B3 `release_eval` (detour16) | хук `0x4DDE700` (2 арг., arity PASS): лог каждого освобождения, чей table id в watch-list (id из слотов `p340/p348` нашей/Flash деки) + троттлинг остальных | `release_eval fn=0x4dde700 caller=0x… a0=… a1=… pool=… slot=… id_tbl=0x… id_alt=0x… id_tbl_after=0x… id_alt_after=0x… watch=… vtbl=0x… p7e=… pd4=… pfe=… ret=…` |
| B4 `state_gate` | **не ставился**: гейт `4→5` и сеттер state — hot/9-байтная функция; покрыт `s4_gate`/`state_trace` пробы | — |
| B5 проба v0.29.0 | `konchelga_stream_diag.rs`: `s4_gate` (для каждой деки ours/control в state=4), `state_trace` (на изменение state) | `s4_gate deck=… slot=0x… state=4->4 handle=… f94=… st61c=… st650=… st655=… prov={id,slot,pool} p340=… p348=… sect=… flag3a0=… d388=… f80=… f88=… d350=… p328=… f328_18=… gate_mgr=… gate_limit=… gate_v=… gate_w=… gate_b=… g1=… g2=… prov_ptr=… prov_d=… p618=… p626=… p630=… p633=… p639=… p63a=… p63b=…` / `state_trace … state=old->new …` |

Старое (`state5_eval`, `trigger`, `readpath`, `readpath_sect`, `kill_fields`, `kill_hex`) сохранено.

## Гейты (все зелёные, `work/session95/gates/`)

- arity `arity_check.py`: **17/17 PASS** (`release_eval 0x4dde700`: declared=2, call-site=59, стек-аргументов нет).
- Ревью «ни одной записи в память игры»: в исходнике хуков нет записей по указателям игры (только свои
  буферы/статики и лог); `f88_fix` в бинаре отсутствует.
- `prerun_verify.py --profile v37`: PASS (17 хуков, прологи совпали, музыка v0.40.0); `stock_integrity.py`: PASS;
  `chain_audit.py`: PASS; `sref_range_check.py`: PASS (198193 внутри стокового блока).
- `vicerpf mod check`: 21 файл, 0 ошибок, 3 известных warning; `verify --deep`: data 23075 / audio 7285, 0 проблем.
- Read-back `VODKA\mods\rpf\audio.rpf`: `budu_tvoim_pesikom.awc` 4 325 856 Б `0398e53e…`; BankSizes = staging
  (`41d70fc4…`); стоковый `good_4_u.awc` из слоя = из стокового `audio.rpf` (`701f8d53…`); `check_bank_sync` SYNC OK.
- Кодек round-trip True/True; Python 129 OK (2 skip); Rust 13/13 OK (12 + новый `state4_gate_and_provider_vectors_run43`).
- Слой v0.40.0 не менялся: audio SHA `4ba237434535fd8667058be08e1ceef69d2f62acd37a3d73f439279014ea01c4`.
- `session.py prepare --closed --id 95 --staging work/session92/staging-v0.40.0 --probe work/probe/konchelga_probe_v0.29.0.dll`
  → **READY** (`work/session95/session.json`): мод 0.40.0, хуки `21f874e6…` (v0.7.0) + `68cb67ce…` (c208),
  проба `588e4d18…` (v0.29.0); `session.py check` STATUS OK. Бэкапы: `work/session95/rollback/` (v0.6.0),
  `work/session94/rollback/` (v0.5.5, не удалять).

## Протокол для владельца (дословно)

1. Запустить игру. Сначала **Flash FM ~1 мин** (stock-smoke), затем **POSHLAYA MOLLY**.
2. Если играет 2 PHONES — дать доиграть ротацию (~3:35) и подождать после перебивки ещё ~30–60 с (окно
   предвыбора нашей entry). Если играет **наш трек** — слушать до конца (~196 с) или до обрыва, запомнить секунды.
3. Если наша entry не выбралась — закрыть игру и запустить заново; до **3–4 запусков** (выбор случаен).
4. Закрыть игру, написать: сколько секунд слышал нашу музыку, что играло до/после, были ли краши.

## Решающая таблица (зафиксирована до прогона)

| Наблюдение | Вывод | Следующий шаг |
|---|---|---|
| Наша дека в `state=5`, `state5_delta` ловит `f94 2→0` / `h340→sentinel` внутри eval; `release_eval` показывает branch X и входы | Кандидат корня №1 = X; DIFF с 2 PHONES того же прогона показывает отличающееся поле | Сессия 96: правка **данных** под X, не рантайм |
| Наша дека висит `state=4`; `s4_gate` показывает поле G, которое не достигает значения из A2, а стоковая дека проходит `4→5` с ним | Корень №2 = G (или планировщик предвыбора) | Сессия 96: правка под G |
| `st61c 3→-1` без промоушена, писатель из A2 объясняет сброс | Планировщик «сдался»; причина в писателе | Разбор писателя, таргетная правка |
| Наша entry не выбрана ни в одном из 3–4 запусков | INVALID для целевых вопросов (не провал гипотез) | Повторный прогон без изменений |
| Молчащий контроль (Flash FM / 2 PHONES) | INVALID (control failed) | Откат инструментации, разбор |

Калибровка: `f94/p340` — не абсолютный признак звука (правило 12), `state 5 ≠ звук` (правило 13);
эталон — слышимый контроль **в том же прогоне**.

## Ожидания по нашим двум UNKNOWN (из RE)

1. **A1 (кто освобождает провайдера):** при первом `state5_eval` с `f94=2` на нашей деке в state=5
   ожидается `state5_delta` с `h340` без изменений, `prov_st=1->2` (или `prov_after` пуст) и `ret=1` — либо
   `release_eval` с `watch=1` и id нашего провайдера (0x38BA-подобный, `pool=5`) и `caller=0x4dde6xx/0x4de13xx`
   (деструктор-обёртка). Тогда корень №1 — освобождение провайдера; кандидат (д) `f88`→стартовый офсет
   проверяется по времени создания/освобождения (в `release_eval`/`state5_delta` `f88` и `d350`).
2. **A2 (state=4):** наша дека в `state=4` (после EOF 2 PHONES) даст `s4_gate` каждые 2 с: сравнить `gate_v/gate_w/
   gate_b/gate_limit/g1/g2` с контрольной декой Flash FM в state=4 (она проходит 4→5 за 2–4 с). Если `g1=0` и
   `g2!=0` — гейт должен был убить `kill(3)`, но не убил → `FUN_140127220` не вызывался (диспетчер не тикает
   деку) — тогда смотреть `state_trace`. Если `g1=1` — второй `FUN_1451cca70` после `vtable+0x48` даёт 0;
   отличающееся поле голосового слота и будет G.

## Откат

```powershell
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 96 `
  --staging "work\session92\staging-v0.40.0" --probe work\probe\konchelga_probe_v0.28.0.dll
```
(хуки v0.6.0/v0.5.5 — в `work/session95/rollback/` и `work/session94/rollback/`).
