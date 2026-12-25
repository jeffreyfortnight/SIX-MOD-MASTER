# Прогон 62 · ПРОТОКОЛ (сессия 122, READY · слой v0.47.0 без изменений; хуки v0.13.0, проба v0.42.0)

> **Статус на момент подготовки:** слой **v0.47.0** в VODKA **не переустанавливался** (`audio.rpf` SHA-256
> `54db809d58289f27827703fdf94614de32644c40a80e5bb8a0a586efbf687ef6` — тот же, что после прогона 61),
> `session.py prepare --closed --id 122 --probe work/probe/konchelga_probe_v0.42.0.dll` выполнен с кодом 0,
> `work/session122/session.json` → **`state = "READY"`, `id = 122`, `version = "0.47.0"`**, `session.py check` →
> **`STATUS: OK`**, проба v0.42.0 и хуки v0.13.0 активны. Игра после подготовки **не запускалась**.
> **Владельцу ничего устанавливать, копировать или запускать вручную (`prepare`/`vicerpf`) НЕ нужно** —
> только перезапустить лаунчер VODKA (он был открыт во время подготовки) и запустить игру как обычно.

## 0. Для владельца — коротко: что проверяем и что делать

### Что нового по сравнению с прогоном 61 (на звук и данные не влияет)

1. **Слой данных — тот же v0.47.0** (побайтно, ничего не пересобиралось): станция №1 `POSHLAYA MOLLY`
   (`0xEC536D31`, `budu → rayskiye → beamer_boy`, `flags_byte = 3`) и станция №2 `MOBLAND` (`0x657C50D8`,
   `Starburster → The Foggy Dew → Lust For Life`, `flags_byte = 3`), колесо 26/26.
2. **Хуки v0.13.0** (`konchelga_runtime_hooks.asi`, **26 хуков, все read-only**):
   - **MOBLAND добавлена в фильтры:** станция `0x657C50D8`, её TL `0x45E3F4FD` и 3 трека
     (`0x034A3480`, `0x61C25322`, `0x727BC545`) теперь попадают во все станционные строки логов
     (`program_select`, `category_select`, `weighted_list`, `stream_pick`, `stream_setup`, `tracklist_enum`,
     `wrapper_enum`, `track_select`, `kill`, `state_wr`, `state5_*`, `duration`, `position`, `release_eval`,
     `state_set`, `bundle_dtor`), а `scan_targets`/`mark_ours` считают её своей.
   - **4 новых read-only наблюдателя за цепочкой предвыбора** (чтобы снять гонку дублей по миллисекундам):
     `resched` (`0x808300`, 4 арг.), `sched_fire` (`0x807870`, 2 арг.), `commit` (`0x1733E70`, 1 арг.;
     пишется только когда у потока есть переносимый узел `+0x308/+0x310`, иначе троттлится),
     `seq_pick` (`0x245E880`, 3 арг.). Все — только чтение, прологи сверены побайтно.
3. **Проба v0.42.0** (`konchelga_probe_v0.42.0.dll`):
   - **MOBLAND — третья цель наблюдения `mob`** в `leafwatch` (дека/провайдер/wave/leaf/handle), в снимках
     `INITIAL`/`PERIODIC` (`mob_ptr=...`) и в `known_hash_label` (станция, TL, треки, контейнеры, волны, листья);
   - `BANKMAP_KEYS` 11 → **14**: `mob1=0xBA0E6C42`, `mob2=0xFEA5F498`, `mob3=0x4A1B5BC6` — в логе будут
     `bankmap_key: mob1 … found size=loaded=…` (ожидание: `9 112 064` / `6 603 248` / `10 326 544` Б);
   - новых смещений наблюдателя нет (89/89 аудит смещений).

### Главные вопросы прогона 62

1. **`MOBLAND` целиком (главная цель):** звучат ли все **3 трека** и идут ли они **строго по кругу** от точки
   входа; доигрывает ли каждый трек до естественного конца; есть ли дубли подряд (как у PM) на её **своей**
   пустой истории; правильные ли названия/исполнители в HUD; громкость, отсутствие перебивок/тишины.
2. **`POSHLAYA MOLLY` целиком:** все 3 трека, порядок по кругу; **где именно повторился трек подряд**
   (дубли ожидаемы — это и есть гонка предвыбора; теперь она снимается в логах `resched`/`sched_fire`/`commit`/
   `seq_pick`). Дубли — **не повод останавливаться**, просто отметь их в отчёте.
