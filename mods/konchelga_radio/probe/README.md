# Konchelga Radio — read-only runtime probe

> **Гейт надёжности пробы (сессия 108, анти-INVALID, D59–D63):** ни один новый offset/поле пробы не
> уходит в `prepare`/запуск без **синтетического unit-теста** на каждое читаемое поле и **офлайн-аудита
> offset'ов**. Каждый `*_fields` парсит только через абстракцию `Mem` (`ProcessMem` = ReadProcessMemory
> в DLL, `FakeMem` = изолированный буфер в `#[cfg(test)]`). Аудит:
> `python mods/konchelga_radio/tools/probe_offset_audit.py` — сверяет константы и `+ 0x...` в
> `*_fields` с таблицей из RE-доков; расхождения → FAIL. `prepare` запрещён, пока тесты и аудит не зелёные.

Активная проба: `konchelga_stream_diag.rs` **v0.42.0** (Rust, DllMain-only DLL для загрузчика
`VODKA\mods\*.dll`; `PROBE_VERSION="0.42.0"`, **35/35** Rust-тестов, `probe_offset_audit.py` 89/89 PASS,
SHA-256 DLL `7626b598ef1d42f2fa5c4bfa5816af482f469145b7235bc7221cebc87a519ce3`). Read-only: не пишет
файлы игры/архивы/ресурсы/аудио, не содержит gameplay/playback-кода, в память игры не пишет,
game-функции не вызывает.

## Что делает

- `PATCH_LIST = false` (с сессии 43): станция регистрируется data-only через class-14; проба — чистая
  телеметрия. `STATION_LIST_ID = 0x00217FAE` (`0x200000 | 98222`) сохранён только для диагностики.
- После `InitStations` (detour на `0x01DFF060`) и далее каждые 2 с (до 1200 с) пишет в
  `VODKA\logs\konchelga-probe.log`:
  - снимки объектов станций (POSHLAYA MOLLY `0xEC536D31`, Flash FM-контроль, MOBLAND `0x657C50D8`),
    UI-таблицу колеса, плейлисты;
  - дек-слоты (`+0x020`, `+0x028`, `+0x030`): state, handle, f94, st61c, id_sound, p318, p340, p348,
    декодированный провайдер (`prov_ok`, `prov_ptr`, `prov_id`, `prov40`);
  - `store1_offsets` / `store2_ids` — объекты `sounds_common` по offset и реестр id `music_common`;
  - `store1_full` — 46-байтные окна `class-8 + leaf` для 10 треков (`STOCK_WINDOWS`: наши `ours`,
    контроли `good4u`/`2phones` и 7 стоковых Flash FM);
  - `bankmap` / `bankmap_key` — размер и указатель карты `BankSizes` (RVA `0x9AB7D80`/`0x9AB7D88`) и
    поиск ключей контейнеров: в `BANKMAP_KEYS` 14 ключей, включая `ours 0xCD340973`, `new 0x4309E344`,
    `ray 0x5AD782C9` (v0.41.0), `mob1 0xBA0E6C42`, `mob2 0xFEA5F498`, `mob3 0x4A1B5BC6` (v0.42.0),
    плюс стоковые; хеш и корзина повторяют цикл вставки `0x1D28790` (`mix32(key)`, `h2 = h & 0x7f`,
    `bucket = (h >> 7) & (nbuckets - 1)`, корзина `0x190` Б, 16 слотов);
  - `regstore` / `store0` / `store0_key` — 10 сторанов реестра `0x764E3A0[i]` и поиск ключей;
  - `scan` (однократно) — обход регионов памяти (≤4 ГиБ на регион, ≤12 ГиБ всего) и поиск сигнатур
    `sig_first3`, `key_new`, `key_good4u`, `key_2phones`; `names` — дамп декодированного блока имён
    pre-index таблицы 1 `sounds_common` (`[u32 len][u32 count][u32 offsets][strings]`);
  - `readpath` — `deck+0x80/0x88/0x350`, `flag3a0`, таблица 12-байтных секций `{start,end,type}`;
  - `s4_gate` / `state_trace` — все поля первого гейта `g1/v/w/limit`, провайдер, `f80/f88/d350`,
    `gate_r1/r2/ep` (refcount-слоты `mgr+0x1e08/+0x2408/+0x2a08`), D-статус pool-слота;
  - `bundle` / `bundle_raw` / `bundle_child` / `bundle_wave` / `bundle_wave_d0` — дамп бандла
    провайдера: контейнер (тип 8, vtable `0x65F9580`, до 16 детей, wave-хендл `+0x7C`) и листья
    (тип `0x11`, vtable `0x65F7E20`, `0x240` Б; `+0x21C` — хендл таблицы `base+0x9AED9D8`); поля
    `FUN_144F1E610` (`+0x20/+0x30/+0x40/+0x4C/+0x84/0x8C/0x9E/0xF3`) живут в листьях;
  - **leaf watch** (отдельный поток, `LEAFWATCH_INTERVAL_MS = 220` мс, абсолютное `t_abs =
    GetTickCount64()`): строки `leafwatch` с тегом по одной на объект — `role=parent` (`vtbl`, `fe`,
    `d170`, `q1c0`, `u184`, `ch`), `role=cont` (`d20/d30`, `f7..f9/fe`, `u120`, `u128`, `h12e`, `b4[]`,
    `slot16`), `role=leaf` (`vtbl`, `fe`, `d20/d30`, `r40`, `f44`, `r4c`, `u84/u8c/u9e`, `f3/f7/f8/f9/f1f`,
    `i1fc`, `h21c/h22e/h230/h234/h236`, `b23a..b23e`, `p118`, `slot16` + декодированные `s0..s3`),
    `role=wave` (`wave`, `w+0x00`, `w+0x840`, `w+0xd0`, `d0+0x08/0x10/0x16/0x19`, `w+0x120`), плюс
    негейтованные `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`, `d60..d62`; `slot16` — 16 Б из
    `base+0x9AED9D8 + handle*16`;
  - `bitflip` (смена `f7/f8/f9/f1f`, `t48/nowtbl/wait_elapsed/expired/bit10`), `wavevt` (vtable wave);
  - `voice` / `ring` — из разделяемой памяти `Local\KonchelgaVoiceBridge.v1` (4096 Б, read-only; пишет
    хук `detour20 voice_start`): one-shot `voice` на захват (`seq, voice, dec, dec_ok, dec_vt, sid,
    flags, pos, total, cap, fill, arr, caller`) и каждые 220 мс `ring` для ≤16 декодеров (`sid, dec,
    dec_ok, cap, fill, write, free, sections, pos, total, vflags, song, hb, dsmp, arr`);
  - `cache` — снимок per-wave кэша `*(u64*)(wave+0xC8)` для `song=4990` (`count, read, free, owns,
    loaded, evicted, blkq, loadq`, sample `{block}:{state}:{ref}:{data}`);
  - `decseek` — для каждого watched декодера: `[dec+0xf4]`, `blk_st/blk_cnt/blk_lim`, `seek0`, `gate`,
    `gate_b8`, `gate_c0`, `vta8_ok`, `ring_cap/ring_fill/ring_free`, `blkq`, `free_xapu`, `len_ok`
    (`seek0 in 1..=640`), `stop_branch` (какая ветка `return 0` помпы `FUN_144e641f0` сработала бы);
  - `handle` — для нашей деки во времени: `h`, `v/w/b`, `limit`, `r1/r2`, `ep`, `free_head`,
    A2-c `d94/d9c/d340/d348/p62a`, `st61c`, `vw_total/vw_hits` и последняя запись v-writer'а;
  - `v_writer` — one-shot строки из бриджа `Local\KonchelgaVWriterBridge.v1` (хук `detour21` на
    `FUN_140035c50`): `seq, h, param_3, param_4, r1_before, r1_after, v, w, caller, mgr, t_ms`.

