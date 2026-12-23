# Прогон 57 · ПРОТОКОЛ (сессия 111, READY · v0.43.0: программа music-only по RE + rayskiye в flash_fm + громкость к стоку)

> **Статус (23.12.2026):** установлен сессией 111 (`prepare --closed --id 111` → **READY**),
> `session.py check` → **STATUS: OK**. Игра после установки **не запускалась**, владельцем не слушалась.
> Всё, что помечено ниже «проверено инструментами/RE», подтверждено чтением кода/дизассемблера и
> проверкой байт установленного `VODKA\mods\rpf\audio.rpf`; **звук и отсутствие новостей в эфире ждут прогона 57**.
>
> **Три независимые правки к run 56 (v0.42.0):**
> 1. **Программа эфира — исправлена схема выбора (RE-опровержение гипотезы про wrapper class 23).**
>    В run 56 все 10 пар class-16 и 19 слотов были сведены к музыке/нашему TL, но `news` всё равно вошёл:
>    `weighted_list` 70+1 раз видел `[music, news 0xf2e0deb8]`, и в `t=92156` `program_select` выбрал news
>    (эфир 196 с). Дизассемблером проверено: `category_select` (`0x1CB250`) берёт программу class-31
>    через **`class-16 + 0x18` → class-30** (совпадение `active_cat` в парах `+0x10/+0x14`, иначе u32 `+8` default),
>    **а не через class-23 wrapper из пар**. Default стокового class-30 `0x230ACF1D` (`+8` = row `11087`,
>    шаблон `0x43623A0F`, `prog_entries=6`) содержит категорию `news` (row `8870` = `0xF2E0DEB8`), а
>    `category_avail` (`0x1CB9C0` → `0x1CBA40`) проверяет **сначала глобальную карту менеджера**
>    `[[DAT_14AB5CDF8]+0x860]` (там есть стоковые TL новостей `0x9217CCCD`/`0x1023B7BD`) → news глобально
>    `ret=1`. Wrapper class 23 `0x27E7EF58` в выборе class-31 на этом пути вообще не участвует.
>    **Что сделано в v0.43.0 (трогаем только свою станцию + 2 новых объекта, сток не тронут):**
>    - новый **class-31** `0x08316417` (`konchelga_music_only_program`, **ext row 98223**, 20 Б) —
>      побайтовый клон стокового `ext[11091]` (`0x0361AF68`): **1 запись** (`cat_row=178` → музыка
>      `0x2BE42A81`, class 28), `nsub=1`, `subref_row=11099` → стоковый вес `0xD5DC2864` (cls 33 `0x21`,
>      `byte1=0xa8` (`&3==0`), float `+8` = **`1.0f`** ≠ `-1.0f` сентинела; cls 33 наследует cls 32
>      по таблице типов пула `music_common` `0x4DD3650`/RVA `0x66286DC`).
>    - новый **class-30** `0xEB1CEDD0` (`konchelga_music_only_map`, **ext row 98224**, 96 Б) — layout
>      стокового class-30: `+8` default = `c31_row 98223`, `+0xC` count = 10, все 10 пар =
>      `(178, 98223)`; 21 релокация на месте.
>    - наш class-16 `0xEC536D31` **`+0x18`: `10341` → `98224`** (с релокацией, которая уже была).
>      Слоты (19× `98221`), пары (10× `(178, 10361)`), наш TL (`[98219, 98220]`) — как в v0.42.0, без изменений.
>    **Важно для критериев:** `category_avail(cat_hash=0xf2e0deb8)` может по-прежнему возвращать `ret=1`
>    (глобальная карта стока мы не трогаем). **Критерий чистоты — наш путь выбора:** `weighted_list` на нашей
>    станции с `prog_entries=1` и `list_count=1` только `0x2be42a81`, `program_select` `out_cat=0x2be42a81`
>    100 %, `track_select` `cat=0x2be42a81` 100 %.
> 2. **`rayskiye` («Райские цветы») — перенесён внутрь реального банкового архива `flash_fm.rpf`.**
>    В прогоне 56 движок выбирал трек (`d350=138.5130`), дека крутилась 138.5 с до `kill(7)`, но провайдера
>    не было (`p340` low32=0, `0x137f` в логах = 0). Причина доказана побайтно (`vicerpf ls`/`cat` + SHA-256):
>    `core.radiostation.konchelga_fm.rpf` не существует ни в стоковом, ни в собранном `audio.rpf`, поэтому
>    vicerpf положил AWC как **запись верхнего уровня** `audio.rpf/e03bf3d2440c477d` (104 записи в корне
>    против 103 в стоке), вне любого банка станции.
>    **В v0.43.0:** AWC стейджится как `audio.rpf/sfx/core.radiostation.flash_fm.rpf/rayskiye_tsvety.awc`
>    → vicerpf кладёт его внутрь существующего `core.radiostation.flash_fm.rpf` (как `budu`, который играет).
>    Согласованно обновлены: **table1[4991]** (индекс `0x137f` **не изменился**, заменена строка на
>    `Core.RadioStation.flash_fm\rayskiye_tsvety`, все 4992 смещения прежние; `joaat` с `/` =
>    **`0x5AD782C9`**), leaf `0x70AF47E1` `[2:6]` (`0x7CA79C8F` → `0x5AD782C9`, wave `0x08DE8DA2` прежний),
>    строка `BankSizes` (ключ `0x7CA79C8F` → `0x5AD782C9`, `size=loaded=4768224`). Фантомный путь и
>    переопределение `packlist_rel.txt` удалены из staging и манифеста → в пересобранном RPF корень снова
>    103 записи как в стоке, а `packlist_rel.txt` побайтно равен стоку.
> 3. **Громкость нормирована к стоку (причина «наша музыка громче» устранена при перекодировании).**
>    Замерено по 15 стоковым трекам Flash FM (`vicerpf convert --wav` → `ffmpeg ebur128=peak=true`):
>    медиана интегральной громкости **I = −10.3 LUFS** (разброс −14.7…−9.5 LUFS, mean −11.15), TP медиана
>    −0.2 dBTP. В v0.42.0 наши треки были **−6.5 LUFS / TP +2.7 dBTP** (`budu`) и **−6.9 LUFS / +2.0 dBTP**
>    (`rayskiye`) — на 3.4–3.8 LU громче медианы стока. При перекодировании из исходных MP3 (libopus,
>    CBR 256k / 20 мс / 48 кГц стерео) применён гейн **−3.8 дБ** (`budu`) и **−3.4 дБ** (`rayskiye`).
>    Перезамер **итоговых AWC** (обёрнуты в копию `appdata0.rpf` в `work/`, прочитаны обратно через
>    `vicerpf cat` со сверкой SHA-256, декодированы `vicerpf convert --wav`, измерены ebur128):
>    **оба ровно −10.3 LUFS** (отклонение от медианы стока **0.0 LU**), TP **−1.1 / −1.4 dBTP** (без клиппинга).
>    Размеры AWC (`6 754 800` / `4 768 224` Б), число пакетов (`9818` / `6926`, все **640 Б**), `cid`
>    (`0x17082B91` / `0x08DE8DA2`), `ns` (`18848696` / `13297216`) и **21 маркер** не изменились →
>    для `budu` строка `BankSizes` (`6754800`) вообще не правилась.
>
> **Что намеренно НЕ менялось (чтобы не путать с ошибкой):**
> - **Название трека в UI (D26):** RTT `0x3EB` — по-прежнему заглушка. UI-колесо по-прежнему покажет имя
>   станции `POSHLAYA MOLLY` и иконку, но **не текст названия трека**. Это отдельная задача v0.45.0.
> - Стоковые станции, их объекты, глобальная карта категорий, `radiostationmetadata.zmt`, локали — не тронуты.
> - A2 (окно ~5 с при `r1_before=2`) — прежняя норма (в run 56 60/60 окон закрывались штатно `2→1`).

