# Прогон 56 · ПРОТОКОЛ (сессия 110, READY · v0.42.0: своя программа + 2-й трек + 256k)

> **Статус (23.12.2026):** подготовлен сессией 110; игра **не запускалась**, `prepare --id 110` выполнен
> (READY). **Переменные к run 55 (решение владельца — три data-правки одним слоем):**
> 1. **Своя программа эфира (D68):** class-16 `0xEC536D31` — все 19 слотов → наш TL (`98221`), все 10
>    пар категорий → `(music 178, music wrapper 10361)`; стоковые `dj_banter`/`ident`/`advert`/`news`
>    больше не доступны. Ожидание: в эфире только наши треки, вставок нет.
> 2. **Второй трек (D69):** `TL 0x0F1BFFD1` = `[98219 budu, 98220 rayskiye]` (стоковый 2 PHONES убран);
>    `sounds_common` table1 4991 → 4992 (`Core.RadioStation.konchelga_fm\rayskiye_tsvety`, ключ
>    `0x7CA79C8F`); `BankSizes 0x7CA79C8F` 2879776 → 4768224.
> 3. **Качество (CBR 256k):** оба AWC пересобраны из Opus CBR 256 кбит/с / 20 мс / 48 кГц стерео =
>    **640 Б payload** (гейт `FUN_144e64710`: `len < 0x281`, 640 проходит; слот XApu `0x280` = 640 Б):
>    budu 6 754 800 Б (13 блоков), rayskiye 4 768 224 Б (10 блоков); `BankSizes 0x4309E344`
>    3379664 → 6754800. `cid/ns/маркеры (21)/длительности (196341/138513 мс)` = v0.41.0.
>
> **Слой — чистый v0.42.0** (не dbg-TL1): `work/session110/staging-v0.42.0`, `audio.rpf`
> `47685345…a6fe9`, 22 файла; изменено ровно 6 файлов (music, sounds, BankSizes, оба AWC, манифест).
> Инструментация та же, что в run 55: хуки **v0.12.0** `44783a5d…df3a`, проба **v0.40.0**
> `c7b3ec42…44ef`. PLAN B отложен до прогона 100.

## 1. Что установлено

| Компонент | Значение |
|---|---|
| Мод | `Konchelga FM native demo` **0.42.0**, 21 файл; стейджинг `work/session110/staging-v0.42.0` (`audio.rpf` `47685345…a6fe9`), `session.py check` → **STATUS: OK**, **READY** (`work/session110/session.json`) |
| Music (`721304c4…`) | `80ec42d3…` → `f27bfa8a…`; 31 u32 в class-16/TL (67 байт): 12 слотов→`98221`, 9 пар→`(178,10361)`, TL row1 `9437→98220`; ext/reloc/объекты стока без изменений (599080 reloc, ext 98223) |
| Sounds (`eea904ba…`) | `b084d5e3…` → `5774b560…`; table1 4991→4992 (+52 Б, XTEA-like roundtrip PASS; имена 0..4990 не изменены; новое имя `0x7CA79C8F` = container листа `0x70AF47E1`) |
| BankSizes (`85428c98…`) | `0x4309E344` 3379664→**6754800**; `0x7CA79C8F` 2879776→**4768224** (size/loaded; 12 байт) |
| AWC (v0.42.0, 256k) | `budu_tvoim_pesikom.awc` **6 754 800 Б** `807850bf…b52e`; `rayskiye_tsvety.awc` **4 768 224 Б** `17cbfffc…134b`; 9818 / 6926 пакетов × **640 Б**, 0 > 640, страницы: 3273 / 2309 (первый пакет 640), 13 / 10 блоков; `ns` 18848696 / 13297216 |
| Гейты | Python **171 OK / 4 skip** (`test_build_v0420.py` +15); `prerun_verify.py --profile v42` → **PASS** (22/22 хука, `arity_errors=[]`; TL `[98219,98220]`, слоты 19/19 = `98221`, пары 10/10 = `(178,10361)`, `table1_count=4992`, `BankSizes` 6754800/4768224, `rayskiye_chain` sref 198194 → leaf `0x70AF47E1` → `0x7CA79C8F`/`0x08DE8DA2`, 138513 мс); `vicerpf mod check` → 21 файл, **0 ошибок** / 3 предупреждения; развёрнутые в `VODKA\mods\rpf\audio.rpf` байты обоих AWC (`vicerpf cat`, путь `…/audio.rpf/sfx/…`) = SHA новых ассетов (оба совпали); `probe_offset_audit.py` не требуется (проба не менялась); `session.py check` → STATUS OK |