## Версии и исправления

- **v0.37.0:** `dec_vt_ok` сравнивает RVA `vt - image_base == 0x65F4730` (ASLR-safe);
  `VOICE_MGR_RVA = 0x0A924088` без разыменования; `RING_MAX_WATCH` 4→16.
- **v0.38.0:** `cache`, `decseek`, `handle` (дискриминаторы A1/A2).
- **v0.39.0:** `emit_cache_row` берёт wave-хендл из `parent+0x7C`; база активного блока
  `act*0x60 + 0x10`.
- **v0.40.0:** D63 fix (`dev = *(u64*)(base+0xA924088)`, `mgr = dev+0x1660`, `limit = u32[dev+0x1548]`
  в `handle` и `s4_gate`), `decseek` + `ring_*`/`blkq`/`free_xapu`/`len_ok`/`stop_branch`, `handle` +
  `vw_*`, строки `v_writer`.
- **v0.41.0:** в `BANKMAP_KEYS` добавлен `("ray", 0x5AD782C9)` (rayskiye внутри `flash_fm.rpf`).
- **v0.42.0 (сессия 121/122):** `MOBLAND_HASH 0x657C50D8`, `MOB_TL_HASH 0x45E3F4FD`, треки
  `0x034A3480/0x61C25322/0x727BC545`, третья цель `mob` в `leafwatch` (+`emit_handle_row`),
  `INITIAL`/`PERIODIC` с `mob_ptr`, `known_hash_label` (станция, TL, треки, контейнеры, волны
  `0xF324B741/0x81CC3168/0x2917F141`, листья `0xE7003B03/0x188EF379/0xCFBFD04D`), `BANKMAP_KEYS`
  11→14 (`mob1..mob3`); Rust-тест `v0420_mobland_watch_target_and_bankmap_keys`, 35 passed.

## Сборка и тесты

```powershell
$Mod  = "C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio"
$Work = "C:\unreal_project\SIX MOD MASTER\work\probe"
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o "$Work\konchelga_probe_v0.42.0.dll" "$Mod\probe\konchelga_stream_diag.rs"
rustc --edition=2021 --test "$Mod\probe\konchelga_stream_diag.rs" -o "$Work\probe_tests_v0420.exe"
& "$Work\probe_tests_v0420.exe"   # 35 passed
python "$Mod\tools\probe_offset_audit.py"   # 89/89 PASS
```

DLL ставится только через `session.py prepare --closed --id <NN> --probe work\probe\konchelga_probe_v0.42.0.dll`
(никогда в папку игры). Прежняя версия v0.41.0 (`805f2ecb…513b`) сохранена в `work/probe/`.

Разбор логов — `session.py finish` + `evidence/runN/ANALYSIS.md`; индекс прогонов —
[`../evidence/README.md`](../evidence/README.md), дефект фрейминга AWC — [`../evidence/AWC_DEFECT.md`](../evidence/AWC_DEFECT.md).
