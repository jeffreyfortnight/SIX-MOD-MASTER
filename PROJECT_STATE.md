# Состояние проекта

Обновлено: 2026-12-23 (**сессия 108: офлайн-RE A1/A2 → причинные модели, гейт надёжности пробы
(анти-INVALID), проба v0.40.0 + хуки v0.12.0, прогон 54 READY; игра не запускалась**).
Базовый слой **v0.40.0** (`4ba23743…01c4`, исходный staging не менялся); установлен
**dbg-TL1** (`c7d21510…5d19`: у нашей станции в TL только наш трек, сток не тронут), хуки
**v0.12.0** (`44783a5d…df3a`, **22 read-only**, новый `detour21 v_writer` на `FUN_140035c50` +
бридж `Local\KonchelgaVWriterBridge.v1`), проба **v0.40.0** (`c7b3ec42…44ef`, **33/33** Rust-тестов:
D63 deref + `blk_st`/`ring`/`stop_branch` + `vw_*`/`v_writer`), c208 `68cb67ce…`.
Python-тесты **148 OK / 4 skip** (`radio81.py` schema `run54-radio81/6`). `session.py prepare --closed
--id 108 --staging work\session104\staging-dbg-TL1 --probe work\probe\konchelga_probe_v0.40.0.dll`
→ **READY**, `session.py check` → `STATUS: OK`; прогон 54 ждёт владельца.
v0.41.0 не ставится (D45/D58); PLAN B отложен до прогона 100 (решение владельца).

**RE сессии 108 (`evidence/run54/RE/`, прочитано в коде + сверено с логами run53; запуском не
проверялось):**
- **A1 — `A1_TRANSFER.md`:** помпа `FUN_144e641f0` встаёт на **гейте размера пакета**
  `FUN_144e64710` (`0x4E64710`): `local_34==1 && bytes-2 < 0x281` (len ≤ 640 Б = размер
  XApu-слота `0x280`), иначе return 0 и `block+0x10` не сдвигается → **вечный стоп декодера**.
  Наши Opus-пакеты VBR до **796 Б** (310/9818 > 640; 299/2095 страниц), у стока ровно 320 Б
  (CBR 128k, 20 мс) — совпадение с логом run53 точное (стоп на стр. 83/88/45 с `seek0=713/682/705`).
  `blk_st` пишут только помпа (`0/1`) и `stream_setup` (`0`); потребитель blkq —
  `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0` (кадровый менеджер, поэтому `blkq≈0`
  — норма); `loadq` — другая очередь. Это **data-рычаг** (перекодировать ≤ 640 Б), не рантайм-баг.
- **A2 — `A2_VINIT.md` + D63:** `DAT_14a924088` — **указатель** на кучный dev (0x3DD90 Б),
  `mgr = dev+0x1660`, `limit = u32[dev+0x1548]` (счётчик кадров); проба v0.37–v0.39 читала BSS
  без deref → **все `v/w/r1/r2/limit/g1/g2` в run52–53 невалидны (D63)**. Гейт `FUN_144da4540` =
  `(w&0x7fff)!=0x7fff && v<=limit` (u32). `v` пишет только `FUN_140035c50` при `r1→0` и
  `param_4>=limit` (дедлайн); при жизни хендла (`r1>0`) `v/w` не пишутся (свежий слот v=0 → гейт
  проходит); sweep `FUN_144ecea30` освобождает при `r2=0 && r1=0` три визита. Общего корня с A1 нет.

**Итог повтора run53 (сессия 107, VALID, `run53/ANALYSIS.md` §5):** A1 все ветки (a)/(b)/(c)
опровергнуты (кэш `state=4`/`refcount=1..2`, гейты помпы открыты, помпа пишет 1–3 с затем
`fill→0`); A2 — хендл не закрепляется (числа A2 из run53 сняты D63). Данные валидны (D58).

Живой снимок «сейчас» (без истории); история по сессиям — [CHANGELOG.md](CHANGELOG.md), стены и
реестр опровергнутого — [docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md), индекс прогонов —
[mods/konchelga_radio/evidence/README.md](mods/konchelga_radio/evidence/README.md).

## Сейчас

- **Цель:** заставить POSHLAYA MOLLY (`0xEC536D31`) играть наши два трека («Буду твоим пёсиком»,
  «Райские цветы») через нативный аудиодвижок игры. Наша станция — отдельная (не копия Flash FM);
  стоковые станции не трогаем, рантайм-подмену PCM и внешние плееры не используем. Пакет
  `core.radiostation.flash_fm.rpf` в v0.35.0 — лишь временный хост для нашего AWC (не финальная схема).
