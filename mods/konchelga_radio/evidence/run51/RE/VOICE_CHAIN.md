# VOICE_CHAIN — read-only цепочка до кольца декодера (сессия 102, офлайн-RE)

Источники: Ghidra `work/session102/re/decomp.txt` + `xrefs.txt` (`0x7fc70`, `0x4ee95f0`,
`0x52dca40`, `0x4e64f00`, `0x4d9fb90`, `0x1452dca40`), `DECODER_CONTRACT.md`. Игра не запускалась.
Метки: **прочитано в коде** / **не установлена** / **гипотеза**.

## 1. Что за объект в `rcx` у `voice_start` `0x7FC70` (прочитано в коде)

`FUN_14007fc70(voice)` (`0x7fc70`, 951 Б) — **метод класса голоса** (vtable `0x65F4F10`,
xref `from 0x65f4f10 (?) type=DATA` — инициализация vtable-указателя; прямых CALL- xref
нет, вызывается виртуально). `param_1` = `voice`:

| Поле | Что делает `FUN_14007fc70` |
|---|---|
| `[voice+0x114]` (u32 flags) | `>>0x19 & 1` = streamed-признак (вход в ветку); `>>0x11 & 0xf` = format (0xb = наш); при `decoder==0` → `|= 0x1000000` |
| `[voice+0x60]` (`param_1[0xc]`) | **декодер** = `FUN_144ee95f0(format, (u16)[voice+0x78], (u16)[voice+0xBC], [voice+0x88])`; при format 0xb аллок `0x5b60`, vtable `0x65F4730` |
| `[voice+0xAC]` | позиция голоса (сэмплы, читается и в `FUN_144e38600`, и здесь) |
| `[voice+0xDC]` | total (сэмплы) — `iStack_38` для format 4/8/0xb |
| `[voice+0x68]` (`(short)param_1[0xd]`) | slot id в wave-таблице (`FUN_144f131b0` → `h*0x868 + 0xA9246E8`) |
| `[voice+0x70]` (`param_1[0xe]`) | block-заголовок (`+4` samples, `+0xc` total, `+0x10` channels, `+0x1c` format tag) |
| `vtable+0x80(voice)` | `(**(code**)(*param_1 + 0x80))(param_1)` — «есть ли照样 block-хедер»; при `!=0` берёт `[voice+0xAC]` напрямую |

`FUN_144ee95f0` → `FUN_144ee9810` ставит vtable `0x65F4730` (xrefs `0x4ee9825`, `0x4ee982f`),
`FUN_1452dca40` (`dec_start`, `vtable+0x20`) инициализирует двухбуферные слоты
`dec+0x10 + [dec+0xf0]*0x60` (cap `+0x28`, fill `+0x48`, write `+0x54`, data `+0x10`).

## 2. Кольцо `decoder+0x100` (прочитано в коде)

`FUN_144e64f00(ring, buf, bytes, section, commit)` ( pumping/ring_write, `PUMP_STOP.md` §2):
`lVar2 = FUN_144d9fb90(*(u32*)(ring+0x34), *(u64*)(ring+0x38), section)`;
`fill = *(int*)(lVar2+8)`, `cap = *(u32*)(ring+0xc)`, `write_pos = *(int*)(lVar2+4)`.
Это **тот же контракт**, что у kunaiss (`decoder+0x100`): `cap=u32[ring+0xC]`,
`arr=u64[ring+0x38]`, `fill=i32[*(arr)+8]`.

## 3. Выводимость цепочки `deck+0x340` → `voice` → `decoder+0x100` — **НЕ УСТАНОВЛЕНА**

Проверено по xrefs:
- `0x7fc70` (`voice_start`) не имеет CALL- xref в `.text` (только DATA `0xabd2db0` и
  `0x65f4f10` = vtable), т.е. вызывается **виртуально** из vtable `0x65F4F10`.
- `0x65f4f10` (voice vtable) — **0 xrefs** как адрес данных в декомпилированном образе
  (vtable задаётся константой в коде создания голоса, который в открытых функциях не найден).
- В наблюдаемых полях дек/провайдера (`deck+0x340` → pool parent → cont → leaf → wave,
  `SLOT16_WRITER.md`, `DECODER_CONTRACT.md`) **нет указателя на `voice`**; связь идёт через
  `slot id` (`voice+0x68` ↔ `h12e`), а не прямой pointer.

**Вывод:** безопасная read-only цепочка от `deck`/`parent` до `decoder+0x100` (и, значит,
до `voice+0xAC`/`voice+0xDC`) **из статики не выводится**. Попытка угадать адрес `voice`
по смещению от провайдера была бы выдумыванием и запрещена правилом «никакой отсебятины».

## 4. Следствие для Шага 3b ТЗ

**Строка `ring` в пробу v0.35.0 НЕ добавляется** (ТЗ: «если цепочка не установлена — 3b не
добавлять, написать причину»). Вместо этого добавляются косвенные read-only поля Шага 3a
(негейтованный `pf8`/`p7f`/`t48`/`nowtbl`/`ptr`) и 3c (`st+0x20/+0x28`, `deck+0x60..0x62`).
H-DECODE остаётся рабочей гипотезой; проверка кольца возможна только после отдельного RE
пути создания голоса (вне этой сессии) или по косвенным признакам (`s1`, `u120`, `wave`).
