# A1_CACHE — мост к кольцу (`voice_start 0x7FC70`) и block-cache/ring (сессия 104, шаг 4)

Источники: Ghidra `work/session104/re/decomp_1.txt` (`FUN_14007fc70`, `FUN_144d9fb90`,
`FUN_1411ca840`, `FUN_1411ca900`, `FUN_144e64f00`, `FUN_144ee95f0`), наш exe
`work/re/game_scarlett_master.exe` (байты прологов, vtable), `run51/RE/{PUMP_STOP,VOICE_CHAIN}.md`,
`run52/RE/KUNAISS_CONTRACT.md`, `work/kunaiss-ref/src/real_station.cpp`. Игра не запускалась.
Метки: **прочитано в коде** / **проверено байтами** / **гипотеза**.

## 1. `voice_start` `FUN_14007fc70` — мост к `voice`/`decoder` (прочитано в коде)

- Виртуальный метод класса голоса: `vtable 0x65F4F10[0] = 0x7FC70` (наш exe, проверено байтами);
  прямых CALL- xref нет. **1 аргумент: `rcx = voice`** (`longlong *param_1`).
- **Пролог (наш exe, 16 байт):**
  `56 57 55 53 48 83 EC 68 8B 81 14 01 00 00 0F BA E0 19` = `push rsi; push rdi; push rbp;
  push rbx; sub rsp,0x68; mov eax,[rcx+0x114]; bt eax,0x19` (далее `0F 83 8F 03 00 00` = `jae`).
  Первые 8 байт — целые инструкции, **RIP-relative/call в них нет** → трамплин VISE переносит
  8 байт (≥5) без проблем; те же 12 байт проверяет kunaiss (`kChecks`, `kVoiceStartRva = 0x7FC70`).
  **Хук hookable.** Fallback (если бы трамплин не пошёл): detour на `FUN_144ee95f0` (ctor
  декодера, 0x4EE95F0; `voice_start` вызывает его при `[voice+0x114] >> 0x19 & 1`) либо vtable-скан
  `0x65F4730` пробой — не требуются.
- **Тело (прочитано в коде):** если `(u32[voice+0x114] >> 0x19) & 1` (бит 27 = streamed):
  1. `dec = FUN_144ee95f0(format = ([voice+0x114]>>0x11)&0xf, (u16)[voice+0x78], (u16)[voice+0xbc],
     [voice+0x88])`; **`[voice+0x60] = dec`** (у нас формат `0xb` → аллокация `0x5b60`, vtable
     `0x65F4730`, `vtable+0x20 = 0x52DCA40` = dec_start).
  2. `dec == 0` → `[voice+0x114] |= 0x1000000`; иначе строится дескриптор из
     `[voice+0x70]` (блок-заголовок), `[voice+0xAC]` (pos), `[voice+0xDC]` (total),
     `[voice+0x78]` (channels), `format`; для форматов 8/0xb: `FUN_145594640(voice+0xd, &local_5c)`,
     `iStack_30 = (short)voice[0xd]` = **`u16[voice+0x68]` = slot id**, затем
     `(*dec_vtable+0x20)(dec, desc)` (dec_start); после — `flags = (flags & 0xff1fffff) | 0x200000`.
- **Поля `voice` (после оригинала, для read-only лога detour20):**
  `+0x60` декодер, `+0x68` u16 slot id, `+0x78` u16 channels, `+0xAC` u32 pos (сэмплы),
  `+0xDC` u32 total (сэмплы), `+0x114` u32 flags (бит 27 streamed, биты 17..20 format).
  У kunaiss те же: `[voice+0x60]`, `[voice+0x68]`, `[voice+0x114]`, `[voice+0xAC]`.
- **Декодер → кольцо:** `ring = dec + 0x100`; `cap = u32[ring+0xC]`; `sections = u32[ring+0x34]`;
  `arr = u64[ring+0x38]`; секция `i` = `arr + i*0x10`: `+4` write_pos (i32), `+8` fill (i32),
  `+0xC` base (i32); `FUN_144e64f00(ring, buf, bytes, section, commit)` пишет и при commit
  двигает `write_pos`/`fill` по модулю `cap` (`write = (write + n) % cap + base; fill += n`).
  `fill = i32[*(arr)+8]`, `write = i32[*(arr)+4]` (section 0 = `arr`).
- **Помпа `FUN_144e641f0` (`vtable 0x65F4730[5]`):** space-гейт
  `if ((u32)(cap - fill) <= (u32)(frames*2)) return;` (kunaiss: `(cap - fill - 0x400) & ~3` при
  frames=512 → 2*512=0x400); `iVar9 = local_34 * *(int*)(dec+0xd4)` — «frames» из шага seek-таблицы.

## 2. Block-cache: `FUN_1411ca840` → `FUN_1411ca900` (прочитано в коде)

- **`FUN_144d9fb90` — НЕ cache get** (поправка к PUMP_STOP §2): это аксессор секции кольца:
  `if (section < u32[ring+0x34]) return arr + section*0x10; else return 0;` (22 Б). В `ring_write`
  вызывается именно так.
