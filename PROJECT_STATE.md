# Состояние проекта

Обновлено: 2026-12-21 (сессия 81, после прогона 33). Это живой снимок «сейчас»; история по сессиям — в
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
- **Прогон 32 разобран** ([run32/ANALYSIS.md](mods/konchelga_radio/evidence/run32/ANALYSIS.md),
  `run32/report.json`, `run32/stores.json`): один короткий запуск (~1 мин), владелец слышал 2 PHONES.
  - Проба v0.23.0 сняла 10 сторанов реестра `0x764E3A0[i]`: idx 0 — 3 группы (112077/115/7166),
    idx 1 — 198195 строк (sref-таблица `sounds_common`), idx 2 — 98223 (music ext ids), idx 5 — 1907,
    idx 6 — 3913/50/2295, idx 7 — 15, idx 9 = тот же указатель, что idx 1; idx 3/4/8 пусты.
  - **Store 0 — не таблица контейнеров (H-store0 опровергнута):** его строки `{u32 hash; u32 off; u16 flags}`
    побайтно совпали с объектами метаданных schema 581 (`audio.rpf/core.metadata.rpf/1f59393d72ae05bb`,
    115183 объекта): row0 → `0xee88daa0` @ `0x99380d` (class 76), row112076 → `0x72b3cdcc` @ `0xbbbcf8`
    (class 68). Поиск 7 контейнерных ключей среди всех 112077 строк — **все absent**
    (`radio79`: `KEYS_ABSENT_STORE0_NOT_CONTAINER_TABLE`).
  - `bankmap`: 8192 корзины, наш ключ `0x4309e344` снова найден (`handle 0x1b310`, `size=loaded=4325680`,
    `header 0x2DF83B87`, `group 0x800`, `flag 2`). Окна: 59 сэмплов, модель 9/9, `ours=0xffffffff`.
  - Хуки/дек: `track_select` 3 раза (`entries=2`): 32.75 с 2 PHONES, 34.72 с наш трек (`0x10e5c8bfb`),
    36.58 с снова 2 PHONES. Слот `+0x020`: 2 PHONES `0x217b3a` state 5, с t=48 с `f94=2 prov=1`;
    слот `+0x028`: наш `0x217fa6` **state=1** с t=18 по 116 с, до state 5 не дошёл, `prov_ok=1` — 0 из 52.
- **Вывод по схеме id:** формат `(store<<20)|row` верен для id звуков (store 2) и sref/defA/defB
  (store 1), но `leaf.bank` указывает не в реестр `0x764E3A0`. Id стока = первый номер контейнерного
  ключа в `tail+4` (9/9, три прогона подряд). Ведущая гипотеза **H-TABLE1**: таблица контейнеров —
  pre-index таблица `sounds_common` (`[len=0x3D37C][count=0x137E=4990]` + 250744 Б блоба с энтропией
  7.999; `count` = число различных ключей `tail+4` = наш ожидаемый id 4990; у schema 18 её `count=1029`
  = число смещений её массива). Авторский тул pre-index таблицы копирует без изменений.
- **Прогон 33 разобран** ([run33/ANALYSIS.md](mods/konchelga_radio/evidence/run33/ANALYSIS.md),
  `run33/report.json`): один запуск ~2 мин (владелец назвал его «прогон 32»), слышны 2 PHONES, на 2-й
  минуте перебивка и снова 2 PHONES. Хуки: 49 музыкальных `track_select` (наш трек 46, 2 PHONES 3),
  88 `stream_setup` type=1; слот `+0x020` 2 PHONES `f94=2 prov=1` t=36–148 с; слот `+0x028` наш
  `0x217fa6` state=1 t=10–144 с (68 сэмплов), провайдер 0/70. Окна: 77 сэмплов, модель 9/9,
  `ours=0xffffffff`; `bankmap` наш ключ видит.
  - **Скан памяти (проба v0.24.0):** `scanned_bytes=4.29 ГиБ` (упёрлись в лимит 4 ГиБ), `regions=3155`,
    `hits_sig=0`, `hits_new=0`, `hits_good4u=2`, `hits_2phones=2`.
    Найдено: (1) **массив строк `BankSizes` в памяти** — регион `0x1dd25600000+0x2cd0000`, строка 24 Б
    `{0x2DF83B87, 2, key, size, loaded, 0x800}`, база `0x1dd256ca884`, шаг 24, порядок = файловый
    (`good4u` строка 2021 @ `0x1dd256d65fc`, `2phones` строка 3615 @ `0x1dd256dfb6c` — сошлось точно);
    (2) две копии данных `sounds_common` (регион `0x1e01ae60000+0x2410000`): «сырая» (`2phones` без
    релокаций) и «релoцированная» (`good4u` sref `0x12b730`, bank `0x9de`).
  - **Почему `hits_sig=0`/`hits_new=0` — не вывод:** v0.24.0 пропускала регионы > 128 МиБ, а карта
    `BankSizes` (ptr `0x12bcf60a0`, где точно есть наш ключ) и крупные пулы кучи лежат именно там;
    `hits_new=0` при найденном пробой ключе в карте это подтверждает.
