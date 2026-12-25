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
| Второй и третий треки «Райские цветы» (rayskiye) и «Beamer Boy» (beamer_boy) на POSHLAYA MOLLY | **Проверено запуском (run 59 — rayskiye 138.5 с полностью; run 60 — все 3 трека и цикл `flags_byte=3` без `track_select`):** в run 60 `beamer` прозвучал с банком 4992 (`0x1380`), со 2-го трека строгий цикл `beamer → budu → rayskiye → beamer → budu`, `kill(2)=0`, перебивок 0. В **v0.47.0** (READY к run 61) станция №1 побайтно не менялась и добавлена **вторая станция MOBLAND** (`0x657C50D8`, 3 трека Starburster / The Foggy Dew / Lust For Life) |
| Название трека в UI | **Проверено запуском (run 59):** владелец видел «Буду твоим пёсиком» и «Райские цветы» + исполнитель `POSHLAYA MOLLY` (скриншоты `061953`, `062439`). HUD ищет `joaat(f"{trackid}S")` / `joaat(f"{trackid}A")` в **`trackid.zldbmt`** по `trackid` из RTT. В **v0.47.0** метки `trackid` 1715 ключей (13 локалей): станция №1 (1003/1005/1006, ключи в т.ч. `0xB417AB3E` «Beamer Boy» в `global`) + Mobland (`trackid` 1008/1010/1012 → `0x8B7D242C`/`0x09C2A04D`, `0x6D26F1BF`/`0xDDC652DC`, `0xB043F5B8`/`0x02B41A77` и заголовки в `global`); надпись станции `MOBLAND` (`0x657C50D8`) в `global` |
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
| **run 58 (CLOSED, VALID, сессия 112/113, 24.12.2026, 1 запуск ~9 мин 30 с без Flash FM)** — слой **v0.44.0** (`audio.rpf` `4cca042e…f39efbc7`) + хуки v0.12.0 + проба v0.41.0 | **Прогон валиден, повтор не нужен:** 22/22 `ok(0)`, проба v0.41.0, штатное закрытие без краша; часы владельца и логов синхронны < 1 с (`1:55`, `5:11`, `8:28` = окна `THIRD B state=5` `4.125/6.406/4.890 с`, закрытие `9:30` совпало). Громкость = сток, программа 100 % music. «Буду» играл 4 круга (первый с `pos=52.44 с`), хотя `track_select` выбрал rayskiye **75 раз против 4 budu**. Причины трёх проблем найдены полностью: **D72** — `ext_rel` починен, но `leaf.bank` (`0x922EC0`) не попал в **секцию 1** `sounds_common` → сырой ключ `0x5AD782C9` вместо ID `4991` (`0x137F`) → 137 `kill(2)`; **D73** — пары `(178, 10361)` → class-23 `0x27E7EF58` → class-3 `0x292FC1F6` → 6 стоковых диджейских джинглов Flash FM (длины `3341–6360 мс`); **D26** — `trackid` из RTT → `joaat("%dS"/"%dA")` ищется в **`trackid.zldbmt`**, а у обоих треков был `1003` без ключей в таблице | [`evidence/run58/ANALYSIS.md`](evidence/run58/ANALYSIS.md), [`run58/RUN58_OBSERVATION.md`](evidence/run58/RUN58_OBSERVATION.md), [`run58/summary.json`](evidence/run58/summary.json), [`run58/logs/`](evidence/run58/logs/) |
| **run 59 (CLOSED, VALID, сессия 113/115, 24.12.2026, 3 запуска по факту)** — слой **v0.45.0** (`work/session113/staging-v0.45.0`, `audio.rpf` `0916eca3…e97e9cd`, 33 файла манифеста) + хуки v0.12.0 + проба v0.41.0 | **Все три правки подтверждены [запуск]:** D72 — rayskiye прозвучал полностью 138.5 с в L3, `kill(2)` = 0; D73 — `type=3` с одним тихим `cat`, окна `state=5` нет, чистый переход budu → rayskiye; D26 — на HUD оба названия + `POSHLAYA MOLLY`. Программа 100 % music, 22/22 `ok(0)` ×3, VISE `loaded=2`. **Открыто (O1–O3, D76):** после здорового `kill(7)` новый поток не запрошен (123/43/25 с тишины) | [`evidence/run59/ANALYSIS.md`](evidence/run59/ANALYSIS.md), [`run59/summary.json`](evidence/run59/summary.json), [`run59/PROTOCOL.md`](evidence/run59/PROTOCOL.md) |
| **run 60 (CLOSED, VALID, сессия 116, 24.12.2026 вечером; 1 запуск ~15 мин 11 с)** — слой **v0.46.0** (`audio.rpf` `f5960d59…5cac6`, 34 файла манифеста) + хуки v0.12.0 (22/22 `ok(0)`) + проба v0.41.0 | **O1 закрыт вживую:** 3 трека в TL [budu 1003, rayskiye 1005, beamer_boy 1006], `flags_byte=3` → штатный цикл `0x245E880` (`list[(i+1)%3]`) без `track_select`. Все 3 трека звучат (`beamer` банк **4992 = `0x1380`** по `q1c0`), со 2-го трека строго `beamer → budu → rayskiye → beamer → budu` (след. `rayskiye`), `kill(7)` 10/10, `kill(2)=0`, `track_select` = 0, `weighted_list` 100 % музыка, 0 перебивок. **Аномалия старта:** трек №1 `beamer` сыграл 62.26 с и повторился полным 2-м (гонка перепланирования тюнинга `0x808300` / `0x807870` до коммита истории `0x1733E70`). Закрыто `finish --closed --id 116` (`archive_unchanged=true`), логи `.log.gz` с проверенными SHA в git | [`evidence/run60/ANALYSIS.md`](evidence/run60/ANALYSIS.md), [`run60/summary.json`](evidence/run60/summary.json), [`run60/logs/`](evidence/run60/logs/), [`docs/RADIO_FULL_PICTURE.md` §17](../../docs/RADIO_FULL_PICTURE.md) |
| **run 61 (CLOSED, VALID с оговорками, сессия 117/119, 25.12.2026; 1 запуск 15 мин 21.5 с)** — слой **v0.47.0** (`audio.rpf` `54db809d…3ef6`, 38 файлов манифеста) + хуки v0.12.0 (22/22 `ok(0)`) + проба v0.41.0 (1 attach) | **Колесо/UI 26/26 [запуск]:** `m_TotalStations` 142→**143**, `m_NumWheelStations` 23→**24**, `m_UIStations.m_Count`/`ui_cap` 25→**26/26**, `visible_stations` 23→**24**, `max_visible_wheel_pos` 24000→**25000**; `UI[24]` — PM, `UI[25]` — `MOBLAND` `0x657c50d8` иконка `0x9854bafe287adcc5`; скриншот владельца: колесо с MOBLAND и HUD «MOBLAND / STARBURSTER / FONTAINES D.C.». **PM:** 7 окон звучания (+5 тихих `type=3`), все 5 окон с `5->6` доиграны до EOF (`kill(7)` 10/10, `kill(2)`=0), `weighted_list` 9/9 музыка, `track_select`=0. **Гонка предвыбора жива:** 4 `repeat_of_started` из 9 `type=1` setup (39.078 rayskiye — слот заменён реинитом; 43.359 rayskiye→rayskiye; 402.406 budu→budu; 795.094 rayskiye→rayskiye запланирован), 3 `correct_next`, 2 `direct_start`. **MOBLAND:** 6 строк входа в 677.812 (`type=1`, `tracklist count=3`, программа `0x002000b2`/`0x2be42a81`), в эфире 112.235/117.25 с; её `state_wr`/`duration`/`position`/`kill`/банки — вне фильтров v0.12.0/v0.41.0 (банков `0x1381`–`0x1383` в `leafwatch` — 0) → цикл 3 треков логами не покрыт, 117 с < 264.8 с. Во время MOBLAND проба видит PM-деку `0x2930F83E0` в `state=5` (budu, `d170` 124.77→154.32) | [`evidence/run61/ANALYSIS.md`](evidence/run61/ANALYSIS.md), [`run61/summary.json`](evidence/run61/summary.json), [`run61/logs/`](evidence/run61/logs/), [`run61/scripts/run61_metrics.py`](evidence/run61/scripts/run61_metrics.py), [`docs/RADIO_FULL_PICTURE.md` §18](../../docs/RADIO_FULL_PICTURE.md) |

