# Прогон 27 — установка (сессия 69): контрольный вариант alias 0.32.0

- **Сборка:** `tools/build_control.py alias work/konchelga-native/staging-v0.31.0 work/session69/staging-alias`
  (отчёт — `evidence/build-v0320-alias.json`): изменён **1 u32** в `music_common` по файловому смещению
  8 635 940 — `ext[98214]` (kind 2): hash `0x852BF263` → `0x124EE6F9`; `ext_rel`/`index`/`sounds` не
  менялись; манифест `0.32.0`. `--verify` PASS. music `8e657f47c07b5b76fd2a4e1ae74c8f1113123534b15b8fa44de849dc104e01bc`,
  sounds `a35bff482d345c8a46579539b4fd05395a9552a2df7d79eab170b25fd2ff06b6` (как в v0.31.0).
- **Гейт** `prerun_verify.py --profile v31`: PASS (16/16 prologue, `arity_errors=[]`, калибровка
  `0x245BA80=8`, цепочка sounds 177968 → 0x915cb173, class8_duration 169590, identical good_4_u,
  TL rows [98219, 9437], RTT 0x1b65) — профиль v31 проверяет общие инварианты; активная ссылка
  проверена отдельно `--verify` и `mod check` (0 ошибок).
- **Сток цел:** `stock_integrity.py` PASS (`evidence/stock-integrity-v0320-alias.json`), `verify --deep`
  установленного `audio.rpf` — 0 problems, 3 notes (`run27/setup/verify-deep.txt`).
- **Установлено:** `mod install` → `mod list` **0.32.0**; развёрнутый music `8e657f47…` совпал со staging,
  sounds `a35bff48…`. Откат — `staging-v0.31.0` (проверенная прогоном 26).
- Хуки v0.5.5 (`16254200…`, 16 хуков) и проба v0.20.0 (`42a4dc5a…`) — без изменений.
- **Не выпускать как исправление:** alias — только диагностика GOOD 4 U; музыка владельца не тестируется.