- **Подготовлен прогон 34 (сессия 81, `READY`, ждёт запуска владельцем):**
  - тот же мод **v0.35.0** (слой уже установлен, `audio.rpf` SHA `6ebe15a9…`);
  - проба **v0.25.0** (`work/probe/konchelga_probe_v0.25.0.dll`, SHA-256 `625bd9fa…ff93`): скан без
    лимита региона (≤4 ГиБ на регион), общий лимит 12 ГиБ, лог пропущенных регионов (`scan_skip`),
    `scan_sig_tail` (ключи около индекса 4990 при попадании сигнатуры); Rust-тесты 11/11;
  - хуки **v0.5.5**, c208 v0.1.0, загрузчик активен (`0d09b392…`);
  - протокол: [mods/konchelga_radio/evidence/run34/PROTOCOL.md](mods/konchelga_radio/evidence/run34/PROTOCOL.md);
  - откат: `session.py prepare --closed --staging work/session70/staging-v0.33.0 --no-hooks` (v0.33.0).
- **Последний завершённый прогон — 33** (валиден по контролю: 2 PHONES звучит с валидным провайдером;
  анализатор — `REVIEW_TRANSITIONS` из-за двух вариантов окон `2phones`/`wild`, по существу
  `NO_JOINT_MATCH` для нашей цепочки).

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, 2 трека в списке | работает | v0.11–v0.24 |
| Наш AWC звучит нативно (подмена стокового банка Flash FM) | работает | прогон 4 |
| Стоковый контент на нашей станции: entry 1 (2 PHONES) слышен, state 5, kill(7), мировой звук | работает | прогоны 24, 27–31 |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → стоковый good_4_u) | работает | прогон 27 |
| Наша цепочка entry 0 доходит до state 5 (запуск 1) / state 1 (запуск 2), провайдер пуст | не звучит | прогоны 28, 29, 31 |
| Ключ `0x4309e344` в runtime-карте `BankSizes` (форма как у стока) | найден | прогон 31 |
| Модель `leaf.bank = первый номер ключа в tail+4` | 9/9 стоковых треков, 3 прогона | прогоны 31, 32 |
| Store 0 реестра `0x764E3A0[0]` — таблица контейнеров | опровергнуто: реестр schema 581, ключей нет | прогон 32 |
| Массив строк `BankSizes` в памяти — таблица контейнеров | опровергнуто: строка 24 Б, индекс 2021 ≠ `leaf.bank 0x9de` | прогон 33 |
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
  (ожидался `0x137e`), хотя ключ есть в runtime-карте `BankSizes`. Прогон 34: полный скан памяти
  (12 ГиБ, без лимита региона) — есть ли таблица контейнеров как массив сырых ключей и где ещё
  встречается наш ключ (`key_new`).
- **H-TABLE1:** таблица контейнеров — стоковая pre-index таблица `sounds_common` (`count=4990`),
  которую наш тул не обновляет; блоб высокоэнтропийный (7.999 бит/Б, не zlib/lzma/bz2, не повторяющийся
  XOR). Если скан не найдёт сырых ключей — идём в RE загрузчика schema 166 (как читается table1).
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **Неизвестно:** структура и формат таблицы контейнеров; условие, при котором relocation пишет `-1`;
  схема pre-index таблиц `0x3D37C`; зачем в памяти две копии данных `sounds_common` (сырая и
  релoцированная); поведение после двух ротаций TL (2-записный TL).

## Артефакты и откат

- Стейджинги: `work/session70/staging-v0.33.0` (v0.33.0, SHA `25c5d563…`), `work/session76/staging-v0.35.0`
  (v0.35.0, SHA `6ebe15a9…`, активен); `work/konchelga-native/staging-v0.29.0` (база v0.33.0), `staging-v0.28.0`,
  `staging-v0.30.0`, `staging-v0.5.0`.
- Пробы: `work/probe/konchelga_probe_v0.25.0.dll` (v0.25.0, `625bd9fa…`), `konchelga_probe_v0.24.0.dll`
  (v0.24.0, `65afedb0…`), `konchelga_probe_v0.23.0.dll` (v0.23.0, `8f265cea…`); исходник
  `mods/konchelga_radio/probe/konchelga_stream_diag.rs`; тесты 11/11. Бэкапы: `work/session78/backup/` …
  `work/session81/backup/`.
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

1. Владелец запускает игру по протоколу [run34](mods/konchelga_radio/evidence/run34/PROTOCOL.md)
   (короткий запуск 1–2 мин: войти → POSHLAYA MOLLY 1–2 мин → закрыть), пишет «Игра закрыта».
2. `python mods/konchelga_radio/tools/session.py finish --closed`, затем `radio78.py` и разбор
   `scan`/`scan_hit`/`scan_sig_tail`/`scan_skip` из `work/session81/logs/probe.log`.
3. По результату скана: найдена сырая таблица → смотреть её длину/наличие нашего ключа; не найдена →
   RE загрузчика schema 166 / pre-index таблицы; точечная правка и новый прогон.
