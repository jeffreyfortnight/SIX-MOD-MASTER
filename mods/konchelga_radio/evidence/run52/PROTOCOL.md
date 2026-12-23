# Прогон 52 · ПРОТОКОЛ (сессия 104 → повтор сессия 105)

> **Статус (обновлено 23.12.2026):** первый прогон 52 (3 запуска, сессия 104) **INVALID —
> инструментальный отказ**: два бага пробы v0.36.0 обнулили `ring`-строки и `g1`/`gate_*`
> (D59, D60; разбор — [`ANALYSIS.md`](ANALYSIS.md)). Хуки v0.11.0, dbg-TL1 и bridge отработали
> штатно (21/21 `ok(0)`, 36546 `voice_start`, без крашей). Исправлено в пробе **v0.37.0**
> (27/27 Rust, SHA `c86cba8c…e8c9c`); повтор подготовлен сессией 105:
> `session.py prepare --closed --id 105 --staging work\session104\staging-dbg-TL1
> --probe work\probe\konchelga_probe_v0.37.0.dll` → **READY** → `session.py finish --closed --id 105` → **CLOSED** (повтор **VALID**, `ANALYSIS.md` §5).
> **Единственная переменная повтора — проба v0.36.0 → v0.37.0 (только read-only фикс D59/D60);
> dbg-TL1 и хуки v0.11.0 не менялись. v0.41.0 не ставится (D45).**

## 0. Сценарий повтора (сессия 105, владелец тестирует только нашу станцию)

- Стартовый 2-мин stock-smoke `detour20` **уже пройден** в запусках 1–3 первого прогона 52
  (21/21 `ok(0)`, 36546 `voice_start`, Flash FM звучал нормально, крашей нет); хуки не менялись,
  поэтому **Flash FM в повторе не обязателен** — включать только **POSHLAYA MOLLY**.
- **Контроль внутренний:** наш `song=4990` (`u32[[wave+0xC0]+4]`) vs любой стоковый декодер в
  том же логе (`ring`/`voice`), плюс зафиксированный слышимый Flash FM из первого прогона 52.
- 1–3 запуска по ~60–90 с на POSHLAYA MOLLY; зафиксировать секунды нашего трека/тишины,
  перебивки/рекламу, краши; закрыть игру, отчитаться, затем `session.py finish --closed --id 105`.
- **Fail-fast после запуска 1 (агент):** в `logs\konchelga-probe.log` проверить
  `leafwatch thread started ... version=0.37.0`, **наличие `dec_ok=1`**, **наличие строк `ring`**
  (`sid`/`fill`/`free`/`cap`/`pos`, в т.ч. с `song=0x137e` = 4990 у нас), и `gate_mgr` ≠ 0 в
  `s4_gate` (ожидается `base + 0xa9256e8`). Если `ring` или `dec_ok=1` нет — стоп, не жечь
  запуски. Если `gate_mgr=0` — D60 не исправлен, стоп.

## 1. Что установлено (проверено гейтами и `session.py check`)

