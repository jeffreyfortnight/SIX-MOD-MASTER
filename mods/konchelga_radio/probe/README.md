# Konchelga Radio — read-only runtime probe

Активная проба: `konchelga_stream_diag.rs` **v0.23.0** (Rust, DllMain-only DLL для загрузчика `VODKA\mods\*.dll`).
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

Сборка и тесты (локально, у владельца):
```powershell
$Mod  = "C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio"
$Work = "C:\unreal_project\SIX MOD MASTER\work\probe"
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o "$Work\konchelga_probe_v0.23.0.dll" "$Mod\probe\konchelga_stream_diag.rs"
rustc --edition=2021 --test "$Mod\probe\konchelga_stream_diag.rs" -o "$Work\probe_tests.exe"
& "$Work\probe_tests.exe"   # 10/10
```
DLL ставить через `python mods\konchelga_radio\tools\session.py prepare --closed --probe work\probe\konchelga_probe_v0.23.0.dll`
(никогда в папку игры). SHA-256 v0.23.0: `8f265ceaaf3de9445c12fb006fcf435d3d5fdc1effa0812144fd12817fdd76bd` (v0.22.0: `38027a64…48d136`).

Исторические пробы и runtime-register удалены как superseded и остаются в git-истории. Разбор логов —
`tools/radio72.py`…`radio78.py`; протокол текущего прогона — `../evidence/run32/PROTOCOL.md`.
