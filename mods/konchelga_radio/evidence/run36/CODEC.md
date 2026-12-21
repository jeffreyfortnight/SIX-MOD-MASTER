# Кодек блока имён — решение по результату прогона 36

## Decision: STOP

`names36.py` завершился с exit `2`:

```text
STOP: names.bin missing: work\session84\konchelga_names.bin (probe likely logged names: not_found)
```

Проба v0.26.1 записала три строки `names: not_found` на тиках 3/4/5; `konchelga_names.bin` в
`VODKA\logs` нет. Known-plaintext пара «decoded memory ↔ encoded file» не получена, поэтому
`codec_probe.json` имеет статус `NOT_RUN`, а вердикт кодека остаётся `UNKNOWN`.

Сборка v0.37.0 **не выполнялась**: `session.py prepare`, установка слоёв и запуск игры не производились.

## Что уже известно (прочитано в коде и данных, не проверено запуском в этой сессии)

- On-disk блок pre-index таблицы 1 `sounds_common` (`eea904bacae41bbe`, смещение 9588019):
  `[u32 len=250748][u32 count=4990][payload 250744 B]`; энтропия 7.9992 (`run36/PROTOCOL.md`) /
  7.999 (`run35/CRASH.md`), длина сохраняется.
- Исключены: zlib, lzma, bz2 и XOR с коротким периодом (`run35/CRASH.md:48-50`,
  `run34/ANALYSIS.md:147`). Декодер в exe ранее не найден.
- Ожидаемая первая строка — `core.script/cooking`, `joaat=0xfde2c994`. В `run35/scan.json`
  `keys_array_head[0].keys[0] = 0xfde2c994`, то есть сигнатура пробы согласована с runtime-таблицей.

## Дополнительное наблюдение (уточнение сессии 86)

В `work/session84/` до начала сессии лежал `table1.decoded.bin` (250744 Б, SHA-256
`7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec`). `names36.py` отверг его,
потому что сравнивал с уже нормализованным `core.script/cooking` и не допускал trailer из 2 байт.
Решающая проверка `table1_check.py` в сессии 86 показала **`identity_confirmed=true`, `slash`
4990/4990**: это **сырая форма той самой таблицы контейнеров**, хранящая `core.script\Cooking`
(регистр смешан, `\` заменяется на `/` и понижается регистр перед `joaat`). Это не дамп пробы;
происхождение файла — `UNKNOWN`, в git он не идёт. Подробности — `TABLE1.md`.

Known-plaintext проверка на этом блоке дала stream-cipher/PRNG-like keystream (без короткого
периода): `xor_keystream_entropy=7.9993`, `repeating_xor=null`, `constant_single_byte_xor=false`.
То есть decoding-блок получен, но ключ/сид кодеком не восстановлены.

## План статического RE (отдельная сессия)

1. Ghidra 12.1.4/12.2 + GhidraMCP 2.0: opened copy of `game_scarlett_master.exe` in `work/`
   (копирование — только из read-only игровой папки; запись в неё запрещена).
2. Точка входа — `0x1b4b3d0`: читает `u32 len`, `u32 count`, `len-4` байт в буфер;
   `r14=count`, `r15=buffer+count*4`; цикл `rcx = r15 + offsets[i] → joaat(rcx) → keys[i]`.
3. Найти функцию декодирования ресурса, вызываемую до этого цикла для payload-блока
   `sounds_common.dat166.rel` (xrefs от reader-кода `0x259fbc0` / `0x1b4b380`, схема 166,
   pre-index table 1). Цель — алгоритм, ключ/сид и подтверждение формата
   `[len][count][offsets][strings]`.
4. Параллельно (гипотеза, не факт) рассмотреть новую версию пробы с другим критерием поиска:
   искать не только точную строку `core.script/cooking`, но и структуру из 4990 возраставших
   смещений перед NUL-строкой. Любая правка пробы — отдельная сессия, без изменения слоя v0.35.0.
5. После получения настоящего дампа: прогнать `names36.py`, дождаться `valid=true`,
   `bytes=250744`, `keys_crosscheck.all_match=true` (4990/4990); только затем запустить
   known-plaintext анализ и обязательный гейт round-trip кодека
   (`encode(decode(block)) == block` байт-в-байт по SHA-256).
6. Лишь при зелёном round-trip — сборка v0.37.0 с полными данными и fixup'ами, гейты и
   подготовка прогона 37 владельцем.

## Что осталось UNKNOWN

- Причина `names: not_found` (недостаточный объём скана, регион, кэш, формат строки) — не установлена.
- Сам кодек, ключ/сид и положение декодера в exe — не установлены.
- Provenance `work/session84/table1.decoded.bin` — не установлена.