- **Состояние на сессию 108 (прогон 54 READY, 23.12.2026; игра не запускалась):**
  - **RE A1 (`run54/RE/A1_TRANSFER.md`):** помпа встаёт на гейте размера пакета `FUN_144e64710`
    (`len ≤ 640 Б`; наши VBR-пакеты до 796 Б, у стока 320 Б) — **data-рычаг**: перекодировать
    оба трека ≤ 640 Б (CBR 128k/20 мс = 320 Б) и оформить `AWC_DEFECT.md`; v0.41.0 **не ставится**
    в этой сессии (решение владельца). Ветки `blk_st`/`space`/`gate_c0`/`vta8_custom` — маловероятны,
    но проба v0.40.0 их различает (`stop_branch`).
  - **RE A2 (`run54/RE/A2_VINIT.md`) + D63:** `DAT_14a924088` — указатель (dev), `mgr=dev+0x1660`,
    `limit=u32[dev+0x1548]`; проба v0.37–v0.39 читала BSS → **числа A2 run52–53 сняты**. `v` пишет
    только `FUN_140035c50` при `r1→0`; гейт `(w&0x7fff)!=0x7fff && v<=limit`; sweep `FUN_144ecea30`
    освобождает при `r2=0 && r1=0` три визита.
  - **Инструментация run54 (сессия 108):** стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`,
    не менялся), хуки **v0.12.0** (`44783a5d…df3a`, **22 read-only**, `detour21 v_writer` на
    `FUN_140035c50` + бридж `Local\KonchelgaVWriterBridge.v1`), проба **v0.40.0** (`c7b3ec42…44ef`,
    **33/33** Rust: D63 deref в `handle` и `s4_gate`, `decseek` + `ring_cap/fill/free`/`blkq`/
    `free_xapu`/`len_ok`/`stop_branch`, `v_writer` + `vw_*` в `handle`), `radio81.py` schema
    `run54-radio81/6` (**148 OK / 4 skip**). Гейты: аудит offset’ов **89 PASS**, arity 22/22 PASS,
    `prerun_verify --profile dbg-tl1` PASS, `session.py check` OK.
  - **Протокол run54:** [`run54/PROTOCOL.md`](mods/konchelga_radio/evidence/run54/PROTOCOL.md) —
    2–3 запуска по 60–90 с на POSHLAYA MOLLY, fail-fast после запуска 1 (`version=0.40.0`,
    `stop_branch=`, `v_writer`/`vw_*`, 22/22 `ok(0)`); решающая таблица — в протоколе.
  - **Гейт надёжности пробы (анти-INVALID):** `probe/README.md`, `docs/WORK_HYGIENE.md`, `AI_CONTEXT.md`
    п. 11 — `prepare` запрещён, пока синтетические unit-тесты и `probe_offset_audit.py` не зелёные.
- **Состояние на сессию 107 (повтор run53 CLOSED, VALID, 23.12.2026):**
  - **Данные (офлайн, openRAGE v0.9.0):** наши AWC декодированы независимым инструментом целиком
    (196.341 с / 138.513 с, 0 обрывов, RMS совпадает с исходными opus; 9/6 блоков Opus 48 кГц),
    метаданные согласованы (`check_bank_sync` SYNC OK, `sref_range_check` — новые строки 198193/198194)
    → **дефекта данных нет**, `AWC_DEFECT.md` не пишется, v0.41.0 не ставится (D45); H-DECODE усилена.
  - **A1 (голос → кольцо):** найден hookable `voice_start FUN_14007fc70` (vtable `0x65F4F10[0]`,
    1 арг `rcx=voice`; пролог 12+ Б без RIP-relative); после него `voice+0x60` = декодер
    (vtable `0x65F4730`), `+0x68` sid, `+0xAC` pos, `+0xDC` total, `+0x114` flags (бит 27 streamed).
    Кольцо `decoder+0x100`: `cap=u32[+0xC]`, `sections=u32[+0x34]`, `arr=u64[+0x38]`,
    `fill=i32[*(arr)+8]`, `write=i32[*(arr)+4]`; block-cache get = `FUN_1411ca840 → FUN_1411ca900`
    (запись `0xB0`, ключ `block<<32|song`); `FUN_144d9fb90` — аксессор секции кольца, не cache get.
    Писатель `s1` в `.text` по-прежнему не идентифицирован (D53); H-DECODE — рабочая гипотеза;
    run52 измеряет `voice`/`ring` напрямую через мост из `detour20`.
  - **A2 (ветка `4→5`):** `FUN_140127220`, vtable деки `0x61DA120`, **`vtbl+0x48 = FUN_14080ea80`**
    (не `FUN_144f22a30` — тот 4-арг метод провайдеров, D56); `FUN_14080ea80` вызывает
    `FUN_14080ebb0`/`FUN_14080eac0` и **не пишет** `h`, `v`, `w`, `limit`, `deck+0x54`; R1′ опровергнута
    ранее (D55). **Повтор run52 (валидный `gate_mgr`) подтвердил A2-a:** `g1=0` на входе
    (`gate_v=0x7fffffff`, `gate_r2=-1`, `g2=0`), промоушен не доходит до `vtable+0x48`;
    остаток — почему менеджер голосов не выдаёт handle `0x00d8` (`mgr+0x608+h*8`).
  - **Инструментация run53 (сессия 106):** стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`),
    хуки **v0.11.0** (21 read-only, `detour20 voice_start` + бридж `Local\KonchelgaVoiceBridge.v1`),
    проба **v0.39.0** (`3df7eae7…2714f`: D61/D62 fixed `cache`/`decseek`/`handle`; **28/28** Rust),
    `radio81.py` schema `run53-radio81/5` (**147 OK / 4 skip**). Гейты: arity 21/21 PASS,
    `prerun_verify --profile dbg-tl1` PASS, `session.py check` OK.
  - **Протокол run53:** [`run53/PROTOCOL.md`](mods/konchelga_radio/evidence/run53/PROTOCOL.md) —
    1–3 запуска по 60–90 с на POSHLAYA MOLLY (только наша станция, Flash FM не обязателен),
    fail-fast после запуска 1 по `version=0.38.0`/`cache`/`decseek`/`handle`; решающая таблица —
    в протоколе. RE: `run53/RE/{A1_LOAD,A2_ISSUER,DATA_XCHECK}.md`.
  - **PLAN B:** [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md) — только документ, решение
    владельца: **отложен до прогона 100**, в сессии 106 не тронут.
  - Разбор run51 — `mods/konchelga_radio/evidence/run51/{ANALYSIS.md,RUN51_OBSERVATION.md,radio81.json,logs/,RE/}`.
  - Полного звучания нет; v0.41.0 не ставится (D45).

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, 2 трека в списке | работает | v0.11–v0.24 |
| Наш AWC звучит нативно (подмена стокового банка Flash FM) | работает | прогон 4 |
| Стоковый контент на нашей станции: entry 1 (2 PHONES) слышен, state 5, kill(7), мировой звук | работает | прогоны 24, 27–31, 34 (запуск 1) |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → стоковый good_4_u) | работает | прогон 27 |
| Наша цепочка entry 0: state 5 (запуск 1 прогона 34, ~116 с) / state 1 (прогоны 31 зап. 2, 32, 33), провайдер пуст | не звучит | прогоны 28, 29, 31, 34 |
| Ключ `0x4309e344` в runtime-карте `BankSizes` | найден (handle `0x1b310`) | прогоны 31–34 |
| Модель `leaf.bank = первый номер ключа в tail+4` | 9/9 стоковых треков, 4 прогона | прогоны 31–34 |
| Store 0 реестра `0x764E3A0[0]` — таблица контейнеров | опровергнуто: реестр schema 581, ключей нет | прогон 32 |
| Массив строк `BankSizes` в памяти — таблица контейнеров | опровергнуто: строка 24 Б, индекс 2021 ≠ `leaf.bank 0x9de` | прогон 33 |
| Таблица контейнеров = `keys[4990]` + карта `(key→id)`; наш ключ отсутствует | найдено сканом 12 ГиБ | прогон 34 |
| v0.36.0: `count` pre-index таблицы 1 4990 → 4991 без данных | краш на старте 6/6 (`0xC0000005` в `joaat`), откат | попытка прогона 35, `run35/CRASH.md` |
| Откат v0.35.0 после краша v0.36.0; контроль 2 PHONES; наша entry 0 | **валиден по контролю**: 1 запуск (~3 мин, 2 PHONES с валидным провайдером); наш дек state 5, `leaf.bank=0xffffffff` (147 сэмплов) | прогон 35, `run35/ANALYSIS.md` |
| Ключ `0x4309e344` в таблице контейнеров (`keys[]`) | отсутствует (`keys[4990]=0`); таблица строится `joaat(имя)` из pre-index таблицы 1 `sounds_common` | прогоны 34–35 |
| Прогон 36: контроль 2 PHONES, наша entry 0, дамп имён | **валиден по контролю**: 2 PHONES 48 сэмплов `0xfdf` + валидный провайдер; наша entry 0 48 сэмплов `0xffffffff`, state 5, пустой провайдер; `names: not_found` | прогон 36, `run36/ANALYSIS.md` |
| Прогон 37: v0.37.0, 4991-е имя контейнера | **наш трек услышан ≈1 с**; `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, провайдер создаётся (5 сэмплов против 90 у 2 PHONES); потом тишина/фолбэк на 2 PHONES, реклама и тишина на ~6:00; CONTROL OK, краша нет | прогон 37, `run37/ANALYSIS.md` |
| Прогон 38: v0.38.0, RTT_ value 0→1 | **наш трек («Буду твоим пёсиком») снова слышен ровно ~1 с**; дальше ~5 с тишины, 2 PHONES, реклама 3:40–4:00, тишина 4:00–5:00; догадка владельца о нестандартной стартовой позиции не проверена | прогон 38, `run38/RUN38_OBSERVATION.md` |
| Разбор логов прогона 38 (офлайн) | `f88=19.8490/35.8034` (RTT-правка не сработала), позиция 36.24→75.96, `kill(7)` не на EOF; 2 provider-тика против 89 → H1/H3 опровергнуты, H2 подтверждена | прогон 38, `run38/POSITION38.md` |
| Прогон 39 (3 запуска) | **наш трек не звучал ни в одном запуске**; 3-й запуск: 2 PHONES с первой секунды ~35 с → диджейская перебивка → тишина; телеметрия не разобрана | прогон 39, `run39/RUN39_OBSERVATION.md`, `run39/logs/` |
| Прогон 40 (v0.39.0, секционные маркеры) | **наш трек снова ~1 с с первой секунды**, затем ~5 с тишины, 2 PHONES, реклама 3:40–4:10; телеметрия не разобрана | прогон 40, `run40/RUN40_OBSERVATION.md`, `run40/logs/` |
| Прогон 41 (v0.40.0, BankSizes 4325856) | **наш трек снова ~1 с**, затем ~5–10 с тишины, 2 PHONES, реклама 3:40–5:30, 1 запуск ~6 мин, краша нет. Объективный гейт пройден: `size=4325856`, у нашей деки `sect_count=10` (тик 5) и провайдер, на тике 6 фолбэк на сток; причина обрыва — не длина банка и не пустая таблица секций | прогон 41, `run41/RUN41_OBSERVATION.md`, `run41/ANALYSIS.md`, `run41/logs/` |
| Прогон 42 (v0.40.0 + проба v0.28.0) | 1 запуск ~2 мин: только 2 PHONES до 1:50, нашей музыки не было; живое подтверждение триггера не получено (entry 0 не выбрана); на деке с нашим банком `f88=0`, `prov=0x1589d`, `state=4` 20 тиков | прогон 42, `run42/RUN42_OBSERVATION.md`, `run42/report.json`, `run42/scan.json`, `run42/logs/` |
| Прогон 43 (v0.40.0 + проба v0.28.0 + хуки v0.6.0, `f88_fix`) | 1 запуск ~6:39: 2 PHONES с первой секунды ~3 мин (215.2 с до EOF) → диджейская перебивка → тишина; Flash FM — порядок. `f88_fix` 8 строк только для `0xec536d31` (105.8297→0, 31.6332→0). **Наша entry 0:** попытка 1 — `state=5`, `f88=0`, `st61c=-1`, провайдера нет; попытка 2 — провайдер `0x37260` создан, но дека застряла в `state=4` (тики 75–129). Наш трек не звучал; успех не объявлен, вывод сессии 93 о предикате ревизован (`p348` пуст) | прогон 43, `run43/RUN43_OBSERVATION.md`, `run43/ANALYSIS.md`, `run43/report.json`, `run43/scan.json`, `run43/logs/` |
| Прогон 44 (v0.40.0 + хуки v0.7.0 + проба v0.29.0) | 3 запуска, контроль валиден, краша нет: зап.3 наш трек **~10 с** → тишина → 2 PHONES. **A1 подтверждён:** провайдер `0x3756` убит `kill(7)` на позиции 159.9175 из 196.341 с при уже нулевой таблице pool-слота; кто обнулил — не пойман (`release_eval` watch=0). A2 сужен: `g1=1`, `v=w=limit=0` у нас и у стока; в зап.3 наша дека прошла `4→5` | прогон 44, `run44/ANALYSIS.md`, `run44/logs/` |
| Прогон 45 (v0.40.0 + хуки v0.8.0 + проба v0.30.0) | 3 запуска, контроль валиден: зап.3 наш трек **~5 с** → ~10 с тишины → 2 PHONES. **Q1 caller релиза:** `release_eval v2` за 15 мс до `kill(7)` дал `caller=0x18370` (`FUN_140018350` → `FUN_144dde700`) для `0x2bb8`; **Q2:** 43/43 `4→5` с `caller=0x1272d8`; триггер деструктора не найден (`prov_tick` вернул константы) | прогон 45, `run45/ANALYSIS.md`, `run45/logs/` |
| Прогон 46 (v0.40.0 + хуки v0.9.0 + проба v0.31.0) | 3 запуска, контроль валиден: зап.2–3 наш трек **~1 с** → 9–12 с тишины → 2 PHONES; зап.1 2 PHONES до EOF 2:15 → тишина (рецидив A2). `bundle_dtor` 334 события: caller `0x42e96a` 331/334 → `FUN_14042e750 → FUN_144dda430` (хвостовой `jmp` в `(*vtable+0x50)(p,1)` при `(p+0xFE&3)==3`); наш провайдер удалён на 85.56/111.47 с (не EOF), звук пропадает раньше (~64.3 с); H-BLOCK не подтверждается | прогон 46, `run46/ANALYSIS.md`, `run46/RE/` |
| Прогон 47 (v0.40.0 **без диагностики**: хуки v0.10.0 не установлены, пробы нет) | 3 запуска, контроль жив, краша нет; **невалиден для Q1/Q2/H-BLOCK** (`vise.log` → `loaded=0`): зап.1–2 2 PHONES → перебивка ~2:30/~1:35 → тишина (A2); зап.3 наш трек **~10–15 с** → тишина → 2 PHONES | прогон 47, `run47/ANALYSIS.md`, `run47/logs/` |
| Прогон 48 (v0.40.0 + проба v0.32.0; хуки v0.10.0 не загрузились — VISE не стартовал) | 4 запуска, контроль валиден: зап.2 наш трек **5 с** → 10 с тишины → 2 PHONES; ни одно из 4 условий `FUN_140017050` не сработало, но `u120=56993` и счётчик `slot16` замерли на ~6.4 с после `f94=2` (за ~10 с до смерти); H-BLOCK опровергнут; зап.1/3/4 — A2 (`state=4`, `u120=d20=d30=0`, `4→5` нет) | прогон 48, `run48/ANALYSIS.md`, `run48/logs/` |
| Прогон 49 (v0.40.0 + хуки v0.10.0 80/80 `ok(0)` + проба v0.33.0) | 4 запуска, контроль валиден: зап.2 наш трек **1 с** → 10 с тишины → 2 PHONES; `s1`/`u120` замерли через 250 мс после `f94=2` на 74 290 мс при валидных wave-полях; `state_set 2→3 caller=0x4ddafd9` (errata run50: это `vtable+0x70==0`, не бит), затем `bundle_dtor`, `kill(7)` ~6 с позже; A2: `state=4`, `g1=1`, `4→5` нет у конкретных дек | прогон 49, `run49/ANALYSIS.md`, `run49/logs/`, `run49/RE/` |
| Прогон 50 (v0.40.0 + хуки v0.10.0 + проба v0.34.0: `bitflip`, `t48/nowtbl`, `wavevt`) | 3 запуска, контроль валиден: зап.3 наш трек **1 с** → 10 с тишины → 2 PHONES. `bitflip` 0/40 `bit10 0→1` → порядок «сталл `s1` → бит» не установлен; `wavevt` (3/3) опроверг упакованный регион `0x60645A0`; писатель `s1` в `.text` не идентифицирован; стоп-бит `+0xF8 & 0x10`, писатель `FUN_144de2a30` (прочитано в коде); errata caller-таблицы run49 | прогон 50, `run50/ANALYSIS.md`, `run50/RE/` |
| Прогон 51 (v0.40.0 + хуки v0.10.0 60/60 `ok(0)` + проба v0.35.0) | 3 запуска, контроль валиден по 2 PHONES (Flash FM не запускался по выбору владельца): зап.3 наш трек **1 с** → 10 с тишины → 2 PHONES. Негейтованный `pf8` всех 6 наших parent = `0x00`/`0x22` → бит `0x10` на нашем провайдере не поднимался; `bit10 0→1` ×4 — только control → писатель `FUN_144de2a30` подтверждён на стоковом голосе; `s1` замер через 265 мс на `u120=183350` (не EOF); **A2 R1′ опровергнута** (`state=4` дека == `st28`, `3→4` но не `4→5`, D55) | прогон 51, `run51/ANALYSIS.md`, `run51/RE/` |

| Прогон 52 (сессия 104, dbg-TL1 + хуки v0.11.0 + проба v0.36.0) | 3 запуска, хуки/bridge штатно (21/21 `ok(0)`, 36546 `voice_start`, Flash FM в порядке, без крашей), но **INVALID — инструментальный отказ**: `ring`-строк 0 (D59), `gate_mgr=0`/`g1=0` во всех 446 `s4_gate` (D60). Наш трек 1 с / 10 с / 1 с; 2 PHONES не звучал (убран из TL) | прогон 52, `run52/ANALYSIS.md`, `work/session104/logs/` |

| Прогон 52 повтор (сессия 105, dbg-TL1 + хуки v0.11.0 + проба v0.37.0) | 3 запуска, только наша станция (Flash FM не включался), **VALID**: fail-fast PASS (`version=0.37.0`, `dec_ok=1` 23265, `ring` 14573, `gate_mgr=0x7ffd7e7d56e8`), слух ~12 с / тишина / ~1 с. **A1 H-DECODE подтверждён:** у нашего `song=0x137e` `fill→0`/`write=0`/`free=cap=23040`/`pos` замер при `fill>0` у контроля → space-гейт исключён, причина A1_CACHE. **A2:** `g1=0` на входе в 42/47 (`gate_v=0x7fffffff`, `gate_r2=-1`, `g2=0`) → A2-a. | прогон 52, `run52/ANALYSIS.md` §5, `RUN52_OBSERVATION.md`, `run52/logs/`, `work/session105/` |

| Прогон 53 (сессия 106, dbg-TL1 + хуки v0.11.0 + проба v0.38.0) | 3 запуска, только наша станция (тишина / ~1 с / тишина), **INVALID (D61/D62)**: `cache`-строк 0, `decseek` blk_* мусор; хуки/bridge/ring/handle/s4_gate валидны (21/21 `ok(0)`, 19070 `voice_start`), H-DECODE 3-й раз, A2: хендл `0x0114` выдан `r1=r2=1`, но `v=0x80000001 > limit` → `g1=0`, `g2=0x0100` → kill(3) | прогон 53, `run53/ANALYSIS.md`, `run53/logs/`, `work/session106/` |
| Прогон 53 повтор (сессия 107, dbg-TL1 + хуки v0.11.0 + проба v0.39.0) | 3 запуска, только наша станция (слух ~3 с / ~1 с / ~1 с + перебивка на 25 с), **VALID**: fail-fast PASS (`cache` 935/527 `owns=1`, `decseek` валиден, `handle` 1532, `ring` 10043). **A1 все ветки (a)/(b)/(c) опровергнуты:** кэш `state=4`/`refcount=1..2`/`evicted=0`/`free=0`, гейты помпы открыты, помпа пишет 1–3 с (`fill` до 20568) затем `fill→0` → подача встаёт после старта, не голодание кэша. **A2:** хендл не закрепляется (`v=0x7fffffff`/`0x80000001`, `r2=-1`/`-32768`, `g1=0`, `g2=0x0100/0x0101` → kill(3)) | прогон 53, `run53/ANALYSIS.md` §5, `run53/logs_repeat/`, `work/session107/` |

| Прогон 54 (сессия 108, dbg-TL1 + хуки **v0.12.0** + проба **v0.40.0**) | **READY — ждёт владельца** (игра не запускалась). RE: `run54/RE/{A1_TRANSFER,A2_VINIT}.md`; проба v0.40.0 (`c7b3ec42…`, 33/33 Rust, D63 fix + `stop_branch` + `v_writer`), хуки v0.12.0 (22 read-only, `detour21`), аудит 89 PASS, arity 22/22 PASS. Цель: подтвердить `vta8_len` (A1) и получить первые валидные A2 (`v_writer`/`vw_*`) | `run54/PROTOCOL.md`, `run54/RE/A1_TRANSFER.md`, `run54/RE/A2_VINIT.md` |

**Повтор run52 (сессия 105) CLOSED; полного звучания нет; точечная правка — по новому ТЗ владельца.**

## Прочитано в коде и данных (офлайн, не проверено запуском)

- **Реестр id:** `0x764E3A0[i]` (i=0..9) — 10 сторанов (`0x4DDB100(idx)` → qword; создаёт `0x58BC4A0`).
  `0x4E66290(id)`: `id > 0xFFFFFFFD` → отказ; `bextr id, 0x414` → store = биты 20..23 (≤ 9);
  `0x4E662D0`: store `+0x60` u16 число групп, `+0x58` группы (шаг `0xF8`), группа `+0xF1` flag,
  `+0x94` count, `+0x98` массив строк по 10 Б `{u32 hash; u32 off; u16 flags}`; `test edx, 0x80000` —
  ветка «по флагам». id звука `0x217fa6` = store 2 row `0x17fa6`; `sref/defA/defB` `0x100000|row` = store 1.
- **Карта `BankSizes`:** строится `0x1D28790` из 5957 строк (schema 26, obj `0xdb84788c`, off `0x2a878`,
  class-27 блоб: 12 Б заголовок + строки `{key,size,loaded,0x800,group,flag}`); lookup `0x8EADB0(key)` →
  `header`. В runtime — 8192 корзины, записи `{key,size,loaded,header,group,flag}` (24 Б).
- **Pre-index таблицы `sounds_common` (v0.35.0):** `data_len=9580235`, таблицы с 9580243:
  table0 `[len=7772][count=592]` + 592 пары `(key,count)` (ключи 0..757, сумма 758) + 758 u32 (энтропия
  ~5.2); table1 с 9588019: `[len=250748][count=4990]` + блок 250744 Б; object index с 9838771.
  **Декодированный вид table1 (из кода `0x1b4b3d0` + краш-дампа):** `[u32 len][u32 count][u32 offsets[count]]
  [strings]` — `offsets[i]` относительно начала блока строк, строки NUL-terminated имена контейнеров
  (`"core…"`), `keys[i] = joaat(strings + offsets[i])` (аллокация `keys` = `count×4`, прогон 34: `0x4e00`).
  **В файле блок закодирован** (энтропия 7.999; не zlib/lzma/bz2, не XOR с коротким периодом, длина
  сохраняется; декодер в exe не найден). У `music_common` обе таблицы пустые (`[4][0]`).
  `native_author.py` их копирует без изменений.
- **Хвост `sounds_common` (schema 166, v0.35.0):** `tail+4` — 51814 смещений (поля `leaf.bank` +2,
  файловые offset = data+8; 4991 различный ключ, наш — #4990), `tail+207260` — 138581, таблица sref
  (198193 строки `(hash,type)`), `tail+2347136` — 363162 (sref/defA/defB). Релокация sref/defA/defB:
  `0x100000|row`; `leaf.bank`: ключ → id таблицы контейнеров или `0xffffffff`.
- **Таблица контейнеров (runtime, прогоны 34–35):** `keys[i] = joaat(name_i)` из pre-index таблицы 1
  `sounds_common` (`0x1b4b3d0`: `rcx = buffer + count*4 + offsets[i]; joaat(rcx)`); ключи идут в порядке
  списка имён (он же порядок первого появления ключей в `tail+4`, 9/9 = модель). За аллокацией `keys`
  (`0x4e00`) — аллокация `0xf0` с указателем на `.rdata` RVA `0x61ECDE0`. Карта `(key→id)` — чанки пар
  `{u32 key; u32 id}`; id глобальные (0..4989 — `sounds_common`, далее другие ресурсы).
  Строка `BankSizes` нашего ключа в памяти: `{0x803e392c, 1}` (в файле `{0x2df83b87, 2}`).
- **Краш v0.36.0 (RVA):** `0x4fc21f0` = `joaat(const char*)` (вызов из `0x1b4b3d0`, стек
  `0x58bc48a → 0x1bd3030 → 0x259fbc0 → 0x1b4b380 → 0x1b4b3d0`); при `count=4991` на `i=4990` смещение
  читается из строк (`"core"`=0x65726f63) → `joaat(0x10b0413bc+0x65726f63)` → AV.
- **Стоковый `sounds_common`:** 241999 объектов, 2289 цепочек `class-8 → sref → leaf(21 Б)`; 4990 различных
  ключей контейнеров в `tail+4`; из них 4793 есть в `BankSizes`, 198 — нет (класс-12/13 «волновые»
  контейнеры). Стоковый файл: `work/konchelga-native/base/config/sounds_common.dat166.rel`.
- **Конвенция имён:** контейнер = `joaat("<pack>/<bank>")` (lowercase, без `.awc`), wave =
  `joaat("<bank>")`, RPF-запись AWC: `joaat("<bank>.awc")` + `name64("<bank>.awc")`; cid AWC =
  `wave & 0x1FFFFFFF`.
- **Стриминг:** пул 16×2048 (`0xAB73AA0`, stride `0x8AD0`), таблица хендлов 768 (`mgr+0x608`,
  невалид `0x7FFF`), kill `0x127320` слот не освобождает; освобождение `0x245AE70`/`0x80EAC0`/`0x807B80`.
- **Маркеры AWC (сессия 89):** парсер `0x18718e0` (единственный caller — `state5_eval 0x1270f2`)
  превращает `0xc801d6c/0x74e06fac/0x3a423fe8/intro/trackid/outro` в 12-байтные секции
  `{start,end,type}` по `deck+0xb0` (счётчик `+0xac`, флаг готовности `+0x3a0`);
  `0x08dba0f8` пропускается. У стоковых банков 3–4 маркера `0x3a423fe8` с шагом ~62.95 с,
  у наших AWC всех трёх типов нет; прямого гейта «нет секции → kill» в коде не найдено.
  `kill(7)` = `state5_eval 0x126f60` → `0x4fd4184` (`edx=7`) → `0x127320`; возврат 1 бывает
  и на EOF (`0x127027`), и при отсутствии компаньонов `+0x340/+0x348` (`0x127168`).
- **Блок релиза `f94==2` (сессия 95, уточнено сессией 96, `evidence/run44/RE/RELEASE_BLOCK.md` /
  `RELEASE_INITIATOR.md`):** `FUN_140b182f0` (громкость/3D), `FUN_141733e70`, `FUN_1418718e0`
  (секции), `FUN_14245b240` (бит), `FUN_140869ba0` (подписи/`d388`), `FUN_14053c060` (категория)
  провайдера **не освобождают**; блок лишь констатирует мёртвый слот. `ret=1` = оба геттера
  `FUN_144da31b0` вернули 0: сырой `p340` в деке остаётся (`0005000B000038BA`), но таблица
  `[pool*0x8AD0 + DAT_14ab73aa0 + 0x6208 + slot*4]` уже не равна id. Слот освобождает
  **асинхронный деструктор** через `FUN_144dde700(provider, pool)` (0x4DDE700, 2 арг.: битсет
  `+0x6000`, таблицы `0x6208/0x7608` → 0, free-list `+0x8AC8/+0x5600`) — вызывается
  деструкторами провайдеров через vtable+0x50 (`0x4DE13E0`/`0x523AE60`/`0x4DDE6D0`);
  переиспользование — `FUN_1450c1550` (0x50C1550).Caller для нашего `(pool=5,slot=0x3c)` не пойман.
  (`FUN_140017840`… `FUN_144de13e0`, `FUN_144de50e0`, `FUN_145445440`, …); асинхронно. `FUN_1404a7a60`
  (через `FUN_14245ae70`/`FUN_14080eac0`) — 3D/параметры (`FUN_14501fd90`), не освобождение; `0x807B80` —
  общий пул памяти, не аудио. Кандидат (д): `FUN_14245ba80` (`stream_ready`, 8 арг.) до создания берёт
  `position(obj)` (= elapsed + f88) и пишет стартовый офсет в дескриптор (`FUN_144ead250`).
- **Гейт `state 4 → 5` (сессия 95, `RE/STATE4_TO_5.md`):** диспетчер `FUN_144fd4020` (hot) зовёт для
  state=4 `FUN_140127220` (hot): `h=u16[deck+0x50]`; `FUN_144ddb170(h)=(h!=0xffff)`; `FUN_1451cca70(h)` =
  `FUN_144da4540(v,w)` в голосовом менеджере `DAT_14a924088+0x1660` (`v=u32[mgr+0x608+h*8]`,
  `w=u16[mgr+0x60c+h*8]`, `v <= u32[DAT_14a924088+0x1548]`, `(w&0x7fff)!=0x7fff`); при 0 —
  `FUN_140279ff0(h)` (`((h>>8)<<8|u8[mgr+0x60e+h*8])&0xff01`, !=0 → kill(3)); vtable+0x48; повторный
  `FUN_1451cca70`; при 0/state==6 — **молчаливый return (state=4 навсегда)**; иначе vtable+0x20,
  `FUN_1411b0bc0(obj,5)`. Единственный писатель state — `FUN_1411b0bc0` (9 байт, монотонный max).
  `st61c` (`station+0x61c`): по логам — часть блока активации станции; `-1` = станция деактивирована
  (уход со станции), писатель статически не изолирован.
- **Провайдер (сессия 95, `RE/PROVIDER_LIFECYCLE.md`):** создание `0x245BA80` → `0x149E6E0` →
  `0x149E720/750/820` → `0x16BB6C0` → `0x4A7AD0` (init слота) → `0x513CCB0` (упаковка handle: id из
  таблицы, slot=(prov-base)/stride, pool=prov+0x7e&0xf; provider==0 → сентинел `000F07FF00000000`);
  готовность `0x8404B0` (флаги `D+0x63a/0x630/0x618/0x639`, `D = *(pools+pool*0x8AD0+0x8AC0)+slot*0x8AD0`);
  `D+0x626`, `D+0x633`, `D+0x63b`, `D+0x3d6`.
- **Стоп-бит, `s1`, помпа и ветка `4→5` (сессии 101–104, `run50/RE/BIT1F_WRITERS.md`,
  `run51/RE/{S1_WRITER,PUMP_STOP,VOICE_CHAIN,A2_R1}.md`, `run52/RE/{A1_CACHE,A2_BRANCH,KUNAISS_CONTRACT}.md`):**
  стоп-бит — `provider+0xF8 & 0x10` (`test byte [rsi+0xf8],0x10`), единственный писатель `FUN_144de2a30`
  (`p[+0x48] = DAT_14aa31a7c[(p[+0x7F]&0x1F)*0x20]; p[+0xF8] |= 0x10`) при `f7&0x40` и
  `FUN_144de1120()==0` и `(f9&8)==0` — маркер ожидания (таймаут `0xea61`, живой ребёнок
  `FUN_144de2290`); `caller=0x4ddafd9` = `vtable+0x70==0`, ветка бита — `0x4ddafc8`.
  `s1` (slot16+4): все 9 сайтов таблицы перечислены, `FUN_144e38600` пишет только `s2.hi`
  (`inc word [rdx+0xa]`), после init `+4` никто не пишет → писатель не идентифицирован (D53).
  Помпа `0x4e641f0` (`vtable[5]` `0x65F4730`) возвращает 0 по gate `vtable+0xb8`, space-гейту
  `cap-fill <= 2*frames`, cache-miss; кольцо `decoder+0x100` (`cap=u32[+0xC]`, `sections=u32[+0x34]`,
  `arr=u64[+0x38]`, `fill=i32[*(arr)+8]`, `write=i32[*(arr)+4]`), запись `FUN_144e64f00`.
  `FUN_144d9fb90` — аксессор секции кольца (не cache get, D57); block-cache get =
  `FUN_1411ca840 → FUN_1411ca900` (запись `0xB0`: `+4` u64 key=`block<<32|song`, `+0xC` state,
  `+0x8C` refcount), `song=u32[[slot+0xC0]+4]`, `slot=0xA9246E8+sid*0x868`; заголовок `w+0xD0`.
  **Голос `voice_start FUN_14007fc70`** (vtable `0x65F4F10[0]`, 1 арг `rcx=voice`, пролог 12 Б
  без RIP-relative, hookable — `detour20`): `voice+0x60` = декодер, `+0x68` sid, `+0x78` channels,
  `+0xAC` pos, `+0xDC` total, `+0x114` flags (бит 27 streamed); `FUN_14007fc70` вызывает
  `FUN_144ee95f0` (ctor декодера) и `(*dec+0x20)(dec, desc)`; мост `detour20 → проба` —
  `Local\KonchelgaVoiceBridge.v1` (read-only для игры). `FUN_144fd4020` — per-deck диспетчер;
  `FUN_140219b80` итерирует `*(st+0x18)[0..count-1]` (`st+0x14` count, `st+0x20`/`st+0x28` — элементы).
  **Ветка `4→5` (`FUN_140127220`):** `(*vtbl+0x48)(deck) = FUN_14080ea80` (vtable деки `0x61DA120`,
  а не `FUN_144f22a30` — тот 4-арг метод провайдеров, D56); `FUN_14080ea80 → FUN_14080ebb0`
  (`stream_ready` `0x14245ba80` + `0x144da31b0`), `FUN_14080eac0` (привязка хендла голоса:
  `FUN_144ddb0e0` + `FUN_1404a7a60`); между `g1` и `g2` не пишутся `h` (`deck+0x50`), таблица
  `mgr+0x608+h*8`, `limit` (`mgr+0x1548`), `state` (`deck+0x54`) → R2 в прежней формулировке
  опровергнута кодом; менеджер голосов `mgr = DAT_14a924088+0x1660`: `+0x608+h*8` `{v u32, w u16,
  b u8}`, `+0x1e08+h*2` refcount#1, `+0x2408+h*2` refcount#2, `+0x2a08+h*2` epoch, `+0x1548` limit.
- **Передача блока, помпа, `v`-инициализация (сессия 108, `run54/RE/A1_TRANSFER.md`,
  `run54/RE/A2_VINIT.md`; сверено с дизассемблером `0x4E641F0..0x4E643A2`):**
  помпа `FUN_144e641f0` порядок ветвей return 0: `gate_b8` (`FUN_144e64420`) → `blk_st==1`
  (`gate_c0=FUN_144e644c0`; иначе consume `FUN_144e64b10`+`FUN_144e64570`, `blk_st=0`) → `blk_st∉{0,1}`
  → `block_fill FUN_144e644e0` → `FUN_144e64480` (len=0 → `blk_cnt++`, `>=blk_lim` → EOF
  `FUN_144e65070`, иначе `FUN_144e64af0` стр. +0x800) → space-гейт `cap-fill <= 2*local_34*d4`
  → `FUN_144e64710` (`local_34==1 && bytes-2 < 0x281`, т.е. **len ≤ 640 Б**) → иначе return 0,
  `block+0x10` не сдвигается (вечный стоп). Потребитель blkq (`0x9AE8C70/80`) — кадровый
  `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0` (слот XApu `0x280` Б); `loadq`
  (`0x9AB8170`) — отдельная очередь. `blk_st` пишут только помпа (`0/1`) и `stream_setup`
  (`block[dec+0xf0]+0x20=0`); значений `∉{0,1}` не пишет никто. Наш AWC: 310/9818 пакетов > 640
  (max 796), сток 8451×320 Б. **`v` (A2):** `DAT_14a924088` — указатель на dev; `FUN_144da4540(v,w)`
  = `(w&0x7fff)!=0x7fff && v<=limit` (u32, `limit` — счётчик кадров `dev+0x1548`); `v` пишет только
  `FUN_140035c50` при `r1→0` и `param_4>=limit`; при `r1>0` `v/w` не пишутся; sweep `FUN_144ecea30`
  освобождает при `r2==0 && r1==0` три визита (`FUN_14006ff90`).

## Гипотезы и открытые вопросы

- **Закрытые гипотезы** (H-TABLE1, H-CODEX, H-BLOCK, «4 условия листа», H-DURATION и др.) — см.
  реестр D в [docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md); повторно не проверять.
- **A1 (сессия 108, прочитано в коде; run54 проверяет):** помпа встаёт на `FUN_144e64710`
  (`len > 640 Б`, `vta8_len`) → у нашего AWC VBR-пакеты до 796 Б; data-рычаг — перекодировать
  ≤ 640 Б (CBR 128k/20 мс = 320 Б). Прежняя H-DECODE (декодер не забирает) снята как объяснение
  причины: `ring`/`pos` замирают потому, что помпа уже не ставит запросы; **данные валидны
  контейнерно (D58)**, но фрейминг не влезает в XApu-слот 0x280. Проба v0.40.0 различает ветки
  (`stop_branch`: `vta8_len`/`space`/`gate_c0`/`blk_st`/`eof`/`vta8_custom`/`pass`).
- **Писатель `s1`:** в `.text` не идентифицирован (D53); кандидат — методы wave-объекта, но
  vtable `0x60645A0` не в упакованном регионе (D51).
- **Ветка `4→5` (A2):** R1′ (D55), R2 (D56) опровергнуты; числа A2 прогонов 52–53 сняты (D63:
  BSS без deref). По коду (A2_VINIT): `v` — дедлайн освобождения, пишется только при `r1→0`;
  свежий слот `v=0,w=0` проходит гейт; sweep освобождает при `r2=0 && r1=0` три визита. run54
  (проба v0.40.0: `dev/mgr/limit/v/w/b/r1/r2/ep/gate_ok` + `v_writer`/`vw_*` из `detour21`)
  даёт первые валидные значения и ответ, кто/когда пишет `v` нашему `h`.
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **D44:** почему строка 5955 в массиве rows в памяти имеет `{0x803e392c, 1}` вместо файловых
  `{0x2df83b87, 2}` при файловых значениях в карте `BankSizes` — открыто.
- **Неизвестно:** кто и зачем переписывает group/kind строки в массиве rows; зачем в памяти две
  копии массива rows и сырые leaf-копии `sounds_common`; почему в запусках 2/3/5 прогона 34
  2 PHONES не получил провайдера (в запуске 1 — получил); причина обработанных `first-chance`
  исключений `konchelga_runtime_hooks.asi+0x1d41d` (на игру не влияют).

## Артефакты и откат

- Активный стейджинг (run54 READY, сессия 108): `work/session104/staging-dbg-TL1` (dbg-TL1 на базе v0.40.0,
  `audio.rpf` SHA `c7d21510…5d19`, 21 файл; в нашем TL только наш трек — `count 2→1`).
- Исходный слой v0.40.0: `work/session92/staging-v0.40.0` (`audio.rpf` SHA `4ba23743…01c4`,
  21 файл; не менялся; единственный staging в `work/` кроме активного). Цепочка пересборки:
  `staging-v0.35.0 → build_v0360 → build_v0370 → build_v0380 → (AWC v0.39.0: make_awc +
  scale_section_markers) → build_v0400`; dbg-TL1 — `tools/build_dbg_tl1.py` (`run52/DBG_TL1.md`).
  - Проба: `work/probe/konchelga_probe_v0.40.0.dll`
    (`c7b3ec422e3e8acff98b82a23697c03b0ca97ba9afa968b0971aa80bb5a144ef`, 33/33 Rust-тестов),
    исходник `mods/konchelga_radio/probe/konchelga_stream_diag.rs` (v0.40.0); активна в VODKA.
    v0.39.0 (`3df7eae7…2714f`, 28/28) — логи повтора run53 в `work/session107/logs/` (и `run53/logs_repeat/`).
    v0.38.0 (`f942d444…466e24`) — INVALID (D61/D62); v0.37.0 (`c86cba8c…e8c9c`) — повтор run52 VALID;
    v0.36.0 (`068d1646…abab`) — INVALID (D59/D60).
- Хуки: `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` (**v0.12.0**, 22 read-only, новый
  `detour21 v_writer` на `FUN_140035c50` + бридж `Local\KonchelgaVWriterBridge.v1`, `.asi`
  `44783a5d…df3a`), `konchelga_c208_hook.c` (`.asi` `68cb67ce…7f24`), сборка
  `vise/build-runtime-hooks.cmd`. Для run54 оба активны в VODKA.
- Откат: `session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0 ...`;
  бинарники хуков v0.11.0 (`7b539c81…`) и пробы v0.39.0 (`3df7eae7…`) — `work/session104/backup/`
  (и `work/session108/backup/disabled_konchelga_runtime_hooks.asi`), архивный rollback —
  `work/session102/backup/` (хуки v0.10.0 `1ad9caca…`, c208 `68cb67ce…`, `xinput1_4.dll`
  `75fbb1ac…`, `vicerpf_mods.dll` `0d09b392…`, проба v0.34.0 `f366eba9…`).
- Патченный `vicerpf`: `work/vicerpf-src/target/release/vicerpf.exe` (поддерживает `.patch.json` и
  сортировку TOC; исходник — `work/vicerpf-src`, патч — `mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch`).
- Откат данных: `python mods/konchelga_radio/tools/session.py prepare --closed --staging <staging> [--no-hooks]`;
  снятие мода полностью — `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods --layer vodka`.
- Сценарий run52 и таблица вердикта — `mods/konchelga_radio/evidence/run52/PROTOCOL.md`;
  дизайн бриджа — `run52/VOICE_BRIDGE_DESIGN.md`; RE — `run52/RE/*.md`; PLAN B (только документ,
  не реализуется) — `docs/PLAN_B_DECODER.md`.

## Окружение

- Игра: `C:\unreal_project\jeff_alpha_project` (GTA VI Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`; VODKA **0.9.0-rc.1** (build
  `a9189406079d-20261220213810`, обновилась в ходе прогона 34). Моды `VODKA\mods` (`vicerpf_mods.dll`
  v0.1.1, `konchelga_probe.dll`, `rpf\`), плагины `VODKA\plugins` (VISE v0.8.0; `.disabled` — выключенные).
- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC; ffmpeg `C:\ffmpeg\bin`.
- RE-инструменты: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), JDK 25 —
  `work/jdk/jdk-25.0.5.1+2` (рабочая копия; вторая установка — `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2`),
  проект `work/re/ghidra_projects/game87`, скрипты `work/re/scripts/*.java`.
  Копия exe для RE — `work/re/game_scarlett_master.exe` (игровая папка не трогалась).

## Следующий шаг

1. **Владелец запускает run54** по [`run54/PROTOCOL.md`](mods/konchelga_radio/evidence/run54/PROTOCOL.md):
   2–3 запуска по 60–90 с на POSHLAYA MOLLY; fail-fast после запуска 1 (`version=0.40.0`,
   `stop_branch=`, `v_writer`/`vw_*`, 22/22 `ok(0)`); затем `session.py finish --closed --id 108`,
   `radio81.py` (schema `run54-radio81/6`), вердикт по решающей таблице.
2. **Ожидание (прочитано в коде, не проверено запуском):** A1 → `stop_branch=vta8_len` (гейт
   `FUN_144e64710`, len > 640 Б) — тогда data-рычаг: перекодировать оба трека ≤ 640 Б (CBR 128k/
   20 мс = 320 Б) и оформить `AWC_DEFECT.md`; решение о v0.41.0 — за владельцем (D45/D58).
   A2 → первые валидные `handle` (`dev/mgr/limit/v/w/r1/r2/gate_ok`) + `v_writer` (`h, param_3,
   param_4, r1_before/after, caller RVA`): кто и когда пишет `v` нашему `h`.
3. **Если корень окажется чисто рантаймовым без data-рычага** — честно зафиксировать (информация
   к решению по PLAN B на run100); data-рычаг искать до конца. PLAN B не трогать.
4. Откат на `work/session92/staging-v0.40.0` — `session.py prepare --closed --id <NN> --staging
   work\session92\staging-v0.40.0`; бинарники — `work/session104/backup/` / `work/session108/backup/`.
   Hot-хуки (`0x127220`/`0x4FD4020`/`0x4F22A30`/`0x80EA80`/помпа `0x4E641F0`) не ставить (правило 2).
