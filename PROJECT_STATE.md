# Состояние проекта

Обновлено: 2026-12-21 (сессия 79, после прогона 31). Это живой снимок «сейчас»; история по сессиям — в
[CHANGELOG.md](CHANGELOG.md), стены и реестр опровергнутого — в
[docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md).

## Сейчас

- **Цель:** заставить POSHLAYA MOLLY (`0xEC536D31`) играть наши два трека («Буду твоим пёсиком»,
  «Райские цветы») через нативный аудиодвижок игры. Сейчас на станции слышен только стоковый
  entry 1 (2 PHONES) и стоковые перебивки/реклама Flash FM; наша entry 0 выбирается, но провайдер
  не создаётся.
- **Прогон 31 разобран** ([run31/ANALYSIS.md](mods/konchelga_radio/evidence/run31/ANALYSIS.md),
  `run31/report.json`): в логах было **два запуска** (8 и 12 мин); `tools/radio78.py` теперь делит
  логи по маркерам и считает модель bank-id.
  - **`BankSizes`-карта в runtime:** `nbuckets=8192`; наш ключ `0x4309e344` **найден**
    (`handle 0x1b310 bucket 6961 slot 0`, `size=loaded=4325680`, `header 0x2DF83B87`, `group 0x800`,
    `flag 2`) — форма записи как у стока. Старый ключ `0xcd340973` не найден (ожидаемо).
    `handle` = `(bucket<<4)|slot` SwissTable, а не id банка (D37 закрыт).
  - **Схема runtime-id вскрыта (прочитано в коде + сверено):** id реестра = `(store << 20) | row`,
    10 сторанов в `0x764E3A0` (`0x4DDB100`, создаёт `0x58BC4A0`); `0x4E66290`/`0x4E662D0` — доступ
    к строке (группы `0xF8`, `+0x94` count, `+0x98` массив 10-байтовых записей `{u32 hash; u32 off; u16 flags}`).
    `leaf.bank` = store 0, **row = порядковый номер контейнерного ключа при первом появлении в списке
    релокаций `tail+4`** (51813 смещений у стока, 4990 различных ключей). Сверка 9/9 в обоих запусках:
    `f1901 0x9c2`, `candy 0x9ca`, `dvno 0x9d2`, `friends 0x9da`, `good4u 0x9de`, `heat 0x9e2`,
    `lemon 0x9ea`, `wild 0xa09`, `2phones 0xfdf` (`cross_check.*.matches_model=true`).
  - **Наш ключ:** в v0.35.0 дописан последним в `tail+4` (индекс 51813) → по модели id **`4990 = 0x137e`**;
    в памяти `0xffffffff` во всех 603 окнах `ours` (245 + 358). Совпадение: pre-index таблица
    `sounds_common` (`0x3D37C` Б) имеет `count=0x137e=4990` — ровно стоковое число контейнеров и наш
    ожидаемый id (гипотеза **H-TABLE1**, не доказана).
  - **Хуки:** запуск 1 — entry 0 (`0x217fa6`) выбрана в 70.45 с, state 5 `f94=0` с пустым провайдером
    ~82 с (t=42–122 с пробы), `kill(7)` в 166.14 с, затем 2 PHONES с валидным провайдером.
    Запуск 2 — наш трек выбирался **103/107** музыкальных `track_select` (209 `stream_setup`), но дек
    висит в state=1 (t=242–420, 430–622 с) и до state 5 не доходит; 2 PHONES играет 196 с ×3
    (t=228–424, 430–626, 632–714), между ними стоковые `0x217864/0x2177f5/0x217879/0x217122/0x2170e4`
    (перебивки/реклама). `0x217fa6`: 0 валидных провайдеров из 190 сэмплов; 2 PHONES — 265 из 280.
    Вывод: «бесконечный 2 PHONES» — не цикл плеера, а фолбэк на единственную играбельную запись.