## 1. Что установлено (проверено инструментами)

| Компонент | Значение (проверено запуском инструментов) |
|---|---|
| Мод | `Konchelga FM native demo` **0.43.0**, **20 файлов** (`mod list` и `session.py check` → `STATUS: OK`, `READY`, `work/session111/session.json`) |
| `audio.rpf` в `VODKA\mods\rpf` | sha256 **`eed785b7265361c7fd3aaf6e80405d7a3062e09ac53aeb2d700bcd59869f3187`** |
| Music (`721304c4…`) | `f27bfa8a…` (11 032 336 Б) → **`e35423b7db03b812a4c40e32b65cfcb40c1f9cf306d0cffe0cdba5d159186637`** (11 032 576 Б, **+240 Б**). В извлечённых из установленного RPF байтах SHA совпал со staging |
| Sounds (`eea904ba…`) | `5774b560…` → **`cb65464b8c466db63c0f0ff08d6f702f05567ba16338d34e8bd016bbfe0a0c93`** (15 574 719 Б, **−4 Б**; table1 `len1` 250852→250848, count **4992** прежний, все 4992 offset прежние, имена 0..4990 побайтно прежние) |
| BankSizes (`85428c98…`) | `cf7d4ec5…` → **`b939538debe98ea311272c27ded0be99cd35aef89f175571d29094b192d010a4`** (399 588 Б; diff ровно 4 байта в `[317164, 317168)` — ключ строки `rayskiye`; строка `budu` на `317140` не тронута) |
| Дерево установленного `audio.rpf` (только чтение `vicerpf ls`/`cat`) | корень `audio.rpf`: **103 записи = множеству стока** (ни добавленных, ни удалённых; `e03bf3d2440c477d` **отсутствует**); `packlist_rel.txt` **3169 Б, sha256 `2d39123d…67c` = сток**, `konchelga` в тексте 0; `core.radiostation.flash_fm.rpf` **171 запись** (169 сток + 2 наших): `budu` = `…/6effc19377dcb13d` (6 754 800 Б, SHA `9eec87db…4152` = новый нормированный AWC), новая запись `rayskiye` = **`…/d72bb06613dfc763`** (4 768 224 Б, SHA `171827ab…3607` = наш AWC). Запись `post_install_verify.json` в `work/session111/gates/` — **`ALL_PASS: true`** |
| Проба | **v0.41.0**, `work/probe/konchelga_probe_v0.41.0.dll` sha256 **`805f2ecb0cd9421a916ef6516b8298343bb1937d98f7f0d947442881a992513b`**. Изменение только в списке чтения `BANKMAP_KEYS`: + `("ray", 0x5AD7_82C9)` (11 ключей); чтение памяти/смещения не менялись |
| Хуки / loader / VISE | хуки **v0.12.0** `konchelga_runtime_hooks.asi` sha `44783a5d…df3a` (не пересобирались), `konchelga_c208_hook.asi` `68cb67ce…` — активны; `vicerpf_mods.dll` активен; VISE `xinput1_4.dll` активен (`active=true, off=false`) |

