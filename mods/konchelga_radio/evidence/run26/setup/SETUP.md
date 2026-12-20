# Прогон 26 — установка (сессия 68): данные v0.31.0 + хуки v0.5.5 + проба v0.20.0

- **v0.31.0** (`tools/build_v0310.py`, `evidence/build-v0310.json`): v0.30.0 + **1 байт** в `sounds_common` —
  `class-8 0x852BF263 +0x0F` (duration): 169591 → **169590** (`0x77` → `0x76`). Наш class-8 побайтно
  идентичен стоковому good_4_u `0x124EE6F9` (25/25, `class8_identical_good4u: true`).
  sounds `a35bff482d345c8a46579539b4fd05395a9552a2df7d79eab170b25fd2ff06b6` (15 574 603 Б),
  music `64bafd6caa6b51b4b1be14790832ba988bb64a22655f385fc6cfab8d5b4f1b2e` (не менялась).
  `mod install` → `mod list` 0.31.0; развёрнутый sounds совпал со staging по SHA-256.
- **Хуки v0.5.5** (`16254200…2755`, 16 хуков) — без изменений с прогона 25.
- **Проба v0.20.0** (`42a4dc5a6a853c6627c71643208a0dfe7f6c7f5f218ef0545ebd6773bc2f325e`, 210 432 Б; собрана
  `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`, тесты 8/8): в каждом тике добавлены
  `deck+0x020/0x028` (state, handle, f94, st61c, id_sound, p318, p340, p348, `prov_ok/prov_ptr/prov40`,
  `p318[0..0x60]`), `store1_offsets` (g0cnt/g0base/флаг + запись по offset `0x922E6F`/`0x882C8F`/`0x893F59`),
  `store2_ids`. Бэкап прежней пробы `c7601fe4…` — `work/session68/backup/konchelga_probe-c7601fe4.dll`.
- **Гейт** (`prerun_verify.py --profile v31`): PASS — 16/16 prologue, `arity_errors=[]`, таблица
  `arity_callsites`, калибровка `0x245BA80 == 8`, цепочка `class8_sref_row=177968 → leaf 0x915cb173 →
  container 0x819ecf49 / wave 0x4fa36bb9`, `class8_duration_ms=169590`, `class8_identical_good4u=true`,
  TL rows `[98219→0x29c9079d, 9437→0x3fde28e0]`, RTT key `0x1b65`.
- **Сток цел:** `stock_integrity.py` PASS (`evidence/stock-integrity-v0310.json`), `mod check` 0 ошибок,
  `verify --deep` установленного `audio.rpf` — 0 problems, 3 notes (`setup/verify-deep.txt`).
- Откат данных — `staging-v0.30.0` (она же откат к прогону 25), пробы — `work/session68/backup/`.
