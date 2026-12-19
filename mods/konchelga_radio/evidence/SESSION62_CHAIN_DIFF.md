# Диф цепочки: наш трек vs стоковый (сессия 62)

| объект | наш, Б | сток, Б | различающихся байт | итог |
|---|---|---|---|---|
| RTB | 68 | - | - | только наш |
| RTT | 20 | 20 | 2 | DIFF |
| class12 | 108 | 108 | 40 | DIFF |
| class15 | 20 | 20 | 8 | DIFF |
| class8 | 25 | 25 | 6 | DIFF |
| leaf | 21 | - | - | только наш |

## Побайтовые различия

| объект | смещение | наш | сток |
|---|---|---|---|
| RTT | +0x10 | eb | 65 |
| RTT | +0x11 | 03 | 1b |
| class12 | +0x08 | 08 | 05 |
| class12 | +0x09 | a8 | a9 |
| class12 | +0x0A | 90 | 7d |
| class12 | +0x0B | 7d | 92 |
| class12 | +0x0C | 42 | 32 |
| class12 | +0x0D | 55 | 5f |
| class12 | +0x0E | 44 | 50 |
| class12 | +0x0F | 55 | 48 |
| class12 | +0x10 | 20 | 4f |
| class12 | +0x11 | 54 | 4e |
| class12 | +0x12 | 56 | 45 |
| class12 | +0x13 | 4f | 53 |
| class12 | +0x14 | 49 | 00 |
| class12 | +0x15 | 4d | 00 |
| class12 | +0x16 | 20 | 00 |
| class12 | +0x17 | 50 | 00 |
| class12 | +0x18 | 45 | 00 |
| class12 | +0x19 | 53 | 00 |
| class12 | +0x1A | 49 | 00 |
| class12 | +0x1B | 4b | 00 |
| class12 | +0x1C | 4f | 00 |
| class12 | +0x1D | 4d | 00 |
| class12 | +0x50 | 00 | ff |
| class12 | +0x51 | 00 | ff |
| class12 | +0x52 | 00 | ff |
| class12 | +0x53 | 00 | ff |
| class12 | +0x54 | 00 | ff |
| class12 | +0x55 | 00 | ff |
| class12 | +0x56 | 00 | ff |
| class12 | +0x57 | 00 | ff |
| class12 | +0x58 | 00 | ff |
| class12 | +0x59 | 00 | ff |
| class12 | +0x5A | 00 | ff |
| class12 | +0x5B | 00 | ff |
| class12 | +0x5C | 00 | ff |
| class12 | +0x5D | 00 | ff |
| class12 | +0x5E | 00 | ff |
| class12 | +0x5F | 00 | ff |
| class12 | +0x64 | a4 | e3 |
| class12 | +0x65 | 7f | 62 |
| class15 | +0x08 | 9d | e0 |
| class15 | +0x09 | 07 | 28 |
| class15 | +0x0A | c9 | de |
| class15 | +0x0B | 29 | 3f |
| class15 | +0x0C | a6 | 3a |
| class15 | +0x0D | 7f | 7b |
| class15 | +0x10 | a7 | 3b |
| class15 | +0x11 | 7f | 7b |
| class8 | +0x0F | f5 | e7 |
| class8 | +0x10 | fe | 43 |
| class8 | +0x11 | 02 | 03 |
| class8 | +0x15 | 31 | 72 |
| class8 | +0x16 | 06 | bd |
| class8 | +0x17 | 03 | 02 |