## 2. Гейты, пройденные ДО установки (проверено запуском)

Все записи сохранены в `work/session111/gates/` (`SUMMARY.json`, `prerun_v43.json`, `vicerpf_mod_check_v0430.txt`,
`post_install_verify.json`, `prerun_v43_installed_archive.json`), отчёт сборки —
`evidence/run57/build-v0.43.0.json` (включая таблицу замеров 15 стоковых треков и наших после нормировки).

- **Python unit/integration:** `session.py tests` → **Ran 186 tests, OK (skipped=4)**. Из них новые
  `test_build_v0430.py` — **15/15 OK** (формат class-30/31, joaat, гейт 640/641, `plan_gain`, побайтовое
  воспроизведение `.awc` из `.opus`, loudness живых ассетов `−10.3 LUFS`, все read-back и tamper-тесты
  патчей, полный прогон `build()` в temp и сверка манифеста/дерева; симуляция `category_select` для `None`
  и всех категорий стока возвращает только class-31 с `music 0x2BE42A81`). Старые тесты `test_build_v0420.py`
  и `test_radio76.py` переведены на архив байтов v0.42.0 (`work/session110/backup_audio_v0420/`, как уже
  делалось для `test_build_v0410.py`).
- **Rust probe:** `rustc --test` → **34 passed, 0 failed** (добавлен тест `bankmap_keys_include_rayskiye_container_v0410`:
  ключ `0x5AD7_82C9` в списке, старого `0x7CA7_9C8F` нет, все 11 ключей/меток уникальны); release cdylib собран
  (`rustc --edition=2021 --crate-type cdylib -O -C panic=abort`).
