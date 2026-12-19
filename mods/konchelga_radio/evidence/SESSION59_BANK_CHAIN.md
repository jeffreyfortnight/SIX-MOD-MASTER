# Аудит адресации банков (сессия 59, офлайн, read-only)

Скрипт: `tools/bank_ref_check.py` → `evidence/bank-chain-audit.json` (budu) и `work/session59/bank-rayskiye_tsvety.json`.
Данные: staging-v0.25.0 (`music 721304c4…`, `sounds eea904ba…`, `BankSizes 85428c98…`), AWC в `assets/audio`.

| поле | budu_tvoim_pesikom | rayskiye_tsvety | сток (конвенция) | итог |
|---|---|---|---|---|
| AWC bytes | 4 325 680 | 2 879 776 | — | — |
| TL entry → class-15 | `0x29C9079D` (20 Б) | `0x8F405242` (20 Б) | class-15 | MATCH |
| class-15 +0x0C → sound hash | `0x852BF263` (class-8 в sounds, duration 196341) | `0xD1449318` (138513) | class-8 25 Б | MATCH |
| class-8 +0x0F duration | 196341 мс | 138513 мс | `u32` мс | MATCH |
| class-8 +0x13..+0x14 | `0c 01` | `0c 01` | `0C 01` | MATCH |
| class-12 leaf +0x02 container | `0xCD340973` = joaat(`core.radiostation.konchelga_fm/budu_tvoim_pesikom`) | `0x7CA79C8F` = joaat(`…/rayskiye_tsvety`) | joaat(`core.radiostation.flash_fm/good_4_u`)=`0x819ECF49` | MATCH |
| leaf +0x06 wave | `0xD7082B91` = joaat(bank) | `0x08DE8DA2` | joaat(bank) | MATCH |
| AWC stream word | `0x37082B91` → cid `0x17082B91` = joaat(bank)&0x1FFFFFFF | `0x28DE8DA2` → `0x08DE8DA2` | cid&0x1FFFFFFF | MATCH |
| BankSizes запись | hash `0xCD340973`, size=size2=`0x420130` (4 325 680), flags `0x800`, group `0x2DF83B87`, kind 2 | `0x7CA79C8F`, `0x2BF120` (2 879 776), `0x800`, `0x2DF83B87`, 2 | та же форма | MATCH |
| запись в паке | `ec406d91` = joaat(`budu_tvoim_pesikom.awc`), размер 4 325 680 | `e9df0ab4` (joaat(`rayskiye_tsvety.awc`)), 2 879 776 | `good_4_u.awc` | MATCH |

**Вывод:** в проверенных полях MISMATCH не найден — адресация наших банков повторяет стоковую конвенцию
байт в байт (имя пака `konchelga_fm` в container-хеше, wave=joaat(bank), cid=joaat(bank)&0x1FFFFFFF,
размер в BankSizes = фактическому размеру AWC, запись в паке по joaat(`<bank>.awc`)).
Размеры 4 325 680 / 2 879 776 (не 4 325 664 / 2 879 760 из старых отчётов) — подтверждены.
Остаётся неисследованным: как движок связывает container-хеш с записью пака (поиск по имени/хешу при
открытии потока) и ветка ret 2 в `0x80ebb0`; решающий эксперимент — прогон 20 (v0.26.0: подмена двух
записей нашего TL на стоковые class-15 good_4_u — H1 адресация vs H2 регресс графа).
