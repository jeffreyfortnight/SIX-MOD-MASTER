# Native radio evidence index

## Сессия 26 — v0.8.0 (проверено офлайн)

- `station-body-fix.json` — независимая перепроверка `music_v07` и полные тела шаблонов.
  Подтверждено: 494 class-17 (`493 × 0x0A00`, naive `1 × 0`), 144 class-16
  (единственная с `+0x14=0` — наша `0xEC536D31`), общие объекты `0x52286504`
  (class-21), `0x3A273640` (class-30), `0xC76F5BDA` (kind-32, только external row),
  `0xDA766FFD` (class-22).
- Writer `native_author.py`: class-16 `+0x10 = -2.0`, общие external-строки переиспользуются
  по hash (новых дублей нет), `+0x1C..+0x2C = 0xFFFFFFFF`; class-17 `+0x10 = 0x0A00`.
- Base (не менялся): `music_common.dat86.rel` SHA-256
  `2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08`;
  `sounds_common.dat166.rel` SHA-256
  `6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d`.
- Новый `music_common` (v0.8.0) SHA-256
  `2d65cf224697f0bbef4f1b8dfba16b696175eaf831a2ca925798fbb6d403b5f3`, 11 031 475 Б, +7 объектов.
- `sounds_common` не изменился: SHA-256
  `85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac`, 15 574 545 Б, +4 объекта.
- `native_author.py build` + `readback` — PASS; стоковые объекты байт-в-байт на своих смещениях.
  Тесты `test_native_author.py` — 6/6 OK.
- Мод v0.8.0 установлен; `music_common` внутри установленного `audio.rpf` совпадает с хешем выше.
  `mod check` — 20 файлов, 0 ошибок, 2 ожидаемых warning; `verify --deep` — `audio.rpf`
  105 архивов / 7286 записей / 0 проблем, `data.rpf` 42 архива / 23075 записей / 0 проблем,
  `ttdb_ui.ttpf` 0 проблем.

Контрольный запуск владельцем 18.12.2026: **проверено запуском — звука нет** (имя и иконка на месте,
стоковые станции играют). Логи — `external-native-radio/round6/logs/`. Дальше — read-only хук
выбора трека/открытия потока; стоки/расписания/WASAPI не трогаются.
