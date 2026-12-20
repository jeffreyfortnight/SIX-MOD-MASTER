# Состояние проекта

Обновлено: 2026-12-20 (сессия 78). Это живой снимок «сейчас»; история по сессиям — в
[CHANGELOG.md](CHANGELOG.md), стены и реестр опровергнутого — в
[docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md).

## Сейчас

- **Цель:** заставить POSHLAYA MOLLY (`0xEC536D31`) играть наши два трека («Буду твоим пёсиком»,
  «Райские цветы») через нативный аудиодвижок игры. Сейчас на станции слышен только стоковый
  entry 1 (2 PHONES); entry 0 (наша цепочка) выбирается, но провайдер не создаётся.
- **Подготовлен прогон 31 (сессия 78, `READY`, ждёт запуска владельцем):**
  - мод-эксперимент **v0.35.0** (`work/session76/staging-v0.35.0`): наш AWC перенесён в стоковый
    пак `core.radiostation.flash_fm.rpf`, ключ контейнера `0xcd340973` → `0x4309e344`
    (`joaat("core.radiostation.flash_fm/budu_tvoim_pesikom")`), wave `0xd7082b91` без изменений;
  - проба **v0.22.0** (`work/probe/konchelga_probe_v0.22.0.dll`, SHA-256 `38027a64…48d136`):
    к прежним дампам добавлены карта `BankSizes` (bucket count/ptr + поиск 10 ключей) и 10 окон
    `class-8 + leaf` (3 наших/контрольных + 7 стоковых треков Flash FM);
  - хуки **v0.5.5** (`16254200…2755`), c208-hook v0.1.0 (`68cb67ce…`), загрузчик `vicerpf_mods.dll`
    активен (`0d09b392…`);
  - `mod list` → `0.35.0`, `audio.rpf` SHA-256 `6ebe15a9517f753ddf563456b4cebb0ea609eaf947e801ace34c87092a2088d3`;
  - протокол: [mods/konchelga_radio/evidence/run31/PROTOCOL.md](mods/konchelga_radio/evidence/run31/PROTOCOL.md);
  - откат: `session.py prepare --closed --staging work/session70/staging-v0.33.0 --no-hooks` (v0.33.0).
- **Последний завершённый прогон — 30** (v0.35.0, диагностика выключена): владелец слышал только
  2 PHONES до ~14 минут, своя песня не прозвучала; Flash FM и сток в порядке. Телеметрии выбора и
  провайдера нет (проба/хуки не включались), поэтому прогон не доказал и не опроверг гипотезу
  «банк в стоковом паке». После него был выполнен откат на v0.33.0
  ([evidence/run30/REPORT.md](mods/konchelga_radio/evidence/run30/REPORT.md)).
- **Прогон 29** (v0.33.0 + проба v0.21.0 + хуки v0.5.5, `VALID` по контролю): entry 0 выбиралась
  (62 среза `state=5`), но `prov_ok=0(empty)`; в памяти `sref`, `defA`, `defB` переписаны в
  runtime-id, `wave` совпадает с диском, **`leaf.bank = 0xffffffff`** (у стоковых контролей
  `good4u = 0x9de`, `2phones = 0xfdf`). Владелец свою песню не услышал
  ([evidence/run29/ANALYSIS.md](mods/konchelga_radio/evidence/run29/ANALYSIS.md)).

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, 2 трека в списке | работает | v0.11–v0.24 |
| Наш AWC звучит нативно (подмена стокового банка Flash FM) | работает | прогон 4 |
| Стоковый контент на нашей станции: entry 1 (2 PHONES) слышен, state 5, kill(7), мировой звук | работает | прогоны 24, 27–30 |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → стоковый good_4_u) | работает | прогон 27 |
| Наша цепочка entry 0 (свой class-8 → leaf → наш банк) доходит до state 5, но провайдер пуст | не звучит | прогоны 28, 29 |
| Тишина после ~277 с в прогоне 27 | исчерпан 2-записный TL (фильтр повтора `0x1140970`), не отказ провайдера | прогон 27 |

## Прочитано в коде и данных (офлайн, не проверено запуском)

- **Цепочка id → провайдер:** `0x4E66270(id)` → запись реестра `{dword0 hash; dword1 offset; u16 flags}`
  (`0x764E3A0[idx]`); `0x4DD3330(id)` → offset; `0x149E6E0` → `0x149E720/750/820` →
  `0x16BB6C0(offset, engine, desc)` → `0x16BBBB0` → `0x45F6E0` (class-8 voice factory). Ключ — hash
  class-8, не sref. `r9 = [obj+0x318]`; ветка 2 в `0x245BA80` — `[[obj+0x318]+0x48] == 0`; пять
  веток `ret 2`; при `station+0x61c == -1` `0x80EBB0` не вызывает `0x245BA80` → state 5 без
  провайдера (тишина, часы 1:1, kill(7)).
- **Хвост `sounds_common` (schema 166):** массивы `tail+4` (51 813 смещений — поля `leaf.bank`),
  `tail+207260` (138 581), таблица sref (198 193 строки), `tail+2347136` (363 162 — `sref`/`defA`/`defB`,
  bias +8). Runtime-релокация переписывает поля: `class-8 +0x15` → `0x100000|row`, `leaf +0x0D/+0x11`
  → `0x100000|row`, `leaf.bank` (hash контейнера) → runtime-id банка или `0xffffffff`.
