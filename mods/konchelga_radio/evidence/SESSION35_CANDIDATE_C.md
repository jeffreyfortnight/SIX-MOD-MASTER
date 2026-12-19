# Сессия 35 — Round 14, кандидат C (v0.13.0): план прогона N=1

Дата: 19.12.2026. Конвенция: проверено запуском / проверено офлайн / гипотеза.
Игра READ-ONLY. Стоковые станции, расписание, WASAPI не трогаем; второй эксперимент без согласования
не запускаем.

## Что установлено

- Мод «Konchelga FM native demo» **v0.13.0** (пакет `work/konchelga-native/staging-v0.13.0` = пакет B
  v0.12.0 с заменённым `audio.rpf/core.metadata.rpf/eea904bacae41bbe` на sounds C):
  - music `9c88d107…09a03497` (11031539 Б) — тот же, что B: class-16 → class-17 (76 Б, `+0x48=0`) →
    `+0x44` class-2 set `0x4A69CA61` (20 Б, 2 ссылки kind 4); external rows 98221 set, 98222 tracklist,
    98223 station → реестровый ID `0x00217FAF`;
  - sounds `d38c1444…4593be3fbe` (15574603 Б) — стоковая sref-конвенция: 4 новых объекта, +2 sref-строки;
    class-12 листья `0x3a80d69f`/`0x70af47e1` ссылаются на стоковые общие class-17 definition-строки
    177187 (`0xb301223e`) и 177188 (`0x20e07dff`); class-8 заголовки как у стоковых;
  - class-16 дескриптор, AWC-пак, метки, иконка, `radiostationmetadata.zmt`, hook, `vise.ini` — без
    изменений относительно v0.11.0.
- Проба `VODKA\mods\konchelga_probe.dll` = `4728cf60…0018ac` (`STATION_LIST_ID = 0x00217FAF`).
  После отката 00:37 на диске была старая `e5c32e33…` (`0x00217FAE`) — переустановлена.
- TOC: пак `audio.rpf/854b3f0cd21c8679.rpf` на `0x6A556F000` (7213184 Б), AWC rel `0x1000` (2879616 Б,
  rayskiye_tsvety) и `0x2C1000` (4325504 Б, budu_tvoim_pesikom); pack-rel диапазоны `0x1000..0x2C0080`
  и `0x2C1000..0x6E1080`.
- Логи очищены; бэкапы прежних логов — `work/session35/pre-run-logs/`.

## Сценарий владельца (один контрольный прогон)

1. Запустить VODKA (Play), загрузиться в мир; сесть в машину.
2. Включить **Flash FM** (стоковая) — слушать ~20 с, зафиксировать таймкод.
3. Переключить на нашу станцию **POSHLAYA MOLLY** — слушать ~45 с (если слышно — оба трека,
   переключение треков), зафиксировать таймкод.
4. Переключить обратно на **Flash FM** — ~20 с, таймкод.
5. Если появился звук: проверить на ходу, при выходе из машины рядом, при удалении от машины;
   переключение станций, выключение радио, реакцию на игровую громкость радио.
6. Штатно выйти из игры.

## Критерии (проверено запуском)

1. Владелец слышит именно свой трек с поведением игрового источника; штатные станции и UI исправны.
2. В `konchelga-probe.log` у нашей станции привязанные к ней class-208 (`+0x030/+0x038`) и class-13
   (`+0x1A8`); общие вызовы конструкторов не считать доказательством.
3. В `vicerpf_mods.log` — чтения внутри диапазонов AWC (pack-rel `0x1000..0x2C0080` и
   `0x2C1000..0x6E1080`), а не только TOC (`rel 0x0`).
4. В `konchelga_c208_hook.log` — вызовы конструкторов с объектами, попавшими в нашу станцию.
5. При неполной телеметрии результат помечается неполным.

## Откат

Тишина, сбой или регресс — закрыть игру, вернуть сохранённый пакет A (v0.11.0) из
`work/session33/backup/konchelga-native-v11-package` патченным CLI:

```
work\vicerpf-src\target\release\vicerpf.exe --exe C:\unreal_project\jeff_alpha_project\game_scarlett_master.exe --layer vodka mod install C:\unreal_project\jeff_alpha_project work\session33\backup\konchelga-native-v11-package --mods C:\unreal_project\VODKA\mods
```

проверить хеши A и `mod list`. Второй эксперимент без согласования не запускать.

## Логи после прогона

`VODKA\logs\launcher.log`, `VODKA\logs\konchelga-probe.log`, `VODKA\mods\vicerpf_mods.log`,
`VODKA\vise.log`, `VODKA\konchelga_c208_hook.log`, `VODKA\vise.ini` → `work/session35/run1/`.

## Результат прогона C (19.12.2026, логи 01:46–01:48) — тот же гейт, что у B

Логи и сводка: `evidence/run-c/` (`run-c-summary.json`).

- Регистрация: `list patch: OK appended ID=0x00217faf at index 141; count 141 -> 142`;
  `post#1 m_TotalStations=142 m_NumWheelStations=23`, `konchelga_station=true`, `visible_stations=23`,
  `max_visible_wheel_pos=24000`, `UI[24] match=true`, `ui_item_konchelga=present index=24`.
- Наша станция: class-13 на `+0x1A8` в t=34, 44, 46, 48, 50, 52, 54, 56, 58 с (9 замеров); class-21
  `0xEAECC0F3` на `+0x380`; class-16 `0xEC536D31` на `+0x360`; `+0x020/+0x028` → class=32.
  **Class-208 на `+0x030/+0x038` отсутствует** (у контроля Flash FM `+0x038` — class=208 в 36 замерах).
  `+0x358` — ложная эвристика пробы (class=16).
- `vicerpf_mods.log`: 562 чтения `audio.rpf`; внутри диапазона пака (`0x6A556F000`, 7213184 Б) только
  4 чтения TOC (`rel 0x0`, `+0x1000`); **чтений AWC 0** (rel ≥ `0x9000` — 0).
- `konchelga_c208_hook.log`: 151 событие (A 74, B 77), `class16`-подсказок 0. `vise.log`: плагин
  `konchelga_c208_hook.asi` загружен (loaded=1, failed=0), трейсер выключен. FPS 32.5–60.2 (последний 35.3).
- Мод v0.13.0 оставлен установленным (не откатывался). Вывод: смена sounds на стоковую sref-конвенцию
  (C) не открыла class-208/AWC; гейт не в форме звуковых листьев sounds_common.
