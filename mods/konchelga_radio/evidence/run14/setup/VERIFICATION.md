# Установка v0.24.0 + хуки v0.3.1 (прогон 14) — проверено до запуска

## Данные v0.24.0 (одно изменение: имя волны = имя банка)

- Оба AWC пересобраны `make_awc.py --stream <bank>` (title id по умолчанию `0x3EB`, маркеры те же,
  что в session 38 — пересборка со старым именем потока байт-в-байт совпала с прежними AWC):
  - `budu_tvoim_pesikom.awc`: cid `0x17082b91` (stream1 `0x37082b91`), 4 325 680 Б, sha
    `015802c0523c903ee38a1d6047d16c5e8509f9bd4420e6df2df6c9d295b0718f`;
  - `rayskiye_tsvety.awc`: cid `0x08de8da2` (stream1 `0x28de8da2`), 2 879 776 Б, sha
    `1ac0205d88dbf8e3f730a1a7f622ccef20c26885f353a447aba8bcce09523e45`.
- `sounds` (`eea904bacae41bbe`): два leaf — `+0x06` (wave hash) `0x1da1805c → 0xd7082b91`
  (leaf `0x3a80d69f`), `0x977c8c51 → 0x08de8da2` (leaf `0x70af47e1`); изменено ровно 8 байт,
  таблицы/индексы/релокации без изменений; sha `970dcf47390606e5b6de0cf1fec614baa3c824225073541e57c6bde94fea82f0`.
- Пак `core.radiostation.konchelga_fm.rpf` пересобран с новыми AWC (те же размеры записей
  2 879 776 / 4 325 680; сам пак 7 221 536 Б, sha `a6a8f4ee…`).
- **Без изменений:** music `bc72a9b9dc9a5fd1c8ded431d893a0ff8873e77ef7ec34073e21f38122f2ffe9`
  (TL `byte1=0x04` и всё прочее), BankSizes `954192de…` (размеры банков совпадают), хеши
  class-8/leaf и ключи class-19.
- Staging: `work/konchelga-native/staging-v0.24.0`; скрипт — `work/session48/build_v0240.py`.

## Хуки v0.3.1

- Удалены горячие per-station хуки `0x2199c0` (station_tick) и `0x4f22990` (wrapper_gate) —
  причина 1 fps в прогоне 13. Осталось 9 read-only хуков: 7 базовых + `0x245e150 stream_pick`
  + `0x11b0a90 stream_setup`.
- ASI `konchelga_runtime_hooks.asi` sha256
  `bed7f59b3beed65c4aad8b736a2702dfc6aaf9ca403968edff6722f57bbb9ab5` (168 960 Б), сборка
  `cl /O2 /W4 /WX` без предупреждений; установлен в `VODKA\plugins\`.

## Проверки

- `prerun_verify.py` (9 хуков, данные v0.24.0): **PASS** — 9/9 prologue match, `arity_errors=[]`,
  TL `byte1=0x04` eligible, `eligible_slots=19`, class-14 142, class-30 на месте.
- `mod check`: 20 файлов, 0 ошибок, 2 ожидаемых warning.
- `mod list`: `Konchelga FM native demo 0.24.0 (20 files)`.
- `verify --deep`: 147 архивов, 30 361 запись, 0 проблем, 17 notes.
- Из слоя `VODKA\mods\rpf\audio.rpf` извлечены и сверены: music `bc72a9b9…` (совпал), sounds
  `970dcf47…` (совпал), BankSizes `954192de…` (совпал), AWC в паке — sha `015802c0…` /
  `1ac0205d…` (совпали), stream1 `0x37082b91` / `0x28de8da2`.
- Логи прогона 13 убраны в `work/session48/vodka-logs-run13-backup/`; перед прогоном 14 логи чистые.
