# Konchelga Radio — POSHLAYA MOLLY (нативный мод)

Мод добавляет **новую радиостанцию** POSHLAYA MOLLY (внутреннее имя `konchelga_fm`, хеш станции
`0xEC536D31`) в радиоколесо GTA VI, не заменяя стоковые станции. Только нативный путь: объекты
audio-config (`music_common`/`sounds_common`), наш AWC-пак, метки в локалях, иконка в `ttdb_ui.ttpf`,
запись в `radiostationmetadata.zmt`. Внешние плееры и WASAPI не используются.

## Статус (честно)

| Что | Состояние |
|---|---|
| Регистрация в радиоколесе (142 станции), имя POSHLAYA MOLLY, иконка | **Проверено запуском** |
| **Наш трек «Буду твоим пёсиком» звучит нативно и доигрывает до конца (196.341 с), повторяется** | **Проверено запуском** (прогон 55: 3 проигрывания подряд, без обрывов; v0.41.0, D67) |
| Второй трек «Райские цветы» (rayskiye): в TL (`98220`), AWC внутри `flash_fm.rpf`, банк загружен в память, выбирается планировщиком — **пока не звучал из-за `ext_rel` (D72)**; правка собрана в **v0.44.0 (READY к прогону 58)** | **Проверено запуском (run 57):** `bankmap_key: ray found size=loaded=4768224`, `track_select` 191 раз, 367 `stream_setup`, но `kill(2)` за ~15 мс и `p1c0=0x137f` = 0 строк. Причина — 3 смещения полей (`0x922EBA`, `0x922ECB`, `0x922ECF`) не попали в `ext_rel` `sounds_common` → сырой индекс `198194` не релокирован в store 1, падает на bounds check store 0 (`112077`). В v0.44.0 добавлены ровно эти 3 offset — ждёт прогона 58 |
| Название трека в UI | **Не отображается:** заголовок идёт от `trackid`/RTT-ключа → таблица названий (D26), наш `0x3EB` — заглушка; RE-задача (v0.45.0) |
| AWC-формат: наши AWC звучат нативно (подмена стокового банка Flash FM, прогон 4) | **Проверено запуском** |
| Планировщик, class-32 (type=1), class-208 (голос), state-машина, kill(7) | **Проверено запуском** (прогоны 13–24) |
| Стоковый entry 1 «2 PHONES» звучит на нашей станции (в т.ч. мировой звук) | **Проверено запуском** (прогоны 24, 27–31, 34 зап. 1) |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → good_4_u) | **Проверено запуском** (прогон 27) |
| **Наша цепочка entry 0** (свой class-8 → sref 198193 → leaf `0x3A80D69F` → наш банк `0x4309E344`) | **Полное звучание без обрывов проверено запуском** (run 55 — на 128k, run 56 и **run 57 — на 256k** CBR 640 Б): 4 полных проигрывания по ~196.38–196.41 с `state=5`, штатные `kill(7)` по EOF, 0 `vta8_len`. (Исторические обрывы 1–15 с прогонов 37–54 объяснялись гейтом размера пакета D65/D67 — снят перекодированием CBR) |
| Причина обрыва (сессия 108; **A1 снят в run 55**) | **A1 = D65 (подтверждено запуском, `run54/ANALYSIS.md` §2), data-рычаг применён (D67):** наш декодер вставал на гейте размера пакета `FUN_144e64710` — `stop_branch=vta8_len`, `seek0=762 > 640`, `len_ok=0`; страницы с первым пакетом ≤ 640 Б (`seek0=73/68`) проходят (`space`/`pass`), кольцо наполняется (`fill` до 9954); у стока `seek0 max=320`. **Слой v0.41.0:** оба трека перекодированы в Opus CBR 128k/20 мс (320 Б/пакет, 0 > 640), AWC пересобраны (`budu_tvoim_pesikom.awc` 3 379 664 Б `965e0d93…2161a`, `rayskiye_tsvety.awc` 2 384 336 Б `a4c9e447…2751e`), BankSizes `0x4309e344` size/loaded `4325856 → 3379664`, `AWC_DEFECT.md`; ожидание — `decseek len_ok=1`, полный трек. **A2 = D66 (подтверждено запуском + код, §3):** штатный путь `4→5` работает (все 17 наших переходов после `v_writer r1 1→0`); intermittent-залипание в `state=4` при релизе `r1_before=2` на свежем слоте с сентинелем `w=0x7fff, v=0` (зап.2 `h=0x00c3` @76422, зап.3 `h=0x0115` @86344); источник лишней ссылки открыт |
| Откат v0.35.0 после краша v0.36.0 | **Проверено запуском:** 1 запуск ~3 мин, контроль 2 PHONES с валидным провайдером; наш дек state 5 с пустым провайдером (прогон 35). Краш v0.36.0 (D45) больше не воспроизводится |
| **run 54 (CLOSED, VALID, сессия 108)** — dbg-TL1 + хуки **v0.12.0** + проба **v0.40.0** | **3 запуска, слух ~5 с / ~3 с / тишина + перебивка на 25 с; 22/22 `ok(0)` ×3, крашей нет.** A1 = D65 (`stop_branch=vta8_len`, `seek0=762`, `len_ok=0`; сток max 320; зап.3 — пробел покрытия бридж-кольца), A2 = D66 (17/17 `4→5` штатно после `v_writer r1 1→0`; залипание `state=4` при `r1_before=2`). Логи — [`evidence/run54/logs/`](evidence/run54/logs/), разбор — [`evidence/run54/ANALYSIS.md`](evidence/run54/ANALYSIS.md), наблюдение — [`evidence/run54/RUN54_OBSERVATION.md`](evidence/run54/RUN54_OBSERVATION.md). run 53 повтор (сессия 107) — **VALID**, ветки A1 (a)/(b)/(c) опровергнуты; run 52 повтор (сессия 105) — VALID, H-DECODE |
| **run 55 (CLOSED, VALID, сессия 109, 23.12.2026, 1 запуск ~7 мин 51 с)** — dbg-TL1-**v0.41.0** (`a37cadbf…52de`) + хуки v0.12.0 + проба v0.40.0 | **A1 снят data-рычагом D67 — трек впервые доигран до конца:** слух — трек с 1-й с (не с начала) ~2.5 мин → перебивка → полный трек с 0 до конца (196.341 с) → перебивка → третий круг (прерван на 74.4 с); 1 attach, 22/22 `ok(0)`, крашей нет; `decseek` 5525 — 0 `vta8_len`, `seek0 max=320`; `d170` 49.70→196.26 / 0.31→195.11 / 0.976→74.358. **A2 (D66)** не залип: 4 окна `r1_before=2` (4.4–5.6 с; `h=0x00be/0x0113/0x00cb/0x00f2`) закрыты записью `v_writer r1 1→0` → `gate_ok=1` → `4→5`. **Перебивки = стоковые категории программы** `0x002000b2`: `dj_banter` `q1c0=0xa1f` (2591, 6.869 с, cat `0x68dcf72c`) и `ident` `q1c0=0xa51` (2641, 10.693 с, cat `0xaca2a0c4`); 9 из 10 пар class-16 ведут на стоковые TL Flash FM; вес музыки 1.0 против 9.5 (`D68`). Пробел покрытия: наши 3 декодера не в `VOICE_WATCH` → 0 `decseek`/`ring` по ним, `cache` 459× `wave_not_found` | [`evidence/run55/ANALYSIS.md`](evidence/run55/ANALYSIS.md), [`run55/RUN55_OBSERVATION.md`](evidence/run55/RUN55_OBSERVATION.md), [`run55/logs/`](evidence/run55/logs/), [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md) |
| **run 56 (CLOSED, сессия 110, v0.42.0)** — `audio.rpf` `47685345…a6fe9` | budu звучит полностью на 256k CBR 640 Б (0 `vta8_len`, A1/A2 закрыты), но **news вышел в эфир** через default стокового class-30 `+8` (`11087`), а rayskiye оказался **в корне `audio.rpf`** (`e03bf3d2440c477d`, 104 записи против 103) вне банка (D71); громкость выше стока | [`evidence/run56/ANALYSIS.md`](evidence/run56/ANALYSIS.md), [`run56/logs/`](evidence/run56/logs/), [`run56/build-v0.42.0.json`](evidence/run56/build-v0.42.0.json) |
| **run 57 (CLOSED, VALID, сессия 111/112, 23.12.2026, 1 запуск 13 мин 18 с)** — слой **v0.43.0** (`audio.rpf` `eed785b7…f3187`), хуки v0.12.0 + проба v0.41.0 | **Громкость = сток на слух.** **Программа music-only победила на 100 % (D70 подтверждён):** наш `cls16+0x18` → новый class-30 `0xEB1CEDD0` (98224) → новый class-31 `0x08316417` (98223, 1 запись music 178 вес 1.0f) → 72/72 `category_select` и `program_select` = `0x2be42a81`, 81/81 `weighted_list` `prog_entries=1 list_count=1`; `category_avail` спрашивает только music; **0 news/рекламы/dj-вставок в эфире**. Budu — 4 полных проигрывания по 196.34 с (`kill(7)` EOF). **D71 подтверждён частично:** rayskiye AWC внутри `flash_fm.rpf` (`d72bb06613dfc763`), `packlist_rel.txt` = сток, банк в памяти (`0x5AD782C9` loaded=4768224), но **трек не звучит из-за D72** — 3 смещения полей его class-8 отсутствуют в `sounds_common` `ext_rel` (`0x922EBA`/`0x922ECB`/`0x922ECF`), сырой индекс `198194` уходит в store 0 вне диапазона (`112077`) → 363 `kill(2)` на NEXT, 0 `bundle p1c0=0x137f`. **Короткие перебивки — отдельный механизм `type=3` на `THIRD` (D73)**, минует `program_select`. Названия в UI нет (D26) | [`evidence/run57/ANALYSIS.md`](evidence/run57/ANALYSIS.md), [`run57/RUN57_OBSERVATION.md`](evidence/run57/RUN57_OBSERVATION.md), [`run57/summary.json`](evidence/run57/summary.json), [`run57/logs/`](evidence/run57/logs/), [`run57/RE/BREAKS_TYPE3.md`](evidence/run57/RE/BREAKS_TYPE3.md) |
| **run 58 (READY, сессия 112, 23.12.2026, игра не запускалась)** — чистый слой **v0.44.0** (`work/session112/staging-v0.44.0`, `audio.rpf` `4cca042e…f39efbc7`, 20 файлов манифеста) + хуки v0.12.0 + проба v0.41.0 | **Одна переменная относительно v0.43.0:** только `sounds_common` `ext_rel` дополнен 3 offset (`0x922EBA`, `0x922ECB`, `0x922ECF` для rayskiye, как у budu), `n_rel` 363165 → 363168 (+12 Б). Все гейты зелёные: пост-установочный read-back из `VODKA/mods/rpf/audio.rpf` `post_install_verify` **`ALL_PASS: true`**, `prerun_verify --profile v44` PASS (`sounds_ext_rel` 6/6) на staging и на извлечённых из установленного архива файлах, Python 193 теста 0 fail (тесты v0.43/v0.44 0 skip, утечка temp-папок исправлена), `mod check` 0 ошибок / 3 предупреждения, `session.py check` OK. Протокол владельца — 1 запуск 10–12 мин POSHLAYA MOLLY + ~30–60 с Flash FM под конец, `prepare` вручную не нужен | [`evidence/run58/PROTOCOL.md`](evidence/run58/PROTOCOL.md), [`run58/build-v0.44.0.json`](evidence/run58/build-v0.44.0.json), [`docs/RADIO_FULL_PICTURE.md` §13](../../docs/RADIO_FULL_PICTURE.md) |

