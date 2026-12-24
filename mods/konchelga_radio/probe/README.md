# Konchelga Radio — read-only runtime probe

> **Гейт надёжности пробы (сессия 108, анти-INVALID, D59–D63):** ни один новый offset/поле пробы
> не уходит в `prepare`/запуск без **синтетического unit-теста** на каждое читаемое поле и
> **офлайн-аудита offset’ов**. Каждый `*_fields` parses только через абстракцию `Mem`
> (`ProcessMem` = ReadProcessMemory в DLL, `FakeMem` = изолированный буфер в `#[cfg(test)]`);
> тест строит фейковую память с известными значениями и проверяет все поля (ловит ×8
> pointer-арифметику, deref-vs-static, ASLR low-24, wave-хендл через `parent+0x7C`).
> Аудит: `python mods/konchelga_radio/tools/probe_offset_audit.py` — сверяет константы и все `+ 0x...`
> в `*_fields` с таблицей из RE-доков (`A1_TRANSFER`/`A2_VINIT`/`A1_LOAD`/`A2_ISSUER`);
> расхождения → FAIL. `prepare` запрещён, пока тесты и аудит не зелёные.

Активная проба: `konchelga_stream_diag.rs` **v0.41.0** (Rust, DllMain-only DLL для загрузчика `VODKA\mods\*.dll`;
`PROBE_VERSION="0.41.0"`, sha256 DLL `805f2ecb…513b`, **34/34** Rust-тестов). Отличие v0.41.0 от v0.40.0 —
в `BANKMAP_KEYS` добавлен ключ `("ray", 0x5AD782C9)` (rayskiye внутри `flash_fm.rpf`, 11 ключей), остальные
читаемые поля/offset'ы без изменений. Ниже описание базовой функциональности (от v0.40.0, всё сохранено).
Read-only: не пишет файлы игры/архивы/ресурсы/аудио, не содержит gameplay/playback-кода; в память
игры не пишет, game-функции не вызывает.

Что делает:
- `PATCH_LIST = false` (с сессии 43): станция регистрируется data-only через class-14; проба — чистая
  телеметрия. `STATION_LIST_ID = 0x00217FAE` (`0x200000 | 98222`) сохранён только для диагностики.
