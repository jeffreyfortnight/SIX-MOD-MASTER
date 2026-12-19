# Установка v0.19.0 — проверено до прогона 9

- Мод: `Konchelga FM native demo` **0.19.0**, 20 файлов (`mod-list-v019.txt`).
- `mod check` staging: 20 файлов, **0 ошибок**, 2 ожидаемых warning
  (`mod-check-v019.txt`).
- `vicerpf verify --deep` на `C:\unreal_project\VODKA\mods\rpf`: 147 архивов,
  30 361 запись, **0 проблем**, 17 note о подписи мод-слоя (`verify-deep-v019.txt`).
- Установленный из слоя `music_common.dat86.rel` sha256
  `f225e65579f1bc23230dae6a804fe5d965d3488dbfce8857ca551aa7da28fc39`
  (11 032 332 Б) — совпадает с patch-отчётом.
- Проба `C:\unreal_project\VODKA\mods\konchelga_probe.dll` sha256
  `29e4eae61541dca3eba94e40ca4ad5f4db93795f4e09fdbc82951fa0f775e50f`
  (`probe-sha256.txt`), `PATCH_LIST = false`, тесты 7/7.
- Логи `C:\unreal_project\VODKA\logs\` (`konchelga-probe.log`, `launcher.log`)
  очищены перед прогоном 9. Игра не запускалась.

Не проверено запуском: всё, что происходит после загрузки resource в движок —
class-14 регистрация, выбор категории и звук.