Подробности — [`evidence/run58/PROTOCOL.md`](evidence/run58/PROTOCOL.md),
[`evidence/run57/ANALYSIS.md`](evidence/run57/ANALYSIS.md),
[`evidence/run57/RE/BREAKS_TYPE3.md`](evidence/run57/RE/BREAKS_TYPE3.md),
[`evidence/run55/PROTOCOL.md`](evidence/run55/PROTOCOL.md),
[`evidence/AWC_DEFECT.md`](evidence/AWC_DEFECT.md),
[`evidence/run54/ANALYSIS.md`](evidence/run54/ANALYSIS.md),
[`evidence/run54/PROTOCOL.md`](evidence/run54/PROTOCOL.md),
[`evidence/run54/RE/`](evidence/run54/RE/), [`evidence/run53/ANALYSIS.md`](evidence/run53/ANALYSIS.md),
[`evidence/run52/DBG_TL1.md`](evidence/run52/DBG_TL1.md),
[`evidence/run51/ANALYSIS.md`](evidence/run51/ANALYSIS.md),
[`evidence/run51/RE/`](evidence/run51/RE/), [`evidence/run50/ANALYSIS.md`](evidence/run50/ANALYSIS.md),
[`evidence/run50/RE/`](evidence/run50/RE/), [`evidence/run46/RE/BUNDLE_ANATOMY.md`](evidence/run46/RE/BUNDLE_ANATOMY.md),
[`evidence/run44/RE/`](evidence/run44/RE/), [`evidence/run44/ANALYSIS.md`](evidence/run44/ANALYSIS.md),
[`evidence/run35/CRASH.md`](evidence/run35/CRASH.md), [`evidence/run34/ANALYSIS.md`](evidence/run34/ANALYSIS.md)
и корневой [`PROJECT_STATE.md`](../../PROJECT_STATE.md), PLAN B — [`docs/PLAN_B_DECODER.md`](../../docs/PLAN_B_DECODER.md).

