# Состояние проекта

Обновлено: 2026-12-21 (сессия 94: первый write-хук v0.6.0 — `f88=0` для нашей станции в
`stream_setup`; все гейты зелёные, `prepare --closed --id 94` → READY, прогон 43 ждёт владельца).
Это живой снимок «сейчас»; история по сессиям — в
[CHANGELOG.md](CHANGELOG.md), стены и реестр опровергнутого — в
[docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md).

**Сессия 94 (v0.6.0, прогон 43 READY):** в `detour8` (`stream_setup 0x11b0a90`) после возврата
оригинала для `OUR_STATION` (`0xec536d31`) в `obj+0x88` (`f88`) пишется `0.0` (SEH, лог `f88_fix`);
сток не затрагивается. Это первый write-хук; остальные 15 хуков read-only. Уточнение RE: `FUN_1415112e0`
= `out00 + d350 − f88`, поэтому предикат `state5_eval` (`d350 − f88 < elapsed + f88`) при `f88=0`
срабатывает только на EOF, как у эталона. Хуки v0.6.0 (`af71b115…90a518`), сборка `/W4 /WX` чистая;
гейты все зелёные (arity 16/16, prerun v37 PASS, stock_integrity PASS, chain_audit PASS, sref PASS,
mod check 0 ошибок, verify --deep 0 проблем, read-back слоя совпал, SYNC OK, кодек True/True,
129 Python + 12 Rust). `session.py prepare --closed --id 94` (слой v0.40.0 + проба v0.28.0) → **READY**,
`session.py check` STATUS OK; протокол — `evidence/run43/PROTOCOL.md`. Прогон 43: владелец сначала
делает stock-smoke (Flash FM + 2 PHONES), затем POSHLAYA MOLLY до 3–4 запусков.

**Сессия 91 (гигиена `work/`):** правило «`work/` не копится» введено в `README.md` (п. 7),
`AI_CONTEXT.md` (п. 11) и [`docs/WORK_HYGIENE.md`](docs/WORK_HYGIENE.md). Инструмент
`tools/work_hygiene.py` (dry-run → `--apply`) очистил `work/` до рабочего набора:
`session90` + `staging-v0.39.0`, rollback `session76` + `staging-v0.35.0`, проба
`konchelga_probe_v0.27.0.dll`, `re/`, `vicerpf-src/`. **Освобождено 31.34 GB** (86 записей);
повторный dry-run — 0 мёртвых записей, `session.py check` → `STATUS OK`. Свободно на C: ~192.7 GB.

**Сессия 92 (v0.40.0, прогон 41 READY):** по логам прогона 40 и read-back из
`VODKA\mods\rpf\audio.rpf` установленный AWC **не stale** (4325856 Б, `0398e53e…`), но в
`BankSizes` для `0x4309e344` записано `size=loaded=4325680` → движок не дочитывает 176 Б
секционных маркеров (`sect_count=0`). v0.40.0 = v0.39.0 + две u32 в строке BankSizes;
`tools/check_bank_sync.py` для budu **SYNC OK**, для `0x5ad782c9` строки нет (не выдумывалась).
Все гейты зелёные с оговорками в [run41/ANALYSIS.md](mods/konchelga_radio/evidence/run41/ANALYSIS.md).
Обычная установка (без `--prepacked`) → `READY`, мод 0.40.0, post-install `size=4325856`,
`session.py check` STATUS OK. Свободно ~192.5 ГБ; prepack-архивы удалены.
**Прогон 41 проведён и сессия закрыта:** 1 запуск ~6 мин, наш трек снова ~1 с → ~5–10 с тишины →
2 PHONES, реклама 3:40–5:30, краша нет. `session.py finish --closed --id 92` → CLOSED,
`archive_unchanged=true`, диагностика снята; логи в `evidence/run41/logs/` запушены.
Объективный гейт **пройден**: в логе `size=4325856`, у нашей деки `d350=196.3410` на тике 5
`sect_count=10`, `prov_ok=1` (`0x38ba`), на тике 6 фолбэк на сток `0x5e5c`. Причина обрыва
больше не в длине банка и не в пустой таблице секций; разбор — по новому ТЗ.