- после `InitStations` (detour на `0x01DFF060`) и далее каждые 2 с в течение 1200 с (`DIAG_TICKS=600`)
  пишет в `VODKA\logs\konchelga-probe.log`:
  - снимки `0x660`-байтных объектов нашей станции и Flash FM (контроль), UI-таблицу, плейлисты;
  - дек-слоты (`+0x020`, `+0x028`, `+0x030`): state, handle, f94, st61c, id_sound, p318, p340, p348,
    декодированный провайдер (`prov_ok`, `prov_ptr`, `prov_id`, `prov40`);
  - `store1_offsets` / `store2_ids`: объекты `sounds_common` по offset и реестр id `music_common`;
  - `store1_full`: 46-байтные окна `class-8 + leaf` для 10 треков (`STOCK_WINDOWS`: наши `ours`,
    контроли `good4u`/`2phones` и 7 стоковых Flash FM: `f1901`, `candy`, `dvno`, `friends`, `heat`,
    `lemon`, `wild`) — поля `duration`, `sref`, `next_bank`, `next_wave`, `next_defA`, `next_defB`;
  - **новое в v0.22.0:** `bankmap` — размер и указатель карты `BankSizes` (RVA `0x9AB7D80`/`0x9AB7D88`)
    и `bankmap_key` — поиск 10 ключей контейнеров (`ours 0xcd340973`, `new 0x4309e344`, `good4u`,
    `2phones`, 6 стоковых Flash): найден ли ключ, handle `(bucket<<4)|slot`, поля строки или
    `notfound` с числом проб/признаком пустого слота. Хеш и корзина повторяют цикл вставки `0x1D28790`
    (`mix32(key)`, `h2 = h & 0x7f`, `bucket = (h >> 7) & (nbuckets - 1)`, корзина `0x190` Б, 16 слотов).
  - **новое в v0.23.0:** `regstore` (INITIAL) — 10 сторанов `0x764E3A0[i]`: указатель, число групп,
    для первых 4 групп `flag/cnt/arr`; `store0` (INITIAL и при смене count) — стор 0 (контейнеры):
    `g0flag/g0cnt/g0arr`, первые 4 и последние 2 строки по 10 Б; `store0_key` — поиск 7 ключей
    (`good4u`, `2phones`, `f1901`, `wild`, `first_a4`, `new 0x4309e344`, `old 0xcd340973`) среди строк
    store 0 (чтение региона строк одним буфером, до 200 000 строк / 4 МБ).
  - **новое в v0.24.0:** однократный read-only `scan` (2-й тик диала, t≈4 с): обход committed
    приватных/отображённых регионов (≤128 МиБ, всего ≤4 ГиБ, чтение по 4 МиБ) и поиск шаблонов:
    `sig_first3` (12 Б: первые различные ключи `tail+4` `0xfde2c994`, `0x645c193d`, `0x0dd9873d`),
    `key_new` (`0x4309e344`), `key_good4u` (`0x819ecf49`), `key_2phones` (`0xb28a65e1`);
    итог `scan: scanned_bytes=… regions=… hits_…` и `scan_hit: … at=… ctx[…]` (32 Б до, 64 Б после).
  - **новое в v0.25.0:** лимит региона поднят до 4 ГиБ (в прогоне 33 регионы >128 МиБ, включая пул
    карты `BankSizes`, пропускались), общий лимит 12 ГиБ; в `scan` добавлены
    `skipped_committed_bytes/regions` и до 6 строк `scan_skip: base=… size=… state=… protect=… type=…`;
    при попадании `sig_first3` — `scan_sig_tail` (64 Б около индекса 4990: `at+4990*4-16`).
  - **новое в v0.26.1:** однократный read-only дамп **декодированного блока имён контейнеров**
    pre-index таблицы 1 `sounds_common` (`[u32 len][u32 count][u32 offsets[count]][strings]`, в файле
    блок закодирован). На тиках 3, 4, 5 (t≈6/8/10 с; ≤8 ГиБ на попытку, регион ≤4 ГиБ, не образы)
    ищет в памяти строку `core.script/cooking` (первое имя, `joaat=0xfde2c994=keys[0]`), читает 250744 Б
    от `hit - 4990*4`, проверяет 4990 строго возрастающих смещений (первое = 0) и NUL-terminated
    печатные ASCII-имена, пишет `VODKA\logs\konchelga_names.bin` и логирует `names: start` /
    `names_hit: at=… region=… start=… read_ok=true wrote=250744 file=…` / `names_head: offsets_first8=…`
    (иначе `names: not_found scanned_bytes=… regions=…`). `SCAN_CARRY` поднят 16 → 32 (шаблон 19 Б).
    В v0.26.0 был шаблон `core.radiostation` без проверки блока — заменена до запуска.
  - **новое в v0.27.0:** read-only `readpath` для деков станции: `deck+0x80/0x88/0x350`,
    `flag3a0`, `sect_cap/sect_count/sect_ptr` и сами 12-байтные записи таблицы секций
    `{start,end,type}` (разбор `0x18718e0`/`0x1872150`), плюс `p358/p368`.
  - **новое в v0.29.0:** `s4_gate` (все поля первого гейта `g1/v/w/limit`, провайдер, `f80/f88/d350`,
    `prov_ptr/prov_d`, D-статус pool-слота) и `state_trace` на каждое изменение state деки.
  - **новое в v0.30.0:** `prov_tick` — покадровый снимок внутреннего состояния провайдера
    (`seek_s`, `mode`, `remain_s`, `remain_ms`, `dur_ms`, `p84`, `p8c`, `p9e`, `flags`), статусных
    байтов `D+0x618/0x626/0x630/0x633/0x639/0x63a/0x63b/0x3d6/0x62a` и головы провайдера (0x40 Б).
    Бюджет ≤~2 строк/с (период 2 с, две деки двух станций). Никаких новых detour-ов, записей
    в память игры и вызовов game-функций; слой v0.40.0 не меняется.
  - **новое в v0.31.0 (сессия 97):** `prov_tick` заменён дампом **бандла провайдера** (RE:
    `evidence/run46/RE/BUNDLE_ANATOMY.md`). Дека (`deck+0x340`) указывает на контейнер (тип 8,
    vtable `0x65F9580`), у которого до 16 детей (`+0x184` count, `+0xB4[16]` слоты пула 5) и
    wave-хендл `+0x7C` (таблица `*(u64*)(base+0xA9246E8)`, шаг `0x868`). Поля `FUN_144F1E610`
    (`+0x20` desc, `+0x30`, `+0x40`, `+0x4C`, `+0x84/0x8C/0x9E/0xF3`) живут в **листьях**
    (тип `0x11`, vtable `0x65F7E20`, `0x240` Б; `+0x21C` — хендл таблицы `base+0x9AED9D8`,
    16-байтные записи), а не в контейнере, который читал `prov_tick` v0.30.0 (потому он и видел
    константы `114.7325`). Каждый тик для каждой деки с живым провайдером пишутся:
    `bundle` (шапка: parent/vtbl/count/слоты/wave/флаги контейнера), `bundle_raw kind=parent`
    (`0x1D0` Б), `bundle_child` (сводка по ребёнку: `vtbl`, `h21c`, `slot16`, `i1fc`, `u234/u236`,
    `b23a..23e`, `d20/u28/f2c/d30/r40/f44/r4c`, `u84/u8c/u9e`, `f3/f7/f8/f9/fe`) + `bundle_raw
    kind=child` (`0x240` Б), `bundle_wave` + `bundle_raw kind=wave` (`0x100` Б) + `bundle_wave_d0`
    (`0x40` Б, если `wave+0xD0 != 0`). Только чтение; игра не вызывается.

  - **новое в v0.32.0 (сессия 99, прогон 48):** отдельный лёгкий поток **leaf watch** с интервалом
    `LEAFWATCH_INTERVAL_MS = 220` мс и абсолютным `t_abs = GetTickCount64()` в каждой строке.
    Таб-раздельные строки с тегом `leafwatch` (по одной на объект) для дек нашей станции и Flash FM
    на `station+0x020/+0x028` с живым провайдером (`p340 != 0`) **или** `state ∈ {3,4,5}` (ловит
    и A2-деку в `state=4`): `role=parent` (`vtbl`, `fe`, `d170`, `q1c0`, `u184`, `ch`), `role=cont`
    (`d20/d30`, `f7..f9/fe`, `u120`, `u128`, `h12e`, `b4[]`, `slot16` по `h12e`), `role=leaf`
    (`vtbl`, `fe`, `d20/d30`, `r40`, `f44`, `r4c`, `u84/u8c/u9e`, `f3/f7/f8/f9/f1f`, `i1fc`,
    `h21c/h22e/h230/h234/h236`, `b23a..b23e`, `p118`, `slot16` по `h21c`). `slot16` — 16 Б из
    `base+0x9AED9D8 + handle*16`; `0xffff`/вне границ/нечитаемо → `none`/`unreadable`, без падений.
    Чтобы тяжёлые дампы не голодали leaf watch, полный `bundle`/`bundle_raw` в `diag_thread`
    гейтится (новый провайдер, смена `state/+0xFE`, не чаще раза в 30 с); `log_line` уже держит
    один файловый дескриптор под мьютексом с flush на каждую строку.
  - **новое в v0.33.0 (сессия 100, прогон 49):** в том же leafwatch-потоке (220 мс, тот же
    `log_line`/мьютекс) строка `role=wave` для wave-хендла родителя `parent+0x7C`:
    `wave`, `w+0x00`, `w+0x840` (статус), `w+0xd0`, `d0+0x08/0x10/0x16/0x19` (count/samples/sr/ch),
    `w+0x120`; неизвестное → `?` (поля из `evidence/run49/RE/WAVE_FIELDS.md`). В строках
    `role=leaf`/`role=cont` рядом с raw-`slot16` добавлены декодированные `s0..s3` (4 dword,
    little-endian; `s1` — счётчик позиции). `s4_gate` **не расширялся**: все поля из
    `GATE2_FIELDS.md` уже логируются, флаг голосового слота не добавлен — индекс слота
    однозначно из `slot16`-записи не выводится (прочитано в коде), new detour-ов нет.
  - **новое в v0.34.0 (сессия 101, прогон 50):** стоп-бит — `[provider+0xF8] & 0x10` (не `+0x1F`:
    декомпилятор печатал `param_1 + 0x1f` на `longlong*` = `+0xF8`). Строка `bitflip` при смене
    `f7/f8/f9/f1f` наблюдаемого провайдера (old→new, `s1`, `u120`, `t48` — метка ожидания `+0x48`,
    `nowtbl` — значение из `DAT_14aa31a7c`, `wait_elapsed`, `expired`, `bit10`); поля `t48`/`nowtbl`
    в строках parent/cont/leaf; разовый дамп `wavevt` (8 qword vtable wave-объекта).
  - **новое в v0.35.0 (сессия 102, прогон 51):** негейтованные `pf8`/`p7f` (`+0xF8`/`+0x7F`) и
    `prov_ptr` (указатель родителя) в **каждой** строке leafwatch — join `state_set` ↔ `leafwatch`
    по `(указатель, класс vtbl)`, а не по переиспользованному `pool/slot`; поля A2 R1 `st20`/`st28`
    (указатели дек станции) и `deck+0x60..0x62` (`d60..d62`) в строках parent/cont/leaf.
  - **новое в v0.36.0 (сессия 104, прогон 52 READY):** строки **`voice`** и **`ring`** через
    именованную разделяемую память `Local\KonchelgaVoiceBridge.v1` (4096 Б, read-only; пишет хук
    `detour20 voice_start` v0.11.0, проба читает лениво; дизайн —
    `evidence/run52/VOICE_BRIDGE_DESIGN.md`). `voice` — one-shot на захват (`seq, voice, dec,
    dec_ok, dec_vt, sid, flags, pos, total, cap, fill, arr, caller`); `ring` — каждый тик 220 мс для
    ≤4 захваченных декодеров (`sid, dec, dec_ok, cap, fill, write, free, sections, pos, total,
    vflags, song, hb, dsmp, arr`; `free = cap - fill`; `song = u32[[slot+0xC0]+4]`,
    `slot = 0xA9246E8+sid*0x868`; `hb_state`). В `s4_gate`/`state_trace` добавлены `gate_r1`
    (`+0x1e08`), `gate_r2` (`+0x2408`), `gate_ep` (`+0x2a08`); в `wave` — `w+0xc0`, `[w+0xc0]+4`,
    `+0xc`; в leaf-строках дек станции — A2-дискриминаторы полей деки (`+0x94/+0x9c/+0x318/+0x330/
    +0x340/+0x348/...+0x350/+0x358`, `pool_rec+0x628/+0x62a/+0x62c/+0x3d6/+0x63a/...`, `b` из
    `mgr+0x60E+h*8`). Тесты 27/27 (добавлены `bridge_slot`, `dec_vt_ok`, `ring_space`,
    `ring_fields_txt`, `wave_fields_txt`).