## После run 57 — что дальше (полная картина — [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md))

- **Прогон 58 (сейчас READY на установленном v0.44.0):** проверяем звучание второго трека после правки
  `ext_rel` (D72). Сценарий и критерии — [`evidence/run58/PROTOCOL.md`](evidence/run58/PROTOCOL.md).
- **D73 — короткие перебивки `type=3`:** отдельный механизм переходов на потоке `THIRD` (`track=MAIN`,
  `out20=NEXT`, `cat` класса 22 `0x16`), минует программу эфира. Сначала смотрим прогон 58 (поменяет ли
  поведение здоровый `NEXT`), затем офлайн-RE `cat` класса 22 и остаточных ссылок Flash FM в class-16
  (`+0x14`, `+0x1c`, `+0x20`, `+0x24`, `+0x28`, `+0x30`) — отдельной переменной, без hot-хуков и без
  зануления `cat` (fallback `[[global]+0x950]`). База RE: [`evidence/run57/RE/BREAKS_TYPE3.md`](evidence/run57/RE/BREAKS_TYPE3.md).
- **v0.45.0 — название трека в UI:** `trackid`/RTT-ключ → таблица названий (D26); наш `0x3EB` —
  заглушка; нужны скриншоты стока и нашей станции (можно из run 58 по желанию).
