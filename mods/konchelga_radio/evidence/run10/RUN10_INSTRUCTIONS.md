# Прогон 10 (N=1) — инструкция владельцу

v0.20.0 = v0.19.0 с единственным откатом: class-30 (`+0x18`) восстановлен. Обязательные
read-only хуки уже установлены; игра и стоковые станции не изменяются.

1. Запустить игру через VODKA. Включить POSHLAYA MOLLY из машины/приёмника на **60–120 с**.
2. Для контроля переключиться на Flash FM на 10–20 с и вернуться на нашу станцию ещё на 30–60 с.
3. Сообщить дословно: есть ли звук, играют ли **наши** треки, слышны ли DJ/реклама/джинглы,
   продолжается ли трек после переключения, есть ли регресс стоковых станций.
4. Скопировать в `evidence/run10/run/` все логи:
   - из `C:\unreal_project\VODKA\logs\`: `konchelga-probe.log`, `launcher.log`;
   - из `C:\unreal_project\VODKA\`: `konchelga_runtime_hooks.log`, `konchelga_c208_hook.log`,
     `vise.log`, `vicerpf_mods.log` (если есть).

## Что ожидать в `konchelga_runtime_hooks.log`

- В начале: семь строк `# hook ... status=ok(0)`. Если хотя бы одна не ok — записать её номер.
- `class14_walk`: `count=142`, `our_ext_row_index>=0`.
- `wrapper_register_tl` / `wrapper_add_item`: `station=0xec536d31`, `tl=0x0f1bffd1`,
  `byte1=0x05`, флаги; это показывает, дошёл ли TL до wrapper.
- `category_select` / `program_select`: выбранная категория; ожидается `0x2be42a81`.
- `tracklist_enum`: `out_hashes_mask` должен содержать биты нашего TL и треков
  (0x2 = TL, 0x4/0x8 = треки).

Если после прогона снова 0 class-208 — хуки покажут, обходит ли `0x242ea80` нашу class-16
и регистрирует ли TL в wrapper. Дальше — по дереву решений в `SESSION44_PLAN.md`, без угадывания.
