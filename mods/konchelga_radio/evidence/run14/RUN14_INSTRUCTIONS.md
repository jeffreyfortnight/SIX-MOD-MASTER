# Прогон 14 — v0.24.0 (имя волны = имя банка) + хуки v0.3.1 (без горячих хуков)

Что изменилось: (1) AWC и два leaf в sounds переведены на стоковое правило «имя волны = имя
банка»; (2) из плагина убраны хуки `0x2199c0`/`0x4f22990`, из-за которых в прогоне 13 игра шла
на 1 fps. Данные: v0.24.0, музыка та же (TL `byte1=0x04`).

## Что сделать

1. Запустить игру через VODKA. Загрузка и геймплей должны быть как в прогоне 12 (~17 fps), не 1 fps.
   Если вдруг снова медленно — сразу выйти и написать, не мучиться.
2. Сесть в машину, включить радио, выбрать **POSHLAYA MOLLY**, слушать 30–60 с.
   Проверить стоковую станцию (Flash FM) для контроля.
3. Выйти из игры.
4. Скопировать в `mods/konchelga_radio/evidence/run14/run/`:
   - `C:\unreal_project\VODKA\logs\konchelga-probe.log`
   - `C:\unreal_project\VODKA\logs\launcher.log`
   - `C:\unreal_project\VODKA\konchelga_runtime_hooks.log`
   - `C:\unreal_project\VODKA\konchelga_c208_hook.log`
   - `C:\unreal_project\VODKA\vise.log`
   - `C:\unreal_project\VODKA\mods\vicerpf_mods.log`
5. Написать коротко: есть ли звук наших треков / что слышно / стоковое радио.

## Признаки успеха в логах

- `konchelga_runtime_hooks.log`: `stream_setup ... station=0xec536d31 ... ret=0x1`, `stream_pick`
  с нашим треком; `tracklist_enum count=2 ret=0x2`.
- `konchelga-probe.log`: у ours `+0x14` > 1, появились class-208 в `+0x030/+0x038/+0x040`,
  `+0x378` = music.
- `konchelga_c208_hook.log`: строки с нашим station/track (косвенно — рост числа class-208).