- Свои джинглы/перебивки (свои TL в категориях); вторая станция — список class-14 до 255, но UI
  колеса 25/25 (проверять рост); адаптер SIX Radio Editor 0.1.0 (`C://unreal_project//UI//arcane-style-radio-builder (2)`).
- A2 (D66) — при рецидиве RE `FUN_14007b2c0`/`FUN_14007b300`; покрытие `VOICE_WATCH` (кольцо бриджа 16 слотов).

## Цепочка звука (что известно)

```
TL 0x0F1BFFD1 row 98219 → ext[98219] (0x29C9079D, 4) → class-15 (наш)
  class-15 +0x0C → ext 98214 (0x852BF263, 2) → class-8 «Буду твоим пёсиком» (25 Б, 196341 мс)
    class-8 +0x15 = 198193 → sref[198193] = (0x3A80D69F, 2) → leaf (class-12, 21 Б)
      leaf +0x02 container = joaat("<pack>/<bank>")  (v0.33.0: 0xCD340973 konchelga_fm; v0.35.0: 0x4309E344 flash_fm)
      leaf +0x06 wave      = joaat("<bank>")          (0xD7082B91)
      leaf +0x0D/+0x11     = строки 177187/177188 → общие class-17 defs 0xB301223E / 0x20E07DFF
```

- Провайдер создаётся по `id` class-15: `0x4E66270(id)` → `{hash, offset, flags}` → `0x149E6E0` →
  `0x16BB6C0(offset, engine, desc)` → `0x45F6E0` (class-8 voice factory). При `station+0x61c == -1`
  `0x80EBB0` пропускает `0x245BA80` → state 5 без провайдера (тишина, часы 1:1, kill(7)).
