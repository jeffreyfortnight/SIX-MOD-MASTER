# Сессия 86 · решающая проверка `table1.decoded.bin`

## VERDICT

**`identity_confirmed: true`** — `best_normalization=slash`, **4990/4990** `joaat(normalize(name_i)) == keys[i]`.
`work/session84/table1.decoded.bin` — это **таблица имён контейнеров pre-index table 1 `sounds_common`**
в сырой (raw) форме, а не посторонняя таблица. Ранее в `ANALYSIS.md`/`CODEC.md` было сделано
предположение «не таблица контейнеров» — оно **опровергнуто** этой проверкой.

## Проверка

Инструмент: `mods/konchelga_radio/tools/table1_check.py` (создан дословно по ТЗ, stdlib +
`import names36`). Команда:

```text
python mods/konchelga_radio/tools/table1_check.py --bin work/session84/table1.decoded.bin \
  --scan work/session84/model_keys_scan.json \
  --sounds work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
  --out work/session84/t1_report.json
```

`scan.json` из прогона 35 содержит только `keys_array_head` (3 ключа) и `sig_tail`, поэтому для
решающей проверки в `work/` создан производный файл `model_keys_scan.json` со списком
`radio80.model_keys_of(sounds_common)[:4990]` (4990 первых различных ключей из `tail+4`).
Это не runtime-дамп; первые 4 ключа совпадают с `keys[0..3]` из `run35/scan.json`
(`0xfde2c994`, `0x645c193d`, `0xdd9873d`, `0xf36b5049`), а индексы 2526/4063 совпадают с
`good4u`/`2phones` из того же скана. Полный список в git не коммитится.

| Нормализация | Совпало |
|---|---|
| `raw` | 0 / 4990 |
| `lower` | 0 / 4990 |
| `slash` (`\` → `/`) | **4990 / 4990** |
| `lower+slash` | **4990 / 4990** |

Структура: `errors=[]`, `nonprintable_names=0`, `strings_len=230784`,
**`trailing_padding_bytes=2`**, 4990 смещений, размер блока 250744 Б.

Первые 5 сырых имён: `core.script\Cooking`, `Core.Props\props.treadmill`,
`Core.Script\Props.GasPump`, `Core.Script\DISCO_Control_Panel`,
`core.script\NIE_Animal_Control_Remove_Gator_Pool`.
Последние 5: `core.streams\RespawnOS_OM_MMv8_Sleep`, `core.streams\loading_music_as3`,
`core.streams\loading_music_om_m13_v4`, `core.streams\loading_music_om_m14_v3`,
`core.streams\loading_music_om_m18_v2`.

## Конвенция хранения (важно для v0.37.0)

В decoded-таблице найдены сырые формы стоковых радио-контейнеров:

- good4u, индекс 2526: `Core.RadioStation.flash_fm\good_4_u` →
  `joaat(lower+slash) = 0x819ecf49` (совпадает с `keys[2526]`);
- 2phones, индекс 4063: `Core.RadioStation.vcrr\2_phones` →
  `joaat(lower+slash) = 0xb28a65e1` (совпадает с `keys[4063]`).

Итого: **в таблице хранится смешанный регистр и обратный слеш `\`**; загрузчик нормализует
(`\` → `/`, нижний регистр) перед `joaat`. Новое имя в v0.37.0 обязано повторить сырую форму:

```text
Core.RadioStation.flash_fm\budu_tvoim_pesikom
```

После нормализации оно даёт `core.radiostation.flash_fm/budu_tvoim_pesikom` → `0x4309e344`.

## Кодек и решение по Ф2/Ф3

`codec_probe` на паре decoded↔on-disk:

- длины совпадают (250744 / 250744), `disk_len_field=250748`, `count=4990`,
  `encoded_entropy=7.9992`, `xor_keystream_entropy=7.9993`;
- `constant_single_byte_xor=false`, `repeating_xor=null`,
  `monoalphabetic_substitution_consistent=false`;
- `chain_xor_plain_prev_ratio=0.0042`, `chain_xor_cipher_prev_ratio=0.0039`;
- вердикт: **stream-cipher/PRNG-like keystream** — короткого периода нет, ключ known-plaintext
  атакой не восстанавливается.

Поэтому **Ф2 заблокирован**: для сборки v0.37.0 требуется не только `CONFIRMED`, но и обратимый
кодек зелёный round-trip gate. **Ф3 формально не срабатывает** (идентичность `CONFIRMED`, а не
`NOT/NEAR`), поэтому проба v0.27.0 не изменялась. Ни v0.37.0, ни `prepare --closed`, ни запуск
игры не производились. Дальше — статический Ghidra/GhidraMCP по `0x1b4b3d0` и декодеру ресурса
(копия exe в `work/`), либо отдельное ТЗ владельца. Дальнейшую правку проб следует согласовать отдельно.

## Provenance `table1.decoded.bin`

- Один файл: `work/session84/table1.decoded.bin`, 250744 Б, `LastWriteTime=21.12.2026 08:25:45`,
  SHA-256 `7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec`.
- В `CHANGELOG.md` до сессии 85 записи о создании нет; в скриптах репозитория упоминаний нет
  (только документы сессии 85 и новый `table1_check.py`). Кто и каким способом создал файл —
  `UNKNOWN`; факт создания до сессии 86 зафиксирован mtime.
- Полный блок в git не коммитится; в evidence идёт только `t1_report.json` с метаданными.

## UNKNOWN

- Автор/способ получения `table1.decoded.bin` (сохранение decoded-буфера из памяти или иной путь).
- Алгоритм, ключ/сид и положение декодера в `game_scarlett_master.exe`.
- Причина, почему проба v0.26.1 не нашла блок (`names: not_found`), несмотря на то что блок
  одновременно получен вне пробы.
