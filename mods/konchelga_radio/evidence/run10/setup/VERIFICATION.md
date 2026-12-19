# Установка v0.20.0 — проверено до прогона 10

- Мод: `Konchelga FM native demo` **0.20.0**, 20 файлов (`mod-list-v020.txt`).
- `mod check`: 20 файлов, **0 ошибок**, 2 ожидаемых warning (`mod-check-v020.txt`).
- `verify --deep`: 147 архивов, 30 361 запись, **0 проблем**, 17 note о подписи мод-слоя
  (`verify-deep-v020.txt`).
- Установленный `music_common.dat86.rel` sha256
  `61bb434ce0af513df14ea8c054e50fde6f58e8d7ec8fdcad4e27fe2435a6e9c0` (11 032 336 Б),
  совпадает с patch-отчётом.
- class-30 ref `+0x18 = 0x2865` (`0x230acf1d`) и его релокация восстановлены; class-14
  registration, 19 слотов и 10 music-пар сохранены (`v0.20.0-patch-report.json`).
- Проба без изменений: `29e4eae6…775e50f`, `PATCH_LIST=false`.
- Read-only хуки: `C:\unreal_project\VODKA\plugins\konchelga_runtime_hooks.asi`
  sha256 `96a04edcfc0638776e6c7b7c7b3dd8f89c0e937497a1219955842ec7bc08ae91`
  (`hooks-sha256.txt`), собраны из `vise/konchelga_runtime_hooks.c` без предупреждений.
- Логи `konchelga-probe.log`, `launcher.log`, `konchelga_runtime_hooks.log`,
  `konchelga_c208_hook.log`, `vise.log` очищены перед прогоном.

Не проверено запуском: всё после загрузки ресурса — class-208, категории, звук.