Подробности — [`evidence/run59/PROTOCOL.md`](evidence/run59/PROTOCOL.md),
[`evidence/run58/ANALYSIS.md`](evidence/run58/ANALYSIS.md),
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

## После run 61 — что дальше (полная картина — [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md) §17–§18)

- **Прогон 63 закрыт (`CLOSED VALID`, [`evidence/run63/ANALYSIS.md`](evidence/run63/ANALYSIS.md)): дубли побеждены.**
  Хуки v0.14.0 — 26/26 `ok(0)`, `# fix early_commit=1`; **11 `fix_commit`** (PM 6, MOB 5) — все с переездом головы
  кольца на стартовавший трек и предвыбором следующего по TL (`successor_ok 11/11`, дублей **0**); поздние вызовы
  `0x1733E70` с `p310=0` → no-op; `kill(7)` 10/10, `kill(2)`=0. Владелец: «Мы победили дубли. Картина выглядит
  идеальной» (MOB foggy → Lust For Life полный; PM rayskiye → Beamer Boy полный → «Буду твоим пёсиком»).
- **Прогон 62 закрыт (`CLOSED VALID`, [`evidence/run62/ANALYSIS.md`](evidence/run62/ANALYSIS.md)):** причина дублей
  доказана — `stream+0x3AB=0` (`0x245B170(cat)`, нашего `0x2BE42A81` в whitelist нет) → коммит `0x1733E70` только
  поздно (`caller=0x1270e6`), а предвыбор `0x245E880` читает старую голову кольца через 16–265 мс (10 дублей из 16
  окон: PM 7/9, MOB 3/7). Лечение — хуки v0.14.0 (`fc59bed2…116a`), отключается `KONCHELGA_NO_FIX=1`.