3. **Переключение `MOBLAND` ↔ `POSHLAYA MOLLY`:** не лезут ли треки одной станции в другую.
4. **Стабильность:** штатный запуск/закрытие без крашей; `hooks.log` → `v0.13.0`, **26/26** `ok(0)`;
   `probe.log` → `version=0.42.0`; `vise.log` → `loaded=2, failed=0`.

### Сценарий — работаем ПО ФАКТУ (без обязательных 10–12 минут и без Flash FM)

- **Перед запуском:** если лаунчер VODKA был открыт — закрой его и открой заново (он должен увидеть новые
  файлы плагинов), затем запускай игру как обычно. **Flash FM переключать не обязательно** — логи пишутся
  непрерывно с первой секунды.

#### Этап A — `POSHLAYA MOLLY` (та же станция, что в прогоне 61)

1. Сядь в машину и включи **`POSHLAYA MOLLY`** (первое включение радио в сессии).
2. Слушай **до 2–3 переходов** (ориентир 8–12 минут; решает факт: услышаны все 3 трека и 2 перехода).
   Отмечай по ходу:
   - какой трек заиграл **1-м** («Буду твоим пёсиком» ≈ 3:16, «Райские цветы» ≈ 2:18, «Beamer Boy» ≈ 3:00)
     и **с начала или с середины**;
   - **был ли дубль** — один и тот же трек два раза подряд (если да — на каком месте, ориентировочно время);
   - порядок после каждого перехода; **HUD** (название / `POSHLAYA MOLLY`); перебивки/тишина/громкость.

#### Этап B — `MOBLAND` (главная цель — полный круг)

3. Переключись на **`MOBLAND`** и слушай **до возврата к первому услышанному треку** (полный круг; ориентир
   9–12 минут, если вошёл с середины; решает факт — как только увидел/услышал все 3 трека и один переход
   после них, можно завершать этап).
   Ориентир по плейлисту (по кругу):
   `Starburster (4:25) → The Foggy Dew (3:12) → Lust For Life (5:00) → Starburster …`
   (вошёл на `The Foggy Dew` → дальше `Lust For Life → Starburster → The Foggy Dew`; вошёл на
   `Lust For Life` → дальше `Starburster → The Foggy Dew → Lust For Life`).
   Отмечай:
   - какой трек заиграл **1-м** и **с начала или с середины**;
   - **был ли дубль подряд** (особенно на первом треке после входа — как в run 60/61 у PM);
   - порядок и какие из 3 треков услышаны; дошли ли треки до конца;
   - **HUD** для каждого трека: `Starburster` / `Fontaines D.C.`, `The Foggy Dew` / `The Young Dubliners`,
     `Lust for Life (The Prodigy Remix)` / `Iggy Pop` (не пустые ли, не обрезано ли длинное название);
   - громкость (сопоставима ли с PM/стоком), перебивки/приглушение/новости/реклама/голос диджея, тишина
     между треками (> 10–15 с).

#### Этап C — возврат на `POSHLAYA MOLLY` (кросс-помехи)

4. Переключись обратно на **`POSHLAYA MOLLY`** и послушай **1 трек или до первого перехода** (3–5 минут):
   звучит ли именно PM (её треки, на экране `POSHLAYA MOLLY`), а не треки MOBLAND; нет ли внезапной тишины.

#### Закрытие и отчёт

5. **Закрой игру штатно** (Esc → выход). Если игра крашнулась — напиши, где и примерно когда; один повторный
   запуск по желанию допустим, но скажи о нём.
6. **После закрытия напиши одно сообщение по пунктам:**
   - **A (PM):** 1-й трек (какой, с начала/середины), были ли дубли (где), порядок, какие треки услышаны,
     HUD, перебивки/тишина/громкость.
   - **B (MOBLAND):** 1-й трек (какой, с начала/середины), был ли дубль, порядок, все ли 3 трека услышаны,
     HUD по каждому, громкость, перебивки/тишина, дошли ли до конца.
   - **C (возврат на PM):** что заиграло и что на экране.
   - **Общее:** краши/зависания, длительность примерно, скриншоты (пути, если делал).

**Дальше ничего запускать не надо** — после закрытия я закрою сессию (`session.py finish --closed --id 122`),
разберу логи (`radio81.py` + новые типы строк), сверю с отчётом и напишу `evidence/run62/ANALYSIS.md` +
`summary.json`.

## 1. Что установлено (проверено инструментами сессии 121/122)