- **`FUN_1411ca840(cache, key, a3, a4, prio)`** (136 Б) — вот это block-cache get:
  - блокировка `DAT_149ab8110`; вызов `FUN_1411ca900(cache + (key < 0xffffffff00000000 ? 0x10 : 0), key)`;
    если найдено — `FUN_1411ca8d0(entry, key, a3, a4, prio)`; разблокировка; возврат entry или 0.
    `key < 0xffffffff00000000` ⇔ старший dword `block != 0xffffffff` (обычный блок); для
    `block == 0xffffffff` (заголовок песни) берётся вторая половина кэша (`cache+0x10`).
  - **`FUN_1411ca900(cache, key)`** (216 Б): `count = u16[cache+8]`; таблица — `count` записей по
    **`0xB0`** байт с базы `*cache`. Поиск: `*(u64*)(e+4) == key && *(i32*)(e+0xC) != 5` → hit
    (`FUN_1443b0fe0(e)` и return). Если hit нет — ищется свободный слот: `state = *(i32*)(e+0xC)`;
    условие `state > 3` (в декомп. `2 < state-1`) и (`(*(u32*)(e+4) | 1) == 0xffffffff` — пустой
    ключ `0xfffffffe/0xffffffff`, либо `state == 5 && *(i32*)(e+0x8C) == 0` — refcount 0);
    найденный слот: `FUN_1414375e0(e)` (реинит), `FUN_1443b0fe0(e)` → return. **Свободного слота
    нет → return 0 (cache-miss).**
  - Поля записи `0xB0`: `+0x04` u64 key = `block<<32 | song`; `+0x0C` i32 state (4 = loaded);
    `+0x8C` i32 refcount (user count; kunaiss держит `0x100000`, чтобы запись не освобождали);
    `+0xA0` ptr data; `+0x90/+0x98` размеры (kunaiss: `0x2290`, `0x80000`).
- **Ключ `song`:** `u32[[slot+0xC0]+4]`, где `slot = 0xA9246E8 + sid*0x868` (sid = `voice+0x68`);
  `slot+0xC0` = указатель на блок-заголовок песни, `slot+0xD0` = заголовок
  `[blocks][block size][1][name][samples][rate]` (`hs[4]` = samples). У нас `wave+0xD0` уже
  читается пробой: `d0+0x08=dcnt, d0+0x10=dsmp, d0+0x16=dsr, d0+0x19=dch` (run49: `dsmp=18 848 696`,
  `dsr=48000`, `dch=2` → 196.341 с — совпадает с openRAGE/AWC). **`wave+0xC0` и `[w+0xC0]+4`
  проба v0.35.0 не читает** — добавить в v0.36.0 (см. §4).

## 3. Почему наш контейнер мог бы дать cache-miss / `space<=0` (гипотезы, не доказано)

1. **song/header.** `song = u32[[slot+0xC0]+4]` у нашей волны должен быть реальным номером песни
   AWC (заголовок `d0` есть, `dsmp/dsr/dch` валидны). Если `slot+0xC0 == 0` или `[+4]` — не тот
   номер, cache get ищет/создаёт запись под чужим ключом; при исчерпании свободных слотов
   (`count` записей, все state>3 и заняты) → `return 0` → блок не читается.
2. **Свободные слоты кэша.** Таблица фиксированного размера (`u16[cache+8]`); наш AWC — **новый**
   контейнер (ordinal 4990), его блоки не были загружены/закэшированы ранее, как у стока; если
   кэш заполнен стоковыми блоками без свободных слотов с `state>3`/refcount 0 → miss.
3. **`space<=0` навсегда** в помпе возможен только если `fill` не убывает (голос не потребляет)
   или `cap-fill <= 2*frames` при нулевом потреблении; сам по себе новый контейнер этого не
   объясняет — это следствие, а не причина.
4. **Хостинг в `core.radiostation.flash_fm.rpf`.** AWC физически лежит в паке Flash FM, но
   `song`/заголовок — наши; контейнерный ключ `0x4309E344` (`keys[4990]`) и `leaf.bank=0x137e`
   уже работают (v0.37.0+): провайдер создаётся. Влияние хостинга на `song`/кэш кодом не
   подтверждено.

**Что даёт прямой замер (проба v0.36.0):** для захваченных детектором `voice_start` декодеров
читать `ring.cap/fill/write`, `space=(cap-fill)`, `voice+0xAC/+0xDC`, `sid` и `[slot+0xC0]+4`
(song) — наш vs контроль. Если у нас `fill→0`/`space<=0` при `fill>0` у контроля → H-DECODE
подтверждён; если `fill>0`, а `voice+0xAC`/`s1` стоят → проблема ниже кольца.

## 4. Что добавить в пробу v0.36.0 (read-only)

- `ring`-строка в leafwatch (220 мс) для декодеров, захваченных detour20 (`voice_start`):
  `dec`, `voice`, `sid` (`voice+0x68`), `cap=u32[dec+0x100+0xC]`, `fill=i32[arr+8]`,
  `write=i32[arr+4]`, `arr=u64[dec+0x100+0x38]`, `sections=u32[dec+0x100+0x34]`,
  `space=cap-fill`, `vpos=u32[voice+0xAC]`, `vtotal=u32[voice+0xDC]`, `vflags=u32[voice+0x114]`,
  `song = u32[[slot+0xC0]+4]` (slot = `0xA9246E8 + sid*0x868`), `d0` поля уже есть в `wave`.
- Связка «наш vs контроль»: детектор `voice_start` пишет `voice`/`dec`/`sid` в общий буфер
  (хук и проба в одном процессе игры; см. дизайн в PROTOCOL/хуках v0.11.0) — матч по `sid`
  (`h12e` из leafwatch) и по `voice+0xAC`/`s1`.
