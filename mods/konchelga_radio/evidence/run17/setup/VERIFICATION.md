# Прогон 17 — установка (сессия 53): данные v0.25.0 без изменений + хуки v0.4.2 + новая проба

## Данные: «Konchelga FM native demo» v0.25.0 (без изменений)

- Установлен в прогоне 16 и не менялся: music `85c45bc4…85439`, sounds `970dcf47…`,
  `mod list` → 0.25.0 (20 файлов), `verify --deep` 0 проблем (`evidence/run16/setup/`).
- Прогон 16 подтвердил: 5/6 категорий доступны, на конце первого трека (`out00=199.4187`)
  `weighted_list=3` → `program_select` → `0xaca2a0c4` → второй type-1 поток `0x2930A2F10`
  (`w44=0`) → class-208 `0x2930fd6c0` на `+0x030` (ветка 4). Тишина — станция переключена через
  0.3 с после появления class-208.

## Хуки: `konchelga_runtime_hooks.asi` v0.4.2

- 12 read-only хуков (те же RVA); изменения: `stream_pick 0x245e150`, `stream_setup 0x11b0a90`
  и `track_select 0x1140970` логируются **без троттлинга** для нашей станции и Flash FM (в
  прогоне 16 глобальный троттлинг 250 мс скрыл наши type=2/type=3 pick/setup); лог
  буферизованный (как в v0.4.1), `category_avail` — только по изменению / раз в 3 с.
- Сборка MSVC `/W4 /WX` без предупреждений; SHA-256 ASI
  `54747113a68c98bcb433a8b75402365351aebd91b325dd07ca14b4fb24967f8a` (`hooks-sha256.txt`,
  совпадает в `work/build/hooks` и `VODKA\plugins`). Копия v0.4.1 —
  `work/session52/backup/konchelga_runtime_hooks-v0.4.1.asi`.
- Гейт `prerun_verify.py` (exe + hooks .c v0.4.2 + music v0.25.0): **PASS** — 12/12 prologue
  match, `arity_errors=[]`, class-14 142, class-30 на месте, TL `byte1=0x04` count 2,
  `eligible_slots=15` (`prerun-report.json`).

## Проба: `konchelga_probe.dll` (сессия 53, буферизованный лог)

- `probe/konchelga_stream_diag.rs`: `log_line` держит файл открытым (один handle + `flush` на
  строку) вместо открытия/закрытия на каждую строку. В прогоне 16 проба писала 43 450 строк
  (~145 строк/с) — главный источник hitch-предупреждений (1189 против 797 в прогоне 15 и 160 в
  прогоне 14; объём лога probe 10 311 → 26 116 → 43 450 строк). Логика телеметрии не менялась.
- Тесты `rustc --test`: **7/7 OK**. SHA-256 DLL
  `c7601fe475b67342009d9c112a8b986aa88408bc55cb5e067c713d76544671dd` (`hooks-sha256.txt`),
  установлена в `VODKA\mods\konchelga_probe.dll`; прежняя — `work/session52/backup/konchelga_probe-v0.18.0.dll`.

## Прочее

- Логи прогона 16 убраны из VODKA в `evidence/run16/run/` (в git); новые логи игра создаст заново.
- `konchelga_c208_hook.asi` v0.1.0 — без изменений.
- Откат: данные — `work/konchelga-native/staging-v0.24.0`; хуки v0.4.1 — `work/session52/backup/`;
  проба — `work/session52/backup/konchelga_probe-v0.18.0.dll`.
