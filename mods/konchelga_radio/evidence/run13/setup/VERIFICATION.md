# Установка хуков v0.3.0 (прогон 13) — проверено до запуска

- **Данные мода не менялись:** «Konchelga FM native demo» v0.22.0, music
  `bc72a9b9dc9a5fd1c8ded431d893a0ff8873e77ef7ec34073e21f38122f2ffe9` (11 032 336 Б),
  проба `29e4eae6…775e50f`, c208-hook `68cb67ce…d27f24`.
- **Хуки v0.3.0:** `konchelga_runtime_hooks.asi` sha256
  `9f93ee0d5c0509883b9ea6d0f089aaa1a5e6cac241cdfbd1a521f1fb8b838d4a` (171 008 Б), собраны
  `cl /O2 /W4 /WX` без предупреждений. 11 read-only хуков: прежние 7 + `0x245e150 stream_pick`,
  `0x11b0a90 stream_setup`, `0x2199c0 station_tick`, `0x4f22990 wrapper_gate`.
- **Гейт `prerun_verify.py`:** **PASS** (`prerun-report.json`): 11/11 prologue match по реальному
  exe, `arity_errors=[]`, данные v0.22.0 (TL `byte1=0x04`, `eligible=true`, `eligible_slots=19`).
  В гейте исправлен разбор `kExp10` (регулярка не понимала двузначные индексы).
- Установлено: `VODKA\plugins\konchelga_runtime_hooks.asi` = v0.3.0 (sha совпал).
  Логи прогона 12 убраны в `work/session47/vodka-logs-run12-backup/`; перед прогоном 13 логи чистые.
