# Прогон 15 — установка (сессия 51): хуки v0.4.0, данные v0.24.0 без изменений

- Мод в VODKA не менялся: «Konchelga FM native demo» v0.24.0 (`VODKA\mods\vicerpf\mods.json`,
  `audio.rpf` 28 550 963 488 Б, `data.rpf` 486 041 072 Б от 19.12 09:11).
- `konchelga_runtime_hooks.asi` **v0.4.0**: 11 read-only хуков (9 из v0.3.1 + `0x1cb9c0 category_avail`
  + `0x1cb630 weighted_list`); `category_select` расширен полями `active_cat/active_cat_hash/
  active_state`, `program_select` — `out_cat/out_cat_cls`. Сборка MSVC `/W4 /WX` без предупреждений.
- SHA-256 ASI: `411969bc711eea5fb89ab18cc5b97581885f749e6938b8f0fa3551a77c34e51d` (совпадает в
  `work/build/hooks` и `VODKA\plugins`).
- Гейт `prerun_verify.py` (exe + hooks .c + music v0.24.0): **PASS** — 11/11 prologue match,
  `arity_errors=[]`, class-14 142, class-16 mod4=0, TL `byte1=0x04` count 2 `+0x44=0xffffffff`,
  `eligible_slots=19` (`prerun-report.json`).
- Логи прогона 14 убраны из VODKA в `work/session51/vodka-logs-backup/`; новые логи будут созданы
  игрой заново.
- `konchelga_c208_hook.asi` v0.1.0 и проба `konchelga_probe.dll` — без изменений.