| Компонент | Значение |
|---|---|
| Мод | `Konchelga FM native demo` `0.40.0`, 21 файл; стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`, см. [`DBG_TL1.md`](DBG_TL1.md)) |
| Слой | `audio.rpf` SHA-256 `c7d2151055719983cb111158446da003caa24c50d10a726533477c6810285d19` (пересобран из dbg-TL1: от v0.40.0 отличается ровно одной переменной — музыкой `721304c4…fd6`, SHA `395982c0…e72`; исходный `work/session92/staging-v0.40.0` не тронут) |
| Хуки | `konchelga_runtime_hooks.asi` **v0.11.0** `7b539c81766b37df2e758c96ec3857bd230a0d8f2c0fc54dfab2a40bb8aca318` — **21 хук, все read-only**, новый `detour20` = `voice_start FUN_14007fc70` (1 арг `rcx=voice`); arity **21/21 PASS**, prerun `--profile dbg-tl1` **PASS** |
| Доп. хук | `konchelga_c208_hook.asi` `68cb67ce4c82bacda3cd8aef305469714d2c2d1d8491007b0ff7c7bb54d27f24` (без изменений) |
| Проба | `konchelga_probe.dll` **v0.36.0** `068d16463e3621a03c79c0b7f89cd3aa811e8e339bb3f7226bbb5e2f3c5eabab` (Rust-тесты **27/27**) |
| VISE | `xinput1_4.dll` **active** (`75fbb1ac…712d`), `vise: active=True`; загрузчик `vicerpf_mods.dll` active |
| Откат | обычный стейджинг `work/session92/staging-v0.40.0` (`audio.rpf` SHA `4ba23743…01c4`); бинарники v0.10.0/v0.35.0 — `work/session104/backup/` и `work/session102/backup/` |

**Гейты офлайн (сессия 104):** `prerun_verify.py --profile dbg-tl1` → **PASS**
(`work/session104/gates/prerun_dbg_tl1.json`; TL `count=1`, entries `[{row:98219, hash:0x29c9079d,
class:15}]`, `row1_value=0`, `row1_relocated=false`; RTT/chain те же, что v0.37/v0.40; хуки 21/21,
arity errors `[]`). Негатив `--profile v37` на dbg-TL1 → **FAIL** (ожидаемо: TL count=2/2 PHONES
нет); исходный v0.40.0 `--profile v37` → PASS. `arity_check.py` → 21/21 PASS
(`work/session104/gates/hook_arity_callsites.json`). `vicerpf mod check` → 0 errors, 3 warnings
(добавляемые AWC/иконка — как в v0.40.0; `work/session104/gates/mod_check_dbg_tl1.txt`).
Python-тесты 146 OK / 4 skip.

**Важно про 2-мин stock-smoke (правило 2):** `detour20` на `0x7FC70` прошёл arity+prologue
офлайн, но 2-минутный stock-smoke физически требует запуска игры, а сессия 104 игру не
запускает. Поэтому **первые ~2 минуты запуска 1 владелец слушает стоковую станцию (Flash FM)**:
это одновременно stock-smoke нового detour'а и слышимый контроль в том же прогоне. Только после
чистых 2 минут (нормальный звук, без крашей/тишины) можно переключаться на нашу станцию.
Если сток молчит/сломан — **STOP**, запуск невалиден, цель не проверяем.

## 2. Что нового в логах (читать перед разбором)

- **Хуки v0.11.0:** в `konchelga_runtime_hooks.log` — заголовок `v0.11.0 session 104`, 21 строка
  `status=ok(0)`; события `voice_start` (`voice=`, `dec=`, `sid=`, `flags=`, `pos=`, `total=`,
  `cap=`, `fill=`). `detour20` читает `voice+0x60/+0x68/+0xAC/+0xDC/+0x114` и `dec+0x100` и
  публикует запись в shared memory `Local\KonchelgaVoiceBridge.v1` (read-only для игры).
- **Проба v0.36.0:** в `konchelga-probe.log` — `leafwatch thread started ... version=0.36.0`;
  one-shot строки **`voice`** из бриджа (`seq, voice, dec, dec_ok, dec_vt, sid, flags, pos,
  total, cap, fill, arr, caller`) и периодические (каждый 220-мс тик) строки **`ring`** для
  захваченных декодеров (`sid, dec, dec_ok, cap, fill, write, free, sections, pos, total,
  vflags, song, hb, dsmp, arr`, плюс `hb_state=`). `free = cap - fill` — свободное место
  (space-гейт помпы). В `s4_gate`/`state_trace` добавлены `gate_r1` (`+0x1e08`), `gate_r2`
  (`+0x2408`), `gate_ep` (`+0x2a08`); в `wave` — `w+0xc0`, `[w+0xc0]+4`, `+0xc`.
- **dbg-TL1:** на нашей станции в TL только наш трек `0x29C9079D` (2 PHONES из нашего TL убран;
  стоковые станции не тронуты). Поэтому 2 PHONES **больше не контроль на нашей станции** —
  контроль только стоковая станция (Flash FM и др.) и стоковые вставки/реклама на нашей.

## 3. Сценарий для владельца (дословно)

1. **Запуск 1.** Войти в игру → включить **Flash FM** (сток) и слушать **~2 минуты**:
   нормальный звук, без крашей, без пропаданий. Это **2-мин stock-smoke** для `detour20` и
   слышимый контроль. Если что-то не так — закрыть и отчитаться, дальше не идти.
2. Не закрывая игру, переключить на **POSHLAYA MOLLY**. Слушать **~1–2 минуты** (ожидаемый
   паттерн: наш трек каждый цикл — ~1 с звука → тишина → повтор; зафиксировать фактические
   секунды музыки/тишины, что играло до/после, перебивки/рекламу, краши). Закрыть игру и
   **отчитаться агенту, НЕ открывая игру снова** — точка fail-fast.
3. **Fail-fast после запуска 1 (агент, без новых запусков):** проверить свежесть логов,
   `21/21 status=ok(0)`, версию пробы `0.36.0`, наличие строк `voice` и `ring`, падение/краш.
   Если fail — **стоп, не жечь запуски 2–3**; чинить/разбирать. Если PASS — владелец делает
   запуски 2–3.
4. **Запуски 2–3 (по 1–2 минуты):** в каждом запуске сначала 15–30 с **Flash FM** (свежий
   слышимый контроль в том же запуске), затем **POSHLAYA MOLLY** ~60–90 с (до 2 повторов
   цикла), записать секунды/паттерн, закрыть игру, отчитаться. **Всего 2–3 запуска**, не больше.
5. После последнего закрытия: `session.py finish --closed --id 104` (агент/владелец), логи
   в `work/session104/logs/`, разбор `radio81.py` (schema `run52-radio81/4`).

## 4. Стоп-проверка после запуска 1 (fail-fast)

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log, C:\unreal_project\VODKA\logs\konchelga-probe.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "^# konchelga|^# hook|voice_start"
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "leafwatch thread started|version=0.36.0|\tvoice\t|\tring\t" |
  Select-Object -First 20
```