**Сессия 93 (триггер доказан, правка НЕ ставится до живого подтверждения):** в одной и той же
деке `0x2930F83E0` наш провайдер `0x38BA` (`f88=137.3651`, `kill position=175.6371`) против
эталона `0x5E5C` (`f88=0.0000`, keep до EOF 213.856) — единственное отличие перед `kill(7)`.
Ghidra 12.2 headless (JDK 25 установлен с разрешения владельца в `.jdks\jdk-25.0.5.1+2`)
показала: `FUN_1411b13e0` (0x11B13E0) перезаписывает `obj+0x88` из `setup+0x28` **после** RTT_=1
из `FUN_1411b0bd0` (0x11B0BD0); `position()` (0x51D3B90) = `(clock - out00) + f88`; предикат
`FUN_140b18a10(obj) - obj+0x80 < position()` в `state5_eval` (0x126F60) → `kill(7)` caller
`0x4FD405C`. Гипотеза разрыва секций **опровергнута** (у эталона разрыв 974 мс > нашего 894 мс).
Отчёт — `run42/trigger_re.md`, таймлайны — `run42/*_timeline.json`.
Сделана только **проба v0.28.0** (read-only строка `trigger`), слой v0.40.0 не менялся;
`prepare --closed --id 93` → `READY`, `session.py check` STATUS OK.
**Прогон 42 проведён, сессия 93 CLOSED:** 1 запуск ~2 мин, владелец слышал только 2 PHONES
с первой секунды до 1:50, нашей музыки не было, краша нет. **Живое подтверждение не получено:**
провайдера `0x38BA` в прогоне нет (наша entry не выбрана); на деке с нашим банком `f88=0.0000`,
`prov=0x1589d` держится 20 тиков в `state=4` без звука. По ТЗ правка v0.41.0 **не ставилась**;
логи в `evidence/run42/logs/` запушены. Цепочка RE остаётся доказанной офлайн, не подтверждённой в игре.

## Сейчас

- **Цель:** заставить POSHLAYA MOLLY (`0xEC536D31`) играть наши два трека («Буду твоим пёсиком»,
  «Райские цветы») через нативный аудиодвижок игры. Наша станция — отдельная (не копия Flash FM);
  стоковые станции не трогаем, рантайм-подмену PCM/внешние плееры не используем. Пакет
  `core.radiostation.flash_fm.rpf` в v0.35.0 — лишь временный хост для нашего AWC (не финальная схема);
  замена треков внутри стоковых станций — чужой подход и нам не нужна.
- **Прогон 35 (откат на v0.35.0 + проба v0.25.0 + хуки v0.5.5) — валиден по контролю, 1 запуск**
  ([run35/ANALYSIS.md](mods/konchelga_radio/evidence/run35/ANALYSIS.md), `run35/report.json`,
  `run35/scan.json`): владелец слышал ~2 мин тишины → джингл/перебивка → **2 PHONES**, слушал ~3 мин.
  В логах наш дек state 5 с пустым провайдером (147 сэмплов, `leaf.bank=0xffffffff`, модель `0x137e`),
  2 PHONES с валидным провайдером (`next_bank=0xfdf`, 116+31 сэмплов), ключ `0x4309e344` есть в карте
  `BankSizes` (`handle=111376=0x1b310`). Скан 12.886 ГиБ: `hits_sig=1, hits_new=2, hits_good4u=7,
  hits_2phones=7`; `keys_array_head` в `0x100200000+0x49400000`; в `keys[]` (id → ключ контейнеров)
  ровно 4990 стоковых ключей, нашего нет. Откат подтверждён: v0.36.0 крашил старт 6/6 (D45, `CRASH.md`).