- **`probe_offset_audit.py`:** **PASS** (89 проверок, 0 ошибок).
- **`prerun_verify.py`:** профиль **`v43`** на staging и **на файлах, извлечённых из установленного `VODKA/mods/rpf/audio.rpf`**
  (`check_music` v43) → **PASS** (22/22 хука по прологам в exe, `arity_errors=[]`, калибровка 8-арг `stream_ready` = 8;
  `cls16+0x18` релокация есть и цель `0xeb1cedd0`; `class30_31_chain` ok: cat `178`/`0x2be42a81`, subref `11099`
  вес `1.0`; `rayskiye_chain` sref `198194` → leaf `0x70af47e1` → `0x5ad782c9` / wave `0x08de8da2` / `138513` мс;
  `bank_sizes` `0x4309e344` и `0x5ad782c9` ровно по 1 строке с `size=loaded`; `table1_count=4992`,
  `table1_name4991="Core.RadioStation.flash_fm\rayskiye_tsvety"`, старого ключа `0x7CA79C8F` в байтах нет).
  Регрессия профиля `v42` на старом staging — **PASS**. Негативные тесты: откат `+0x18` на `10341` и подмена
  категории нашей class-31 на `8870` (news) гейтом `v43` **отклоняются** (`False`).
- **`vicerpf mod check`:** `20 files: 0 errors, 3 warnings` (exit code 0; предупреждения `no such entry, so it is
  added` для обоих AWC и иконки — те же, что у `budu`, который играет, потому что в банке AWC лежат под hex-именами).

## 3. Что ожидать в логах (шаблоны взяты из реальных строк run 56)

- **Версия и хуки:** `probe.log` — `version=0.41.0` (`leafwatch thread started ... version=0.41.0`);
  `hooks.log` — `# konchelga runtime hooks v0.12.0`, все 22 хука `status=ok(0)`; в `vise.log` —
  `plugin directory load complete: loaded=2, failed=0` (проверено по строке из `prior/vise.log` run 56).
- **Программа (наша станция `station=0xec536d31`):**
  - `weighted_list	station=0xec536d31` → **`prog_entries=1`** (у стокового шаблона было `6` — это главный маркер,
    что применилась наша class-31), **`list_count=1`**, в квадратных скобках **только `[... cat=0x2be42a81 ...]`**;
    **0 строк** `weighted_list` на `0xec536d31` с `0xf2e0deb8` или `list_count>1`.
  - `program_select	station=0xec536d31	... out_cat=0x2be42a81	out_cat_cls=28` — **100 % строк** (ни одной
    `out_cat=0xf2e0deb8`, `0x949f37d0`, `0x68dcf72c`, `0xaca2a0c4` или `out_cat=0` по нашей станции).
  - `track_select	station=0xec536d31	cat=0x2be42a81` — 100 % строк; `stream_setup type=1` на нашей станции —
    только треки с `d350=196.3410` (`budu`) или `d350=138.5130` (`rayskiye`); **0 строк** с `d350=73.5660`
    (новости из run 56) или другой стоковой длительностью на нашей деке.
  - `category_avail	station=0xec536d31	... cat_hash=0xf2e0deb8 ... ret=1` — **может присутствовать**:
    это глобальная стоковая доступность из `manager+0x860`, мы её не меняли. Сама по себе строка `ret=1`
    НЕ провал, если `weighted_list`/`program_select` её не выбирают.
- **Банк и провайдер `rayskiye` (ключевое отличие от run 56):**
  - `probe.log` `bankmap_key: ray key=0x5ad782c9 found ... size=4768224 loaded=4768224` (не `notfound`).
  - `bankmap_key: new key=0x4309e344 found ... size=6754800 loaded=6754800` — по-прежнему `found`.
  - Когда играет `rayskiye`: `leafwatch	ours` на деке — **`role=parent`**, **`d350=138.5130`**,
    **`q1c0=0x...137f`** (low32 = `0x137f` = 4991; у `budu` было `q1c0=0x10000000000137e`), `p340` слот
    провайдера **не пустой**; строки **`ours bundle ... p188=138513 p1c0=0x137f`** (в run 56 таких не было вообще).
  - Когда играет `budu`: `role=parent`, `d350=196.3410`, `q1c0` low32 `0x137e`, `ours bundle ... p188=196341 p1c0=0x137e`.
  - `hooks.log` `voice_start` / `duration` с `total=13297216` (ret `138.513...`) и `total=18848696` (ret `196.341...`).
  - A1 (256k): 0 `vta8_len` в `decseek`, `stop_branch=pass` доминирует; A2: окна `r1_before=2` закрываются `2→1`.
- **Слух (главный критерий):**
  - Звучат **только наши два трека** («Буду твоим пёсиком» ~3:16 и «Райские цветы» ~2:18) **один за другим по кругу**,
    без новостей, диджея, идентов и рекламы; оба **слышно** (не молчащая дека 138 с).
  - **Громкость наших треков субъективно одинакова по уровню со стоковым радио** (проверить переключением на Flash FM
    и обратно в машине без изменения настроек громкости игры).
  - Контрольная стоковая станция (Flash FM `0x89290E4E`) звучит нормально (проверка, что перенос AWC в `flash_fm.rpf`
    не задел стоковый банк).

