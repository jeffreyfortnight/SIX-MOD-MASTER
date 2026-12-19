# Прогон 19 — установка хуков v0.5.0 (сессия 57)

- Данные: v0.25.0 без изменений; проба `c7601fe4…` без изменений; `konchelga_c208_hook.asi` v0.1.0.
- Хуки: `konchelga_runtime_hooks.asi` **v0.5.0** — 16 read-only хуков: +`kill 0x127320`,
  `state5_eval 0x126f60`, `duration 0x4fc4550`, `position 0x51d3b90` (низкочастотные: state 5 / kill).
  Сборка MSVC `/W4 /WX` чистая; SHA-256 `01a5c669…803d6f` (`hooks-sha256.txt`), установлен в
  `VODKA\plugins`. Копия v0.4.2 — `work/session57/backup/konchelga_runtime_hooks-v0.4.2.asi`.
- Гейт `prerun_verify.py`: **PASS** — 16/16 prologue match, `arity_errors=[]`, music v0.25.0
  (`prerun-report.json`).
- Откат: `work/session57/backup/konchelga_runtime_hooks-v0.4.2.asi`; данные — `staging-v0.24.0`.