- **Прогон 61 закрыт (`CLOSED VALID` с оговорками, [`evidence/run61/ANALYSIS.md`](evidence/run61/ANALYSIS.md)):**
  колесо/UI 26/26, `MOBLAND` с именем и иконкой, `POSHLAYA MOLLY` — без перебивок и все треки до EOF; гонка
  предвыбора (лечится v0.14.0), `MOBLAND` в эфире 112–117 с (в run 62 — уже полные окна).
- **Сделано в сессии 120 — UI, ступень 2 и Electron-мост:** `tools/editor_build.py` (сборка слоя из N станций или
  бандла `six.radio.project/1`: AWC Opus 256k/20 мс −10.3 LUFS или оригинал, кэш AWC, `music_common`/
  `sounds_common`/`BankSizes`/ZMT, иконка 768×768 → 512×512 PNG, 13 локалей, гейты, установка в профили
  `vodka`/`custom` с бэкапом/откатом), адаптер `editor_adapter.py` расширен до ступени 2, мост
  `ui/six-radio-editor/{bridge-core.cjs,preload.cjs,desktop.cjs}`. Тесты: 309 OK (`skipped=56`), node 12/12;
  изолированный smoke install/upgrade/rollback/uninstall — PASS. См. `docs/EDITOR_ADAPTER.md`.
