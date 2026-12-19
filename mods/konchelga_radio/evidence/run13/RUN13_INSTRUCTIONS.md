# Прогон 13 — диагностика stream-пути (данные v0.22.0 без изменений, хуки v0.3.0)

Данные не менялись (TL `byte1=0x04`, music sha `bc72a9b9…f2ffe9`). Новое только в
`konchelga_runtime_hooks.asi` v0.3.0: добавлены 4 read-only наблюдателя
(`0x245e150 stream_pick`, `0x11b0a90 stream_setup`, `0x2199c0 station_tick`, `0x4f22990 wrapper_gate`).

## Что сделать

1. Запустить игру через VODKA, сесть в машину, включить радио, выбрать **POSHLAYA MOLLY**.
2. Подождать 20–30 с (можно переключиться на Flash FM и обратно — это тоже полезно).
   Звука по-прежнему не ждём — это диагностический прогон.
3. Выйти из игры.
4. Скопировать в `mods/konchelga_radio/evidence/run13/run/`:
   - `C:\unreal_project\VODKA\logs\konchelga-probe.log`
   - `C:\unreal_project\VODKA\logs\launcher.log`
   - `C:\unreal_project\VODKA\konchelga_runtime_hooks.log`
   - `C:\unreal_project\VODKA\konchelga_c208_hook.log`
   - `C:\unreal_project\VODKA\vise.log`
   - `C:\unreal_project\VODKA\mods\vicerpf_mods.log`
5. Написать коротко: что слышно / переключал ли станции.

## Что смотрим в `konchelga_runtime_hooks.log`

- `wrapper_gate` и `station_tick` для `station=0xec536d31`: `count14`, `f5ec`, `f655`, `f657`.
- `stream_pick`: с каким `out` (type, cat, track, out20, out00) вызывается `0x245e150` и что
  возвращает (`ret`).
- `stream_setup`: `ret=0x0` или `0x1` для наших вызовов (и при каком `type`/`out20`).
- Если в логе будет только `stream_pick ... ret=(nil)` и `stream_setup ... ret=0x0` — смотрим,
  какой из типов (1..4) и какой `out20`; это укажет, чинить имя волны (bank vs stream) или
  что-то ещё.