## 2. Что ожидать в логах

- **Программа (наша станция `0xec536d31`):** `category_avail` — только музыка `0x2be42a81` = 1
  (остальные 4 категории = 0); `weighted_list` — `list_count=1`, только `0x2be42a81`;
  `program_select` — всегда `out_cat=0x2be42a81`; `track_select` `cat=0x2be42a81` `entries=2`
  (наш TL: 2 трека); **0 строк** `program_select`/`stream_setup` для `0x68dcf72c`, `0xaca2a0c4`,
  `0x949f37d0`, `0xf2e0deb8`; `stream_pick` type=1 только `cat=…8BA8` (музыка).
- **Второй трек:** `leafwatch ours` `role=parent` — `q1c0` низ = `0x137e` (4990, budu, `d350=196.3410`)
  и **`0x137f` (4991, rayskiye, `d350=138.5130`)**; волна rayskiye `c0+4=4991`,
  `c0+0xc=4`, `d0+0x10=13297216`, `d0+0x16=48000`, `d0+0x19=2`; `voice_start` хуков с
  `total=13297216` (rayskiye) и `total=18848696` (budu); `duration` хуков ret `138.5130` / `196.3410`.
- **256k:** пакеты 640 Б (гейт проходит); у наших декодеров `decseek` (если попадут в watch) —
  `len_ok=1`, `seek0=640`, 0 `vta8_len`. **Покрытие:** как и в run 55, наши деки могут не попасть
  в `VOICE_WATCH` (кольцо бриджа 16 слотов) → тогда `decseek`/`ring` по ним 0 строк, `cache` —
  `wave_not_found`; вывод — по `leafwatch`/`handle`/`duration`/`voice_start`/слуху.
- **A2 (D66):** без изменений — окно ~5 с при `r1_before=2`; следить за `handle` (`state=4` дольше
  ~6 с) и `v_writer`.
- **Слух (главный критерий):** звучат оба трека (≈3:16 и ≈2:18), идут один за другим **без
  перебивок/рекламы**; при закрытии — играть может любой из них.
- **Скриншоты (владелец):** 1) стоковое радио (например, Flash FM) во время проигрывания трека —
  референс, что показывает UI; 2) наша станция во время проигрывания — видно, что UI показывает
  сейчас (иконка/станция/название трека). Нужны для задачи «название трека в UI» (D26).

## 3. Сценарий для владельца

1. Запустить игру через VODKA как обычно, выбрать **POSHLAYA MOLLY**, слушать.
   **1–3 запуска**; в каждом: слушать 4–8 минут (2 трека + переход), отметить: какие треки и в каком
   порядке (по звуку), были ли перебивки/реклама/тишина/обрывы, доиграл ли каждый трек до конца,
   закрыть игру. По возможности сделать 2 скриншота (сток + наша станция во время трека).
2. После последнего закрытия: `session.py finish --closed --id 110`, затем разбор логов
   (`work/session110/logs/`) и `radio81.py`.

## 4. Fail-fast после запуска 1 (агент, без новых запусков)

```powershell
Get-Item C:\unreal_project\VODKA\logs\konchelga-probe.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "version=0.40.0" | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "# konchelga runtime hooks v0.12.0|status=ok\(0\)" | Select-Object -First 3
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tleafwatch\tours' | Select-String "role=parent" | Select-Object -First 3
```