- **Причина тишины нашей entry 0:** таблица контейнеров строится загрузчиком `0x1b4b3d0` как
  `keys[i] = joaat(name_i)` из **pre-index таблицы 1 `sounds_common`**: в памяти это
  `[u32 len][u32 count][u32 offsets[count]][strings]`, 4990 стоковых имён; имени нашего контейнера
  там нет. Сессия 86 подтвердила `work/session84/table1.decoded.bin` как **сырую форму именно этой
  таблицы**: `table1_check.py` → `identity_confirmed=true`, нормализация `slash` (`\`→`/`, регистр
  понижается загрузчиком) даёт **4990/4990** `joaat==keys`, `trailing_padding_bytes=2`. В сыром виде
  первое имя `core.script\Cooking`; good4u = `Core.RadioStation.flash_fm\good_4_u` (idx 2526),
  2phones = `Core.RadioStation.vcrr\2_phones` (idx 4063). Новое имя для v0.37.0 должно быть
  `Core.RadioStation.flash_fm\budu_tvoim_pesikom` (после нормализации `0x4309e344`). Сессия 87
  восстановила кодек statically: `FUN_145541720` (RVA `0x5541720`), 6-раундовый XTEA-like цепной
  transform, ключ `f261d3db06a8b9ba4f0ca7478070b780` из callback `0x14585f3f0` по hash `0xac9e7e35`
  (данные `0x1465f92a0`). Round-trip зелёный: `decode` → `7610ede6…680ec`, `encode` → `5b1cc610…53d2b`.
  Цель прежняя: `keys[4990]=0x4309e344` → `leaf.bank=0x137e` → провайдер.
- **Прогон 36 (сессия 84) закрыт и разобран — валиден по контролю** ([run36/ANALYSIS.md](mods/konchelga_radio/evidence/run36/ANALYSIS.md),
  `run36/report.json`, `run36/scan.json`): 1 запуск ~2 мин; владелец слышал 2 PHONES с первой секунды,
  на ~30 с джингл/перебивка и продолжение. `2phones` — 48 сэмплов, `next_bank=0xfdf`,
  `state5_f94_2_prov1=44`; наша entry 0 — 48 сэмплов, `next_bank=0xffffffff`, state 5, провайдер пуст.
  `archive_unchanged=true`, диагностика снята, загрузчик активен. Entry 1 выбран первым случайно;
  entry 0 могла не попасть в окно 2 мин — не дефект.
  **Проба v0.26.1 дала `names: not_found` на тиках 3/4/5**, `konchelga_names.bin` нет; но сессия 86
  опознала decoded-блок как таблицу контейнеров (`TABLE1.md`, `t1_report.json`), а сессия 87
  восстановила кодек и собрала v0.37.0 (`CODEC_RECOVERED.md`, `build-v0370.json`).
- **Прогон 37 выполнен (сессия 87 CLOSED):** v0.37.0 = v0.35.0 + 4991-е имя контейнера в
  pre-index table1 `sounds_common` (count 4991, `offset[4990]=230784`, payload 250796, len 250800;
  +52 Б вместо +50 из ТЗ — кодек поко Word'овый, добавлены 2 байта паддинга). Владелец слышал
  **наш трек ≈1 с с первой секунды**, затем тишину и 2 PHONES (~5 с), рекламу (~3:40–6:00) и
  полную тишину на ~6:00; закрыл игру на 7-й минуте. Логи: `keys[4990]=0x4309e344`,
  `leaf.bank=0x137e`, `ours_in_container_table=true`, verdict `CONTAINER_TABLE_HAS_OURS`,
  провайдер у нашей entry 0 создаётся (5 сэмплов `f94=2 && prov_ok=1` против 90 у 2 PHONES),
  краша нет, контроль 2 PHONES жив. Разбор — [run37/ANALYSIS.md](mods/konchelga_radio/evidence/run37/ANALYSIS.md).
  Гейты сборки и 126 тестов были зелёными; `archive_unchanged=true`, диагностика снята.
- **Сессия 88 / прогон 38 READY:** AWC перепроверен (`AWC_OK=true`, `parse_back` + `check_owner_audio`
  зелёные, маркеры/seek по ТЗ) — гипотеза «AWC отдаёт только начало» закрыта. Из логов прогона 37
  извлечён таймлайн: у нашего трека `f88=[obj+0x88]` = **155.8955 с** на первом setup и
  **101.5598 с** на втором, у 2 PHONES `0.0000`; H1 подтверждена, H3 опровергнута (`duration=196.341`
  = AWC), H2 не подтверждена. Одна правка: `RTT_` entry value **0 → 1** для двух наших треков
  (`tools/author_track_meta.py`, `tools/build_v0380.py`), чтобы setup явно писал `+0x88 ≈ 0.001 с`.
  v0.38.0 = v0.37.0 + 2 байта в music; sounds/кодек/контейнер/AWC/duration/cue-grid не тронуты.
  Гейты все зелёные, 129 тестов OK, `session.py check` STATUS OK; протокол —
  [run38/PROTOCOL.md](mods/konchelga_radio/evidence/run38/PROTOCOL.md). Прогон 38 проведён и
  разобран в сессии 89.
- **Прогон 38 проведён владельцем (21.12.2026):** v0.38.0, наш трек опознан как «Буду твоим пёсиком»,
  снова слышен ровно ~1 с с первой секунды; затем ~5 с тишины, 2 PHONES, реклама 3:40–4:00,
  полная тишина 4:00–5:00, закрыл игру на 5-й минуте. Владелец предполагает, что трек играется
  не с начала и не с конца — это его догадка, не проверенный факт. Слышимая длительность не
  изменилась относительно прогона 37. Сырой отчёт —
  [run38/RUN38_OBSERVATION.md](mods/konchelga_radio/evidence/run38/RUN38_OBSERVATION.md).
- **Сессия 89 / разбор прогона 38:** телеметрия из `work/session89/logs` (`VODKA`, read-only копии)
  дала `f88 = 19.8490 / 35.8034 с` — правка RTT_ **не дала ≈0.001**; позиция нашего трека
  36.2407 → 75.9634 с (48 тиков), `kill(7)` на 75.9634 с, а не на EOF `d350=196.3410`;
  `prov_ok=1` — **2 тика** против 89 у 2 PHONES. **H1 как причина обрыва опровергнута,
  H3 опровергнута, H2 (дата-путь) подтверждена.** Отчёты —
  [run38/POSITION38.md](mods/konchelga_radio/evidence/run38/POSITION38.md),
  [run38/READPATH.md](mods/konchelga_radio/evidence/run38/READPATH.md).
- **Сессия 89 / подготовка прогона 39:** три отсутствующих у наших AWC маркера
  (`0x3a423fe8`, `0x74e06fac`, `0x08dba0f8`) прочитаны в коде как section/cue-маркеры
  (парсер `0x18718e0`, таблица `deck+0xb0`), но прямого гейта «нет секции → kill» не найдено —
  добавлять маркеры вслепую нельзя. Сделана **только проба v0.27.0** (read-only логирование
  `readpath`/`readpath_sect`: `f80/f88/d350`, `sect_count/sect_ptr`, `{start,end,type}`, `p358/p368`);
  слой v0.38.0 не тронут. Все гейты зелёные (129 тестов, кодек round-trip, mod check 0 ошибок,
  verify --deep 0 проблем, SHA слоя `f084dfbb…130f`), `session.py check` STATUS OK,
  `work/session89/session.json` = READY. Протокол —
  [run39/PROTOCOL.md](mods/konchelga_radio/evidence/run39/PROTOCOL.md).
- **Прогон 39 проведён владельцем (21.12.2026):** три запуска, **ни в одном не было слышно
  нашего трека ни одной секунды**. В третьем запуске с первой секунды шёл 2 PHONES (~35 с),
  затем диджейская перебивка и тишина; владелец слушал ~2 мин и закрыл игру. В логах ровно
  3 attach-маркера пробы и 3 заголовка хуков, записаны 338 строк `readpath` и 638
  `readpath_sect`. `session.py finish --closed --id 89` → CLOSED, `archive_unchanged=true`,
  диагностика снята, загрузчик активен; логи (run39 + run38/prior) запушены в
  `evidence/run3{8,9}/logs/`. Наблюдение —
  [run39/RUN39_OBSERVATION.md](mods/konchelga_radio/evidence/run39/RUN39_OBSERVATION.md).
- **Сессия 90 / причина найдена:** по логам 39 локально подтверждено — наша дека
  (`d350=196.3410`, 157 тиков) имеет `sect_count=0`, `sect_ptr=0x0`, `f88=0.0000`; контроль
  (`d350=213.9910`, 63 тика) — `sect_count=10`, `sect_cap=13`. То есть главная причина —
  пустая таблица секций из-за отсутствующих маркеров. RE снял рецепт: `0xda8f5f53`→kind4,
  `0x3a423fe8`→kind3, `0x74e06fac`→kind2, `0xc801d6c`→kind1, `0x5d40b28d`→kind5,
  `0x08dba0f8` пропускается, `0xe89ae78c` уходит в beat-массив; kind6 — sentinel на `d350`.
  Разбор — [run39/SECT39.md](mods/konchelga_radio/evidence/run39/SECT39.md) и
  [run38/READPATH.md](mods/konchelga_radio/evidence/run38/READPATH.md).
- **Сессия 90 / v0.39.0 READY:** одна переменная — секционные маркеры в обоих AWC
  (11 на трек, масштабированы с стокового `2_phones.awc`, всего 21 маркер); кодек/контейнер/
  имя/duration/RTT=1/sounds не тронуты. Новый AWC: budu `4325856` Б SHA `0398e53e…fe9481`,
  rayskiye `2879952` Б SHA `a6fec84e…5b723cf`. Гейты все зелёные (129 тестов, 12 Rust,
  кодек round-trip, mod check 0 ошибок, verify --deep 0 проблем, check_owner_audio green),
  `session.py check` STATUS OK; `work/session90/session.json` = READY. Протокол —
  [run40/PROTOCOL.md](mods/konchelga_radio/evidence/run40/PROTOCOL.md).
- **Прогон 40 проведён владельцем (21.12.2026):** v0.39.0, **один запуск**, наш трек снова
  звучал с первой секунды ровно ~1 с; затем ~5 с тишины, 2 PHONES, реклама 3:40–4:10 (~30 с),
  игра закрыта на ~4,5 мин. В логах 1 attach-маркер пробы и 1 заголовок хуков, 436 строк
  `readpath`. `session.py finish --closed --id 90` → CLOSED, `archive_unchanged=true`,
  диагностика снята, загрузчик активен; логи запушены в `evidence/run40/logs/`. Наблюдение —
  [run40/RUN40_OBSERVATION.md](mods/konchelga_radio/evidence/run40/RUN40_OBSERVATION.md).
- **Последний разобранный прогон — 39 (причина подтверждена); прогон 40 проведён, но не разобран.**
  Предыдущие — 38 (H2 подтверждена), 37 (наш трек услышан), 36 и 35 (валидны по контролю).

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, 2 трека в списке | работает | v0.11–v0.24 |
| Наш AWC звучит нативно (подмена стокового банка Flash FM) | работает | прогон 4 |
| Стоковый контент на нашей станции: entry 1 (2 PHONES) слышен, state 5, kill(7), мировой звук | работает | прогоны 24, 27–31, 34 (запуск 1) |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → стоковый good_4_u) | работает | прогон 27 |
| Наша цепочка entry 0: state 5 (запуск 1 прогона 34, ~116 с) / state 1 (прогоны 31 зап. 2, 32, 33), провайдер пуст | не звучит | прогоны 28, 29, 31, 34 |
| Ключ `0x4309e344` в runtime-карте `BankSizes` | найден (handle `0x1b310`) | прогоны 31–34 |
| Модель `leaf.bank = первый номер ключа в tail+4` | 9/9 стоковых треков, 4 прогона | прогоны 31–34 |
| Store 0 реестра `0x764E3A0[0]` — таблица контейнеров | опровергнуто: реестр schema 581, ключей нет | прогон 32 |
| Массив строк `BankSizes` в памяти — таблица контейнеров | опровергнуто: строка 24 Б, индекс 2021 ≠ `leaf.bank 0x9de` | прогон 33 |
| Таблица контейнеров = `keys[4990]` + карта `(key→id)`; наш ключ отсутствует | найдено сканом 12 ГиБ | прогон 34 |
| v0.36.0: `count` pre-index таблицы 1 4990 → 4991 без данных | краш на старте 6/6 (`0xC0000005` в `joaat`), откат | попытка прогона 35, `run35/CRASH.md` |
| Откат v0.35.0 после краша v0.36.0; контроль 2 PHONES; наша entry 0 | **валиден по контролю**: 1 запуск (~3 мин, 2 PHONES с валидным провайдером); наш дек state 5, `leaf.bank=0xffffffff` (147 сэмплов) | прогон 35, `run35/ANALYSIS.md` |
| Ключ `0x4309e344` в таблице контейнеров (`keys[]`) | отсутствует (`keys[4990]=0`); таблица строится `joaat(имя)` из pre-index таблицы 1 `sounds_common` | прогоны 34–35 |
| Прогон 36: контроль 2 PHONES, наша entry 0, дамп имён | **валиден по контролю**: 2 PHONES 48 сэмплов `0xfdf` + валидный провайдер; наша entry 0 48 сэмплов `0xffffffff`, state 5, пустой провайдер; `names: not_found` | прогон 36, `run36/ANALYSIS.md` |
| Прогон 37: v0.37.0, 4991-е имя контейнера | **наш трек услышан ≈1 с**; `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, провайдер создаётся (5 сэмплов против 90 у 2 PHONES); потом тишина/фолбэк на 2 PHONES, реклама и тишина на ~6:00; CONTROL OK, краша нет | прогон 37, `run37/ANALYSIS.md` |
| Прогон 38: v0.38.0, RTT_ value 0→1 | **наш трек («Буду твоим пёсиком») снова слышен ровно ~1 с**; дальше ~5 с тишины, 2 PHONES, реклама 3:40–4:00, тишина 4:00–5:00; догадка владельца о нестандартной стартовой позиции не проверена | прогон 38, `run38/RUN38_OBSERVATION.md` |
| Разбор логов прогона 38 (офлайн) | `f88=19.8490/35.8034` (RTT-правка не сработала), позиция 36.24→75.96, `kill(7)` не на EOF; 2 provider-тика против 89 → H1/H3 опровергнуты, H2 подтверждена | прогон 38, `run38/POSITION38.md` |
| Прогон 39 (3 запуска) | **наш трек не звучал ни в одном запуске**; 3-й запуск: 2 PHONES с первой секунды ~35 с → диджейская перебивка → тишина; телеметрия не разобрана | прогон 39, `run39/RUN39_OBSERVATION.md`, `run39/logs/` |
| Прогон 40 (v0.39.0, секционные маркеры) | **наш трек снова ~1 с с первой секунды**, затем ~5 с тишины, 2 PHONES, реклама 3:40–4:10; телеметрия не разобрана | прогон 40, `run40/RUN40_OBSERVATION.md`, `run40/logs/` |
| Прогон 41 (v0.40.0, BankSizes 4325856) | **наш трек снова ~1 с**, затем ~5–10 с тишины, 2 PHONES, реклама 3:40–5:30, 1 запуск ~6 мин, краша нет. Объективный гейт пройден: `size=4325856`, у нашей деки `sect_count=10` (тик 5) и провайдер, на тике 6 фолбэк на сток; причина обрыва — не длина банка и не пустая таблица секций | прогон 41, `run41/RUN41_OBSERVATION.md`, `run41/ANALYSIS.md`, `run41/logs/` |

## Прочитано в коде и данных (офлайн, не проверено запуском)

- **Реестр id:** `0x764E3A0[i]` (i=0..9) — 10 сторанов (`0x4DDB100(idx)` → qword; создаёт `0x58BC4A0`).
  `0x4E66290(id)`: `id > 0xFFFFFFFD` → отказ; `bextr id, 0x414` → store = биты 20..23 (≤ 9);
  `0x4E662D0`: store `+0x60` u16 число групп, `+0x58` группы (шаг `0xF8`), группа `+0xF1` flag,
  `+0x94` count, `+0x98` массив строк по 10 Б `{u32 hash; u32 off; u16 flags}`; `test edx, 0x80000` —
  ветка «по флагам». id звука `0x217fa6` = store 2 row `0x17fa6`; `sref/defA/defB` `0x100000|row` = store 1.
- **Карта `BankSizes`:** строится `0x1D28790` из 5957 строк (schema 26, obj `0xdb84788c`, off `0x2a878`,
  class-27 блоб: 12 Б заголовок + строки `{key,size,loaded,0x800,group,flag}`); lookup `0x8EADB0(key)` →
  `header`. В runtime — 8192 корзины, записи `{key,size,loaded,header,group,flag}` (24 Б).
- **Pre-index таблицы `sounds_common` (v0.35.0):** `data_len=9580235`, таблицы с 9580243:
  table0 `[len=7772][count=592]` + 592 пары `(key,count)` (ключи 0..757, сумма 758) + 758 u32 (энтропия
  ~5.2); table1 с 9588019: `[len=250748][count=4990]` + блок 250744 Б; object index с 9838771.
  **Декодированный вид table1 (из кода `0x1b4b3d0` + краш-дампа):** `[u32 len][u32 count][u32 offsets[count]]
  [strings]` — `offsets[i]` относительно начала блока строк, строки NUL-terminated имена контейнеров
  (`"core…"`), `keys[i] = joaat(strings + offsets[i])` (аллокация `keys` = `count×4`, прогон 34: `0x4e00`).
  **В файле блок закодирован** (энтропия 7.999; не zlib/lzma/bz2, не XOR с коротким периодом, длина
  сохраняется; декодер в exe не найден). У `music_common` обе таблицы пустые (`[4][0]`).
  `native_author.py` их копирует без изменений.
- **Хвост `sounds_common` (schema 166, v0.35.0):** `tail+4` — 51814 смещений (поля `leaf.bank` +2,
  файловые offset = data+8; 4991 различный ключ, наш — #4990), `tail+207260` — 138581, таблица sref
  (198193 строки `(hash,type)`), `tail+2347136` — 363162 (sref/defA/defB). Релокация sref/defA/defB:
  `0x100000|row`; `leaf.bank`: ключ → id таблицы контейнеров или `0xffffffff`.
- **Таблица контейнеров (runtime, прогоны 34–35):** `keys[i] = joaat(name_i)` из pre-index таблицы 1
  `sounds_common` (`0x1b4b3d0`: `rcx = buffer + count*4 + offsets[i]; joaat(rcx)`); ключи идут в порядке
  списка имён (он же порядок первого появления ключей в `tail+4`, 9/9 = модель). За аллокацией `keys`
  (`0x4e00`) — аллокация `0xf0` с указателем на `.rdata` RVA `0x61ECDE0`. Карта `(key→id)` — чанки пар
  `{u32 key; u32 id}`; id глобальные (0..4989 — `sounds_common`, далее другие ресурсы).
  Строка `BankSizes` нашего ключа в памяти: `{0x803e392c, 1}` (в файле `{0x2df83b87, 2}`).
- **Краш v0.36.0 (RVA):** `0x4fc21f0` = `joaat(const char*)` (вызов из `0x1b4b3d0`, стек
  `0x58bc48a → 0x1bd3030 → 0x259fbc0 → 0x1b4b380 → 0x1b4b3d0`); при `count=4991` на `i=4990` смещение
  читается из строк (`"core"`=0x65726f63) → `joaat(0x10b0413bc+0x65726f63)` → AV.
- **Стоковый `sounds_common`:** 241999 объектов, 2289 цепочек `class-8 → sref → leaf(21 Б)`; 4990 различных
  ключей контейнеров в `tail+4`; из них 4793 есть в `BankSizes`, 198 — нет (класс-12/13 «волновые»
  контейнеры). Стоковый файл: `work/konchelga-native/base/config/sounds_common.dat166.rel`.
- **Конвенция имён:** контейнер = `joaat("<pack>/<bank>")` (lowercase, без `.awc`), wave =
  `joaat("<bank>")`, RPF-запись AWC: `joaat("<bank>.awc")` + `name64("<bank>.awc")`; cid AWC =
  `wave & 0x1FFFFFFF`.
- **Стриминг:** пул 16×2048 (`0xAB73AA0`, stride `0x8AD0`), таблица хендлов 768 (`mgr+0x608`,
  невалид `0x7FFF`), kill `0x127320` слот не освобождает; освобождение `0x245AE70`/`0x80EAC0`/`0x807B80`.
- **Маркеры AWC (сессия 89):** парсер `0x18718e0` (единственный caller — `state5_eval 0x1270f2`)
  превращает `0xc801d6c/0x74e06fac/0x3a423fe8/intro/trackid/outro` в 12-байтные секции
  `{start,end,type}` по `deck+0xb0` (счётчик `+0xac`, флаг готовности `+0x3a0`);
  `0x08dba0f8` пропускается. У стоковых банков 3–4 маркера `0x3a423fe8` с шагом ~62.95 с,
  у наших AWC всех трёх типов нет; прямого гейта «нет секции → kill» в коде не найдено.
  `kill(7)` = `state5_eval 0x126f60` → `0x4fd4184` (`edx=7`) → `0x127320`; возврат 1 бывает
  и на EOF (`0x127027`), и при отсутствии компаньонов `+0x340/+0x348` (`0x127168`).

## Гипотезы и открытые вопросы

- **H-TABLE1 (подтверждена прогонами 34–35, D45):** таблица контейнеров = `joaat(имя)` по списку имён
  pre-index таблицы 1 `sounds_common` (4990 стоковых имён; `keys[4990]=0`). Правка одного `count`
  невозможна (краш v0.36.0). Сессия 87 закрыла план: блок декодирован, добавлено 4991-е имя,
  закодировано обратно; **прогон 37 подтвердил запуском** `keys[4990]=0x4309e344` и
  `leaf.bank=0x137e`, наш трек впервые услышан. Гипотеза закрыта.
- **H-CODEX (закрыта сессией 87):** кодек блока pre-index таблицы 1 — 6-раундовый XTEA-like цепной
  transform `FUN_145541720` (RVA `0x5541720`), дельта `0x61c88647`, сумма `0xb54cda56`, ключ
  `f261d3db 06a8b9ba 4f0ca747 8070b780` из callback `0x14585f3f0` (hash `0xac9e7e35`).
  Known-plaintext « XOR-keystream» оказался побочным эффектом цепного transform, а не потоковым
  шифром. Round-trip зелёный, подробности — `run36/CODEC_RECOVERED.md`.
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **D44:** почему строка 5955 в массиве rows в памяти имеет `{0x803e392c, 1}` вместо файловых
  `{0x2df83b87, 2}` при файловых значениях в карте `BankSizes` — открыто.
- **Неизвестно:** кто и зачем переписывает group/kind
  строки в массиве rows; зачем в памяти две копии массива rows и сырые leaf-копии `sounds_common`;
  почему в запусках 2/3/5 прогона 34 2 PHONES не получил провайдера (в запуске 1 — получил); причина
  обработанных `first-chance` исключений `konchelga_runtime_hooks.asi+0x1d41d` (на игру не влияют).

## Артефакты и откат

- Стейджинги: `work/session92/staging-v0.40.0` (v0.40.0, audio SHA `4ba23743…`, **активен,
  прогон 41 READY**), `work/session90/staging-v0.39.0` (v0.39.0, audio SHA `588cb962…`,
  предыдущий), `work/session76/staging-v0.35.0` (v0.35.0, SHA `6ebe15a9…`, **единственный
  архивный rollback**). Старые стейджинги v0.33.0,
  v0.36.0 (`3d47319b…`, крашил старт 6/6 — не использовать), v0.37.0, v0.38.0 и все
  `konchelga-native/staging-*` удалены инструментом гигиены; при необходимости собираются
  заново из `tools/build_v0*.py`.
- Проба: `work/probe/konchelga_probe_v0.27.0.dll` (`8bd1f7a9…23bf9d9`, активна в прогонах 39–40;
  хэш совпадает с `session90/session.json`), исходник
  `mods/konchelga_radio/probe/konchelga_stream_diag.rs`. Остальные DLL, PDB и test-exe удалены
  гигиеной. Хуки v0.5.5 — `mods/konchelga_radio/vise/`, рабочий `backup/` — в `work/session90`.
- Хуки: `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` (**v0.6.0**, SHA `af71b115…90a518`,
  первый write-хук `f88_fix` для `0xec536d31`), `konchelga_c208_hook.c` (`68cb67ce…`), сборка
  `vise/build-runtime-hooks.cmd`. Бэкап v0.5.5 — `work/session94/rollback/`.
- Патченный `vicerpf`: `work/vicerpf-src/target/release/vicerpf.exe` (поддерживает `.patch.json` и
  сортировку TOC; исходник — `work/vicerpf-src`, патч — `mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch`).
- Откат данных: `python mods/konchelga_radio/tools/session.py prepare --closed --staging <staging> [--no-hooks]`;
  снятие мода полностью — `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods --layer vodka`.

## Окружение

- Игра: `C:\unreal_project\jeff_alpha_project` (GTA VI Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`; водка обновилась в ходе прогона 34:
  **0.9.0-rc.1** (build `a9189406079d-20261220213810`, была 0.8.1). Моды `VODKA\mods` (`vicerpf_mods.dll` v0.1.1,
  `konchelga_probe.dll`, `rpf\`), плагины `VODKA\plugins` (VISE v0.8.0; `.disabled` — выключенные).
- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC; ffmpeg `C:\ffmpeg\bin`.
- RE-инструменты: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), JDK 25 из
  `work/downloads/jdk25/`, проект `work/re/ghidra_projects/game87`, скрипты `work/re/scripts/*.java`.
  Копия exe для RE — `work/re/game_scarlett_master.exe` (игровая папка не трогалась).

## Следующий шаг

1. **Прогон 43 (READY, `work/session94/session.json`).** Владелец запускает игру: сначала
   stock-smoke (Flash FM ~1 мин + 2 PHONES), затем POSHLAYA MOLLY; если наша entry не выбралась
   (играет только 2 PHONES) — закрыть и повторить, до 3–4 запусков. Критерий: `f88_fix` только
   для `0xec536d31`, у нашей деки `f88=0.0000`, `state5_eval ret=0` десятки тиков, `kill(7)` на EOF
   (~196 с); наш трек звучит до конца ротации.
2. После закрытия игры: `session.py finish --closed --id 94`, разбор логов, `evidence/run43/`
   (`ANALYSIS.md`, `report.json`, `scan.json`, `logs/`), обновить STATE/CHANGELOG, коммит и пуш.
3. Если при `f88=0` и выбранной entry всё ещё ~1 с — гипотеза f88 неверна: успех не объявлять,
   вернуть на разбор (что ещё отличает нашу деку от эталона в state=5).
4. Новые detour'ы без arity-proof и stock-smoke не ставить. Гигиена `work/`: dry-run → `--apply`,
   `--keep work\session94`.