**Критерии PASS (все обязательны; для повтора сессии 105 читать `version=0.37.0` вместо `0.36.0`,
`dec_ok=1` и `gate_mgr ≠ 0` — см. раздел 0 и D59/D60):**
- все четыре лога **свежие** (после запуска 1), в `vise.log` `loaded=…` без `loaded=0`;
- в hooks-логе `# konchelga runtime hooks v0.11.0 session 104`, **21/21 `status=ok(0)`**,
  есть `voice_start` строки (или хотя бы `# hook … voice_start … status=ok(0)`);
- в probe-логе `leafwatch thread started ... version=0.36.0`, есть строки **`voice`** с
  `dec_ok=1` (младшие 24 бита `dec_vt` = `0x5f4730`, базовый адрес образа обычно даёт
  `0x14065f4730`) и строки **`ring`** с `sid=`/`fill=`/`free=`/`cap=`/`pos=`;
- сток (Flash FM) в запуске 1 звучал нормально 2 минуты, крашей нет.

**Если `voice`/`ring` строк нет** — бридж/проба не сработали (или не поймали ни одного
`voice_start`): это **fail-fast**, запуски 2–3 не делать, разбирать установку/логи.
**Если хуки не встали** (`<21 ok(0)`/`loaded=0`) — стоп, чинить VISE; не жечь запуски.

## 5. Решающая таблица run52 (наш vs контроль)

| Наблюдение (наш vs контроль) | Вывод |
|---|---|
| `ring.fill→0` и `space<=0` (`free<=0`) у нас, `fill>0`/`free>0` у контроля | **H-DECODE подтверждён** (подача встаёт) → причина A1_CACHE, data/config-правка только с байт-доказательством |
| `ring.fill>0` у нас, но `s1`/`voice+0xAC` (`pos` в `ring`/`voice`) встают | проблема **ниже кольца** (чтение голосом) → другой RE |
| `voice_start`/`voice` для нашего `sid` **не вызван** (нет нашей строки `voice`, а у контроля есть) | у нашего провайдера **нет голоса** → отдельный узел (создание голоса) |
| A2: `v/w/h` (`gate_v`/`gate_w`/`gate_b`, `gate_r1/r2/ep`) меняются вокруг `vtable+0x48`, `g2` падает (`gate_r1/gate_r2`, `g2=0`) | причина A2 найдена → точечная правка (отдельная сессия, D45) |

Дополнительно (не в таблице, но фиксировать): если в логах `ring` у нашего декодера нет ни
одной строки, но `voice` с нашим `sid` есть — смотреть `dec_vt`/`dec_ok` (валиден ли декодер);
если строк `voice` нет вообще — нет `voice_start` (хук/провайдер не дошёл до голоса).
Калибровка прежняя: **`state 5 ≠ звук`**; эталон — слышимый сток в том же прогоне; молчащий
контроль/сломанные хуки → `INVALID`, выводов о переменной нет.

## 6. Обратимость / откат

- dbg-TL1 — **не фикс и не v0.41.0**; откат: после `session.py finish --closed --id 104`
  выполнить `session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0`
  (обычный v0.40.0: `audio.rpf` SHA вернётся `4ba23743…01c4`), при необходимости вернуть
  бинарники хуков v0.10.0 / пробы v0.35.0 из `work/session104/backup/` или
  `work/session102/backup/`.
- `work/session104/staging-dbg-TL1`, `session.json`, `logs/`, отчёты гейтов в git **не
  коммитить**; в репозитории — только документ `DBG_TL1.md`, этот протокол и инструменты.
- После закрытия игры отчёт владельца — `RUN52_OBSERVATION.md` (создаётся по факту), разбор
  логов и вердикт по таблице — отдельным шагом/в следующей сессии.