**Критерии PASS (все обязательны):** логи свежие; `vise.log` `loaded=2`; хуки 22/22 `ok(0)` и
`v0.12.0`; `version=0.40.0`; в `hooks.log` есть `weighted_list station=0xec536d31` с `list_count=1`
(только `0x2be42a81`) и `tracklist_enum`/`track_select` с `entries=2`; в `probe.log` `leafwatch ours`
`role=parent` с `d350=196.3410` и/или `138.5130`; `handle` с `dev=`, `v_writer`-строки есть; крашей нет.

**Если `mod list` → не `0.42.0` или `audio.rpf sha` ≠ `47685345…a6fe9`** — развёрнут не тот слой: стоп,
переустановить (`session.py prepare … --id <NN>`), выводов о v0.42.0 не делать.

## 5. Решающая таблица run56

| Наблюдение (слух + логи) | Вывод |
|---|---|
| Оба трека звучат по кругу, вставок/рекламы нет; `weighted_list list_count=1` (только музыка), `program_select out_cat=0x2be42a81`, `leafwatch` `q1c0` 0x137e и 0x137f, `d350` 196.3410/138.5130 | **v0.42.0 работает целиком:** программа очищена (D68), 2-й трек в эфире (D69), 256k CBR звучит |
| Только budu по кругу (`q1c0` только 0x137e, `entries=2`), rayskiye не звучит | 2-й трек не разрешается (leaf.bank/table1/BankSizes): смотреть `leafwatch ours` (q1c0/wave), `cache`, `voice_start total=13297216`; вероятно `leaf.bank=0xffffffff` у rayskiye → проверить ids в `keys[]` (4991) — отдельный разбор |
| **Тишина**, но `weighted_list list_count=1`, `track_select`/`stream_setup` идут, `handle state=5 gate_ok=1`, `leafwatch` d170 растёт | «только музыка» ломает старый путь (как v0.24: `weighted_list=1` → нет второго type-1 w44=0 → class-208 не создаётся): откат на v0.42.1 — оставить 2 категории (music + одна фиктивная, обе → наш TL/wrapper), проверить |
| Перебивки/реклама остались (`weighted_list list_count>1`, `program_select` ≠ музыка, `dj_banter`/`ident` в эфире) | правка программы не сработала (пары/слоты не там или class-30 перекрывает): сверить `class-16` read-back, `category_avail`; откат к v0.41.0 |
| Звук прерывается как в run54 (`decseek stop_branch=vta8_len`, `seek0>640`) | 256k не прошёл гейт (маловероятно: 640<641) → сверить пакеты AWC, откат на 128k AWC (v0.41.0) |
| `handle`: `state=4` держится >6 с, `r1=1`, `w=0x7fff`, `v=0`, `gate_ok=0`, нет записи `v_writer r1 1→0` | A2 (D66) залип → RE `FUN_14007b2c0`/`0x7b300`; в отчёте отделить от программы/2-го трека |
| `version≠0.40.0`, нет `weighted_list`/`leafwatch ours`, 22/22 не все `ok(0)` | Инструментальный отказ → `INVALID`, переустановить слой/пробу |

Калибровка прежняя: `state 5 ≠ звук`; эталон — слышимый сток; молчащий контроль/сломанные хуки → `INVALID`.

## 6. Обратимость

- `session.py finish --closed --id 110`.
- Откат на проверенный v0.41.0 (dbg-TL1): `session.py prepare --closed --id <NN> --staging
  work\session108\staging-dbg-TL1-v0.41.0 --probe work\probe\konchelga_probe_v0.40.0.dll`.
- Бэкапы: бинарники — `work/session110/backup/`; ассеты v0.41.0 (128k AWC/opus) —
  `work/session110/backup_audio_v0410/`; staging v0.41.0 — `work/session108/staging-v0.41.0`
  (чистый) и `staging-dbg-TL1-v0.41.0`; rollback v0.40.0 — `work/session92/staging-v0.40.0`.