- **Наши дописанные объекты** (offset ≥ `0x922E6F`) получают релокацию только если их смещения
  дописаны в хвостовые массивы (v0.33.0 добавила 4 записи: `bank @4 +0x922E92`, `refs @2347152
  +0x922E8C/9D/A1`). В v0.30/v0.31 (без этих записей) наши поля оставались сырыми индексами — этим
  объясняется провал прогонов 25/26 (H-REL).
- **`BankSizes` (schema 26, obj `0xdb84788c` = `joaat("BankSizes")`, 5957 строк × 24 Б
  `{key,size,loaded,header,group,flag}`):** `0x1D28790` строит по строкам глобальную карту
  (SwissTable-подобная: корзина `0x190` Б = 16 слотов × 24 Б + 16 control-байт; hash `mix32(key)`;
  при 5957 строках — 512 корзин), значение — `{size,loaded,header,group,flag}`; `0x8EAD80(key)`
  возвращает `header`. Офлайн-прогноз handle для 512 корзин: `good4u=0x1283`, `2phones=0x17f6`,
  `new (0x4309e344)=0x131e` — **не совпадает** с наблюдаемыми `leaf.bank` `0x9de`/`0xfdf`, значит
  `leaf.bank` берётся не из этой карты (или из другой структуры); проверяется пробой v0.22 в прогоне 31.
- **Конвенция имён:** контейнер = `joaat("<pack>/<bank>")` (lowercase, без `.awc`), wave =
  `joaat("<bank>")`, RPF-запись AWC: `joaat("<bank>.awc")` + `name64("<bank>.awc")`; cid AWC =
  `wave & 0x1FFFFFFF`. `2_phones` лежит в паке `core.radiostation.vcrr`, не в `flash_fm`.
- **Стриминг:** пул 16×2048 (`0xAB73AA0`, stride `0x8AD0`), таблица хендлов 768 (`mgr+0x608`,
  невалид `0x7FFF`), kill `0x127320` слот не освобождает; освобождение `0x245AE70`/`0x80EAC0`/`0x807B80`.
- **Стоковый `sounds_common`:** 241 999 объектов, 2 289 цепочек `class-8 → sref → leaf(21 Б)`;
  `class-12` title-объект: `+0x50..+0x5F` = `FF×16` (нет ссылок; `00×16` в v0.25–v0.27 ломало голос).

## Гипотезы и открытые вопросы

- **H-BANK (главная):** `leaf.bank = 0xffffffff` — отказ разрешения контейнера в runtime; пока не
  установлено, какая структура/таблица даёт id `0x9de`/`0xfdf` у стока и почему наш ключ не находится.
  Прогон 31: карта `BankSizes` + 10 стоковых пар container→id + поведение ключа `0x4309e344`.
- **H-PACK:** перенос AWC в стоковый пак Flash FM с согласованным ключом контейнера делает контейнер
  разрешимым (прогон 30 не дал телеметрии; прогон 31 проверяет с пробой и хуками).
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **Неизвестно:** выбор entry 0 в прогоне 30; схема runtime-id банка; регистрация контейнера при
  монтировании пака; поведение после двух ротаций TL (2-записный TL).

## Артефакты и откат

- Стейджинги: `work/session70/staging-v0.33.0` (v0.33.0, SHA `25c5d563…`), `work/session76/staging-v0.35.0`
  (v0.35.0, SHA `6ebe15a9…`); `work/konchelga-native/staging-v0.29.0` (база v0.33.0), `staging-v0.28.0`,
  `staging-v0.30.0`, `staging-v0.5.0`.
- Проба: исходник `mods/konchelga_radio/probe/konchelga_stream_diag.rs` (v0.22.0), сборка
  `work/probe/konchelga_probe_v0.22.0.dll`; тесты 9/9. Бэкапы: `work/session78/backup/`,
  `work/session70/backup/konchelga_probe-v0.20.0-42a4dc5a.dll`.
- Хуки: `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` (v0.5.5), `konchelga_c208_hook.c`,
  сборка `vise/build-runtime-hooks.cmd`.
- Патченный `vicerpf`: `work/vicerpf-src/target/release/vicerpf.exe` (поддерживает `.patch.json` и
  сортировку TOC; исходник — `work/vicerpf-src`, патч — `mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch`).
- Откат данных: `python mods/konchelga_radio/tools/session.py prepare --closed --staging <staging> [--no-hooks]`;
  снятие мода полностью — `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods --layer vodka`.

## Окружение

- Игра: `C:\unreal_project\jeff_alpha_project` (GTA VI Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`; моды `VODKA\mods` (`vicerpf_mods.dll` v0.1.1,
  `konchelga_probe.dll`, `rpf\`), плагины `VODKA\plugins` (VISE v0.8.0; `.disabled` — выключенные).
- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC; ffmpeg `C:\ffmpeg\bin`.

## Следующий шаг

1. Владелец запускает игру по протоколу [run31](mods/konchelga_radio/evidence/run31/PROTOCOL.md)
   (Flash FM 30 с → POSHLAYA MOLLY до 10 мин), закрывает игру.
2. `python mods/konchelga_radio/tools/session.py finish --closed`, затем
   `python mods/konchelga_radio/tools/radio78.py work/session78/logs --out work/session78/report.json`.
3. По `cross_check`/`bankmap_key`/`next_bank` и `attempt` — вывод о схеме runtime-id банка и о том,
   разрешился ли контейнер; при необходимости точечная правка и новый прогон.