| Компонент | Проверенное значение |
|---|---|
| Мод | `Konchelga FM native demo` **0.47.0**, **38 файлов** манифеста — слой **не менялся** с прогона 61; `session.py check` → **`STATUS: OK`**; `work/session122/session.json` = **`state=READY`, `id=122`, `version="0.47.0"`** |
| `VODKA\mods\rpf\audio.rpf` | SHA-256 **`54db809d58289f27827703fdf94614de32644c40a80e5bb8a0a586efbf687ef6`** — совпадает с `session.json` (`audio_sha256`), с закрытой сессией 117 (`archive_unchanged=true`) и с `evidence/run61/PROTOCOL.md` §1 (все детали слоя: `music_common`, `sounds_common`, `BankSizes`, 6 AWC, метки 13 локалей, ZMT, иконки — там же) |
| `konchelga_runtime_hooks.asi` | **v0.13.0**, 26 хуков, 217 600 Б, SHA-256 **`838f7afcd8ae54320dc4038e871d363c774a745c810c191dad7d549bcd1ca35e`** — собран `build-runtime-hooks.cmd` (`/W4 /WX`, 0 предупреждений), лежит в `VODKA\plugins\` (активен) |
| `konchelga_c208_hook.asi` | без изменений, SHA-256 `68cb67ce4c82bacda3cd8aef305469714d2c2d1d8491007b0ff7c7bb54d27f24` (активен) |
| Проба | **v0.42.0**, 342 016 Б, SHA-256 **`7626b598ef1d42f2fa5c4bfa5816af482f469145b7235bc7221cebc87a519ce3`** — `VODKA\mods\konchelga_probe.dll` (активна; прежняя v0.41.0 — в `work/session122/backup/disabled_konchelga_probe.dll`) |
| loader / VISE | `vicerpf_mods.dll` `0d09b392…ea69` активен; `xinput1_4.dll` `75fbb1ac…712d` активен (`off=False`) |

## 2. Гейты (пройдены до подготовки сессии 122)

- **Сборка хуков:** `mods\konchelga_radio\vise\build-runtime-hooks.cmd` → `work\build\hooks\konchelga_runtime_hooks.asi`
  (v0.13.0, 26 хуков, `/W4 /WX`; в бинарнике строка `v0.13.0 session 121 (26 hooks; ALL read-only; …)`).
  Прологи новых хуков (сверены с `.text`, инструкции целиком, без RIP-relative/call в перемещаемом префиксе):
  `0x808300` 14 Б (`push r15,r14,rsi,rdi,rbx; sub rsp,0x1a0`), `0x807870` 16 Б (`push r15,r14,r12,rsi,rdi,rbx; sub rsp,0x158`),
  `0x1733E70` 19 Б (`push rsi; sub rsp,0x20; mov rax,[rcx+0x310]; or rax,[rcx+0x308]`),
  `0x245E880` 16 Б (`push r15,r14,r13,r12,rsi,rdi,rbp,rbx; sub rsp,0x78`).
- **Арность/пролог-гейт `prerun_verify.py --profile v47`** (по `work/re/game_scarlett_master.exe`, `konchelga_runtime_hooks.c`,
  `music_common` staging v0.47.0): **PASS** (`rc=0`), хуков **26/26**, прологи совпали **26/26**,
  `arity_errors: []`; новые хуки: `resched` 4 арг. (2 call-site), `sched_fire` 2 арг. (1), `commit` 1 арг. (2),
  `seq_pick` 3 арг. (3) — стековых аргументов в телах нет, `gate_ok=true`
  (`work/session121/gates/prerun_v47_v0130.json`; `evidence/hook-arity-callsites.json` перегенерирован — 26 функций).
  Калибровка `arity_calibration_stream_ready` (0x245BA80, 8 арг.) — `ok=true`.
- **Проба:** `rustc --edition=2021 --crate-type cdylib -O -C panic=abort` → `work/probe/konchelga_probe_v0.42.0.dll`;
  `rustc --edition=2021 --test` → `probe_tests_v0420.exe`: **35 passed, 0 failed** (34 прежних + новый
  `v0420_mobland_watch_target_and_bankmap_keys`: `MOBLAND_HASH 0x657C50D8`, TL/3 трека, `BANKMAP_KEYS.len()==14`,
  подписи `known_hash_label` для станции/TL/треков/контейнеров/волн/листьев MOBLAND).
- **Аудит смещений пробы (anti-INVALID, D59–D63):** `python mods/konchelga_radio/tools/probe_offset_audit.py` →
  **`checks: 89, failures: 0`, RESULT: PASS** (новых смещений наблюдателя в v0.42.0 нет — только константы-цели).
- **`session.py tests`** (Python 3.10, PIL/capstone): **`Ran 309 tests … OK (skipped=56)`**, 0 fail / 0 error, 175 с
  (`work/session121/session_tests.log`; без PIL падает импорт `test_editor_build` — запускать тем же Python 3.10,
  что и в сессии 120).
- **Слой данных не пересобирался:** staging v0.47.0 не менялся, install не запускался; `archive_unchanged=true`
  у закрытой сессии 117; установленный `audio.rpf` SHA совпадает.

## 3. Что ожидать в логах (шаблоны; адреса кучи НЕ хардкодить)

В `hooks.log` разделитель колонок — **TAB**, адреса меняются от запуска к запуску.

- **Старт:** `# konchelga runtime hooks v0.13.0 session 121 (26 hooks; …)`, затем **26/26** `ok(0)`;
  `probe.log` — `version=0.42.0`; `vise.log` — `loaded=2, failed=0`; закрытие штатное.