- **Подготовлен прогон 32 (сессия 79, `READY`, ждёт запуска владельцем):**
  - тот же мод **v0.35.0** (слой уже установлен, `audio.rpf` SHA `6ebe15a9…`, переустановка не нужна);
  - проба **v0.23.0** (`work/probe/konchelga_probe_v0.23.0.dll`, SHA-256 `8f265cea…d76bd`):
    к v0.22.0 добавлены `regstore` (10 сторанов `0x764E3A0[i]`: ptr, группы, count/arr),
    `store0` (счётчик строк store 0, первые 4 и последние 2 строки) и `store0_key` (поиск 7 ключей:
    `good4u`, `2phones`, `f1901`, `wild`, `first_a4`, `new 0x4309e344`, `old 0xcd340973`);
    Rust-тесты 10/10;
  - хуки **v0.5.5** (`16254200…2755`), c208-hook v0.1.0 (`68cb67ce…`), загрузчик `vicerpf_mods.dll`
    активен (`0d09b392…`);
  - протокол: [mods/konchelga_radio/evidence/run32/PROTOCOL.md](mods/konchelga_radio/evidence/run32/PROTOCOL.md);
  - откат: `session.py prepare --closed --staging work/session70/staging-v0.33.0 --no-hooks` (v0.33.0).
- **Последний завершённый прогон — 31** (валиден по контролю: Flash FM и 2 PHONES звучат; анализатор —
  `REVIEW_TRANSITIONS` из-за двух вариантов окон `2phones`/`wild`, байты 35–36, как в прогоне 29;
  по существу `NO_JOINT_MATCH` для нашей цепочки). Прогон 30 — без телеметрии (v0.35.0, только 2 PHONES),
  после него был откат; прогон 29 — 62 среза state 5, `leaf.bank=ffffffff`.

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, 2 трека в списке | работает | v0.11–v0.24 |
| Наш AWC звучит нативно (подмена стокового банка Flash FM) | работает | прогон 4 |
| Стоковый контент на нашей станции: entry 1 (2 PHONES) слышен, state 5, kill(7), мировой звук | работает | прогоны 24, 27–31 |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → стоковый good_4_u) | работает | прогон 27 |
| Наша цепочка entry 0 доходит до state 5 (запуск 1) / state 1 (запуск 2), провайдер пуст | не звучит | прогоны 28, 29, 31 |
| Ключ `0x4309e344` в runtime-карте `BankSizes` (форма как у стока) | найден | прогон 31 |
| Модель `leaf.bank = (store 0 << 20) \| первый номер ключа в tail+4` | 9/9 стоковых треков, 2 запуска | прогон 31 |
| Тишина после ~277 с в прогоне 27 | исчерпан 2-записный TL (фильтр повтора `0x1140970`), не отказ провайдера | прогон 27 |

## Прочитано в коде и данных (офлайн, не проверено запуском)

- **Реестр id:** `0x764E3A0[i]` (i=0..9) — 10 сторанов (`0x4DDB100(idx)` → qword; создаёт `0x58BC4A0`).
  `0x4E66290(id)`: `id > 0xFFFFFFFD` → отказ; `bextr id, 0x414` → store = биты 20..23 (≤ 9);
  `0x4E662D0`: store `+0x60` u16 число групп, `+0x58` группы (шаг `0xF8`), группа `+0xF1` flag,
  `+0x94` count, `+0x98` массив строк по 10 Б `{u32 hash; u32 off; u16 flags}`; `test edx, 0x80000` —
  ветка «по флагам». id звука `0x217fa6` = store 2 row `0x17fa6`; `sref/defA/defB` `0x100000|row` = store 1.
- **Карта `BankSizes`:** строится `0x1D28790` из 5957 строк; lookup `0x8EADB0(key)` → поле `header`
  (фактически group-хеш `0x2DF83B87`); вызовы `0x8EAD80` — из `0x8EAA40` (групповая логика) и `0x43CBC84`
  (стриминг, `0x43CBA10`).