- Runtime переписывает поля объектов `sounds_common`: `class-8 +0x15` и `leaf +0x0D/+0x11` →
  `0x100000|row` (store 1, строка row); `leaf.bank` → id (первый номер контейнерного ключа в `tail+4`, 0..4989) или `0xffffffff`.
  `row` — порядковый номер контейнерного ключа при первом появлении в списке релокаций `tail+4`
  (сток: 4990 ключей; `good4u=0x9de`, `2phones=0xfdf`; модель 9/9, прогоны 31–32). Это не store 0
  реестра (D41: store 0 — реестр schema 581). Реестр: 10 сторанов
  `0x764E3A0[i]` (`0x4DDB100`, создаёт `0x58BC4A0`), `0x4E66290`/`0x4E662D0` — доступ к строке
  (группы `0xF8`, `+0x94` count, `+0x98` 10-байтовые строки `{u32 hash; u32 off; u16 flags}`).
  Дописанные нами объекты (offset ≥ `0x922E6F`) переписываются только при наличии их смещений в
  хвостовых массивах релокаций (v0.33.0 добавила 4 записи; см. `tools/radio70.py`).
- `BankSizes` (schema 26, obj `0xdb84788c`, 5957 строк `{key,size,loaded,header,group,flag}`) грузится
  в runtime-карту (`0x1D28790`, корзина `0x190` Б, **8192 корзины** в игре);
  `0x8EADB0(key)` → `header`. В прогоне 31 наш ключ `0x4309e344` в карте найден (`handle 0x1b310`),
  но `leaf.bank` остался `0xffffffff`: `handle` — позиция в SwissTable, не id банка (D37).
- **Таблица контейнеров (прогон 34; формат — краш v0.36.0):** плотный массив `keys[4990]` (`id → ключ`,
  аллокация `0x4e00` = 8 + 4990×4, голова = `sig_first3`) + глобальная карта `(key → id)`; id 0..4989 —
  `sounds_common`, дальше другие ресурсы. `keys[i] = joaat(name_i)` по списку имён pre-index таблицы 1
  `sounds_common`: в памяти `[u32 len][u32 count][u32 offsets[count]][strings]` (`"core…"`), в файле блок
  закодирован. Наш ключ `0x4309e344` = `joaat("core.radiostation.flash_fm/budu_tvoim_pesikom")` — его
  имени в списке из 4990 стоковых имён нет (`keys[4990]=0`). Правка одного `count` (v0.36.0) → краш на
  старте (`0xC0000005` в `joaat`); нужны данные имени и кодек блока (`evidence/run35/CRASH.md`).
  **Важно:** наша станция — отдельная, не копия Flash FM; пакет `core.radiostation.flash_fm.rpf` в
  v0.35.0 — временный хост для нашего AWC, не финальная схема. Стоковые станции и их треки не меняем.

## Структура

- `tools/` — генератор и сборки (`native_author.py`, `make_awc.py`, `author_track_meta.py`,
  `scale_section_markers.py`, `build_v0360.py`, `build_v0370.py`, `build_v0380.py`, `build_v0400.py`,
  `build_v0410.py`, `build_v0420.py`, `build_v0430.py`, `build_v0440.py` (+ `loudness_measure.py`),
  `build_dbg_tl1.py`, `radio70.py`, `build_control.py`), гейты (`prerun_verify.py` с профилем `v44`, `stock_integrity.py`, `arity_check.py`,
  `sref_range_check.py`, `companion_census.py`, `check_owner_audio.py`, `chain_audit.py`,
  `chain_diff.py`), анализ прогонов (`radio72.py`…`radio81.py`, `audit71.py`, `audit_run26.py`,
  `timeline70.py`, `control71.py`), `session.py` (жизненный цикл прогона), `patches/` (патч vicerpf),
  тесты `test_*.py`. `radio78.py` — legacy (его внутренний `radio73.py` требует хуки v0.5.5 / один
  запуск и даёт `HOOKS_UNAVAILABLE`; долг, чинить отдельно).