**v0.37.0 (сессия 105, D59/D60):** исправлены два инструментальных бага, обнуливших решающие
замеры первого прогона 52 (`evidence/run52/ANALYSIS.md`): `dec_vt_ok` теперь проверяет RVA
`vt - image_base == 0x65F4730` (ASLR-safe, вместо low24 abs), `VOICE_MGR_RVA = 0x0A924088` без
разыменования (вместо `0x1A924088` за пределом образа + deref); `RING_MAX_WATCH` 4→16 с
приоритетом `song=4990` (наш контейнер). Тесты 27/27.

**v0.38.0 (сессия 106, run53):** добавлены read-only дискриминаторы корней A1/A2 из
`evidence/run53/RE/{A1_LOAD,A2_ISSUER}.md` (сохранено всё v0.37.0):
- `cache` — снимок per-wave кэша `*(u64*)(wave+0xC8)` для `song=4990` (`count`, `read`, `free`,
  `owns`, `loaded`, `evicted`, `blkq`, `loadq`, sample `{block}:{state}:{ref}:{data}`);
- `decseek` — для каждого watched декодера: `[dec+0xf4]` активный блок, `blk_st/blk_cnt/blk_lim`,
  `seek0`, `gate` (`DAT_149ae8c90+[dec+0x5b58]*0xc`), `gate_b8`, `gate_c0`, `vta8_ok`, `d10/d18/d4/dc`, `f9`;