## 4. Сценарий для владельца

1. Запустить игру через VODKA как обычно, сесть в машину, выбрать **POSHLAYA MOLLY**.
2. **Прослушать 8–12 минут** за запуск (при ~3:16 и ~2:18 это даёт 2–3 смены треков, чтобы услышать оба).
   Если первым идёт `budu` и после него сразу второй трек — дослушать второй хотя бы до середины.
3. Во время эфира **один раз переключиться на стоковый Flash FM** (минимум на 20–30 с): убедиться, что стоковая
   Flash FM играет и сравнить громкость с нашей (без кручения громкости радио/игры), затем вернуться на POSHLAYA MOLLY.
4. Отметить для отчёта (можно прямо одним сообщением агенту после закрытия):
   - слышно ли «Райские цветы» (да/нет; примерное время, когда включилось);
   - порядок и количество проигрываний обоих треков, были ли обрывы/тишина/повторное зависание на одном треке;
   - были ли новости/голос диджея/реклама (да/нет, примерное время);
   - громкость по сравнению со стоковой Flash FM (тише / так же / громче);
   - работает ли стоковая Flash FM после переключения.
5. Сделать **2 скриншота**: (1) стоковая Flash FM во время трека, (2) POSHLAYA MOLLY во время трека
   (для истории; отсутствие строки названия трека на (2) — ожидаемо из-за D26, не ошибка этого билда).
6. Закрыть игру штатно. Если нужен второй запуск (например, первый раз не выпали «Райские цветы») — повторить
   пункты 1–5 (**1–3 запуска всего**). После последнего закрытия написать агенту результат (агент сам выполнит
   `session.py finish --closed --id 111` и разбор логов в `work/session111/logs/`).

## 5. Fail-fast после первого запуска (команды агента, без новых запусков игры)

```powershell
Get-Item C:\unreal_project\VODKA\logs\konchelga-probe.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "version=0.41.0" | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "# konchelga runtime hooks v0.12.0" | Select-Object -First 2
$w = Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "`tweighted_list`tstation=0xec536d31"
"w_total=$($w.Count) prog_entries1=$(@($w | Where-Object Line -Match 'prog_entries=1').Count) with_news=$(@($w | Where-Object Line -Match '0xf2e0deb8|list_count=[2-9]').Count)"
$p = Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "`tprogram_select`tstation=0xec536d31"
"p_total=$($p.Count) out_music=$(@($p | Where-Object Line -Match 'out_cat=0x2be42a81').Count)"
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "bankmap_key: (ray|new) " | Select-Object -Last 4
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "p1c0=0x137f|p188=138513" | Select-Object -First 5
```

**Критерии технического PASS (проба/хуки/слой валидны):** свежие логи; `vise.log` показывает загрузку 2 хуков;
хуки 22/22 `status=ok(0)` и `v0.12.0`; `version=0.41.0`; `w_total > 0` и `prog_entries1 == w_total` (или 100 %
строк `weighted_list` нашей станции после старта радио с `prog_entries=1`); `with_news == 0`; `p_total > 0` и
`out_music == p_total`; `bankmap_key: ray ... found ... size=4768224 loaded=4768224`; крашей игры нет.

**Если `mod list` → не `0.43.0`, `audio.rpf` sha ≠ `eed785b7…f3187` или в логе `version≠0.41.0`** — развёрнут
не тот слой/проба: стоп, выводы о v0.43.0 не делать (`INVALID`), переустановить через `session.py prepare`.

## 6. Решающая таблица run57

