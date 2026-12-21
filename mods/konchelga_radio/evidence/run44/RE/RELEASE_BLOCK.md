# RELEASE_BLOCK — блок `f94==2` в `state5_eval 0x126F60` (сессия 95, A1)

Метод: Ghidra 12.2 headless, проект `game87`, копия exe `work/re/game_scarlett_master.exe`; скрипты
`work/re/scripts/{DumpDeckWriters,DumpMore,DecompileList}.java`; дампы `work/session95/re/{session95_dump,session95_more,decomp_list}.txt`.
Статус: **прочитано в коде** (не проверено запуском; живое подтверждение — прогон 44).

## 1. Карта решений `FUN_140126f60(obj)` (RVA 0x126F60), путь `f94==2`

```
iVar2 = *(u32*)(obj+0x94)                       // f94
if (f94 == 0) { if (station+0x650 == 0) { pos=position(obj); dur=duration(obj); if (pos < dur) goto LAB_043; }
                ... ret=1 если pos>=dur ... }
if (f94 == 2) {
  if (*(u8*)(station+0x650) != 1) {
    st61c = *(i32*)(station+0x61c);
    if (st61c == -1) { FUN_141f74530(obj); goto end; }            // ret=0
    if (st61c == *(i32*)(obj+0x9c)) {                              // d9c == st61c (снимок из stream_ready)
      slot = obj+0x340;
      if (FUN_144da31b0(slot) != 0) {                              // 0x1270C9..0x1270D9
         FUN_140b182f0(obj, slot);  FUN_141733e70(obj);
         if (*(u8*)(obj+0x3a0)==0) FUN_1418718e0(obj);
         FUN_14245b240(obj); FUN_140869ba0(obj); FUN_14053c060(obj);
      }
      slot2 = obj+0x348;                                           // 0x12710F..0x127163: только для 0x348 (всегда пуст)
      if (FUN_144da31b0(slot2) != 0) { FUN_140b182f0(obj,slot2); ... FUN_1409519a0(prov,1,0x7585d45d); }
      if (FUN_144da31b0(slot) == 0 && FUN_144da31b0(slot2) == 0) ret = 1;   // 0x12716B..0x127178
      goto end;
    }
  }
  FUN_1408080a0(obj); goto end;                                    // ret=0
}
end: *(u32*)(obj+0x368)=DAT_14aa31abc; FUN_144d9dab0(obj+0x2d0); return ret;
```
`ret=1` -> `FUN_144fd4150` (state 5 handler, 0x4FD4150) -> `FUN_140127320(obj, 7)` -> `kill reason=7 caller=0x4FD405C` (`_ReturnAddress` из 0x4FD4150).
`ret=2` -> kill(5). Ветка `FUN_140b18a10(obj)-obj+0x80 < position()` (строки 103–108) — **внутри `if (FUN_144da31b0(obj+0x348)!=0)`**; `p348 = 000F07FF00000000` во всех 2783 замерах прогонов 41/43 (D46).

## 2. Что делает каждая функция блока (ни одна не освобождает провайдер)

| RVA | Функция | Читает | Пишет | Освобождает слот? |
|---|---|---|---|---|
| 0xB182F0 | `FUN_140b182f0(obj, &slot)` | `FUN_144da31b0(slot)`, `FUN_144da31b0(obj+0x348)`, `obj+0x2f0`, `obj+0x78`, `obj+0x244`, `obj+0x210..0x240`, `p328` vtable | `FUN_144e63040(pool_slot_data, volume)` (громкость), `FUN_145021a20/5173180/4a7e20/5173280/51732c0/5173320/5020b00/5173100/4a7e40/4a8020` (параметры голоса), `obj+0x244=0` | **нет** |
| 0x1733E70 | `FUN_141733e70(obj)` | `obj+0x310`, `obj+0x308`, `obj+0x2f0`, `station` | при `obj+0x310/0x308!=0`: `FUN_141733f00` -> `FUN_1457baa60(...)`, `obj+0x308=0`, `FUN_141733f70(station, obj+0x2f0)` | **нет** |
| 0x18718E0 | `FUN_1418718e0(obj)` | `obj+0x318`, `obj+0x2f8`, маркеры/секции AWC | таблица секций `obj+0xb0/+0xac` (+`+0xa8` cap), `obj+0x3a0` | **нет** |
| 0x245B240 | `FUN_14245b240(obj)` | vtable `+0x88` (позиция), `+0x90`, `obj+0xcc`, `obj[0x1a]` (бит-грид) | `obj+0x364`, `obj+0x36c`, `obj+0x6c` (тайминг бита) | **нет** |
| 0x869BA0 | `FUN_140869ba0(obj)` | `obj+0x35c`, `obj+0x338`, `obj+0x384`, `obj+0x388`; `FUN_1451d3b90` (position) | `obj+0x384`, `obj+0x388` (d388), `obj+0x2cc` — субтитры/подпись | **нет** |
| 0x53C060 | `FUN_14053c060(obj)` | `FUN_14053c0b0()`, `obj+0x38c`, `obj+0xec`, `obj+0xf0` | `obj+0x38c`; `FUN_14245b380(station, ...)` — синхронизация категории радио | **нет** |
| 0x4DA31B0 | `FUN_144da31b0(&slot)` | `handle = *slot`: id=`u32@+0`, slot=`u16@+4 & 0x7ff`, pool=`u8@+6 & 0xf`, alt=`u8@+6 & 0x10`; таблица `DAT_14ab73aa0 + pool*0x8AD0 + (0x6208|0x7608) + slot*4` | — | **это геттер**: 0 если таблица `!= id` |