- **UI (сессия 123):** renderer подключён к `window.sixBridge` — вкладка **Release** (`src/Release.tsx`: цель
  VODKA/custom, Check/Build/Verify/Install/Rollback/Cancel, лог `six:event`, пины `trackid`, чекбокс «оригинал»),
  `projectBundle` (`six.radio.project/1`), модалки «Translations & loudness» (13 локалей) и «Icon from URL»
  (768×768 PNG). Проверено: tsc 0 ошибок, `npm run build` OK, node 12/12, бандл прогнан `editor_build.py plan
  --project` → `ok: true`; GUI-прогон Electron и реальные build/install из интерфейса — за владельцем; перевод
  старых русских подписей наброска на английский — следующий шаг UI.
- **UI (сессия 124):** `editor_library.json` (`six.radio.library/1`, базовый слой v0.47.0: POSHLAYA MOLLY
  `0xEC536D31`/`radio_konchelga_fm`/24000 и MOBLAND `0x657C50D8`/`radio_mobland`/25000, треки с `trackid`, иконки
  `assets/icons/icon-*.png`) + `tools/test_editor_library.py` (3 теста, сверка со staging v0.47.0); мост
  `bridge-core.cjs → library()` (канал `six:library`, read-only, без Python) → «Мои радиостанции» в редакторе
  (read-only «В игре · базовый слой»); два языка RU/EN; выделение трека + `Del` + «Вернуть»; «Собрать мод» → сразу
  Release (чекбоксы «В сборке», демо Chaos FM вне сборки по умолчанию, предупреждение о колесе 27+). Проверено:
  node 15/15, `session.py tests` 312 OK (skipped 56), Playwright-смоук Electron-окна (реальный `plan` 2 станций с
  пинами) и упакованного `win-unpacked` — PASS; portable EXE `release/SIX-Radio-Editor.exe` 82 682 701 Б, sha256
  `ef7b19cf…091d` (сессия 125: заменён форматом `release-dist/SIX RADIO EDITOR` + ZIP + NSIS Setup). Детали — `CHANGELOG.md` сессия 124, `ui/README.md`.
- **UI (сессия 125, 0.2.0 — самодостаточная раздача):** `scripts/prepare-runtime.mjs` упаковывает в `resources/runtime/`
  замыкание `editor_build.py` (20 модулей), базовый слой v0.47.0 и официальный **`vicerpf` v0.13.0** (SHA-256 пин + живой
  `SHA256SUMS`), больше не нужен репозиторий `SIX MOD MASTER` (`SIX_BASE_STAGING`, `SIX_VICERPF` и др. env-переопределения в
  `editor_adapter.py`/`editor_build.py`; `_canon_label_map` для имён лейблов в `.zldbmt` JSON нового `vicerpf`). Мастер
  первого запуска `CONNECT SIX RADIO EDITOR` (5 шагов, без `SIX MOD MASTER`, `setupDone` гейт, live-проверки введённых путей,
  нормализация `VODKA\mods` и `.exe`, кнопки «в 1 клик» Python+Pillow / ffmpeg / `vicerpf names build` и кнопка установки
  `vicerpf_mods.dll` через `vicerpf mod loader`); чистый профиль (`userData` в `<home>/profile`, без «Династии») и пустой
  «Редактор» без иконки/названия/плеера; безопасная очистка временных файлов в настройках. Проверено: node 27/27,
  `session.py tests` 313 OK, vicerpf v0.13.0 18 OK, NSIS install/uninstall `/S` rc=0, Playwright-смоук упакованного EXE
  `SMOKE_ALL_OK` (детали и SHA-256 — `CHANGELOG.md` сессия 125, `ui/README.md`). Игра и VODKA не менялись.
