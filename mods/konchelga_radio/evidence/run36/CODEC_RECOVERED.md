# Сессия 87 · кодек table1 восстановлен, v0.37.0 собран

## Результат

**Кодек восстановлен полностью: алгоритм + 128-битный ключ.** Round-trip гейт на известной паре
**зелёный**: оба SHA совпали. v0.37.0 собран, все гейты пройдены, `session.py prepare` перевёл
сессию 87 в `READY` (прогон 37 ждёт владельца). Игра в этой сессии **не запускалась**.

## Provenance decoded-блока (Ф0)

- `work/session84/table1.decoded.bin` создан `21.12.2026 08:25:45`, 250744 Б, SHA-256
  `7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec`.
- Поиск по `work/` (`*.py,*.ps1,*.cmd,*.rs,*.txt,*.md`) на `table1.decoded|decoded\.bin|rc4|xor|decode|keystream|0x4309e344`:
  скрипта/ключа/алгоритма, создавшего блок, **не найдено**; самый свежий `.bin` — сам decoded-блок.
  Автор/способ остаётся **UNKNOWN**. Идентичность 4990/4990 подтверждена сессией 86.

## дешёвая атака (Ф1)

- `tools/codec_attack.py` (дословно по ТЗ) прогнан: RC4 с кандидатскими ключами, LCG/xorshift32/MT19937
  с кандидатскими сидами — нет совпадения. Verdict: `no RC4/PRNG candidate matched - codec is custom`.
  Keystream SHA-256 `1d341d74252dfd9ee597093d3dc4bdbfe106fe80f6d69137fab88971f7ffaf3f`.
- Дополнительно: Rust-перебор всех 2^32 сидов xorshift32 и LCG (4 константы, 4 позиции байта,
  2 порядка вывода) — совпадений нет. Это не опровергло XTEA-like алгоритм: `K = decoded XOR encoded`
  у него неkeystream, а разность после цепного transform.

## Статический RE (Ф2)

- Ghidra 12.2 headless, JDK 25, 16 ГБ heap, автоанализ копии exe в `work/re/`.
  Проект `work/re/ghidra_projects/game87`, скрипты `work/re/scripts/*.java`,
  сырые дампы (не коммитятся) в `work/session87/`.
- Декодер: `FUN_145541720`, RVA `0x5541720`, вызов из `FUN_141b4b3d0` по RVA `0x1b4b475`.
- Ключ: аудио-менеджер получает его через callback `(manager+0x48)(hash)`. Callback —
  `0x14585f3f0` (установлен в `FUN_145cb31a0`: `lea r8,[rip-0x453de0]` → `[rdx+0x68]` → `[manager+0x48]`).
  Для hash `0xac9e7e35` он возвращает `lea rax,[rip+0xd99ea1]` → данные `0x1465f92a0`:
  `db d3 61 f2 ba b9 a8 06 47 a7 0c 4f 80 b7 70 80`.

| Что | Значение (прочитано в коде) |
|---|---|
| Декодер | `FUN_145541720`, RVA `0x5541720` |
| Вызов | RVA `0x1b4b475` внутри `FUN_141b4b3d0` |
| Ключ | `f261d3db 06a8b9ba 4f0ca747 8070b780` (4 uint32, little-endian) |
| Источник ключа | callback `0x14585f3f0`, hash `0xac9e7e35`, данные `0x1465f92a0` |
| Начальная сумма | `0xB54CDA56` |
| Дельта | `0x61C88647` (отрицательная дельта XTEA) |
| Раундов | 6: `b54cda56, 1715609d, 78dde6e4, daa66d2b, 3c6ef372, 9e3779b9` |
| Индекс слова ключа | `((sum >> 2) ^ i) & 3`; для i=0 — `(sum >> 2) & 3` |
| Формула | `v6 = v4 - (((k^v1)+(v6^sum)) ^ ((v1<<4 ^ v6>>3) + (v6*4 ^ v1>>5)))` |

Это XTEA-like цепной transform по всему буферу u32 (не потоковый шифр).

## Round-trip гейт (Ф3) — зелёный

Проверено запуском `tools/codec_recovered.py` на `decoded=table1.decoded.bin`,
`encoded=sounds_common[9588027:9588027+250744]`:

- `decode(encoded) == decoded` — **True**, SHA-256 `7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec`
- `encode(decoded) == encoded` — **True**, SHA-256 `5b1cc6103d07cee78ed0e0aa6add47371b148823b913d71220e762cc2db8532b`

`codec_recovered.py` содержит и генератор keystream-эквивалента (полный `encode`/`decode`),
поэтому ключ работает для блока любой длины, кратной 4 байтам.

## Сборка v0.37.0 (Ф4)

- `tools/build_v0370.py` → `work/session87/staging-v0.37.0`, отчёт `evidence/build-v0370.json`.
- count `4990 → 4991`; `offset[4990] = 230784`; новое имя `Core.RadioStation.flash_fm\budu_tvoim_pesikom`
  + NUL (46 Б); strings `230784 → 230832`; payload `250744 → 250796`; len `250748 → 250800`.
- **Отклонение от ТЗ на 2 байта:** ТЗ предполагал +50 Б (payload 250794). Кодек поко Word'овый
  (`FUN_141b4b3d0` передаёт `len >> 2`), поэтому 250794 оставили бы 2 последних байта незакодированными.
  Добавлены 2 байта паддинга по образцу стокового хвоста → +52 Б, весь новый payload проходит round-trip.
- 4990 стоковых имён побайтно неизменны; `joaat(name[4990] нормализованное) = 0x4309e344`;
  `leaf.bank` нашего `0x3a80d69f` уже ссылается на этот ключ. Объекты, индекс, sref-строки и
  хвостовые массивы релокаций побайтно совпадают со v0.35.0 (они хранят data-смещения < data_len).
- `sounds_common` SHA-256 `b084d5e34c2be95dd7351953030345d424d795a02b27064657de4c255e240471`;
  `audio.rpf` SHA-256 `edef52d9eab05f274904356990139f9bba6fbbd4d027b0f7332852bbfeb8a63b`.

## Гейты и подготовка прогона

- `stock_integrity.py`, `chain_audit.py`, `sref_range_check.py` — exit 0 (отчёты в `work/session87/`).
- `prerun_verify.py --profile v37` — PASS. В инструмент добавлен профиль `v37` с фактическими
  значениями v0.35/v0.37 (`rtt_key=0x3eb`, `container=0x4309e344`, `sref_row=198193`, `dur=196341`);
  старые профили v28–v31 описывают другие цепочки.
- `vicerpf mod check` — 0 ошибок; `vicerpf verify --deep` запакованных архивов — 0 проблем
  (audio 104 архива / 7285 записей, data 42 / 23075).
- `session.py prepare --closed --id 87 --staging work/session87/staging-v0.37.0
  --probe work/probe/konchelga_probe_v0.26.1.dll` → **READY**, `session.py check` → STATUS OK.
  Протокол владельца: `evidence/run37/PROTOCOL.md`.

## Дальше

Владелец запускает прогон 37 (1–2 минуты, контроль 2 PHONES) → `session.py finish --closed`
→ разбор `work/session87/logs` (ожидаем `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, валидный
провайдер и слышный трек). Краш/молчащий контроль → откат на v0.35.0 и разбор.

## UNKNOWN

- Происхождение `work/session84/table1.decoded.bin` (автор/способ) и причина `names: not_found`
  у пробы v0.26.1 — отдельные задачи.
- Поведение игры с v0.37.0 (прогон 37 ещё не conducted).
