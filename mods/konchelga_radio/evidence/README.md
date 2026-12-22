# Evidence index — Konchelga Radio

Здесь лежат отчёты, JSON-доказательства, протоколы и логи прогонов. История решений по сессиям —
[`../../../CHANGELOG.md`](../../../CHANGELOG.md), живой снимок — [`../../../PROJECT_STATE.md`](../../../PROJECT_STATE.md).
В выводах разделяем: **проверено запуском** / **прочитано в коде и данных** / **не доказано**.

## Прогоны

| Прогон | Версия / диагностика | Итог | Файлы |
|---|---|---|---|
| 4 | подмена AWC в стоковом банке Flash FM | наши AWC звучат нативно | `run4-analysis.json` |
| 5–7 | первые сборки станции | регистрация/UI/тишина | `run5-result.json` … `run7-result.json` |
| 8–14 | v0.18.0–v0.24.0 | TL, планировщик, class-32; инцидент 1 fps (13), устранён (14) | `run8/`…`run14/`, `run*-result.json` |
| 15–18 | v0.25.0 + хуки v0.4.x | class-208 создан (16), окно конца трека (17–18) | `run15/`…`run18/` |
| 19–22 | v0.25.0–v0.28.0 | state-машина; 22 — `INVALID (control failed)` | `run19/`…`run22/` |
| 23 | v0.29.0 + хуки v0.5.4 | `INVALID (instrumentation)` — хук `stream_ready` сломал поток | `run23/` |
| 24 | v0.28.0 + хуки v0.5.3 | **валиден**: сток и entry 1 (2 PHONES) звучат; entry 0 — kill(2) | `run24/` |
| 25 | v0.30.0 + хуки v0.5.5 | **валиден**: реестр id в порядке (D31), sref-строка не лечит (D32) | `run25/` |
| 26 | v0.31.0 (class-8 = good_4_u) | **валиден**: store1 покрывает наш offset (D33), провайдер снова пуст (D34); наши поля без релокаций | `run26/` |
| 27 | alias 0.32.0 → стоковый good_4_u | **валиден**: GOOD 4 U играл; наша class-15/ext-id исправны; тишина после 277 с = 2-записный TL | `run27/` |
| 28 | v0.33.0 + проба v0.20.1 + хуки v0.5.5 | entry 0: state 5, провайдер пуст (0/174 против 207/274); `leaf.bank=ffffffff` | `run28/ANALYSIS.md`, `run28/PROTOCOL.md`, `run28/` |
| 29 | v0.33.0 + проба v0.21.0 + хуки v0.5.5 | 62 среза state 5, `joint_valid=0`; sref/defA/defB переписаны, `leaf.bank=ffffffff` | `run29/ANALYSIS.md`, `run29/report.json` |
| 30 | v0.35.0 (AWC в Flash FM pack, ключ `0x4309e344`), без диагностики | владелец слышал только 2 PHONES; телеметрии нет; откат на v0.33.0 | `run30/REPORT.md`, `run30/summary.json` |
| 31 | v0.35.0 + проба v0.22.0 + хуки v0.5.5 | **валиден по контролю, 2 запуска (8 и 12 мин)**: ключ `0x4309e344` есть в runtime-карте `BankSizes` (8192 корзины, handle `0x1b310`), но `leaf.bank=ffffffff` (603 окна); схема id вскрыта — `(store 0 << 20) \| первый номер ключа в tail+4` (9/9), наш ожидаемый id `4990=0x137e` не присвоен; entry 0 выбирается (103/107 во 2-м запуске), провайдер пуст; слышен только 2 PHONES + стоковые перебивки/реклама | `run31/ANALYSIS.md`, `run31/report.json`, `run31/PROTOCOL.md` |
| 32 | v0.35.0 + проба v0.23.0 + хуки v0.5.5 | **валиден по контролю** (1 запуск ~1 мин, 2 PHONES): 10 сторанов реестра сняты; store 0 = реестр объектов schema 581 (112077 строк), 7 контейнерных ключей absent → D41; `BankSizes`-карта наш ключ видит, `leaf.bank=ffffffff` (59/59), модель 9/9; наш дек висит в state=1 | `run32/ANALYSIS.md`, `run32/report.json`, `run32/stores.json` |
| 33 | v0.35.0 + проба v0.24.0 + хуки v0.5.5 | **валиден по контролю** (1 запуск ~2 мин, 2 PHONES + перебивка): скан 4.29 ГиБ (лимит), нашёл массив строк `BankSizes` в памяти (D42) и две копии `sounds_common`; `hits_sig=0`, `hits_new=0` — крупные регионы кучи пропущены (лимит региона 128 МиБ); модель 9/9, `ours=ffffffff` (77/77) | `run33/ANALYSIS.md`, `run33/report.json` |
| 34 | v0.35.0 + проба v0.25.0 + хуки v0.5.5 | **валиден по контролю, 6 запусков (в разборе 1–3)**: в запуске 1 (отчёт владельца) наш дек state 5 с пустым провайдером ~116 с → `kill(7)` → перебивка → 2 PHONES с валидным провайдером 159.2→266 с; скан 12 ГиБ: **таблица контейнеров найдена** — `keys[4990]` (id → ключ) + глобальная карта `(key → id)`; наш ключ в неё не попал (`keys[4990]=0`, 4990 = `count` pre-index таблицы 1) → H-TABLE1 подтверждена как граница; D43/D44 | `run34/ANALYSIS.md`, `run34/report.json`, `run34/scan.json` |
| 35 (попытка) | v0.36.0 (`count` pre-index таблицы 1 4990 → 4991) | ❌ **краш на старте 6/6** (D45): `0xC0000005` в `joaat`; дамп вскрыл формат — таблица контейнеров = `joaat(имя)` из pre-index таблицы 1 `[count][offsets][strings]`; откат | `run35/CRASH.md` |
| 35 (откат) | v0.35.0 + проба v0.25.0 + хуки v0.5.5 | **валиден по контролю, 1 запуск (~3 мин, 2 PHONES + перебивка)**: откат стартует; `ours=0xffffffff` (147 сэмплов, модель 0x137e), 2 PHONES `0xfdf` (116+31), ключ `0x4309e344` в карте `BankSizes` (`handle 0x1b310`); скан 12.886 ГиБ: `hits_sig=1, hits_new=2, hits_good4u=7, hits_2phones=7`; наш дек state 5 с пустым провайдером | `run35/ANALYSIS.md`, `run35/report.json`, `run35/scan.json`, `run35/CRASH.md` |
| 36 | v0.35.0 + проба v0.26.1 + хуки v0.5.5 | **валиден по контролю, 1 запуск (~2 мин, 2 PHONES + перебивка на ~30 с)**: CONTROL OK; `2phones` 48 сэмплов `next_bank=0xfdf` (`state5_f94_2_prov1=44`), наша entry 0 — 48 сэмплов `next_bank=0xffffffff`, state 5, провайдер пуст; `archive_unchanged=true`. Проба дала `names: not_found`, но сессия 86 подтвердила `table1.decoded.bin` как сырую таблицу контейнеров (`slash` 4990/4990, padding 2) | `run36/ANALYSIS.md`, `run36/CODEC.md`, `run36/TABLE1.md`, `run36/report.json`, `run36/scan.json`, `run36/t1_report.json`, `run36/names_report.json`, `run36/codec_probe.json`, `run36/PROTOCOL.md` |
| 37 | v0.37.0 + проба v0.26.1 + хуки v0.5.5 | **Наш трек впервые услышан ≈1 с в начале**; `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, провайдер создаётся (5 сэмплов против 90 у 2 PHONES); дальше тишина → 2 PHONES → реклама (~3:40–6:00) → тишина. CONTAINER_TABLE_HAS_OURS, контроль жив, краша нет; обрыв звука разбирается отдельно | `run36/CODEC_RECOVERED.md`, `run37/ANALYSIS.md`, `run37/PROTOCOL.md`, `run37/report.json`, `run37/scan.json`, `build-v0370.json` |
| 38 | v0.38.0 + проба v0.26.1 + хуки v0.5.5 | Проведён владельцем: наш трек («Буду твоим пёсиком») снова слышен ровно ~1 с; затем ~5 с тишины, 2 PHONES, реклама 3:40–4:00, тишина 4:00–5:00. Разбор логов: `f88=19.8490/35.8034` (RTT-правка не дала ≈0.001), позиция 36.24→75.96, `kill` не на EOF, 2 provider-тика против 89; **H1/H3 опровергнуты, H2 подтверждена** | `run37/AWC.json`, `run37/POSITION.*`, `build-v0380.json`, `run38/PROTOCOL.md`, `run38/RUN38_OBSERVATION.md`, `run38/POSITION38.*`, `run38/READPATH.md`, `run38/marker_survey*.json` |
| 39 | v0.38.0 + проба v0.27.0 + хуки v0.5.5 | Проведён владельцем, **3 запуска**: ни в одном не слышно нашего трека; 3-й запуск — 2 PHONES с первой секунды ~35 с → диджейская перебивка → тишина. Разбор (сессия 90): наша дека `sect_count=0` (157 тиков), контроль `sect_count=10` (63 тика), `f88=0` — найдена главная причина | `run39/PROTOCOL.md`, `run39/RUN39_OBSERVATION.md`, `run39/SECT39.*`, `run39/logs/`, `run38/READPATH.md` |
| 40 | v0.39.0 + проба v0.27.0 + хуки v0.5.5 | Проведён владельцем, **1 запуск**: наш трек снова ~1 с с первой секунды, затем ~5 с тишины, 2 PHONES, реклама 3:40–4:10; закрыл на ~4,5 мин. Секционные маркеры не убрали обрыв на слух; телеметрия не разбирается — ждём ТЗ | `run40/PROTOCOL.md`, `run40/RUN40_OBSERVATION.md`, `run40/logs/`, `build-v0.39.0.json`, `budu_sections.json`, `rayskiye_sections.json`, `marker_survey.json`, `SECT39.json` |

| 41 | v0.40.0 + проба v0.27.0 + хуки v0.5.5 | Проведён владельцем, **1 запуск ~6 мин**: наш трек снова **~1 с**, затем ~5–10 с тишины, 2 PHONES; реклама 3:40–5:30; краша нет. Объективный гейт **пройден** — `size=4325856` дошёл до движка, у нашей деки `d350=196.3410` `sect_count=10` на тике 5 и провайдер `0x38ba`, но на тике 6 фолбэк на сток. Причина обрыва не в длине банка и не в пустой таблице секций; разбор — по новому ТЗ | `run41/PROTOCOL.md`, `run41/RUN41_OBSERVATION.md`, `run41/ANALYSIS.md`, `run41/report.json`, `run41/scan.json`, `run41/logs/`, `run41/bank_sync.json`, `build-v0.40.0.json` |

| 42 | v0.40.0 + проба v0.28.0 (диагностический) | Проведён владельцем, 1 запуск ~2 мин: **только 2 PHONES с первой секунды до 1:50, нашей музыки не было**, краша нет. **Живое подтверждение триггера НЕ получено** — провайдер `0x38BA` отсутствует (наша entry не выбрана); на деке с нашим банком `f88=0.0000`, `prov=0x1589d` держится 20 тиков в `state=4` без звука. Триггер остаётся доказанным только офлайн; правка v0.41.0 не ставилась | `run42/PROTOCOL.md`, `run42/RUN42_OBSERVATION.md`, `run42/trigger_re.md`, `run42/ours_timeline.json`, `run42/stock_timeline.json`, `run42/report.json`, `run42/scan.json`, `run42/logs/` |
| 43 | v0.40.0 + проба v0.28.0 + **хуки v0.6.0** (первый write-хук: `f88=0` для `0xec536d31` в `stream_setup`) | Проведён владельцем, 1 запуск ~6:39: 2 PHONES с первой секунды ~3 мин (215.2 с до EOF) → диджейская перебивка → тишина; Flash FM — порядок, краша нет. `f88_fix` 8 строк только для `0xec536d31` (105.8297→0, 31.6332→0). **Наша entry 0 не дошла до state=5 с провайдером:** попытка 1 — `state=5`, `f88=0`, `st61c=-1`, провайдера нет; попытка 2 — провайдер `0x37260` создан, дека застряла в `state=4` (тики 75–129). Наш трек не звучал; **успех не объявлен**; вывод сессии 93 о предикате f88 ревизован (`p348` пуст) | `run43/PROTOCOL.md`, `run43/RUN43_OBSERVATION.md`, `run43/ANALYSIS.md`, `run43/report.json`, `run43/scan.json`, `run43/logs/` |
| 44 | v0.40.0 + **хуки v0.7.0** (17 хуков, все read-only: `state5_delta` + `release_eval` на `0x4DDE700`; f88-write откачен — D46) + **проба v0.29.0** (`s4_gate`, `state_trace`) | **Проведён, 3 запуска, контроль валиден:** наш трек услышан ~10 с в 3-м запуске; A1 подтверждён (провайдер `0x3756` убит на 159.9175/196.341 с при уже нулевой таблице pool-слота), caller не пойман (`release_eval watch=0` во всех 5247 строках); A2 сужен (гейт `g1=1` у нас и у стока, причина во втором гейте/диспетчере). RE: `run44/RE/`; краша нет | `run44/PROTOCOL.md`, `run44/RE/`, `run44/RUN44_OBSERVATION.md`, `run44/ANALYSIS.md`, `run44/report.json`, `run44/scan.json`, `run44/logs/` |

| 45 | v0.40.0 + **хуки v0.8.0** (18/18 read-only: `release_eval v2` watch по `{id,pool,slot,prov_ptr}`, все `pool=5` без троттлинга; `state_wr` на `0x11B0BC0`) + **проба v0.30.0** (`prov_tick`) | **Проведён, 3 запуска, контроль валиден, краша нет.** Зап.3: наш трек ~5 с, тишина ~10 с, 2 PHONES. **Q1 caller доказан:** `release_eval v2` в 84 016 мс (за 15 мс до `kill(7)`) записал `caller=0x18370`, `watch=1`, `prov_ptr/deck` для `0x2bb8` (`pool=5,slot=0x33`); это деструктор `FUN_140018350` → `FUN_144dde700`. Q2 закрыт: 43/43 `4→5` с `caller=0x1272d8`. `prov_tick` не прочитал поля остатка/done, v0.41.0 не ставится | `run45/PROTOCOL.md`, `run45/RUN45_OBSERVATION.md`, `run45/ANALYSIS.md`, `run45/report.json`, `run45/logs/` |
| 46 | v0.40.0 (слой не менялся) + **хуки v0.9.0** (19/19 read-only: новый `bundle_dtor` на `FUN_140018350` — `caller` + до 12 code-кандидатов из стека) + **проба v0.31.0** (дамп бандла: `bundle`/`bundle_child`/`bundle_wave`/`bundle_raw` вместо `prov_tick`) | **Проведён, 3 запуска, контроль валиден, краша нет.** Зап.2/3: наш трек ~1 с, тишина ~9–12 с, 2 PHONES; зап.1: 2 PHONES до перебивки 2:15 (EOF), затем тишина — дека нашего трека застряла в `state=4` (рецидив A2). **Q1 закрыт:** `bundle_dtor` 334 события, caller `0x42e96a` 331/334 → `FUN_14042e750 → FUN_144dda430` (хвостовой `jmp` в `(*vtable+0x50)(p,1)`) при `(p+0xFE & 3)==3`; state 3 ставят `FUN_144ddab50`/`FUN_144de2690`. Наш провайдер удалён на 85.56/111.47 из 196.341 с (не EOF); звук пропал раньше (~64.3 с). H-BLOCK не подтверждается. v0.41.0 не ставится | `run46/PROTOCOL.md`, `run46/RUN46_OBSERVATION.md`, `run46/ANALYSIS.md`, `run46/RE/{BUNDLE_ANATOMY,RELEASE_CHAIN}.md`, `run46/report.json`, `run46/scan.json`, `run46/logs/` |
| 47 | v0.40.0 (слой не менялся) **без диагностики** (`vise.log` → `loaded=0`; сессия 98 собрала хуки v0.10.0 `detour19 state_set`, но не установила их; пробы v0.32.0 нет) | **Проведён, 3 запуска, контроль валиден, краша нет; невалиден для Q1/Q2/H-BLOCK.** Зап.1–2: 2 PHONES с 1-й секунды → перебивка ~2:30/~1:35 → тишина (рецидив A2); зап.3: наш трек **~10–15 с** → короткая тишина → 2 PHONES. Логи хуков/пробы за прогон 47 отсутствуют (файлы от 09:21 относятся к run46). После 3 запусков мод отключён, остальные сессии исключены по указанию владельца | `run47/PROTOCOL.md`, `run47/RUN47_OBSERVATION.md`, `run47/ANALYSIS.md`, `run47/report.json`, `run47/gates/`, `run47/logs/` |
| 48 | v0.40.0 (слой не менялся) + **проба v0.32.0** (leaf-watch 220 мс, `t_abs`, `slot16`, гейт тяжёлых дампов; 4/4 запуска, 0 разрывов >400 мс) + хуки v0.10.0 (`detour19 state_set`) **установлены, но НЕ загрузились** (VISE не стартовал: `xinput1_4.dll.off`, нет `hooks.log`) | **Проведён, 4 запуска, контроль валиден, краша нет.** Зап.2: наш трек 5 с → 10 с тишины → 2 PHONES; ни одно из 4 условий `FUN_140017050` не сработало, но замерли `u120=56993` и счётчик `slot16` на ~6.4 с после `f94=2` (за ~10 с до смерти провайдера); H-BLOCK не подтверждается (22.29 с до границы). Зап.1/3/4: A2 подтверждён (наша дека `state=4`, `u120=d20=d30=0` с рождения, `h21c`/`slot16` валидны, `4→5` нет). **Цель №1 (автор `state 3`) НЕ отвечена** — нет `state_set`. Новый парсер `tools/radio81.py` (+5 тестов) | `run48/PROTOCOL.md`, `run48/RUN48_OBSERVATION.md`, `run48/ANALYSIS.md`, `run48/report.json`, `run48/radio81.json`, `run48/scan.json`, `run48/logs/`, `run48/gates/` |
| 49 | Сессия 100 **READY**: v0.40.0 + хуки v0.10.0 (`1ad9caca…`, без изменений) + проба **v0.33.0** (`a3ae0312…`: `wave` в leafwatch, `slot16 s0..s3`) + VISE восстановлен и защищён в `session.py` | **Ждём прогонов владельца.** Гейты 20/20 arity + prerun v37 PASS, `check STATUS: OK` с `vise: active`. Форензика: владелец подтвердил, что выключал VISE вручную после run47 и включил обратно; SHA прокси = manifest. Офлайн-RE: 6 документов, caller-таблица `state 3`, `s1` как числитель `+0x120`, wave/A2-поля, ценз замираний (H-BLOCK опровергнута дважды) | `run49/PROTOCOL.md`, `run49/RE/*.md` |

## Тематические разборы (офлайн-RE и аудит)

| Файл | О чём |
|---|---|
| `run36/CODEC_RECOVERED.md` | сессия 87: XTEA-like кодек table1, ключ, RVA, round-trip SHA, сборка v0.37.0 |
| `run37/AWC.json`, `run37/POSITION.md` | сессия 88: проверка AWC и потиковый таймлайн `f88`/position, вердикт H1/H2/H3 |
| `run38/RUN38_OBSERVATION.md` | прогон 38: сырой отчёт владельца (наш трек ~1 с, отмечена догадка о позиции) |
| `run38/POSITION38.md`, `run38/POSITION38.json` | сессия 89: потиковый разбор логов прогона 38, вердикт H1/H2/H3 |
| `run38/READPATH.md`, `run38/marker_survey*.json` | сессия 89: xref маркеров, таблица секций `deck+0xb0`, kill/read-path, survey стоковых AWC |
| `run39/RUN39_OBSERVATION.md`, `run39/logs/`, `run38/logs/` | сырой отчёт владельца по прогону 39 и логи 39/38 (запушены по явной просьбе) |
| `run39/SECT39.md`, `run39/SECT39.json` | сессия 90: подтверждение причины — `sect_count=0` у нашей деки против 10 у контроля |
| `run40/PROTOCOL.md`, `build-v0.39.0.json`, `*_sections.json`, `marker_survey.json` | сессия 90: рецепт маркер→kind, сборка v0.39.0 и протокол прогона 40 |
| `run40/RUN40_OBSERVATION.md`, `run40/logs/` | сырой отчёт владельца по прогону 40 и логи (1 запуск, 436 строк `readpath`; разбор — по отдельному ТЗ) |
| `SESSION42_RESEARCH.md` | регистрация станций, категории, плейлисты (class-16/17) |
| `SESSION50_STATIC_RE.md` | ветки тика `0x2199c0`, гейт class-208 |
| `SESSION54_STATIC_NOTES.md`, `STATE_MACHINE_RE.md` | state-машина class-32 |
| `SESSION59_BANK_CHAIN.md`, `AWC_AUDIT.md` | адресация банков/AWC, конвенция хешей |
| `SESSION60_PROVIDER_RE.md`, `SESSION60_TYPE2_RE.md` | `0x80EBB0` ret 2; type-2 |
| `SESSION62_CHAIN_DIFF.md`, `SESSION64_CHAIN_FULL.md` | дифы цепочки против стока |
| `SESSION66_CHAIN_FULL.md`, `SESSION66_CHAIN_DIFF_GOOD4U.md`, `SESSION66_MUSIC_HEALTH.md`, `SESSION66_STREAM_RE.md` | полная цепочка class-8 → sref → leaf, стриминг, музыкальный health |
| `SESSION67_ID_VALIDATION.md`, `SESSION67_ROWID_RE.md` | `0x4E66270`/`0x149E6E0`, пространство номеров строк |
| `SESSION68_CLASS8_IDENTITY.md`, `SESSION68_COMPANIONS.md`, `SESSION68_PROVIDER_RE.md` | class-8 vs good_4_u, спутники (RTDJ/RTT/RTB), таблица отказов провайдера |
| `session77/REPORT.md`, `full.json`, `summary.json` | статическое сравнение контейнеров v0.33.0 → v0.35.0 (BankSizes, Flash, контроли) |

## JSON-артефакты сборок и аудитов

- Сборки: `build-v0250.json` … `build-v0330.json`, `build-v0320-alias.json`, `build-v0360.json`,
  `build-v0370.json`, `build-v0380.json`, `census-v0330.json`.
- Цепочка/банки: `awc-audit.json`, `bank-chain-audit.json`, `bank-group-test.json`, `chain-audit-v0280.json`,
  `companions.json`, `ours-chain.json`, `stock-chain-9437.json`, `stock-chain-good4u.json`,
  `class17-wave-def-reverse.json`, `sref-range-check.json`, `hook-arity-callsites.json`,
  `registry-decode.json`, `playlist-population-re.json`, `sref-name-hash-convention.json`,
  `station-graph-compare.json`, `substitution-result.json`, `substitution-tracks.json`,
  `schedule-linkage.json`, `track-meta-report.json`, `state5-observations.json`, `music-health-summary.json`.
- Гейты стока: `stock-integrity*.json`.
- Результаты прогонов: `run4-analysis.json`, `run5-result.json` … `run26-result.json`.

Сырые логи и извлечения в git не коммитятся (кроме явно перечисленных в `evidence/runN/`); рабочие
копии и бэкапы — в `work/sessionNN/`.