- **`MOBLAND` (`station=0x657c50d8`) — теперь в логах полностью:** `program_select`/`category_select`/
  `weighted_list` (`0x002000b2`/`0x2be42a81`, `prog_entries=1 list_count=1`), `tracklist_enum` (`tl=0x45e3f4fd`,
  `count=3`), `stream_pick`/`stream_setup` (`type=1`), `track_select` (ожидание: 0 после старта),
  `state_wr`/`state5_delta`/`state5_eval`, `duration`/`position`, `kill` (ожидание: только `reason=7`),
  `release_eval`, `state_set`, `bundle_dtor`.
  - Треки по `d350`: **`264.8240`** (Starburster, trackid 1008), **`191.9130`** (The Foggy Dew, 1010),
    **`300.1410`** (Lust For Life, 1012); банки: младшие 16 бит `q1c0` = **`0x1381` / `0x1382` / `0x1383`**.
  - Проба: `INITIAL`/`PERIODIC` — `mob_ptr=…` и снимки объекта; `bankmap_key: mob1 key=0xba0e6c42 … size=9112064 loaded=9112064`
    (`mob2` `0xfea5f498` `6603248`; `mob3` `0x4a1b5bc6` `10326544`); `leafwatch` — строки с префиксом `mob`,
    `handle` — и для `mob`; подписи `MOBLAND station 0x657C50D8`, `MOBLAND tracklist 0x45E3F4FD`,
    `MOBLAND track 1 Starburster 0x034A3480`, `… track 2 The Foggy Dew 0x61C25322`, `… track 3 Lust for Life 0x727BC545`,
    `MOBLAND container 1/2/3`, `MOBLAND wave 1/2/3`, `MOBLAND leaf 1/2/3`.
  - HUD (по `trackid.zldbmt`): `1008S` `Starburster` / `1008A` `Fontaines D.C.`; `1010S` `The Foggy Dew` /
    `1010A` `The Young Dubliners`; `1012S` `Lust for Life (The Prodigy Remix)` / `1012A` `Iggy Pop`.
- **Гонка предвыбора (новые типы строк, только для наших станций + контроль):**
  - `sched_fire station=… obj=… t=… st3a8=… st3ab=… st61c=… st650=… st655=… list=lc0->lc1 cat_h=… streams=[i(obj ty= st= cat= trk=)…] ringT=0x…->0x… ringS=0x…->0x…`
    — срабатывание расписания станции (`0x807870`): какие потоки были в списке до вызова, что с ними стало, голова кольца истории на обеих картах (`T` = `[station]`, `S` = `*station`) до/после;
  - `resched station=… obj=… stream=… x2=… x3=… s90=… s54=… cat=… cat_h=… trk=… trk_h=… out00=… f88=… d350=… f94=… d9c=… f3ab=… st61c=… st650=… list=lc0->lc1 newobj=… newtrk=0x… ringT=0x…->0x… ringS=0x…->0x… caller=0x…`
    — перепланирование (`0x808300`): поля потока-источника, запрос и выбранный трек (`newobj`/`newtrk`), список потоков станции до/после;
  - `commit obj=… T=… S=… stationT=… stationS=… p308=… p310=… p308_after=… p310_after=… cat_h=… trk_h=… state=… f94=… d9c=… out00=… f88=… d350=… f3ab=… st61cT=… st650T=… st61cS=… st650S=… histT=… histS=… ringT=0x…->0x… ringS=0x…->0x… caller=0x… ret=0x…`
    — коммит в историю (`0x1733E70`): пишется, когда у потока есть узел (`+0x308/+0x310 != 0`), т.е. на реальном переносе в голову кольца; видно `trk_h` (какой трек), `f94`, `d9c` vs `st61c*` (условие коммита) и голову кольца до/после;
  - `seq_pick station=… obj=… cat=… cat_h=… cat_after=… cat_h_after=… flags64f=… st61c=… st650=… st3a8=… list=… ringT=0x…->0x… ringS=0x…->0x… out0=… out1=… out2=… trk_h=0x… ret=0x… caller=0x…`
    — последовательный выбор (`0x245E880`, `flags_byte=3`): что прочитано из кольца истории (`ringT` до) и что выбрано (`trk_h`), `list` = число записей категории.
  - **Как читать дубль:** в `seq_pick`/`resched` голова кольца `ringT` до вызова указывает на трек `P` предыдущего окна, а выбранный `trk_h` = следующий по списку за `P` — и это ровно тот трек, что только что стартовал (он ещё не успел попасть в кольцо). В `commit` видно, в какой момент трек реально лёг в голову кольца: **до** `resched` (тогда выбор «правильный») или **после** (тогда дубль). Если `ringT=0` — сработал fallback на `list[0]`/`0x1BE0D70`.
