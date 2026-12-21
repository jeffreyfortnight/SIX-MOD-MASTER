# PROVIDER_LIFECYCLE — создание, готовность, освобождение провайдера (сессия 95, A3)

Метод: Ghidra 12.2 headless (`work/session95/re/{session95_dump,session95_more,decomp_list}.txt`), capstone.
Статус: **прочитано в коде** (не проверено запуском).

## 1. Пул провайдеров (данные)

- `DAT_14ab73aa0` (RVA `0xAB73AA0`) — указатель на массив пулов; `DAT_14ab73a88` (RVA `0xAB73A88`) — stride (runtime `0x8AD0`),
  `DAT_14ab73a8c` — размер слота (шаг индексации внутри пула, `*(u16*)handle_slot` умножается на него в 0x9519A0 и т.п.).
  Блок пула `P = pools + pool*0x8AD0`:
  - `P+0x8AB8` — база слота пула (ptr); слот = `база + slot*stride`;
  - `P+0x8AC0` — указатель на блок данных голосов (используется `0x9519A0`, `0xB182F0`, `0x80EAC0`, `0x4A7AD0`);
  - `P+0x6000` — битсет занятости (32-битные слова); `P+0x6208` — таблица id (u32[768]); `P+0x7608` — alt-таблица id;
  - `P+0x8AC8` — голова free-list (u16), `P+0x5600` — next[slot] (u16), `P+0x8AAC` — счётчик освобождений.
- **Handle** (8 байт, как в `deck+0x340/0x348`): `{u32 id; u16 slot&0x7ff (+бит 0x10 alt? нет: alt в байте 6); u8 pool (низкий ниббл) | alt<<4}`.
  Упаковка `FUN_14513ccb0(handle*, provider)`: `id = table[0x6208|0x7608 + slot*4]`, `slot = (prov - base)/stride`, `pool = prov->+0x7e & 0xf`;
  для `provider==0` — сентинел `000F07FF00000000` (`byte6 |= 0xF`, `u16@+4 |= 0x7FF`, `id=0`).
- Разрешение `FUN_144da31b0(&handle)` -> ptr: проверяет `pool!=0xf`, `slot!=0x7ff`, `id!=0`, `table[pool][slot]==id`; иначе **0**.
  Пустой/мёртвый слот неотличим от «нет провайдера» — сырой handle в деке при этом остаётся прежним.

## 2. Создание (первый `state5_eval` с `f94==1`)

```
state5_eval (f94==1, 0x126FA7):
  if (!FUN_144da2930(st61c)) -> FUN_141f74530; ret 0
  if (!FUN_141511190(obj))  -> FUN_1408080a0; ret 0
  FUN_140869e30(obj);
  r = FUN_14080ebb0(obj);                  // подготовка провайдера
  if (r != 1) { if (r==0) {...; ret 0} else {FUN_1408080a0; ret 0} }
  if (station[0x650] != 0) -> ret 0
  FUN_14245ae70(obj);                      // "bind": FUN_1404a7a60(prov) для обоих слотов (3D/параметры, НЕ освобождение)
  f94 = 2; ret 0
```
`FUN_14080ebb0(obj)` (0x80EBB0):
```
st61c = station+0x61c;
if (st61c == -1) { FUN_141f74530(obj); uVar3=1; goto check_slot340; }     // <- наша entry 0 в 52000..59313 (run43)
if (!FUN_141511190()) { uVar3=1; goto check_slot340; }
p318 = obj+0x318; if (!p318) uVar3=1; else {
   param6 = st61c+0x5b (или st61c+99 при (*(u8*)(p2f0+0x18)&0x10)); param7 = ...
   param5 = FUN_141511320(out00, p328) - out00;                          // = max(0,-f328_18) = 0 при p328=0
   r = FUN_14245ba80(obj, *(u32*)(p2f8+0xc) /*id*/, &obj+0x340, p318, param5, param6, param7, &obj+0x9c);
   if (r > 1) { obj+0x9c = -1; return 2; }
}
if (obj+0x330 != 0) { r2 = FUN_14245ba80(obj, id2, &obj+0x348, p330, ..., 0); ... }   // второй слот (у музыки пуст)
check_slot340: if (FUN_144da31b0(&obj+0x340)!=0) { if (uVar3!=1) return 0; goto ready; }
               if (FUN_144da31b0(&obj+0x348)==0) return 1; else ...
ready: f94 = 2; return 1;
```
`FUN_14245ba80(obj, id, &slot, p318, param5, param6, param7, &d9c)` — **stream_ready, 8 аргументов (D27, не хукать)**:
```
clock = thunk_FUN_1451d3c50(station+8); if (!clock) return 2;
dVar10 = position(obj);                            // = (clock - out00) + f88   <-- f88 входит в стартовый офсет
... desc: FUN_144ead250(&desc+0x00, max(0, dVar10 - param5));  // стартовый офсет (double), clamp >= 0
desc+0x94 = param6; desc+0x93 = param7; desc+0xa4 = *(u16*)(station+8);
if (obj+0x244 == 1) { скопировать громкости/панораму obj+0x210..0x240, obj+0x110..0x210 в desc; obj+0x244 = 0; }
FUN_14149e6e0(DAT_14ab5cdf8+0xb88, id, &slot, &desc);   // -> 0x149E720 -> 0x149E750 -> 0x149E820 -> 0x16BB6C0 -> 0x4A7AD0 (init)
if (FUN_144da31b0(&slot)==0) return 2;             // ветка 4 (провайдер не создан)
if (d9c) *d9c = station+0x61c;                     // снимок категории голоса (deck+0x9c)
r = FUN_1408404b0(prov, *(p318+0x48), 1, 0);
if (r == 1) { if (d350 <= 0) d350 = vtable+0x30(prov,0)*0.001; return 1; }
return r;
```
- `FUN_14149e6e0` (0x149E6E0, 4 арг.) → `FUN_144dd3330(id)` (hash) → `FUN_14149e720(manager, hash, &slot, desc)` →
  `FUN_14149e750` (проверки, `FUN_14149e820`) → `FUN_1416bb6c0` (резолв ресурса) → `FUN_1404a7ad0(prov, desc, flags)` (инициализация слота:
  громкости, фейды, стартовый офсет `desc[0]` и т.д.) → `FUN_14513ccb0(&slot, prov)` (упаковка handle в `obj+0x340`).