- `handle` — для нашей деки во времени: `h`, `v/w/b`, `limit`, `r1/r2`, `ep`, `free_head`,
  A2-c `d94/d9c/d340/d348/p62a`, `st61c`.
Тесты **28/28** (добавлен `v0380_cache_summary_and_constants`), `radio81.py` schema `run53-radio81/5`.

**v0.39.0 (сессия 107, D61/D62):** исправлены два бага пробы v0.38.0, обнуливших `cache` и
исказивших `decseek` в первом прогоне 53 (`evidence/run53/ANALYSIS.md`): `emit_cache_row`
теперь берёт wave-хендл из `parent+0x7C` (`parent = provider_ptr(base, deck+0x340)`), а не
`deck+0x7C`; база активного блока `decseek_block_off(act) = act*0x60 + 0x10` (pointer-арифметика
`longlong*` ×8 в `FUN_144e641f0`), а не `act*0xC + 2`. Тесты **28/28**.

**v0.40.0 (сессия 108, A1_TRANSFER / A2_VINIT + D63):** сохранено всё v0.39.0, добавлено:
- **D63 fix:** `dev = *(u64*)(base+0xA924088)`, `mgr = dev+0x1660`, `limit = u32[dev+0x1548]`
  (`voice_mgr`) — и в `handle`, и в `s4_gate`/`state_trace` (v0.37–v0.39 читали BSS без deref);