- `vise/` — `konchelga_runtime_hooks.c` **v0.12.0** (22 read-only хуков: регистрация/категория/
  плейлист, `stream_pick`, `stream_setup`, kill/eval/duration/position, `kill_fields`/`idreg`,
  `release_eval v2` (watch по id/pool/slot/prov_ptr), `state_wr` на `0x11B0BC0`,
  `bundle_dtor` на `FUN_140018350` — caller + до 12 code-кандидатов из стека,
  `detour19 state_set` на `FUN_144de1600` — old/new state + caller RVA, `detour20 voice_start`
  на `FUN_14007fc70` → бридж `Local\KonchelgaVoiceBridge.v1`, и новый **`detour21 v_writer`** на
  `FUN_140035c50` (`0x35C50`, 4 арг., холодный путь) → бридж `Local\KonchelgaVWriterBridge.v1`;
  `.asi` `44783a5d…df3a`), `konchelga_c208_hook.c` (class-208), `build-runtime-hooks.cmd`, `sdk/`.
- `probe/` — `konchelga_stream_diag.rs` **v0.41.0** (read-only, **34/34** Rust-тестов; в `BANKMAP_KEYS`
  добавлен ключ `("ray", 0x5AD782C9)`, остальное как в v0.40.0; каждый
  `*_fields` парсит через `Mem`/`FakeMem`, синтетические тесты на все поля; гейт —
  `tools/probe_offset_audit.py`): станция/плейлист, дек/провайдер, store1/store2, карта `BankSizes`,
  `s4_gate`/`state_trace`/`trigger`/`readpath`, бандл, leaf-watch 220 мс (`parent/cont/leaf` +
  `slot16 s0..s3`), `wave`, `bitflip`, `wavevt`, негейтованные `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`,
  `d60..d62`, `voice`/`ring` (из бриджа `detour20`), `cache`/`decseek`/`handle` (v0.39.0: D61/D62
  fixed) и **новое в v0.40.0:** D63 deref (`dev/mgr/limit` в `handle` и `s4_gate`), `decseek`
  + `ring_cap/ring_fill/ring_free/blkq/free_xapu/len_ok/stop_branch`, `handle` + `vw_*`, строки
  `v_writer` (из бриджа `detour21`); установленная DLL v0.41.0 — `805f2ecb…513b` (v0.40.0 была
  `c7b3ec42…44ef`), подробности — [`probe/README.md`](probe/README.md).
- `evidence/` — индекс в [`evidence/README.md`](evidence/README.md): `run4`…`run58` (отчёты, JSON,
  протоколы, логи — у run 54/56/57 большие логи сжаты в `.log.gz` с `SHA256SUMS*.txt`), `AWC_DEFECT.md`,
  `session77/`, тематические `SESSION*.md`, `build-v*.json`.
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/icon-poshlaya-molly.png`).
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `konchelga.json` — конфиг станции и треков.

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # STATUS OK (сейчас v0.44.0 READY)
python mods\konchelga_radio\tools\session.py tests     # Python 193 теста 0 fail (skip только исторические из work/); Rust 34/34 отдельно
# гейт анти-INVALID перед новой пробой/prepare: синтетические тесты Rust + аудит offset'ов
python mods\konchelga_radio\tools\probe_offset_audit.py

# === ПРОГОН 58 (текущий): prepare НЕ НУЖЕН, v0.44.0 уже установлен ===
# Владелец запускает игру сам, играет по evidence/run58/PROTOCOL.md и закрывает игру.
# После закрытия игры это делает агент:
python mods\konchelga_radio\tools\session.py finish --closed --id 112

# === Шаблон для будущей новой сборки NN (только когда нужен новый слой/проба) ===
# python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> `
#   --staging work\session<NN>\staging-vX.Y.Z --probe work\probe\konchelga_probe_vX.Y.Z.dll
# python mods\konchelga_radio\tools\session.py finish --closed --id <NN>

# разбор логов (основной анализатор — radio81.py; radio80.py — скан памяти; radio78.py — legacy;
# --sounds/--banksizes брать из активного staging или read-only стока, а не удалённых стейджингов):
python mods\konchelga_radio\tools\radio81.py work\session112\logs --out work\session112\radio81.json

