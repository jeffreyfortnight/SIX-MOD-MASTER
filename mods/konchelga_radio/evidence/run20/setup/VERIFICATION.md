# Хуки v0.5.1 (сессия 59) — установка

- `konchelga_runtime_hooks.asi` **v0.5.1**: те же 16 хуков/RVA; SEH `safe_read` вместо `VirtualQuery`
  на скалярных чтениях (горячий путь), кэш `obj→station hash` (512 слотов), ранний выход для чужих
  станций в `state5_eval`/`duration`/`position`, `kill` чужих только при `reason!=7` и 250 мс,
  `stats` раз в 10 с (вызовы/логи по всем 16 хукам), все 16 detour'ов инкрементируют `g_calls`,
  `raw340` (16 байт hex) в `state5_eval`.
- Сборка MSVC `/W4 /WX` чистая; SHA-256 `fd77e2b4…2635c35`, установлен в `VODKA\plugins`.
  Копия v0.5.0 — `work/session59/backup/konchelga_runtime_hooks-v0.5.0.asi`.
- Гейт `prerun_verify.py`: PASS — 16/16 prologue match, `arity_errors=[]`, music v0.25.0.
- Критерий приёмки: в логе прогона 20 есть строки `stats`; город fps ≥ 15 (иначе сборка 0.5.1-lite без
  хуков 14/15).