- **Pre-index таблицы `sounds_common`:** table0 = `[len][count=592]` + пары `(key,count)` (ключи 0..757) +
  массив `758` u32 (энтропия ~8 бит); table1 = `[len=0x3D37C][count=0x137E=4990]` + 250744 Б
  высокоэнтропийного блоба. `native_author.py` их копирует без изменений. У `music_common` обе пустые.
- **Хвост `sounds_common` (schema 166, v0.35.0):** `tail+4` — 51814 смещений (поля `leaf.bank` +2,
  файловые offset = data+8), `tail+207264` — 138581, таблица sref (198195 строк `(hash,type)`),
  `tail+2347156` — 363165 (sref/defA/defB). Релокация sref/defA/defB: `0x100000|row`; `leaf.bank`:
  ключ → id store 0 или `0xffffffff`.
- **Стоковый `sounds_common`:** 241999 объектов, 2289 цепочек `class-8 → sref → leaf(21 Б)`; 4990 различных
  ключей контейнеров в `tail+4`; из них 4793 есть в `BankSizes`, 198 — нет (класс-12/13 «волновые»
  контейнеры). Стоковый файл: `work/konchelga-native/base/config/sounds_common.dat166.rel`.
- **Конвенция имён:** контейнер = `joaat("<pack>/<bank>")` (lowercase, без `.awc`), wave =
  `joaat("<bank>")`, RPF-запись AWC: `joaat("<bank>.awc")` + `name64("<bank>.awc")`; cid AWC =
  `wave & 0x1FFFFFFF`.
- **Стриминг:** пул 16×2048 (`0xAB73AA0`, stride `0x8AD0`), таблица хендлов 768 (`mgr+0x608`,
  невалид `0x7FFF`), kill `0x127320` слот не освобождает; освобождение `0x245AE70`/`0x80EAC0`/`0x807B80`.

## Гипотезы и открытые вопросы

- **H-BANK (главная):** `leaf.bank = 0xffffffff` — relocation не выдал id нашему ключу `0x4309e344`
  (ожидался `0x137e`), хотя ключ есть в runtime-карте `BankSizes`. Прогон 32: есть ли ключ в store 0
  (4990 или 4991 строка) и как выглядит строка контейнера.
- **H-TABLE1:** таблица контейнеров строится из стоковой pre-index таблицы (`count=4990`), которую наш
  тул не обновляет. Проверяется прогоном 32 (отсутствие ключа в store 0).
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **Неизвестно:** условие, при котором relocation пишет `-1`; структура store 0 (поля строки);
  схема pre-index таблицы `0x3D37C`; поведение после двух ротаций TL (2-записный TL).

## Артефакты и откат

- Стейджинги: `work/session70/staging-v0.33.0` (v0.33.0, SHA `25c5d563…`), `work/session76/staging-v0.35.0`
  (v0.35.0, SHA `6ebe15a9…`, активен); `work/konchelga-native/staging-v0.29.0` (база v0.33.0), `staging-v0.28.0`,
  `staging-v0.30.0`, `staging-v0.5.0`.
- Пробы: `work/probe/konchelga_probe_v0.23.0.dll` (v0.23.0, `8f265cea…`), `konchelga_probe_v0.22.0.dll`
  (v0.22.0, `38027a64…`); исходник `mods/konchelga_radio/probe/konchelga_stream_diag.rs`; тесты 10/10.
  Бэкапы: `work/session78/backup/`, `work/session79/backup/`.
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

1. Владелец запускает игру по протоколу [run32](mods/konchelga_radio/evidence/run32/PROTOCOL.md)
   (короткий запуск: меню/вход в игру → POSHLAYA MOLLY ~30 с → закрыть), пишет «Игра закрыта».
2. `python mods/konchelga_radio/tools/session.py finish --closed`, затем разбор `regstore`/`store0`/`store0_key`
   из `work/session79/logs/probe.log`.
3. По наличию ключа `0x4309e344` в store 0 — вывод о H-TABLE1 и точечная правка (источник таблицы
   контейнеров) либо разбор условия отказа relocation; новый прогон.