| Наблюдение (слух + логи) | Вывод и следующий шаг |
|---|---|
| Слышны оба трека по кругу, новостей/вставок 0, громкость как у стока; `weighted_list prog_entries=1 list_count=1` только `0x2be42a81`, `program_select` 100 % `0x2be42a81`, `ray` bankmap found, у `rayskiye` `bundle p1c0=0x137f p188=138513` и `leafwatch role=parent q1c0=...137f d350=138.5130` | **v0.43.0 закрывает D70 (программа), D71 (2-й трек) и громкость (запуском).** Остаётся отдельная задача D26 (название трека в UI → v0.45.0) и опционально финальная очистка хвостов |
| `rayskiye` слышно, но новости/вставки всё равно есть | `weighted_list` покажет, откуда пришла другая категория: если `prog_entries>1` — движок не взял наш `cls16+0x18` (проверить путь `category_select` / активную программу через `category_select` лог); если `prog_entries=1`, но `list_count>1` — внутри class-31 есть второй subref/ветка (проверить read-back и разбор `weighted_list` asm). Не трогать звук — зафиксировать точные строки |
| Новостей 0, но «Райские цветы» снова **не слышно** (молчащая дека 138.5 с), при этом `ray` bankmap `found` и `p1c0=0x137f` / `p188=138513` есть | Упаковка и банк заработали, провайдер/волна созданы, но тишина внутри потока: смотреть `decseek` (`len_ok`, `seek0`, `ring_free`, `stop_branch`), `cache` для `song=4991`, `handle` `state/v/w` и `v_writer` по `rayskiye` — это уже транспорт декодера/провайдера, а не метаданные или RPF-путь |
| «Райские цветы» не слышно и `ray` bankmap `notfound` / нет `bundle` | Строка `BankSizes 0x5AD782C9` не загрузилась в runtime-карту или имя контейнера в leaf/table1 не совпало с ожиданием загрузчика: проверить `vicerpf cat` строки `BankSizes` в установленном RPF и сопоставление имени table1 (`Core.RadioStation.flash_fm\rayskiye_tsvety`) с поиском AWC внутри `flash_fm.rpf` |
| Слышны оба трека, но `rayskiye` громче/тише `budu` или оба заметно отличаются от стока на слух при `−10.3 LUFS` в замере | Движок применяет свой gain/ducking на конкретный класс/банк или стрим: замерить реальный уровень в логе (gain-поля деки/`out00`/`f88` на `d350=196.3410` vs `138.5130`) и скорректировать целевой LUFS под стоковую цепочку усиления |
| Наша станция **молчит полностью**, хотя `weighted_list prog_entries=1`, `track_select` идёт | Сравнить с патологией «одиночного списка» (как v0.24): проверить, создаётся ли class-208 и есть ли `track_select entries>=1` + `stream_setup type=3`. В этом случае запасной вариант — 2 музыкальные записи в class-31 или оставить в class-16 не-музыкальные пары, но с перехватом только на уровне нашего class-30 default (не трогая глобальную доступность). Откат за 1 команду (ниже) |
| Слышны новости **только при включении/переключении станции**, дальше только наши треки | Возможен кэш предыдущего выбора (`category_select` override slot `param_1+0x368` или уже идущий поток при переключении): сверить время эфира news с моментом переключения на нашу станцию. Отдельно классифицировать — не путать со штатным выбором из `weighted_list` |
| Сломанная инструментация (`version≠0.41.0`, хуков `<22` `ok(0)`, нет `vise loaded`, молчит и стоковый Flash FM) | `INVALID`: выводы по моду не делаются; вернуть слой/хуки (`prepare` либо `finish`), проверить VISE |

Калибровка прежняя: `state=5 ≠ звук`; эталон — слышимый сток; молчащий стоковый контроль или битые хуки → `INVALID`.

## 7. Обратимость

- Завершить прогон (диагностика выключится, логи переедут в `work/session111/logs/`, loader останется активным):
  `python mods\konchelga_radio\tools\session.py finish --closed --id 111` (игра должна быть закрыта).
- **Откат ровно на состояние перед прогоном 57 (проверенный прогоном 56 v0.42.0, `budu` играет):**
  ```powershell
  python mods\konchelga_radio\tools\session.py prepare --closed --id <следующий_NN> `
    --staging work\session110\staging-v0.42.0 `
    --probe work\probe\konchelga_probe_v0.40.0.dll
  ```
  Слой v0.42.0 сохранён целиком в `work\session110\staging-v0.42.0`, проба v0.40.0 —
  `work\probe\konchelga_probe_v0.40.0.dll` (проверено, файл на месте), архив v0.42.0 ассетов
  (до нормировки громкости) — `work\session110\backup_audio_v0420\`.
- Бинарники, которые были в VODKA до `prepare` сессии 111 (loader `vicerpf_mods.dll`, disabled проба/хуки,
  `xinput1_4.dll`), лежат в `work\session111\backup\` (+ `SHA256SUMS.txt`). Старые логи run 56 перенесены в
  `work\session111\prior\` (и полный разбор run 56 уже лежит в `evidence/run56/ANALYSIS.md`).