- **Потом:** свой отдельный `.rpf` пак вместо временного хоста `flash_fm.rpf`; правка базовых станций в редакторе
  (режим `replace` в сборщике); опциональная авто-ротация staging-сборок (ручная чистка уже есть); подпись кода (Authenticode);
  свои джинглы (по желанию); локализация строк названий под
  каждую локаль; покрытие `VOICE_WATCH` (проба v0.42.0 не знает ключ beamer `0xB1FA7D86` — его банк виден по
  `p1c0=0x1380`); A2 (D66) при рецидиве.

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
  `build_v0410.py`, `build_v0420.py`, `build_v0430.py`, `build_v0440.py` (+ `loudness_measure.py`), `build_v0450.py`,
  `build_dbg_tl1.py`, `radio70.py`, `build_control.py`), гейты (`prerun_verify.py` с профилями `v44`/`v45`, `stock_integrity.py`, `arity_check.py`,
  `sref_range_check.py`, `companion_census.py`, `check_owner_audio.py`, `chain_audit.py`,
  `chain_diff.py`), анализ прогонов (`radio72.py`…`radio81.py`, `audit71.py`, `audit_run26.py`,
  `timeline70.py`, `control71.py`), `session.py` (жизненный цикл прогона), `editor_adapter.py`
  (адаптер SIX Radio Editor `six.radio.source/1` и `six.radio.project/1`: `validate`/`plan`/`validate-project`/
  `plan-project`, ступени 1–2), `editor_build.py` (сборка слоя редактора, гейты, установка/откат),
  см. `docs/EDITOR_ADAPTER.md`, `patches/` (патч vicerpf),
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
- `evidence/` — индекс в [`evidence/README.md`](evidence/README.md): `run4`…`run59` (отчёты, JSON,
  протоколы, логи — у run 54/56/57/58 большие логи сжаты в `.log.gz` с `SHA256SUMS*.txt`), `AWC_DEFECT.md`,
  `session77/`, тематические `SESSION*.md`, `build-v*.json`.
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/icon-poshlaya-molly.png`).
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `konchelga.json` — конфиг станции и треков.

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # STATUS OK (сейчас v0.47.0 READY)
python mods\konchelga_radio\tools\session.py tests     # Python 271 тест OK (0 fail/error, skipped=56 исторические; нужен Python 3.10 с capstone); Rust 34/34 отдельно
# гейт анти-INVALID перед новой пробой/prepare: синтетические тесты Rust + аудит offset'ов
python mods\konchelga_radio\tools\probe_offset_audit.py

# === ПРОГОН 61 (текущий): prepare НЕ НУЖЕН, v0.47.0 уже установлен ===
# Владелец запускает игру сам, слушает ПО ФАКТУ (этапы A/B/C по evidence/run61/PROTOCOL.md, Flash FM не обязателен)
# и закрывает игру. После закрытия игры это делает агент:
python mods\konchelga_radio\tools\session.py finish --closed --id 117

# === Шаблон для будущей новой сборки NN (только когда нужен новый слой/проба) ===
# python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> `
#   --staging work\session<NN>\staging-vX.Y.Z --probe work\probe\konchelga_probe_vX.Y.Z.dll
# python mods\konchelga_radio\tools\session.py finish --closed --id <NN>

# разбор логов (основной анализатор — radio81.py; radio80.py — скан памяти; radio78.py — legacy;
# --sounds/--banksizes брать из активного staging или read-only стока, а не удалённых стейджингов):
python mods\konchelga_radio\tools\radio81.py work\session113\logs --out work\session113\radio81.json

# в конце сессии (после finish и переноса нужного в evidence/): гигиена work/ — сначала DRY-RUN
# ВНИМАНИЕ: --keep пути указываются от корня репо ПРЯМЫМИ слэшами ("work/..."), НЕ используйте --rollback
# для стейджинга внутри sessionNN (иначе сохранится вся папка sessionNN с backup/ и логами).
# В среде WorkBuddy --apply Python застревает на safe-delete shim (корзина возвращает большие файлы) —
# удалять проверенный список из dry-run через PowerShell .NET FileInfo.Delete()/DirectoryInfo.Delete($false)
# (короткими командами, лимит длины командной строки — см. docs/WORK_HYGIENE.md).
python tools\work_hygiene.py `
  --keep work/session117 `
  --keep work/session116 `
  --keep work/session113 `
  --keep work/probe/konchelga_probe_v0.41.0.dll `
  --keep-re --keep-vicerpf
python mods\konchelga_radio\tools\session.py check     # STATUS OK
```