- **`decseek`:** `ring_cap` (`u32[dec+0x10c]`), `ring_fill` (`i32[*(dec+0x138)+8]`), `ring_free`,
  `blkq=q0/q1` (`0x9AE8C74/84`), `free_xapu` (`0x9AE8C6C`), `len_ok` (`seek0 in 1..=640`),
  `stop_branch` — производное: какая ветка `return 0` помпы `FUN_144e641f0` сработала бы
  (`gate_b8`/`gate_c0`/`consume`/`blk_st`/`eof`/`skip_page`/`seek_unknown`/`space`/`vta8_custom`/
  `vta8_len`/`pass`);
- **`handle`:** поля `vw_total`, `vw_hits` и последняя запись v-writer’а для нашего `h`
  (`vw_p3/p4/r1b/r1a/v/w/caller/age_ms`, `?` если записей не было);
- **`v_writer`:** one-shot строки из бриджа `Local\KonchelgaVWriterBridge.v1` (хуки v0.12.0,
  `detour21` на `FUN_140035c50`): `seq, h, param_3, param_4, r1_before, r1_after, v, w, caller, mgr, t_ms`.
Тесты v0.40.0 **33/33** (синтетические на каждое поле через `FakeMem`/`Mem` + `synthetic_vwriter_entry_and_handle_summary`).

**v0.41.0 (сессия 111, прогон 57):** сохранено всё v0.40.0, в `BANKMAP_KEYS` добавлен ключ
`("ray", 0x5AD7_82C9)` — контейнер `Core.RadioStation.flash_fm/rayskiye_tsvety` после переноса
AWC внутрь `core.radiostation.flash_fm.rpf` и переключения table1[4991] / leaf `0x70AF47E1` /
`BankSizes` с `0x7CA79C8F` на `0x5AD782C9`. В логе ожидается
`bankmap_key: ray key=0x5ad782c9 found ... size=4768224 loaded=4768224` и `bundle` с
`p1c0=0x137f`, `p188=138513` для `rayskiye` (для `budu` остаётся `p1c0=0x137e`, `p188=196341`,
`bankmap_key: new ... size=6754800 loaded=6754800`). Смещения и чтение памяти не менялись.
Тесты **34/34**, `tools/probe_offset_audit.py` — **PASS (89/89)**.

Сборка и тесты (локально, у владельца):
```powershell
$Mod  = "C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio"
$Work = "C:\unreal_project\SIX MOD MASTER\work\probe"
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o "$Work\konchelga_probe_v0.41.0.dll" "$Mod\probe\konchelga_stream_diag.rs"
rustc --edition=2021 --test "$Mod\probe\konchelga_stream_diag.rs" -o "$Work\probe_tests_v0410.exe"
& "$Work\probe_tests_v0410.exe"   # 34/34
```
DLL ставить через `python mods\konchelga_radio\tools\session.py prepare --closed --id 111 --staging work\session111\staging-v0.43.0 --probe work\probe\konchelga_probe_v0.41.0.dll`
(никогда в папку игры). SHA-256 v0.41.0: `805f2ecb0cd9421a916ef6516b8298343bb1937d98f7f0d947442881a992513b`
(v0.40.0: `c7b3ec422e3e8acff98b82a23697c03b0ca97ba9afa968b0971aa80bb5a144ef`;
(v0.39.0: `3df7eae7cb66851dd1c2a9c95496a31d437bf3a8826e0a9f838b88ca2012714f`;
(v0.38.0: `f942d444…466e24` — INVALID, D61/D62;
(v0.37.0: `c86cba8c…e8c9c`; v0.36.0: `068d1646…abab` — INVALID, D59/D60; v0.35.0: `dedd6fe7…2594`,
v0.34.0: `f366eba9…f887fb0`, v0.33.0: `a3ae0312…44895e7`, v0.32.0: `7678a193…e02d4b1`,
v0.31.0: `0cc02784…5719f`, v0.30.0: `6a47750a…ac642`, v0.29.0: `588e4d18…2e0d`, v0.27.0: `8bd1f7a9…b9d9`).

Исторические пробы и runtime-register удалены как superseded и остаются в git-истории. Разбор логов —
`tools/radio81.py` (основной анализатор, schema `run54-radio81/6`), `tools/radio80.py` (скан),
`tools/deck_timeline.py`, `work/session96/phase0.py`; протокол последнего прогона —
[`../evidence/run51/PROTOCOL.md`](../evidence/run51/PROTOCOL.md), разбор —
[`../evidence/run51/ANALYSIS.md`](../evidence/run51/ANALYSIS.md), анатомия бандла —
[`../evidence/run46/RE/BUNDLE_ANATOMY.md`](../evidence/run46/RE/BUNDLE_ANATOMY.md).
