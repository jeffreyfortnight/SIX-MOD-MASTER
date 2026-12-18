# Konchelga Radio — read-only runtime probe

Активная проба: `konchelga_stream_diag.rs` (Rust, DllMain-only DLL для загрузчика `VODKA\mods\*.dll`).
Read-only: не пишет файлы игры/архивы/ресурсы/аудио, не содержит gameplay/playback-кода.

Что делает:
- патчит список `RegisterRadioList` copy-on-write, добавляя ID нашей станции; **`STATION_LIST_ID =
  0x00217FAF`** (`0x200000 | 98223`) — соответствует раскладке external-строк графа B/C
  (98221 set, 98222 tracklist, 98223 station). Для графа A (direct-track) ID был бы `0x00217FAE`.
- снимает read-only дампы `0x660`-байтных объектов нашей станции и играющего стока, playlist-объекты,
  UI-таблицу, `GetRadioStationUiData`; логирует в `VODKA\logs\konchelga-probe.log`.

Сборка и тесты (локально, у владельца):
```powershell
$Mod  = "C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio"
$Work = "C:\unreal_project\SIX MOD MASTER\work\probe"
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o "$Work\konchelga_probe.dll" "$Mod\probe\konchelga_stream_diag.rs"
rustc --edition=2021 --test "$Mod\probe\konchelga_stream_diag.rs" -o "$Work\probe_tests.exe"
& "$Work\probe_tests.exe"   # 7/7
```
DLL копировать в `C:\unreal_project\VODKA\mods\konchelga_probe.dll` (никогда в папку игры).
Исторические пробы (`konchelga_probe.rs`, `konchelga_diag.rs`) и runtime-register удалены как
superseded; остаются в git-истории. Следующий диагностический шаг — `../evidence/NEXT_DIAGNOSTIC.md`.
