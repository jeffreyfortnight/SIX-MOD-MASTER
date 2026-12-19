# Подготовка v0.21.0 — проверено до gate-запуска

- Мод: `Konchelga FM native demo` **0.21.0**, 20 файлов (`mod-list-v021.txt`).
- Данные **идентичны v0.20.0**: music sha `61bb434ce0af513df14ea8c054e50fde6f58e8d7ec8fdcad4e27fe2435a6e9c0`
  (извлечён из слоя, совпал). Изменена только диагностика.
- `mod check`: 20 файлов, **0 ошибок**, 2 ожидаемых warning.
- `verify --deep`: 147 архивов, 30 361 запись, **0 проблем**, 17 note о подписи мод-слоя.
- Хуки v0.2.0: `konchelga_runtime_hooks.asi`
  sha256 `bb78acff23fc51a851d1aec3d08376845b7c687e422b136e636234f7b6fc305e`,
  собраны `/W4 /WX` без предупреждений (`hooks-sha256.txt`).
- Step 1 `prerun_verify.py`: **PASS** (`prerun-report.json`): 7/7 prologue по реальному exe,
  arity без ошибок, data-build checks PASS.
- Логи VODKA и хуков очищены. Игра не запускалась; Step 2 ожидает gate-запуска.