- **Ориентиры длительностей:** полный круг PM ≈ **8:35** (3:16 + 2:18 + 3:00), MOBLAND ≈ **12:37**
  (4:25 + 3:12 + 5:00); при входе с середины круг короче.

## 4. Решающая таблица (после закрытия игры и разбора логов)

| # | Что показал прогон 62 (логи + слух) | Вывод | Следующий шаг |
|---|---|---|---|
| 1 | **MOBLAND:** все 3 трека по кругу, каждый до `kill(7)`, `kill(2)=0`, `track_select`=0, `weighted_list` 100 % музыка, в пробе `mob1..mob3` `found size=loaded`, `leafwatch` по `mob` идёт, `q1c0` = `0x1381..0x1383`, HUD верный; **PM:** дубли сняты строками `sched_fire`/`resched`/`commit`/`seq_pick` (видно `ringT` до/после и кто кого опередил) | цикл MOBLAND доказан логами; механика дублей PM доказана по миллисекундам | зафиксировать причину в D79/D80; выбрать рычаг: (а) данные (кандидат — whitelist-категория `0x245B170` / `+0x3ab=1`, рискованно, нужен отдельный пилот v0.48.0) или (б) принять как свойство «живого эфира»; затем — свой `.rpf` пак / renderer редактора |
| 2 | **MOBLAND:** дубль первого трека подряд (как у PM) или порядок не по кругу | дубль — универсальное свойство входа в эфир новой станции (та же гонка `resched` до `commit`) | сверить `resched`/`commit` MOBLAND: тот же механизм → лечить одной правкой обе станции |
| 3 | **MOBLAND:** тишина / `kill(2)` / нет `bankmap_key mob*` / нет `state=5` | проблема в банке/метаданных MOBLAND, а не в фильтрах | разобрать `kill`/`bankmap_key`/`leafwatch mob`; при необходимости — отдельная сессия RE/сборки |
| 4 | **PM:** дублей нет вовсе (все переходы чистые) | гонка вероятностная; прогон 62 не воспроизвёл | смотреть `resched`/`commit`: были ли `resched` позже `commit`; для доказательства механики достаточно и одного случая |
| 5 | нет логов / `VISE loaded≠2` / хуки не 26/26 / краш | инструментальная или стартовая проблема | `vise.log`/`hooks.log`/`probe.log`, `session.py check`; не повторять запуск до выяснения |

## 5. Ссылки

- Предыдущий разбор: `evidence/run61/ANALYSIS.md`, `summary.json`, `PROTOCOL.md`, `logs/`.
- Слой и его состав: `evidence/run61/PROTOCOL.md` §1, `evidence/run61/build-v0.47.0.json`.
- Гонка: `evidence/run60/ANALYSIS.md` §3, `evidence/run61/ANALYSIS.md` §4, `docs/RE_O1_SESSION116_CHECKPOINT.md` §4.3,
  `docs/RE_O1_SESSION116_ADDENDUM2.md`, `docs/RADIO_FULL_PICTURE.md` §18.
- Инструментация: `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` (v0.13.0), `probe/konchelga_stream_diag.rs`
  (v0.42.0), `work/session121/gates/prerun_v47_v0130.json`, `evidence/hook-arity-callsites.json`.
