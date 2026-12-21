# Прогон 36 · POSHLAYA MOLLY · v0.35.0 + проба v0.26.1 + хуки v0.5.5

**Цель:** получить из памяти **декодированный блок имён контейнеров** pre-index таблицы 1
`sounds_common` (`[u32 len][u32 count][u32 offsets[count]][strings]`, 4990 имён) и записать его в
`VODKA\logs\konchelga_names.bin` (250744 Б). На диске этот блок закодирован (энтропия 7.9992, длина
сохраняется). Сравнение «файл ↔ память» даст кодек, после чего v0.37.0 добавит имя нашего контейнера
`core.radiostation.flash_fm/budu_tvoim_pesikom` (или имя нашего пака) и получит `keys[4990]=0x4309e344`.

**Что изменилось относительно прогона 35 (откат, валиден):** только проба — **v0.25.0 → v0.26.1**.
Слой (v0.35.0), хуки (v0.5.5), загрузчик — те же. v0.26.0 была собрана, но не запускалась и заменена
на v0.26.1 (точный шаблон первой строки + проверка структуры блока; см. `work/session84/session.v0260-superseded.json`).

## Состояние (сессия 84, подготовлено `session.py prepare`)

- Мод: **0.35.0** (`work/session76/staging-v0.35.0`), `audio.rpf` SHA-256
  `6ebe15a9517f753ddf563456b4cebb0ea609eaf947e801ace34c87092a2088d3`; `sounds_common`
  (`audio.rpf/core.metadata.rpf/eea904bacae41bbe`) SHA-256 `19feab6c…`, `count = 4990`.
- Проба: **v0.26.1** (`work/probe/konchelga_probe_v0.26.1.dll`, SHA-256
  `6811950e50b670fda3756133ce798ab49e8c576f68d250e258200d913c4f5295`; Rust-тесты 12/12 OK,
  Python 120 OK). Установлена в `VODKA\mods\konchelga_probe.dll` (хэш совпал).
- Хуки: **v0.5.5** (`16254200…2755`), `konchelga_c208_hook.asi` (`68cb67ce…`); загрузчик
  `vicerpf_mods.dll` активен (`0d09b392…`).
- `session.py check` → `STATUS: OK`; `work/session84/session.json` → `READY`.
- Прошлые логи (прогон 35) — в `work/session83/logs/` и `work/session84/prior/`.

## Что делает проба v0.26.1

На тиках **3, 4, 5** после старта диала (t≈6, 8, 10 с; пока не найдено) — read-only проход по
committed-регионам памяти (не образы; регион ≤ 4 ГиБ, ≤ 8 ГиБ на попытку), поиск строки
`core.script/cooking` (первое имя списка: `joaat("core.script/cooking") = 0xfde2c994 = keys[0]`,
первый различный ключ `tail+4`). От `hit - 4990*4` читается 250744 Б; проверяется, что это ровно
4990 строго возрастающих смещений (первое = 0) и NUL-terminated печатные ASCII-имена. При совпадении
файл пишется в `VODKA\logs\konchelga_names.bin`, в `probe.log` — строки:
- `… names: start`
- `… names_hit: at=… region=… start=… read_ok=true wrote=250744 file=…`
- `… names_head: offsets_first8=[…] offsets_last4=[…] offsets_monotonic=true strings_ok=true ascii="core.script/cooking\0…"`
- если не найдено: `… names: not_found scanned_bytes=… regions=…`

Дополнительно (как в прогоне 35): скан `keys[]`/маркеров на тике 2, окна 10 треков, `BankSizes`-карта,
дек-слоты; хуки пишут `track_select`/`state5_eval`/`kill` и провайдеры.

## Что делает владелец

1. Открыть лаунчер, вкладку **МОДЫ не трогать** (всё уже включено: загрузчик, `konchelga_probe.dll`,
   VISE, оба хука). Нажать **ИГРАТЬ**.
2. Дождаться загрузки, войти в игру, включить **POSHLAYA MOLLY** и послушать **1–2 минуты**
   (контроль: должен зазвучать 2 PHONES; в первые ~10–20 с после загрузки возможен короткий подлаг —
   это скан памяти пробы).
3. Закрыть игру и написать: «Игра закрыта» + коротко, что услышал (или «краш»).

## Ожидания в логах (после `session.py finish --closed`)

- `launcher.log`: нет `Crash`/`unhandled`; `Mod konchelga_probe loaded`, `Play finished`.
- `probe.log`: `scan: … hits_sig=1 hits_new=2 hits_good4u=7 hits_2phones=7`; окна `ours=0xffffffff`;
  строка `names_hit` + `wrote=250744` (или `names: not_found`).
- `VODKA\logs\konchelga_names.bin` — 250744 Б (если `names_hit`), SHA-256 снять и записать в отчёт;
  файл в git **не коммитить** (имена из данных игры) — хранить в `work/session84/`.
- `hooks.log`: наш дек state 5 с пустым провайдером; 2 PHONES с валидным провайдером.

## Критерии

- **Успех прогона:** контроль (2 PHONES) звучит; `names_hit` записан и файл 250744 Б проходит проверку
  (`offsets[0]=0`, 4990 смещений, строки `core…`). → сравнить с блоком на диске
  (`sounds_common` смещение 9588019: `len=250748`, `count=4990`; блок 250744 Б с 9588027) и искать
  кодек/кодер (энтропия 7.9992; при необходимости — Ghidra 12.1.4 / GhidraMCP 2.0 по загрузчику
  `0x1b4b3d0` и декодеру).
- **Если `names: not_found`:** слой не менялся, прогон не портит станцию; переходим к статическому RE
  (Ghidra) — декодер ресурса в exe.
- **Невалидно:** краш на старте или контроль (2 PHONES) не звучит.

## После прогона

```powershell
python mods\konchelga_radio\tools\session.py finish --closed
python mods\konchelga_radio\tools\radio78.py work\session84\logs --out work\session84\report.json `
  --sounds work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe
python mods\konchelga_radio\tools\radio80.py work\session84\logs --out work\session84\scan.json `
  --sounds work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe `
  --banksizes work\session76\staging-v0.35.0\audio.rpf\core.metadata.rpf\85428c98e5b4a8a6
# затем скопировать C:\unreal_project\VODKA\logs\konchelga_names.bin в work\session84\ (если есть)
```

Дальше: v0.37.0 — `count = 4991`, новый offset = длина блока строк, строка
`"core.radiostation.flash_fm/budu_tvoim_pesikom\0"`, перекодировать блок тем же кодеком; ожидаем
`keys[4990]=0x4309e344`, `leaf.bank=0x137e`, создание провайдера.