- `FUN_1408404b0(prov, p318+0x48, 1, 0)` (0x8404B0) — «готовность»: если `(prov[0xf8] & 4)==0 && (prov[0xf8]&2)==0` →
  `FUN_144de14c0(prov, p318_48, 1, 0)` → `FUN_144de14b0(ret)`; при успехе пишет в pool-slot-data: `+0x63a = (..&0xEF)|(1<<4)`,
  `+0x630 = short(slot_index(p318_48))` (или 0xffff), `+0x618 = -1`, `+0x639 = (..&0xFC)|(arg4&3)`, `+0x63a |= 1`;
  возвращает `1` (готов) / `2` (не готов). Иначе (флаги уже стоят) — `1` или `2` сразу.

## 3. Блок `f94==2` (каждый `state5_eval`) — только чтение/обновление, без освобождения

`FUN_140b182f0` (громкость: `FUN_144e63040(pool_slot_data, vol)` + параметры 3D), `FUN_141733e70` (уведомление/сброс `obj+0x308`),
`FUN_1418718e0` (таблица секций `obj+0xb0/+0xac/+0xa8/+0x3a0`), `FUN_14245b240` (тайминг бита), `FUN_140869ba0` (субтитры/`d388`),
`FUN_14053c060` (синхронизация категории). Ни одна не вызывает `FUN_144dde700`. Подробно — `RELEASE_BLOCK.md` §2.

## 4. Освобождение

- `FUN_144dde700(provider, pool)` (0x4DDE700) — **единственный** писатель, обнуляющий таблицы id (`0x6208`/`0x7608`) и битсет `+0x6000`,
  возвращающий слот в free-list. После него `FUN_144da31b0` -> 0 (handle в деке протухает, но не затирается).
- Вызывается из 59 мест: деструкторы-обёртки провайдеров (42 байта, `if (param_2) FUN_144dde700(this, this->pool)`) через
  **vtable провайдера слот +0x50** `(*vtable+0x50)(prov, 1)`, и деструкторы классов-владельцев (`FUN_1406b00f0`, `FUN_144de50e0`,
  `FUN_145445440`, `FUN_1400175e0`, `FUN_140017870`, `FUN_141346fd0`, `FUN_14087ebe0`, ...). `FUN_1450c1550` (alloc) переиспользует слот
  и перезаписывает id в таблице новым значением.
- `FUN_14245ae70(obj)` (0x245AE70) и `FUN_14080eac0(obj, ptr)` (0x80EAC0) вызывают `FUN_1404a7a60(prov)` — это **не освобождение**:
  `FUN_1404a7a60` -> `FUN_14501fd90(prov, pool_slot_data)` (3D-позиционирование/параметры голоса) + установка бита в `pool_slot_data+0x3d6`.
- `FUN_140807b80` (0x807B80) — освобождение в *общем* пуле памяти `DAT_1475a0ea0` (не пул провайдеров); к аудио-провайдерам не относится.
- **Итог:** провайдер освобождается асинхронно (владелец/аудиодвижок); `state5_eval` в `f94==2` только обнаруживает
  `FUN_144da31b0(&slot340)==0` и возвращает 1 -> `kill(7)`. Точный caller освобождения нашего `0x38BA` ловит `detour16 release_eval`
  (хук `0x4DDE700`, read-only) в прогоне 44.

## 5. Статусные поля pool-slot-data, доступные пробе (для `s4_gate`/`release_eval`)

`prov_ptr` = `pools + pool*0x8AD0 + *(pools+pool*0x8AD0+0x8AB8) + slot*stride` (как в `provider_ptr` пробы);
данные голоса `D = *(pools + pool*0x8AD0 + 0x8AC0) + slot*0x8AD0` — именно `D` читают `0x9519A0`, `0xB182F0`, `0x80EAC0`, `0x4A7AD0`:
`D+0x62a` (u16, пишется 0x80EAC0), `D+0x626` (u16, 5000/200), `D+0x618` (u32, -1), `D+0x630` (i16, индекс слота p318+0x48),
`D+0x633` (u8), `D+0x639` (u8, биты 0-1), `D+0x63a` (u8: бит0 готовность 0x8404B0, бит1, бит2, бит4, бит5), `D+0x63b` (u8), `D+0x3d6` (битсет).
В пробе v0.29.0 `s4_gate` пишет `prov={id,slot,pool}`, `prov_head` (0x40 Б от `prov_ptr`) и статусные байты `D+0x618/0x626/0x630/0x633/0x639/0x63a/0x63b`.