`session.py` сам: бэкапит активные бинарники в `work/sessionNN/backup/`, ставит стейджинг
(`vicerpf mod install`), **включает загрузчик** (если он оказался `.disabled`), включает пробу и хуки,
уносит старые логи в `prior/`, пишет `session.json`; `finish` — снимает диагностику (в `.disabled`),
копирует логи в `work/sessionNN/logs/` и сверяет SHA слоя. Без `--closed` команды не выполняются.

`session.py prepare` плодит `backup/` в каждой сессии: пока текущая сессия в `READY`, её `backup/`
(`work/session117/backup/`) нужен `finish` — не удаляем. Рабочий набор `work/` после гигиены сессии 117:
`work/session117` (READY v0.47.0: `staging-v0.47.0` + `backup/` + `gates/` + `session.json` +
`verify_installed.py`), `work/session116` (`staging-v0.46.0` — **rollback-слой** на подтверждённый прогоном 60
слой и одновременно `SRC_STAGING` для `test_build_v0470.py`), `work/session113/staging-v0.45.0` (нужен
`SRC_STAGING` в `test_build_v0460.py`, чтобы тесты v0.46.0 шли без skip), активная проба
`work/probe/konchelga_probe_v0.41.0.dll`, `work/vicerpf-src` (`vicerpf.exe` + исходники, без Cargo `deps`/`build`)
и `work/re` (RE-проект и скрипты/выводы Ghidra; скрипты RE
run 57/116 сохранены в git в `evidence/run57/RE/ghidra_scripts/` и `evidence/re_session116/`). Удалённые
гигиеной стейджинги (`session110/staging-v0.42.0`, `session111/staging-v0.43.0`, `session112/staging-v0.44.0`,
`beamer_build`) и старые исторические пути вроде `session92`, `session108` в нижних разделах не использовать
как живые команды.
Подробности и таблица keep/delete — [`docs/WORK_HYGIENE.md`](../../docs/WORK_HYGIENE.md).
Авто-prune внутри `session.py` пока не делаем, чтобы не рисковать жизненным циклом прогона.

