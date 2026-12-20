# Прогон 28 — установка (сессия 70): кандидат v0.33.0 + проба v0.20.1

- **Сборка:** `python mods/konchelga_radio/tools/radio70.py work/konchelga-native/staging-v0.29.0 --build work/session70/staging-v0.33.0`
  (отчёт — `evidence/build-v0330.json`, полный census — `work/session70/census.json`).
  - Census (2289 стоковых цепочек class-8 → leaf kind 2, поля сравнивались с массивами u32 хвоста
    `sounds_common` до и после sref-таблицы, отдельно для data и file): `stream.sref` 2289/2289 в
    массиве `@2347152` (bias +8), `leaf.bank` 2289/2289 в `@4` (bias +8), `leaf.defA` и `leaf.defB`
    2289/2289 в `@2347152` (bias +8), `leaf.wave` — совпадений нет. `blockers: []`.
  - Дописано 4 смещения (append-only, порядок сохранён): `@4` ← `0x922E92` (leaf.bank); `@2347152` ←
    `0x922E8C` (stream.sref), `0x922E9D` (leaf.defA), `0x922EA1` (leaf.defB). Хвост 3 799 804 → 3 799 820 Б
    (+16); `data`/`index`/`sref` и music не менялись.
  - music `d45119c4c9ec6db579a026bd79507e48fbad56c0331b8eb3cf3fbbb004d2b844` (как в v0.29.0), sounds
    `970dcf47…` (v0.29.0) → `6469fcaff9d42e4a0a7114cb47ba18c291d533a254bc859b81ed1f9fdcb52241`,
    BankSizes `954192de338f992f477da42620308bbec1e1f44e6068585070ccac53cfd5de1d` (без изменений);
    манифест `0.33.0`, описание «EXPERIMENT ONLY: owner entry 0, inferred sound tail markers. Not verified in game.»
  - Цепочка entry 0 (v0.29.0): class-8 `0x852BF263` (+0x0F = 196341 мс, +0x15 = sref 198193) → `sref[198193]`
    = `0x3A80D69F` kind 2 → leaf (container `0xCD340973`, wave `0xD7082B91`); RTT ключ `0x3EB`; TL
    rows `[98219, 9437]`; entry 1 — 2 PHONES (стоковый row 9437). Music и AWC не менялись.
- **Тесты:** `python -m unittest test_radio69 test_radio70` — 19 тестов OK; `check_owner_audio.py` — все
  проверки true для обоих AWC (source, container, wave, sid, metadata, deployed_bytes, unique_bank_signature).
- **Гейт** `prerun_verify.py --profile v29`: **PASS** (16/16 прологов, `arity_errors=[]`, калибровка
  `0x245BA80=8`, цепочка 852bf263 → leaf 0x3a80d69f / 0xcd340973 / 0xd7082b91, class8_duration 196341,
  TL rows [98219, 9437], RTT 0x3eb) — `setup/prerun-v33.json`. Профиль v29 проверяет общие инварианты;
  новые маркеры хвоста семантически им не проверяются (это предмет прогона 28).
- **Сток цел:** `stock_integrity.py` PASS (`evidence/stock-integrity-v0330.json`); `mod check` — 20 файлов,
  0 ошибок, 2 предупреждения (наши новые sfx-rpf и png); `verify --deep` установленного `audio.rpf` —
  105 архивов, 7286 записей, 0 problems, 3 notes (`setup/verify-deep.txt`).
- **Проба v0.20.1:** `probe20.patch` (только `DIAG_TICKS 240 → 600` в коде и тесте); Rust-тесты — 8 passed;
  сборка `work/session70/konchelga_probe.dll`, SHA-256 `b859c9e678f764cd4cf32c82616e72884a0b88dc520a3743cd9d1d8295b281fd`;
  установлена в `VODKA\mods\konchelga_probe.dll` (SHA совпал). Бэкап v0.20.0 (`42a4dc5a…`) —
  `work/session70/backup/konchelga_probe-v0.20.0-42a4dc5a.dll`. `PATCH_LIST=false` не менялся.
- **Установлено:** `mod install` → `mod list` **0.33.0**; развёрнутые music/sounds/BankSizes, извлечённые
  из `VODKA\mods\rpf\audio.rpf` (vicerpf extract `audio.rpf/core.metadata.rpf`), совпали со staging по SHA;
  `check_owner_audio --extracted work/session70/deployed-awc --sizes work/session70/85428c98e5b4a8a6` — все
  проверки true. AWC извлечены из установленного слоя: `work/session70/deployed-awc/{budu_tvoim_pesikom,rayskiye_tsvety}.awc`.
- Хуки v0.5.5 (`16254200…2755`, 16 хуков) и c208-hook (`68cb67ce…`) — без изменений.
- **Откат:** данные — `work/session69/staging-alias` (v0.32.0 alias, проверен прогоном 27); проба —
  `work/session70/backup/konchelga_probe-v0.20.0-42a4dc5a.dll`.
- **Не выпускать как исправление:** v0.33.0 — эксперимент (гипотеза H-REL), не проверен в игре.