# в конце сессии (после finish и переноса нужного в evidence/): гигиена work/ — сначала DRY-RUN
# ВНИМАНИЕ: --keep пути указываются от корня репо ("work/..."). Для rollback-стейджинга используйте
# --keep work/session<prev>/staging-vX.Y.Z, а не --rollback (иначе сохранится вся папка session<prev>).
# В среде WorkBuddy --apply Python застревает на safe-delete shim (корзина возвращает большие файлы) —
# удалять проверенный список из dry-run через PowerShell .NET (см. docs/WORK_HYGIENE.md, факт сессии 112).
python tools\work_hygiene.py `
  --keep work\session<prev>\staging-vX.Y.Z `
  --keep work\probe\konchelga_probe_vX.Y.Z.dll `
  --keep-re --keep-vicerpf
python mods\konchelga_radio\tools\session.py check     # STATUS OK
```


`session.py` сам: бэкапит активные бинарники в `work/sessionNN/backup/`, ставит стейджинг
(`vicerpf mod install`), **включает загрузчик** (если он оказался `.disabled`), включает пробу и хуки,
уносит старые логи в `prior/`, пишет `session.json`; `finish` — снимает диагностику (в `.disabled`),
копирует логи в `work/sessionNN/logs/` и сверяет SHA слоя. Без `--closed` команды не выполняются.

`session.py prepare` плодит `backup/` в каждой сессии: пока текущая сессия в `READY`, её `backup/`
(`work/session112/backup/`) нужен `finish` — не удаляем. Рабочий набор `work/` после гигиены сессии 112
(`docs/WORK_HYGIENE.md` «Факт применения — сессия 112»):
`work/session112` (READY v0.44.0 + `staging-v0.44.0` + `backup/` + `gates/`), единственный rollback-слой
`work/session111/staging-v0.43.0` (без остальной папки `session111`), `work/session110/staging-v0.42.0`
(80.7 МБ — источник `PatchTests` для `test_build_v0430.py`), активная проба
`work/probe/konchelga_probe_v0.41.0.dll`, `work/vicerpf-src` (`vicerpf.exe` + исходники, без Cargo
`deps`/`build`) и `work/re` (RE-проект открытых задач D73/D26; скрипты Ghidra сохранены в git в
`evidence/run57/RE/ghidra_scripts/` и в `work/re/scripts/session111_v043/`). Дубль JDK `work/jdk` удалён
(внешний JDK 25 — `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2`). Исторические пути вроде `session92`,
`session102/backup`, `session104`, `session108`, `session109` в старых разделах ниже помечены как
удалённые гигиеной — не использовать их как живые команды.
Подробности и таблица keep/delete — [`docs/WORK_HYGIENE.md`](../../docs/WORK_HYGIENE.md).
Авто-prune внутри `session.py` пока не делаем, чтобы не рисковать жизненным циклом прогона.