Сборка пробы и хуков (для текущего прогона 60 пересборка не нужна — активны проба v0.41.0 и хуки v0.12.0):

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o work\probe\konchelga_probe_v0.41.0.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0410.exe
& work\probe\probe_tests_v0410.exe   # 34/34 (тестовый exe удалить после проверки гигиеной)
mods\konchelga_radio\vise\build-runtime-hooks.cmd
copy work\build\hooks\konchelga_runtime_hooks.asi C:\unreal_project\VODKA\plugins\
```


## Установленные версии и откат

- **Текущее состояние (сессия 123, прогон 63 закрыт, 25.12.2026):** в VODKA установлен слой **v0.47.0** (не менялся;
  `VODKA\mods\rpf\audio.rpf` SHA `54db809d58289f27827703fdf94614de32644c40a80e5bb8a0a586efbf687ef6`, 38 файлов манифеста,
  состав — [`evidence/run61/PROTOCOL.md`](evidence/run61/PROTOCOL.md) §1: станция №1 `POSHLAYA MOLLY` `0xEC536D31` +
  станция №2 `MOBLAND` `0x657C50D8`, колесо 26/26). `work/session123/session.json` → **`state=CLOSED`**
  (`archive_unchanged=true`), прогон 63 — **`CLOSED VALID`**: хуки **v0.14.0** (`fc59bed2…116a`: 26 наблюдателей +
  **лечение дублей** — ранний коммит истории `0x1733E70` на входе `state5_eval` для наших 2 станций / `type==1` /
  `cat 0x2BE42A81`; отключается `KONCHELGA_NO_FIX=1`) отработали 11/11, дублей **0** — [`evidence/run63/ANALYSIS.md`](evidence/run63/ANALYSIS.md);
  диагностика после `finish` отключена (проба `work/probe/konchelga_probe_v0.42.0.dll`, хуки в `.disabled`), loader
  остаётся активным. Прежние данные (v0.46.0 и раньше) — ниже, исторические разделы.
- **Данные v0.47.0 (сессия 117; поверх v0.46.0, сток не тронут):** добавлена вторая станция **MOBLAND** (`0x657C50D8`,
  `WheelPosition=25000`, `class-16` клон с `flags_byte=3` и 19 слотами → TL `0x45E3F4FD`, 3 трека `Starburster` 1008 /
  `The Foggy Dew` 1010 / `Lust For Life (The Prodigy Remix)` 1012, банки 4993–4995 = `0x1381`–`0x1383`, 3 разных тега,
  иконка `9854bafe287adcc5`, метка `MOBLAND` в 13 локалях, `class-14` 143, ZMT 26); станция №1 и её TL побайтно = v0.46.0.
  Детали — [`evidence/run61/PROTOCOL.md`](evidence/run61/PROTOCOL.md), `evidence/run61/build-v0.47.0.json`.
- **Данные v0.46.0 (поверх v0.45.0; сток и стоковые станции не тронуты):**
  1. Третий трек **`beamer_boy`** (порядок TL 1 budu → 2 rayskiye → 3 beamer): class-15 `0x2852675A`, title
     `0xB417AB3E` «BEAMER BOY», RTT `0xC5EC0C89` `{1,1,1006}`, RTB `0x6CA04A1D`, class-8 `0x575808A4` + leaf
     `0x42B453EF` (container `0xB1FA7D86` → bank ID **4992 = 0x1380**), AWC 6 195 696 Б (CBR 256k 640 Б ×9006,
     180.094 с, −10.3 LUFS, MK_TRACKID 1006.0) в `flash_fm.rpf` (entry `25dfd3838644e746`, 172 записи),
     `BankSizes` строка 5957 (6 195 696 Б), table1 4993 (`Core.RadioStation.flash_fm\beamer_boy`), метки
     13 локалей 1709 (`1006S` `0x3A9C04A7` «Beamer Boy», `1006A` `0x479B9EAA` `POSHLAYA MOLLY`, global
     `0xB417AB3E`). `music_common` `f3ab51b2…0213` (+464 Б), `sounds_common` `21b40066…fc32` (+130 Б),
     `BankSizes` `8b720067…420c` (+24 Б).
  2. **`flags_byte 2→3`** в нашем `class-16` (`+0x184`): бит 1 — случайный первый трек при пустой истории
     (`0x1BE0D70`), бит 0 — последовательный `list[(i+1)%N]` (`0xF3D4F0` → `0x245E880`, без `track_select`).
  3. **Теги разведены:** class-7 `0x2EEBD017` (budu) / `0xE53E38CB` (rayskiye, ext 98213 перенаправлена) /
     `0x95E3B5A7` (beamer) — текст «POSHLAYA MOLLY» у всех, указатели разные.
  Отчёт сборки — [`evidence/run60/build-v0.46.0.json`](evidence/run60/build-v0.46.0.json), пост-установочный
  read-back — [`evidence/run60/post-install-verify.json`](evidence/run60/post-install-verify.json)
  (**`ALL_PASS: true`**), сборщик — `tools/build_v0460.py` (из `work/session113/staging-v0.45.0`).
- **Rollback на v0.45.0 (единственный сохранённый rollback-staging после гигиены сессии 116):**
  `work/session113/staging-v0.45.0` (33 файла манифеста; 2 трека budu+rayskiye, все три правки D72/D73/D26
  подтверждены run 59, но нет третьего трека, `flags_byte=3` и разведения тегов). Проба та же **v0.41.0**
  (`work\probe\konchelga_probe_v0.41.0.dll`). Откат только через `session.py` при закрытой игре:
  ```powershell
  python mods\konchelga_radio\tools\session.py prepare --closed --id <следующий_NN> `
    --staging work\session113\staging-v0.45.0 `
    --probe work\probe\konchelga_probe_v0.41.0.dll
  ```
- **Удалённые гигиеной `work/` пути — не использовать в командах отката:** `work/session110/staging-v0.42.0`,
  `work/session111/staging-v0.43.0`, `work/session112/staging-v0.44.0`, `work/beamer_build` (удалены сессиями
  113/116) и более старые стейджинги/бэкапы/копии JDK из сессий 109–112. Внешний JDK 25 для Ghidra —
  `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2` (запуск `analyzeHeadless.bat` только с явным
  `$env:JAVA_HOME = "C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2"` и **одним** `-postScript` за вызов,
  `-readOnly -noanalysis`).
- **v0.36.0** (старый билд с `count` 4990 → 4991 без данных) — **крашил старт 6/6**
  (`0xC0000005` в `joaat`), не использовать (`evidence/run35/CRASH.md`, D45).
- Снять мод полностью: `work\vicerpf-src\target\release\vicerpf.exe mod uninstall "Konchelga FM native demo" --mods "C:/unreal_project/VODKA/mods" --layer vodka`,
  плагины из `VODKA\plugins` убрать в `VODKA\plugins\.disabled`, пробу — в `.disabled`.
- Резервы бинарников: рабочий `work\session116\backup\` живёт до `finish` текущей сессии; старые
  архивные `sessionNN/backup/` убраны гигиеной `work/` — рабочий механизм отката через сохранённый стейджинг
  `work\session113\staging-v0.45.0` (правило «один rollback-staging»).

## Правила контента и прогонов

- **Внутренние имена паков/банков и идентификаторы — латиница (ASCII):** `budu_tvoim_pesikom`, `rayskiye_tsvety`,
  `BUDU TVOIM PESIKOM`/`RAYSKIYE TSVETY` для ASCII-ключей. **Строки HUD в `trackid.zldbmt` — на языке локали**
  (с v0.45.0 «Буду твоим пёсиком» и «Райские цветы», кириллица в `trackid.zldbmt` штатна — в русском стоке 47
  кириллических строк).
- Стоковые станции не трогаем. **Слушать стоковые станции в каждом прогоне владельцу НЕ обязательно** (решение
  24.12.2026, подтверждено валидным run 58 без Flash FM): валидность — штатный запуск/выход без краша, рабочая
  инструментация (проба v0.41.0, 22/22 хука `ok(0)`, VISE `loaded=2 failed=0`) и однозначные данные в логах нашей
  станции + слух владельца. Если владелец сам заметил молчащий сток или сбой звука игры — сообщает, это отдельный
  разбор (`INVALID (instrumentation/control)`).
- **Прогон по факту:** не требовать 10–12 минут и N повторов трека — останавливаться по факту проверки цели
  (для run 59 — оба трека и 1–2 перехода между ними + названия). Логи пишутся на диск непрерывно с начала
  запуска, ждать «второго круга» не нужно.
- **Принцип эфира владельца:** включение радио подключает к живому эфиру (любой трек, не обязательно с начала);
  для плейлистов N > 2 порядок плейлиста обязан соблюдаться циклически («после №4 идёт №5»). План data-only —
  в `docs/KONCHELGA_ROADMAP.md`.
- Гейты перед прогоном: `prerun_verify.py`, `stock_integrity.py`, `vicerpf mod check`,
  `vicerpf verify --deep` на собранном архиве, сверка SHA развёрнутого слоя и post-install read-back из
  установленных архивов (`post_install_verify`).
- Хуки только read-only; никаких per-station per-tick detour'ов; новые detour'ы на функции >4 аргументов
  — только после проверки арности и 2-минутного stock-smoke.
- **Никакой линейной дизассембляции `.text` (~99.6 МБ) в Python Capstone** (вешает ОС по RAM/swap — инцидент
  сессии 112). Только `bytes.find` + `.pdata` бинарный поиск и точечный Ghidra headless `-readOnly -noanalysis`
  с одним `-postScript` за запуск.
- Менять одну переменную за раз (если владелец прямо не поручил объединить независимые правки с раздельными
  маркерами, как в v0.45.0); гипотезы, не подтверждённые запуском, не считать фактами.
