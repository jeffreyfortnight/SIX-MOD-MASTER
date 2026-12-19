# Установка v0.22.0 — проверено до прогона 12

- Мод: `Konchelga FM native demo` **0.22.0**, 20 файлов (`mod-list-v022.txt`).
- **Одна переменная данных:** `byte1` нашего TL `0x0f1bffd1` в `music_common`: `0x05 → 0x04`
  (`native_author.py patch-v0220`, read-back PASS, изменён ровно 1 байт данных;
  `v0.22.0-patch-report.json`). Всё остальное байт-в-байт как v0.21.0: class-14 142 + ref
  `0x17fae`, 19 слотов → наш TL, 10 music-пар, class-30 на месте (`+0x18=0x2865`), class-16
  off mod4=0.
- Music: sha256 `bc72a9b9dc9a5fd1c8ded431d893a0ff8873e77ef7ec34073e21f38122f2ffe9`
  (11 032 336 Б); извлечён из установленного слоя `VODKA\mods\rpf\audio.rpf` — sha совпал.
- `mod check`: 20 файлов, **0 ошибок**, 2 ожидаемых warning (`mod-check-v022.txt`).
- `verify --deep`: 147 архивов, 30 361 запись, **0 проблем**, 17 note о подписи мод-слоя
  (`verify-deep-v022.txt`).
- Step 1 `prerun_verify.py` (обновлённый гейт): **PASS** (`prerun-report.json`):
  7/7 prologue по реальному exe, arity без ошибок, `our_tl.byte1=0x04`, `eligible=true`,
  `count=2`, `+0x44=0xffffffff`, `eligible_slots=19`.
- Хуки без изменений: `konchelga_runtime_hooks.asi` v0.2.0
  `bb78acff23fc51a851d1aec3d08376845b7c687e422b136e636234f7b6fc305e`; c208-hook
  `68cb67ce…d27f24`; проба `29e4eae6…775e50f` (`hooks-sha256.txt`).
- Логи VODKA/хуков после прогона 11 убраны в `work/session46/vodka-logs-run11-backup/`
  (копии — в `evidence/run11/run/`); перед прогоном 12 логи чистые.
- Игра не запускалась; ждём прогон 12 (владелец).