Сборка пробы и хуков (для текущего прогона 58 пересборка не нужна — активны проба v0.41.0 и хуки v0.12.0):

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o work\probe\konchelga_probe_v0.41.0.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0410.exe
& work\probe\probe_tests_v0410.exe   # 34/34 (тестовый exe удалить после проверки гигиеной)
mods\konchelga_radio\vise\build-runtime-hooks.cmd
copy work\build\hooks\konchelga_runtime_hooks.asi C:\unreal_project\VODKA\plugins\
```


## Установленные версии и откат

- **Текущее состояние (сессия 112, 23.12.2026):** установлен чистый слой **v0.44.0**
  (`work/session112/staging-v0.44.0`, установленный `VODKA\mods\rpf\audio.rpf` SHA
  `4cca042e6e9a62c17716792a514170d53cb1c383e848087d09f7344fa39efbc7`, 20 файлов манифеста).
  `work/session112/session.json` → **`state=READY`**, `session.py check` → `STATUS: OK`, проба
  **v0.41.0** (`805f2ecb…513b`), хуки **v0.12.0** (`44783a5d…df3a`) и c208 (`68cb67ce…`) активны, VISE
  активен. **Прогон 58 готов — владельцу только запустить игру** (протокол
  [`evidence/run58/PROTOCOL.md`](evidence/run58/PROTOCOL.md)); после закрытия игры агент выполняет
  `finish --closed --id 112`.
- **Данные v0.44.0:** только `sounds_common` `ext_rel` +3 смещения (`0x922EBA`, `0x922ECB`, `0x922ECF` —
  D72, `n_rel` 363165 → 363168). Программа music-only class-30/31 через `cls16+0x18` (D70) и перенос AWC
  rayskiye внутрь `flash_fm.rpf` (`d72bb06613dfc763`, ключ `0x5AD782C9`, D71), громкость −10.3 LUFS
  и Opus CBR 256k/20 мс 640 Б — унаследованы от v0.43.0 и проверены в run 57 (кроме звука rayskiye).
  Отчёт сборки — [`evidence/run58/build-v0.44.0.json`](evidence/run58/build-v0.44.0.json), сборщик —
  `tools/build_v0440.py` (из `work/session111/staging-v0.43.0`).
- **Rollback на v0.43.0 (сохранён гигиеной специально под run 58):** стейджинг
  `work/session111/staging-v0.43.0` (`audio.rpf` `eed785b7…f3187`, 20 файлов; чистая music-only
  программа, играющий budu, стоковая громкость, но тихий rayskiye). Проба та же **v0.41.0**
  (`work\probe\konchelga_probe_v0.41.0.dll`). Откат делать только через `session.py` (при закрытой игре):
  ```powershell
  python mods\konchelga_radio\tools\session.py prepare --closed --id <следующий_NN> `
    --staging work\session111\staging-v0.43.0 `
    --probe work\probe\konchelga_probe_v0.41.0.dll
  ```
- **Удалённые гигиеной сессии 112 пути — больше не использовать в командах отката:** стейджинги и папки
  `work/session92/staging-v0.40.0`, `work/session104/*`, `work/session108/*`, `work/session109/backup/`,
  `work/session102/backup/`, `work/session110/backup_audio_v0410/`, `work/session110/backup_audio_v0420/`,
  старые DLL пробы `v0.40.0` в `work/probe/` и копия `work/jdk`. Внешний JDK 25 для Ghidra —
  `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2` (запуск `analyzeHeadless.bat` только с явным
  `$env:JAVA_HOME = "C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2"`, т.к. системная `JAVA_HOME` указывает на
  несуществующий каталог).
- **v0.36.0** (старый билд с `count` 4990 → 4991 без данных) — **крашил старт 6/6**
  (`0xC0000005` в `joaat`), не использовать (`evidence/run35/CRASH.md`, D45).
- Снять мод полностью: `work\vicerpf-src\target\release\vicerpf.exe mod uninstall "Konchelga FM native demo" --mods "C:/unreal_project/VODKA/mods" --layer vodka`,
  плагины из `VODKA\plugins` убрать в `VODKA\plugins\.disabled`, пробу — в `.disabled`.
- Резервы бинарников: рабочий `work\session112\backup\` живёт до `finish` текущей сессии; старые
  архивные `sessionNN/backup/` убраны гигиеной `work/` — рабочий механизм отката теперь через
  сохранённый стейджинг `work\session111\staging-v0.43.0` (правило «один rollback-staging»).

## Правила контента и прогонов

- Названия наших треков/станции — только латиница (ASCII): `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY`.
- Стоковые станции не трогаем; контроль в каждом прогоне — любой слышимый сток: entry 1 «2 PHONES»
  на нашей станции достаточно, Flash FM не обязателен (решение run51). В run52 (dbg-TL1) 2 PHONES
  убран из нашего TL, поэтому контроль — только стоковая станция (Flash FM). Молчащий контроль →
  прогон `INVALID (control failed)`, выводов о переменной нет.
- Гейты перед прогоном: `prerun_verify.py`, `stock_integrity.py`, `vicerpf mod check`,
  `vicerpf verify --deep` на собранном архиве, сверка SHA развёрнутого слоя.
- Хуки только read-only; никаких per-station per-tick detour'ов; новые detour'ы на функции >4 аргументов
  — только после проверки арности и 2-минутного stock-smoke.
- Менять одну переменную за раз; гипотезы, не подтверждённые запуском, не считать фактами.