Вывод: **в блоке `f94==2` провайдер не освобождается**. `ret=1` в 88250 (run41) — ветка
`if ((lVar6 == 0) && (slot348 getter == 0)) uVar7 = 1` (0x12716B..0x127178): геттер `FUN_144da31b0(obj+0x340)`
вернул 0 при **сыром** `p340 = 0005000B000038BA` (detour13 post + `kill_fields@88250`: id=0x38BA, slot=0x0B=11,
pool=5). То есть к этому моменту таблица `[pool 5][slot 11]` уже не содержала `0x38BA`.

## 3. Кто обнуляет таблицу пула (настоящий релиз)

`FUN_144dde700(provider_ptr, pool)` (RVA 0x4DDE700, 2 аргумента; пролог `41 57 41 56 56 57 53 48 83 EC 30 89 D0 48 8B 3D`):
```
pool_base = DAT_14ab73aa0 + pool*0x8AD0
slot = (provider_ptr - *(void**)(DAT_14ab73aa0 + 0x8AB8 + pool*0x8AD0)) / DAT_14ab73a88   // stride 0x8AD0
bitset[slot/32] &= ~(1 << slot%32)                       // +0x6000
*(u32*)(pool_base + 0x6208 + slot*4) = 0                 // основная таблица id
*(u32*)(pool_base + 0x7608 + slot*4) = 0                 // alt-таблица id
pool->count++ (+0x8AAC); next[slot] = pool->free_head (+0x5600); pool->free_head = slot (+0x8AC8)
```
Это и есть освобождение слота: после него `FUN_144da31b0` возвращает 0, **сырой handle в деке не затирается**.
Кто вызывает `FUN_144dde700` (59 прямых call-site, по capstone): почти все — 42-байтные деструкторы-обёртки
`if (param_2) FUN_144dde700(this, this->pool)` (`FUN_140017840`, `FUN_140017b20`, `FUN_140018350`, `FUN_140536f10`,
`FUN_1406b00c0`, `FUN_1407e0a20`, `FUN_144dde6d0`, `FUN_144dde7e0`, `FUN_144de13e0`, `FUN_144de1740`, ...), которые
вызываются через **vtable провайдера, слот +0x50** `(*vtable+0x50)(provider, 1)`, и деструкторы классов-владельцев
(`FUN_1406b00f0`, `FUN_144de50e0`, `FUN_145445440`, `FUN_1400175e0`, `FUN_140017870`, `FUN_141346fd0`, `FUN_14087ebe0`, ...),
освобождающие свои pool-handle'ы при разрушении. Также `FUN_144dde700` вызывается из `FUN_14045f6e0` (ветка ошибок)
и из `FUN_1450c1550`-аллокатора (переиспользование слота).
**Вывод:** освобождение асинхронное — провайдер уничтожает его владелец/аудиодвижок (EOF/ошибка/смена станции),
`state5_eval` лишь констатирует «слот мёртв». Точный caller для нашего `0x38BA` назовёт `detour16 release_eval`
(хук на `0x4DDE700`, лог `caller`, id/slot/pool до освобождения) в прогоне 44.

## 4. Кандидат (д): `f88` через `position()` внутри `stream_ready 0x245BA80`

`FUN_14245ba80(obj, id, &slot, p318, param_5, param_6, param_7, &d9c)` (арность 8, RVA 0x245BA80):
```
lVar5 = clock(station+8); if (0) return 2;
dVar10 = position(obj);                  // = (clock - out00) + f88   <-- f88 здесь!
...
iVar3 = (int)((param_5 - dVar10) * 1000); iVar4 = max(0, iVar3); iVar1 = (iVar3 < 1) ? iVar4 : iVar4 + 5000;
FUN_144ead250(&desc.field, max(0, dVar10 - param_5));   // стартовый офсет (double), param_5 = FUN_141511320(out00,p328)-out00 = 0 при p328=0
desc +0x94 = param_6 (st61c+0x5b), desc +0x93 = param_7, desc +0xa4 = *(u16*)(station+8)
FUN_14149e6e0(DAT_14ab5cdf8+0xb88, id, &slot, &desc)    // -> 0x149E720 -> 0x149E750 -> 0x149E820 -> 0x16BB6C0 -> 0x4A7AD0
if (FUN_144da31b0(&slot)==0) return 2;
if (d9c) *d9c = station+0x61c;
if (FUN_1408404b0(prov, *(p318+0x48), 1, 0)==1) { if (d350<=0) d350 = vtable+0x30(prov,0)*0.001; return 1; }
```
То есть при создании провайдера (первый `state5_eval` с `f94==1`) **стартовый офсет = position(obj) = elapsed + f88**;
в run41 это `137.3651` с (остаток трека 196.341−137.365 = 58.98 с). Это не мёртвый предикат, а реальный вход
создания провайдера — проверять в прогоне 44 (в `state5_delta`/`release_eval` сопоставить момент освобождения
с f88 и стартовым офсетом; проба v0.29.0 пишет `prov_head` слота, в т.ч. `prov+0x30`-поля, если понадобится).

## 5. Что это значит для прогона 44 (ожидания)

- `state5_delta` на нашем деке в `state=5/f94=2`: если `h340` сырой не меняется, а `prov_after` = `stale`/`none`
  (таблица `!= id`) и `ret=1` — подтверждён асинхронный релиз (кандидат 1).
- `release_eval` (`fn=0x4dde700`) покажет строку с `id=0x38BA` (или иным id нашего провайдера), `pool=5`, `slot=11`
  и `caller` (обёртка-деструктор) — точный адрес освободителя.
- Если `release_eval` для нашего id не сработал, а `prov_after` = `stale` — слот переиспользован аллокатором
  (`FUN_1450c1550`, таблица перезаписана новым id) — тогда смотреть `prov_after` (tbl id) и время.
