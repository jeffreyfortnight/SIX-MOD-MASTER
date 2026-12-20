# Состояние проекта

## Сессия 72 · офлайн-разбор прогона 28

- [ANALYSIS](mods/konchelga_radio/evidence/run28/ANALYSIS.md): поколение H240–2686, 60 совпадений по deck+handle без провайдера. Не доказано, что ffffffff — ошибка регистрации.
- Добавлены radio72.py, test_radio72.py и актуальный ROADMAP. 32 теста Python и проверка исходных AWC прошли на базе eee00a1. Старый комплект больше не нужен в дереве проекта.
- Игра не запускалась. Дальше: сверить staging и активный слой; расширенная проба только отдельно. Релиза нет.

### Сессия 72 · проверка слоя v0.33.0 (офлайн, до запуска)
- Свежее извлечение `C:/unreal_project/VODKA/mods/rpf/audio.rpf` (`--layer vodka`) → `work/session72/deployed`.
  `radio72.py --layer … --awc …` для staging и deployed даёт **одинаковый** `static_target` и все `checks=true`:
  music `d45119c4…`, sounds `6469fcaf…`, BankSizes `954192de…`, оба AWC побайтно равны исходникам.
  `packlist_rel.txt`-identical, 103 строки, 0 дубликатов; ours — индекс 45, Flash FM — 30.
- **Коррекция (важно):** `854b3f0cd21c8679` = `name64('sfx/core.radiostation.konchelga_fm')`.
  Различие в выводе `vicerpf ls` возникло из-за отсутствия этой строки в локальном `names.txt`,
  а не из-за ошибочного имени в слое. Повторная установка с копией names.txt (+ строка) сделала имя видимым
  (`audio.rpf/sfx/core.radiostation.konchelga_fm.rpf`), но **не изменила данные, TL, граф или DLL**;
  это не исправление и не объяснение тишины. Причина отказа разрешения контейнера остаётся UNKNOWN.
- Хуки, проба v0.20.1, данные v0.33.0 не менялись. v0.34.0 не трогался.
- **Проба подготовлена, но не установлена:** `02-probe.patch` применён к исходнику; `PATCH_LIST=false`,
  `DIAG_TICKS=600`; `rustc --test` — 8 passed; сборка `work/session72/konchelga_probe_v0.21.0.dll`
  SHA256 `67ef8d87ec4940fbc895af05198aace1ae994d49a4e9d838d18421173e838188`. В `VODKA` активных DLL
  нет: пробы и хуки лежат в `.disabled` с прежними SHA `b859c9e6…`, `16254200…`, `68cb67ce…`.
  Установка и короткий smoke — отдельный шаг после решения владельца; граф/DLL/данные v0.33.0 не тронуты.

## Сессия 77 · статическое сравнение контейнеров (20.12.2026)
- Комплект из `C:\Temp\SIX77`; `start77.py --tests-only` — 82 теста OK; патч добавил `tools/radio77.py`/`test_radio77.py`.
- Полный аудит с независимым стоковым BankSizes `bacbfd62…`: `STATIC_COMPARISON`, код 0, `stock_order_verified=true`. Изменена ровно одна строка index 5955: key `0xcd340973` → `0x4309e344`; остальные поля и соседи неизменны. Вторая песня index 5956 key `0x7ca79c8f`, wave `0x8de8da2`.
- Flash: 159/159 AWC сопоставлено, ranges `[1896,1986]`/`[1997,2064]`, nearest distance 3891. `control_row_delta=1594` против `run29_control_id_delta=1537` — не формула.
- `runtime_registry=UNKNOWN`, `selection_run30=UNKNOWN`, звук NOT_TESTED. Игра не запускалась. Отчёт: `evidence/session77/REPORT.md`, `full.json`, `summary.json`.
- Дальше — штатный экспорт разрешения контейнеров/провайдеров этой сборки; не повторять тот же аудит и не править байты наугад.

## Сессия 76 · прогон 30 v0.35.0, откат (20.12.2026)
- Эксперимент: AWC «Буду твоим пёсиком» перенесён в Flash FM pack, bank `0xcd340973` → `0x4309e344`, group `0x2df83b87`. 65 тестов OK, `mod check` 0 ошибок / 3 warning, `verify --deep` 0 problems, `LAYER_MATCH`, `stock_unchanged=169`. SHA архива: `25c5d563…` → `6ebe15a9…`.
- Владелец: Flash FM и сток ок; POSHLAYA MOLLY — 2 PHONES сразу и почти непрерывно до ~14 минуты, диджеи на ~0:40 и ~4:20, переключение на Flash в ~5:30 ок, возврат в ~8:00 — снова 2 PHONES. Своя песня не прозвучала; затухание/возврат не проверялись.
- Диагностика не включалась: для прогона 30 нет `track_select`/provider/`joint_valid`. Лог загрузчика: 1362 строки, 557 чтений audio.rpf, 0 hint, AWC offset `28543782912`, 0 пересечений. Статус анализатора — INCONCLUSIVE/NO_TELEMETRY; вывод о причинах не делается.
- Откат выполнен: `mod list` 0.33.0, `verify --deep` 0 problems, SHA `audio.rpf` снова `25c5d563…`, загрузчик активен. Отчёт: `mods/konchelga_radio/evidence/run30/REPORT.md`, `summary.json`.
- Дальше — локальное сравнение состава реестра контейнеров стока с новой записью; не менять wave/TL/граф и не повторять прогон автоматически.

## Сессии 74–75 · офлайн-поиск регистрации банка (20.12.2026)
- Сессия 74: аудит BankSizes по активному `audio.rpf` SHA `25c5d563…` и BankSizes `954192de…`;
  `tools/radio74.py` + `test_radio74.py` (8 тестов OK), код 3 `REVIEW_PACK_WORD`. `JOAAT(pack)=0xba01780d`,
  но у всех трёх банков (наш, 2phones, good4u) pack word `0x2df83b87` — флаг не уникален. По одному
  кандидату на каждый ключ; TOC/pack-list подтверждены, mount-list и событие регистрации UNKNOWN,
  границы BankSizes не доказаны парсером. Игра не запускалась.
- Сессия 75: сохранён лог загрузчика прогона 29 (один запуск, 1366 строк, SHA `f53af70e…`);
  `tools/radio75.py` + `test_radio75.py` (10 тестов OK), код 3 `NO_BANK_TELEMETRY`. `exact_awc_copies=1`,
  `audio_reads=561`, `intersects=0`, `hint_count=0`; `0xcd340973` и `0xb28a65e1` — UNKNOWN.
  Игра не запускалась, звук NOT_TESTED.
- Дальше: ждём штатный экспорт аудиосистемы или новое ТЗ; не повторять тот же аудит и не ставить
  хуки/DLL без отдельного решения.

## Сессия 73 · прогон 29 разобран (20.12.2026)
- Владелец: Flash/сток в порядке; POSHLAYA MOLLY ~1:30 тишины, ~1:35 DJ + 2 PHONES, ~5:00–7:00 DJ/реклама, ~7:00–14:00 полная тишина. Своя песня не слышна.
- `session.py finish` выполнен, диагностические копии сняты, логи сохранены в `work/session73/`; срез одного запуска — `slices/`. `radio73.py` → `REVIEW_TRANSITIONS`: два окна 2phones отличаются только байтами 35–36, значимые поля одинаковы. По нашей цепочке — **NO_JOINT_MATCH**: 62 среза `+020 state=5`, `joint_valid=0`; контроль 2 PHONES — 98 успешных.
- P80→P69046: `sref` в памяти `0x130631` (runtime-id), `wave` = disk `0xd7082b91`, defA/defB как у контролей (`0x12b423/24`), но **bank `ffffffff`** вместо disk `0xcd340973`. Причина UNKNOWN; это гипотеза, не код ошибки.
- Отчёт: `mods/konchelga_radio/evidence/run29/ANALYSIS.md`, `report.json`. Дальше — одна проверка регистрации банка `0xcd340973` и ключа контейнера против рабочего `0xfdf` у 2 PHONES; не трогать wave/TL/граф без доказательств.

## Сессия 73 · подготовка прогона 29 (20.12.2026)
- Коммит `7a5ce71` запушен: `tools/radio73.py`, `tools/test_radio73.py` (13 тестов OK). База `3eb4206` == origin/main, `session.py check` — бинарники OK, `mod list` 0.33.0.
- `session.py prepare --closed` выполнен: активны probe v0.21.0 (`67ef8d87…`), hooks v0.5.5 (`16254200…`), c208 (`68cb67ce…`); старые логи в `work/session73/prior/`, SHA audio.rpf `25c5d563…`.
- **Найдено и исправлено вне репо:** `vicerpf_mods.dll` (загрузчик RPF-слоя) был отключён как `.disabled`; без него станция не появляется. Включён: активная копия `VODKA/mods/vicerpf_mods.dll`, SHA `0d09b392b65ce32cadcd727a5a9a7bc158ed28572deb2f0e100a0cea0310ea69`; резерв — `work/session73/backup/vicerpf_mods.dll.disabled`. Hooks/probe из сессии 73 не менялись.
- Игра не запускалась. Состояние — **READY for ONE owner launch**; после запуска владельцем — `session.py finish`, `radio73.py`, `evidence/run29/ANALYSIS.md`.

### Предыдущие записи

Обновлено: **20.12.2026** (сессия 71).

## Сделано и проверено

### Сессия 71 (20.12.2026, подготовка внешнего разбора): логи прогона 28, инструменты аудита, ANALYSIS ещё нет
- [x] В репо добавлен `radio-music-playback-technical-specification.zip` (комплект для коммита `0842056`):
      `TASK.md`, `README.md`, `01-tools.patch`, `02-probe.patch`, `capture71.py`, `SHA256SUMS.txt`.
      Это диагностические инструменты, **не готовый мод и не исправление**.
- [x] Логи прогона 28 сохранены до нового запуска: `evidence/run28/run/` — сырые `konchelga-probe.log`
      и `konchelga_runtime_hooks.log` + `SHA256SUMS.txt`; `evidence/run28/slices/` — ровно один сеанс
      (probe 45 284 строки, hooks 11 861) + SHA; `audit-run28.json`, `trace28_nonpos.txt`, `SHA256SUMS.txt`.
- [x] `01-tools.patch` применён: `tools/audit71.py`, `tools/control71.py`, `tools/test_radio71.py`;
      `python -m unittest test_radio69 test_radio70 test_radio71` — **24 OK**. `02-probe.patch` намеренно
      не применялся (нужен только если не хватит 46 байт дампа).
- [x] Первый офлайн-аудит (`audit-run28.json`): `CUSTOM_ROW`, один сеанс, 292 замера
      `store2 ours@98214=63f22b856f2e92000100`; у нашего class-8 в памяти `sref=0x130631`
      (`0x100000|198193`) — маркер релокации **переписан**, но переход по нему движком не доказан;
      `0x217fa6` — 174 сэмпла, `state5_f94_2_prov1=0`; `0x217b3a` — 274 сэмпла и 207 успешных.
      Часы probe/hooks независимы; сэмплы не равны ни выбору трека, ни звуку.
- [ ] `evidence/run28/ANALYSIS.md` (цепочки, номера строк, первое расхождение) **не написан**. Следующий
      единственный шаг — дочитать сохранённые логи, затем выбрать 46-байтовую пробу (`02-probe.patch`)
      либо изолированный контроль `control71.py` → v0.34.0 (v0.31 + одно смещение `0x922E8C`).
      v0.33.0 и v0.34.0 — эксперименты, не релиз; стоковые станции не трогать до слуховой приёмки владельцем.

### Сессия 66 (20.12.2026, офлайн; прогона не было): прогон 22 — INVALID, цепочка и стриминг разобраны, v0.29.0 подготовлен
- [x] **Прогон 22 → `INVALID (control failed)`**: молчали и наша цепочка (entry 0), и стоковый контроль
      (entry 1 «2 PHONES»), затем и сток; вывод о сентинеле отозван (D25). **Доказанный подшаг:** сентинел
      class-12 `+0x50..+0x5F = FF×16` убрал kill(2) (218→0) и вернул голос нашей цепочке (state 5, полные
      треки, kill(7)). Поправки: `f94=0` в `state5_eval` у всех; заголовок на экране — от `trackid→таблица`
      (D26). `evidence/run22/ANALYSIS.md`, `run22-result.json`.
- [x] **Цепочка (`tools/chain_audit.py` → `evidence/chain-audit-v0280.json`, `SESSION66_CHAIN_FULL.md`):**
      `class-8 +0x15..+0x18` = u32-строка sref (kind 2 → leaf): 2717/2717 стоковых class-8, строки
      177186–180166, 1:1; Flash FM музыка — 72 банка, строки 177940–178011 по алфавиту; корреляции с
      длительностью/размером AWC/листингом ≈ 0 (−0.10/+0.10). В v0.28.0 `+0x15` = 198193 → наш leaf
      `0x3A80D69F`, побайтно равный стоковому leaf `good_4_u` (`0x915CB173`) — **рассогласования нет**.
      `class-12 +0x50..+0x5F` = 4 слота ссылок, FF×16 = «нет ссылки» (804/804 стока), 00×16 = 4 ссылки на
      ext[0] → class-68 `0xF7B52789`. Исправлен RTT в `stock-chain-9437.json`: 2_PHONES — пак
      `core.radiostation.vcrr`, RTT `0x1992C1CD` (key 0x0609), RTB `0x907BF370`. Дифы: `SESSION62_CHAIN_DIFF.md`
      (перегенерирован, +leaf/artist), `SESSION66_CHAIN_DIFF_GOOD4U.md` (leaf 21/21 MATCH, RTT MATCH).
- [x] **Стриминг/провайдер (`evidence/SESSION66_STREAM_RE.md`):** пул голосов/потоков — 16 пулов × 2048
      слотов (глобал `0xAB73AA0`, страйд `0x8AD0`, слот = `(provider−base)/stride & 0x7FF`), таблица
      хендлов менеджера 768 (`mgr+0x608`, невалидный хендл — младшие 15 бит `0x7FFF`); `0x8404B0` (взвод,
      ret 1/2), `0x80EAC0`/`0x245AE70` (освобождение провайдеров), `0x245BA80` → `0x149E6E0` (engine+0xB88)
      → `0x8404B0`; **kill `0x127320` слот не освобождает** (`vtbl+0x30 = ret`), освобождение — в
      `0x245AE70`/`0x80EAC0`/деструкторе `0x807B80→0x807DF0→0x8080A0`. Долг: очередь блоков AWC, код-читатель
      `+0x50..+0x5F`, освобождение при kill(7)/kill(2) запуском не проверено.
- [x] **Здоровье музыки (`tools/run_music_health.py`, `SESSION66_MUSIC_HEALTH.md`):** часы музыки не вставали
      ни в run19–22; в run22 у Flash FM разрыв 349.7–472.1 с — блок рекламы/джинглов (категории
      `0x949f37d0`, `0xef7ff3e4`), затем музыка вернулась (477.3 с, `0x2be42a81`) до конца лога. Часы не
      отличают звук от тишины (F15). `music-health.json` в run19–22 + `music-health-summary.json`.
- [x] **v0.29.0 подготовлен, НЕ установлен** (`tools/build_v0290.py`, `staging-v0.29.0`, `build-v0290.json`):
      v0.28.0 + наша цепочка обратно на наш банк: leaf container `0xCD340973`/wave `0xD7082B91`, class-8
      duration 196341, RTT key `0x3EB`, наша сетка RTB (v0.25.0), FF×16 остаётся; `mod check` 0 ошибок;
      `prerun_verify.py --profile v29` PASS (`work/session66/prerun-v0290-hooks054.json`).
- [x] **Гейты и дисциплина:** `tools/stock_integrity.py` (сток не тронут: только class-14 141→142 + 4 байта;
      PASS), `prerun_verify.py --profile v28/v29`; `verify --deep` на `VODKA\mods
pfudio.rpf` — 0 problems.
      В `KONCHELGA_ROADMAP.md`: D25, D26, правило валидного контроля, гейт целостности стока, откат, ASCII.
      README мода обновлён (статус, откат/снятие мода, правила). `author_track_meta.py`: ASCII-ассерт.
- [x] **Прогон 24 проведён (владельцем) → ВАЛИДЕН (v0.28.0 + хуки v0.5.3, 16 хуков):** сток (Flash FM и все
      стоковые) снова звучит; на POSHLAYA MOLLY **entry 1 (стоковый row 9437, «2 PHONES») играет слышимо**
      (state 5, handle `0x00b2`/`0x012a`/`0x0158`, kill(7), мировой звук при выходе из машины; перебивки —
      стоковые Flash FM); **entry 0 (наша цепочка → good_4_u) — 209× kill(2), handle 0xffff** (139.7–359.6 с),
      в state 5 не доходит (дек `0x2930C2880` ждёт `voice_time > out00=116.24`, затем цикл setup → kill(2)
      каждые ~0.4 с). **Сентинел FF×16 не помог** (run 21 `00×16`: 218 kill(2); run 24 `FF×16`: 209) —
      `kill(2) 218→0` прогона 22 было артефактом сломанного хука v0.5.4 (D25 опровергнут, D24 в силе).
      kill(2) — в `0x80EBB0` (2→3) → `0x245BA80(obj, [[obj+0x2F8]+0xC], &obj+0x340, [obj+0x318], double,
      u32, u32, &obj+0x9C)` ret ≥ 2 → `0x127320(obj,2)`; ветки ret 2: voice lookup, `[r9+0x48]==0`,
      `0x4E66270(edx)==0` (id ≤ 0xFFFFFFFD, биты [20..23] ≤ 9), провайдер пуст после `0x149E6E0`,
      `0x8404B0` ret 2. Разбор — `evidence/run24/ANALYSIS.md`, `run24-result.json`. **Дальше (офлайн):**
      исправленный 8-аргументный хук `stream_ready` v0.5.5 или дамп пробы `+0x2F0..+0x340` — найти ветку ret 2.
- [x] **Прогон 23 проведён (владельцем) → `INVALID (instrumentation)`.** Сток (Flash FM и все стоковые)
      молчал **с первой минуты**, до выбора нашей станции (только диджейские перебивки; музыка менялась).
      На POSHLAYA MOLLY: «GOOD 4 U — OLIVIA RODRIGO» (entry 0) без звука, затем «2 PHONES — KEVIN GATES»
      (entry 1) без звука, перебивок на нашей станции не слышно; лог: Flash FM 3 музыкальных дека (часы
      растут, kill 7×reason=7), наши деки 213.991 и 169.591 — state 5, kill(7), kill(2)=0;
      `stream_ready` у нас ret=2 **7060/7060** (state 5). **Причина — хук v0.5.4 `stream_ready 0x245BA80`:**
      реально 8 аргументов (4 регистровых + 4 стековых: double, u32, u32, ptr), detour16 вызывает `orig(a)`
      с 1 → стековые аргументы теряются → движок `0x149E6E0` не открывает поток → ret 2 → в state 5
      `0x126F60 → 0x127079 → 0x8080A0` сбрасывает суб-состояние и освобождает провайдеров каждый тик →
      тишина у всех станций. **Хуки откачены на v0.5.3** (`cc65a366…`, 16 хуков, без `stream_ready`),
      `0x245BA80` в гейте — арность 8, гейт `--profile v28` PASS 16/16. Разбор — `evidence/run23/ANALYSIS.md`,
      `run23-result.json`. **Прогон 24** — `evidence/run24/PROTOCOL.md` (v0.28.0 + v0.5.3: 2 мин Flash FM →
      2 мин POSHLAYA MOLLY → 30 с Flash FM).

### Репозиторий и документация
- [x] Репозиторий опубликован: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (публичный, ветка `main`).
- [x] Структура монорепозитория: `docs/`, `tools/`, `mods/`, `work/` (gitignored).
- [x] Правила: игра только для чтения; файлы игры не коммитим; рабочие ассеты пушим временно и вычищаем
      после интеграции; только нативный путь радио (аудиодвижок игры).
- [x] `README.md`, `AI_CONTEXT.md` (EN), `PROJECT_STATE.md`, `CHANGELOG.md`, `docs/TOOLS.md`,
      `docs/GAME_ENVIRONMENT.md`, `docs/MODDING_NOTES.md`, `docs/RADIO_RESEARCH.md`, `docs/ROADMAP.md`.
- [x] `tools/fetch-tools.ps1` (vicerpf v0.4.0, SHA-256).
- [x] Индекс имён vicerpf построен (1 255 039 записей, 95.3 % с именами).

### Konchelga Radio (`mods/konchelga radio/`) — только нативный путь
- [x] **Не нативный путь полностью удалён 18.12.2026 (сессия 33)** по требованию владельца: из
      репозитория удалены `studio/`, `packs/`, `runtime/`, `docs/`, `Konchelga Radio.cmd`,
      `tools/install-bbc-runtime.ps1`; из `C:\unreal_project\VODKA` удалены сторонний рантайм Custom Radio
      (bbc-mods), `custom-radios\`, `mods.ini`, WASAPI-плеер, его DLL/логи/конфиги; внешний архив
      `implement-game-radio-audio.zip` (не нативное приложение + патч `install.py`) удалён. Активные
      документы переписаны под нативный путь. Звук — строго через аудиодвижок игры.
- [x] Нативный путь: `mods/konchelga_radio/` (рефактор `e735238` от 19.12.2026: `mods/konchelga radio/native/`
      перенесён в `mods/konchelga_radio/`, временные бандлы `external-native-radio/round4–13` удалены из
      репозитория; структура: `tools/`, `vise/`, `probe/`, `runtime/`, `evidence/`, `assets/`, `templates/`,
      `round3-result/`).
- [x] **Сессия 58 (после прогона 19): state-машина исправна, duration верна — тишина в доставке AWC голосу.**
      Прогон 19 (20:42:20–21:09:20 UTC, 27 мин; v0.25.0 + хуки v0.5.0 16/16 ok(0)): станция работала
      непрерывно, окно немузыки открывалось (`0xaca2a0c4`, `0x68dcf72c`), class-208 создан 5×,
      `stream_setup` 332. **duration** (`0x4fc4550`) = `d350` = 196.3410 / 138.5130 / 6.0 / 20.2,
      `p328=0` → class-8 найден, длительность верна (кандидат 1 опровергнут). **`p340/p348`** =
      `0x000F07FF00000000` у нас (495/495) и у Flash FM (741/828) → кандидат 3 не отличает.
      **`state5_eval`**: ret 0 — 487, ret 1 — 8 (на `position>=duration`, конец трека), как у стока.
      **kill**: 12× reason=7 (конец трека, caller `0x4fd405c`), 318× reason=2 (caller `0x12775c` →
      `0x1276e0` 2→3, `0x80ebb0` ret 2), у стока reason=2 — 0. **Звука нет** при state 5, валидном
      handle и верной длительности → гейт тишины = доставка AWC-данных голосу (провайдер/открытие
      потока, class-8/class-12/leaf/пак, DirectStorage) + отличие kill(2). Город 0.5 fps (меню 60 до
      +282 с; run 18: 8 fps). Логи — `evidence/run19/run/` (4 сегмента подряд), разбор —
      `evidence/run19/ANALYSIS.md`, статус — `evidence/run19-result.json`.
- [x] **Следующий шаг (сессия 59):** офлайн-RE доставки AWC голосу (что делает `+0x340/+0x348`-поле
  `0x000F07FF00000000`, провайдер `0x80eac0`/`0x80ebb0` ret 2, открытие потока по class-8/leaf/паку,
  AWC-таблица `0xA3`→`0x55` как sanity); прогон 20 — после понимания.
- [x] **Сессия 57 (офлайн + хуки v0.5.0, прогона не было): поправки к run18, хуки kill/evaluator.**
  Подтянут `fd7f8ae` (`evidence/state5-observations.json`, `NEXT_STEP_KILL_HOOK.md`): наш поток
  достигает state 5 неоднократно (seg3 t=16–28 handle `0x00b0`/`0x00a9` и t=426–480 handle `0x009d`);
  провал t=120–424 (state 0↔1, handle `0xffff`); `reason +0x58` в probe всегда 0; поля провайдера
  `+0x340/+0x348` и `+0x61c` вне дампа; **тишина сохраняется и при state 5** — гейт тишины =
  доставка AWC-данных голосу + цикл kill. RE: `0x4fc4550` (duration) = `max([obj+0x350],
  [obj+0x350]-float[[obj+0x328]+0x18])`; `[obj+0x350]` в setup `0x11b0bd0` берётся из **class-8
  streaming** (`0xe10050` → `[class8]` мс × 0.001; 0 если не найден); `0x51d3b90` (position) =
  `[voice] - out00 + [obj+0x88]` (fallback через `+0x340`). **Хуки v0.5.0** (16 read-only:
  +`kill 0x127320`, `state5_eval 0x126f60`, `duration 0x4fc4550`, `position 0x51d3b90`), ASI
  `01a5c669…803d6f`, гейт `prerun_verify.py` PASS (16/16 prologue, `arity_errors=[]`, music v0.25.0),
  установлены в `VODKA\plugins` (`evidence/run19/setup/`; копия v0.4.2 — `work/session57/backup/`).
  Данные/проба/c208-хук без изменений. Дополнение — `evidence/STATE_MACHINE_RE.md` п. 5–6.
- [x] **Прогон 19 (следующий шаг):** тот же build (v0.25.0 + хуки v0.5.0 + проба `c7601fe4…`); держать
  POSHLAYA MOLLY включённой, **радиоколесо не открывать**, пока окно немузыки + class-208 не
  проживут ≥ 60 с (D14; окно в произвольный момент — D13), затем Flash FM 20–30 с для контроля.
  Смотреть: `kill` (reason 7/5/2/3, caller), `state5_eval` (ret, f94, p340/p348, st61c/st650, d350),
  `duration`/`position` (d350=0? position>=duration?).
- [x] **Сессия 56 (офлайн, без прогона): state-машина class-32 разобрана — путь отказа найден.**
      `evidence/STATE_MACHINE_RE.md`: сеттер `0x11b0bc0` (state только растёт), насос `0x4fd4020`
      (из `0x4fd3f20` ← цикл `0x219b80` по type-1 объектам станции): 0→kill(1); 1→2 при `+0x60!=0`
      (ставит `0x127760` из `0x1276e0`) или `+0x62==1`; 2→3 через `0x1276e0`/`vtbl+0x38 0x80ebb0`;
      3→4 через `0xc40e40`/`0x1fba120`/`vtbl+0x40 0x80eac0` при `+0x61==1`; 4→5 через `0x127220`
      (`0x51cca70` handle валиден, `vtbl+0x48 0x80ea80`); 5 → `0x4fd4150` → `0x126f60` (ret 1 →
      `0x127320(obj,7)`, ret 2 → kill(5)); `0x127320` = state 6 + reason в `+0x58`. `0x11b0b30`
      (начало `stream_setup`) обнуляет `+0x60..+0x63` и ставит state 1. Предикат `0x51cc9a0`:
      «принят» = state 5, либо state 4 с валидным handle (`0x51cca70` → таблица менеджера
      `0x4da4590`, `0x51ccaa0`), либо `+0x63==1`. **Не доказано:** какая ветка `0x126f60` возвращает
      отказ для нашего потока (кандидаты: `0x51d3b90(obj) >= 0x4fc4550(obj)` при sub-state 0;
      `0x1f74530`/`0x8080a0`; `[obj+0x340]`/`[obj+0x348]`; `0x245ae70`). Следующий шаг: разобрать
      эти функции и сравнить поля с probe; затем одна data-правка и прогон 19.
- [x] **Сессия 55 (после прогона 18): class-208 создан и жил, но снова не при включённой станции; звука нет.**
      Логи VODKA дописываются между запусками — в `evidence/run18/run/` три сегмента: прогон 17
      (19:40:41–19:44:32 UTC), попытка seg2 (19:55:20–19:59:02, 222 с) и основной seg3
      (20:00:23–20:13:25, 782 с). Разбор — `evidence/run18/ANALYSIS.md`, статус —
      `evidence/run18-result.json`. **seg3:** наша станция играла 7:10 (t=28.5–458.6 с, `out00`
      0→424.03, obj `0x2930A39A0`, cat `0x10E212488`, наши треки `0x10E7CBDBB`/`0x10E7CBDCF`,
      `stream_setup` 2 636×, `stream_pick` 2 636 успехов + 1 133 отказа); `category_select` 1429/1434
      и `program_select` 1413/1418 — музыка; `weighted_list` 1 535× `list_count=1`; окно открылось на
      t=458.66 с (advert `0x949f37d0`, стоковый трек `0x10E6E97D0`, type=1 `0x2930DC110` `w44=0`,
      type=2 `ret=0`, type=3 `0x293111020`); через 0.1 с станция переключена (радиоколесо
      `context=Radio` +459.95 с), class-208 жил 158 с (B на 617.1 с). **seg2:** станция 2:15
      (t=28.8–164.0 с, `out00` 0→128.49), окно на t=163.94 с (`list_count=2`: музыка 1.0/3.0 +
      `0xaca2a0c4`) → type=1 `0x2930DC1D0` (стоковый `0x10E34F900`) → type=3 `0x2930FDAE0` (A 164078,
      жил 53 с до конца игры 217.4 с); станция переключена через 0.3 с (радиоколесо +164.99 с).
      **Улика probe:** class-32 (`+0x020`) не держит state 5 — state 5 только на probe t=14–28 с,
      затем `handle=0xffff`, state 0↔1, `+0x60=0`; предикат `0x51cc9a0` считает поток неактивным,
      тик 3 раза/с перезапускает `stream_setup`. У Flash FM — state 5 с валидными handle. Второй
      type-1 — state 1, handle `0xffff`. AWC-чтения по `vicerpf_mods.log` неинформативны (стоковые
      AWC тоже не видны: 568 строк `audio.rpf` против 563 в прогоне 17). Перф: seg3 3 813 hitch,
      seg2 740; город ~8 fps.
- [x] **Следующий шаг (сессия 56):** офлайн-RE state-машины class-32 (что переводит 4→5 и что
  сбрасывает в 0: `0x11b0bd0`/`0x11b13e0`, `0x51cc9a0`, `0x51cca70`, `0x1168950`/`0x11688a0`,
  провайдер/открытие AWC, цепочка class-19→class-12→class-8→AWC); прогон 19 — только после
  понимания причины state 0/1.
- [x] **Сессия 54 (после прогона 17): стена 11 не проверялась — прогон не дошёл ~7 с до конца трека.**
      Прогон 17 (v0.25.0 + хуки v0.4.2 + буферизованная проба; 19:40:41–19:44:32 UTC, 230.9 с):
      владелец — наша станция без звука, стоковые в порядке. Логи — `evidence/run17/run/`, разбор —
      `evidence/run17/ANALYSIS.md`, статус — `evidence/run17-result.json`. Наша станция активна
      непрерывно `t=29.156…228.2 с`: `stream_setup` 611× (все type=1 музыка, obj=`0x2930A3A60`),
      `track_select` 612 успехов (наши треки `0x10E7CFDCF`/`0x10E7CFDBB`), `out00` 0 → **192.6773**;
      `category_avail` 5/6 (как в прогоне 16); `weighted_list` 560× `list_count=1` (339× 1.0/0.0 до
      t=156.1 с, 221× 1.0/1.0 после), `program_select` 492/492 и `category_select` 486/486 — музыка;
      второго type-1 потока и class-208 нет (c208-хук: 401 строка, A 211 / B 184 — стоковые станции;
      probe `+0x028`/`+0x030` у нас не появлялись); чтений AWC 0 (4 чтения TOC `0x6A556F000`).
      Причина тишины: в прогоне 16 окно немузыки открылось на `out00=199.4187` (через 205.94 с после
      первого `stream_setup`; class-208 на t=239.6 с); в прогоне 17 игра закрыта на t≈229.6 с — за
      **~6.9 с** до этого момента (недобор 6.74 с позиции). v0.25.0 не опровергнута, откат не нужен.
      **Производительность:** hitch 1216 (прогон 16: 1189) при логе пробы в 2.7× меньше (12 751 строка
      / 63 в с против 43 450 / 171) → гипотеза «лог пробы — причина hitch» опровергнута (D12);
      меню 60 fps, с +74.9 с (загрузка города) ~8 fps. Отличие от прогона 14 (160 hitch, ~17 fps):
      VODKA 0.8.0 → 0.8.1 (установлен 18:36 UTC), хуки v0.3.1 → v0.4.x, данные v0.24.0 → v0.25.0,
      вечерняя сцена — не разделено, не блокер. Заметки по коду class-208 —
      `evidence/SESSION54_STATIC_NOTES.md`.
- [x] **Прогон 18 (следующий шаг, тот же build — ничего не переустанавливать):** держать POSHLAYA
      MOLLY включённой **≥ 4:30–5:00 после включения радио** (первый трек кончается через ~3:26 после
      включения станции, class-208 на ~3:27, дать ему ≥ 60 с), не переключать и не закрывать игру
      раньше; таймер продублировать в чате. Смотреть: `weighted_list` `list_count=3` →
      `program_select` `0xaca2a0c4` → второй type-1 `w44=0` → c208 «A» → probe `+0x028`/`+0x030`;
      чтения пака `rel ≥ 0x9000`; звук (наш трек или стоковая вставка `0xaca2a0c4`).
- [x] **Сессия 52 (после прогона 15):** прогон 15 (v0.24.0 + хуки v0.4.0) — тишина, стоковые в
      порядке; **гипотеза сессии 51 подтверждена логами** (у нас `category_avail`: только музыка и
      `0xf2e0deb8`; `weighted_list=1`; `category_select` 472/472 и `program_select` 464/464 — музыка;
      `stream_pick` 460× type=1 `w44=0x0101`, 1 успех; class-208 нет; у Flash FM 5/6 категорий,
      `weighted_list=4`, выбор `0x68dcf72c` → type=1 `w44=0` → type=2 → type=3 → class-208). Разбор —
      `evidence/run15/ANALYSIS.md`. Обнаружена регрессия производительности прогона 15 (797 hitch vs
      160): небуферизованный лог хуков + `category_avail` без троттлинга (5 862 строки).
- [x] **Собран и установлен эксперимент v0.25.0** (`tools/build_v0250.py`, read-back PASS):
      наш TL (`byte1=0x04`, 2 трека) в 7 музыкальных слотах (0–4, 12, 13) + 12 стоковых TL и 10 пар
      Flash FM в остальных слотах (раскладка прогона 8 + фиксы v0.22–v0.24); music
      `85c45bc4…85439` (11 032 336 Б), sounds/BankSizes/пак/тексты/иконка без изменений; `mod check`
      0 ошибок, `mod list` 0.25.0 (20 файлов), развёрнутый music в `VODKA\mods
pfudio.rpf`
      совпадает с staging. Откат — `staging-v0.24.0`.
- [x] **Хуки v0.4.1** (12 read-only: +`track_select 0x1140970`; буферизованный лог с `fflush` раз в
      500 мс; `category_avail` только по изменению/раз в 3 с), ASI `10bbed06…c9fe` установлен; гейт
      `prerun_verify.py` — PASS (12/12 prologue, arity 0, music v0.25.0). Отчёт —
      `evidence/run16/setup/` (`VERIFICATION.md`, `prerun-report.json`, `hooks-sha256.txt`).
- [x] **Дорожная карта и реестр опровергнутого:** `docs/KONCHELGA_ROADMAP.md` (стены 1–13, 9
      закрыто, ~65 %, тупики D1–D9, страховка от хождения по кругу).
- [x] **Сессия 53 (после прогона 16): стена 10 пробита — class-208 создан.** Прогон 16 (v0.25.0 +
      хуки v0.4.1): у нас `category_avail` 5/6 (как у Flash FM); `weighted_list` 586× из 1 записи,
      на конце первого трека (`out00=199.4187`, t=238.9 с) — 3 записи (музыка 1.0/3.0, advert
      0.1119/1.0, `0xaca2a0c4` 1.0/1.0) → `program_select` → `0xaca2a0c4` → второй type-1 поток
      `0x2930A2F10` (`w44=0`, track `0x10E5700E0`, t=239500) → хук c208 «A» t=239625 `rcx=0x2930fd6c0`
      → probe `+0x030` class=208 (t=210..254 с). Тишина: владелец переключил станцию на
      `0x0d1d1def` через 0.3 с (t=239781); чтений AWC в паке 0 (4 чтения TOC). Разбор —
      `evidence/run16/ANALYSIS.md`, статус — `evidence/run16-result.json`.
- [x] **Производительность прогона 16:** 1189 hitch (15: 797, 14: 160); причина — лог пробы
      (`log_line` открывал файл на строку; probe 43 450 строк ≈ 145 строк/с). Проба пересобрана:
      один handle + `flush` (SHA `c7601fe4…671dd`, тесты 7/7). Хуки **v0.4.2** (ASI
      `54747113…f8a`): `stream_pick`/`stream_setup`/`track_select` без троттлинга для нашей
      станции и Flash FM; гейт `prerun_verify.py` PASS (12/12). Данные v0.25.0 без изменений.
      Отчёт — `evidence/run17/setup/`.
- [x] Сессия 50 (офлайн, без запусков): статический разбор веток тика `0x2199c0` — class-208
      создаётся только веткой 4 (type=3, `0x4eddac0`) и требует второго type-1 объекта с `w44=0x0000`
      (entry из немузыкальной категории); у нас `category_select` 460/460 и `program_select` 467/467
      возвращают только музыку и default-программу. Отчёт — `evidence/SESSION50_STATIC_RE.md`.
- [x] Документы актуализированы (сессия 49–50): из репозитория удалены устаревшие раунды/прогоны
      (`research/rounds/*`, `round3-result/`, `run4–7`, `run-c`, `run-sub`, старые JSON/скрипты);
      остались актуальные `tools/`, `vise/`, `probe/`, `templates/`, `assets/`, `evidence/run8–14`.

### Нативный звук — единственное направление (с сессии 6)
- [x] Требование владельца: **не имитация**, а нативное воспроизведение игровым аудиодвижком (мировой
      звук внутри движка); внешние плееры и WASAPI-имитации исключены и удалены.
- [x] Владелец подчеркнул, что цель мода — **новые станции**, а не замена существующих станций/треков.
- [x] Установлен `vicerpf_mods.dll` v0.1.1 в `VODKA\mods` (SHA-256 `0d09b392…310ea69`).
- [x] Временный тест с заменой 20 треков Flash FM проведён инструментом и **полностью откатан**:
      в игровых архивах нашего демо нет (`good_4_u.awc` снова 169.597 с, `mods/rpf/audio.rpf` отсутствует).
- [x] Исследовано: `_0x20B11317` в `radiostationmetadata.zmt` = `joaat("radio_<имя>")`; метки станций
      лежат в `global.zldbmt.json` под тем же хешем; 8-байтовый `_0xC458D70E` не разрешается name list.
      `radioschedule.zmt` содержит 79–80 элементов с неразобранными ID `_0x6098A50E` — связь с станцией
      пока не найдена (главный блокер для новой станции).
- [x] Сессия 7: подготовлены `mods/konchelga radio/external-native-radio/BRIEF_FOR_EXTERNAL_AI.md` и
      `assets/` (наши Opus-демо + иконка) — задание внешнему ИИ по новой нативной станции.
- [x] Сессия 8: по прямому требованию владельца была добавлена **временная** папка `game-assets/` с
      игровыми файлами; в сессии 9 она удалена из git, локальная копия осталась в `work/konchelga-native/`.
- [x] Сессия 9: интегрирован ответ внешнего ИИ в `mods/konchelga radio/native/` (исследование, шаблоны,
      инструмент и отчёт). ИИ не смог собрать установимую станцию: нет writer'а audio-config и доказательства
      монтирования нового AWC-пака. Нами исправлен баг name64 в инструменте, self-test проходит;
      уточнены хеш иконки и ограничение Vault-проверки; запущенный analyze подтвердил 5/80 сопоставлений ID.
- [x] Сессия 10: подготовлен временный набор `game-assets-round2/` с raw-участком audio-config из `audio.rpf`,
      54 МБ carve-нутым blob'ом и экспортом графа RadioSim для второго раунда внешнего ИИ. RadioSim собран
      и запущен локально; игровая папка не изменена. Папка подлежит удалению после интеграции ответа.
- [x] Сессия 11: интегрирован второй ответ внешнего ИИ (`native/AUTHORING.md`, `AUTHORING_TEST_PLAN.md`
      с гейтами G0–G10, `konchelga.json`, `tools/native_author.py`, `tools/test_native_author.py`,
      `evidence/g0-corpus.json`, `evidence/authoring-real-base-probe.json`): append-writer графа
      audio-config (schema 86/166) и read-back. Проверено: тесты 5/5 OK; probe на реальных
      `music_common.dat86.rel` / `sounds_common.dat166.rel` (только чтение, синтетический AWC) — PASS
      read-back, все старые объекты байт-в-байт. Временный `game-assets-round2/` удалён из git.
- [x] Сессия 12: демо-станция KONCHELGA FM на двух треках владельца («Буду твоим пёсиком», «Райские
      цветы»): `native/tools/make_awc.py` собирает streamed music AWC (flags 0xFF250001) из нашего Ogg
      Opus; банки `budu_tvoim_pesikom.awc` (stream `0x1da1805c`, 196.341 с) и `rayskiye_tsvety.awc`
      (`0x177c8c51`, 138.513 с) в `native/audio/` (gitignored). Round-trip `vicerpf convert` — PCM
      совпадает. `native_author.py build`/`readback` — PASS (music +7 объектов, sounds +4). Новый пак
      `core.radiostation.konchelga_fm.rpf` (2 AWC, шаблонные записи удалены) — `verify --deep` 0 проблем.
      Мод «Konchelga FM native demo» (вариант A: rebuilt `music_common`/`sounds_common` + новый пак, без
      packlist) установлен в `VODKA\mods`: `VODKA\mods\rpf\audio.rpf` 28.55 ГБ, `verify` 0 проблем,
      config и пак в архиве совпадают с нашими. Подготовлен вариант B (+строка в `config/packlist_rel.txt`),
      `mod check` 0 ошибок, не установлен. Найдено: стоковые радио-банки есть в BankSizes.
- [x] Сессия 13–15: прогоны в игре A/B/C/D. A: загрузчик загрузил rebuilt `audio.rpf`, игра прочитала наши
      `music_common`/`sounds_common`, пак не открыт. B: +строка в `packlist_rel.txt` прочитана, пак не открыт.
      Найдено и исправлено: `vicerpf` дописывает новые записи в конец TOC, а у игры TOC отсортирован
      (внешний `audio.rpf` по name64, вложенные — по joaat); локальный патч `vicerpf-core` + пересборка
      (`mkrpf`, `work/tools-src/mkpack`) → C: **пак открылся** (4 чтения заголовка на `0x6a5566000`).
      D (полный мод v0.3.0): добавлены 2 записи BankSizes (`85428c98e5b4a8a6`, group `joaat("radio.stream")`,
      flag 2), 25-я запись `radiostationmetadata.zmt.patch.json`, метка `KONCHELGA FM` в `global.zldbmt`,
      иконка 256×256 в loose-store `data/ttdb/ui/ttdb_ui.ttpf`; собран пропатченный CLI `vicerpf`
      (`work/vicerpf-src/target/release/vicerpf.exe`, patch.json + сортировка TOC); установлено 3 rebuilt-файла
      (`audio.rpf` 28.55 ГБ, `data.rpf` 481.8 МБ, `ttdb_ui.ttpf` 845 МБ). В игре (прогон D): игра прочитала
      4 изменённых записи audio.rpf (включая BankSizes) и заголовок нового пака, но `radiostationmetadata.zmt`,
      `american_final.rpf` и текстуры иконок **не читались**, станции в колесе нет.
- [x] Сессия 16: по решению владельца собран временный пакет `external-native-radio/round3/` (бриф, статус,
      мод v0.3.0, оба трека mp3/opus/awc, оригинальные ресурсы игры, инструменты, патч, логи) и запушен в
      репозиторий для внешнего ИИ — задача: найти нативный механизм регистрации станции в радиоколесе и
      проверить граф/банки. После интеграции ответа папка удалена из git.
- [x] Сессия 17: интегрирован ответ внешнего ИИ по раунду 3 (zip `konchelga-fm-radio-troubleshooting.zip`):
      `native/round3-result/` (`REPORT.md`, `README.md`, `tools/round3_patch.py`, `patches/`, `templates/`,
      браузерный workbench в `workbench/`). Применён патч `native_author_wheel_position.patch` к
      `native/tools/native_author.py` (класс-16 `+0x0C`: `WheelPosition` = максимум видимых стоковых позиций
      + шаг 1000, read-back проверяет ненулевую позицию и visible-флаги; тесты 6/6 OK). Сборка пропатченным
      `native_author.py` из оригинальных ресурсов совпала с эталоном внешнего ИИ байт-в-байт
      (`music_common` sha256 `56f9ae91…0017`, `sounds_common` `85f36cfb…ceac`).
- [x] Сессия 17, E0 офлайн: `round3_patch.py build` → PASS; `WheelPosition` 0 → 24000 (стоковый максимум
      23000), изменены только 2 байта в нашем class-16 объекте; BankSizes (5955→5957 записей), packlist
      (102→103 строки), граф — PASS; добавлены 4 CText-метки (станция, 2 трека, исполнитель). `mod check` —
      0 ошибок (3 ожидаемых warning). Мод «Konchelga FM native demo» v0.4.0 (8 файлов) установлен в
      `VODKA\mods`; `verify --deep` на `audio.rpf` (105 архивов, 7286 записей, 3 note), `data.rpf`
      (42 архива, 23075 записей, 2 note) и `ttdb_ui.ttpf` — 0 проблем; `music_common` в установленном
      архиве совпадает с эталоном `56f9ae91…0017`. Временный `external-native-radio/round3/` удалён из git
      и рабочей папки; zip ответа сохранён в `work/backup/`. Отчёт E0 — `native/evidence/round3-e0-verification.json`.
- [x] Сессия 18: прогон E (мод v0.4.0, запуск игры 05:24 UTC) — **KONCHELGA FM в колесе снова нет**.
      По `work/backup/vicerpf_mods-runE.log`: игра прочитала изменённые записи `audio.rpf` (4 записи,
      включая `music_common`/`sounds_common`, `packlist_rel.txt`, BankSizes `85428c98e5b4a8a6`) и заголовок
      пака, но ни одна изменённая запись `data.rpf` не читалась (612 чтений / 496 записей, 0 изменённых;
      максимум смещения `0x1C0E6000` ниже `american_final.rpf` `0x1C0E8000`); `data\ttdb\ui\ttdb_ui.ttpf`
      прочитан только как 2 страницы заголовка (`0x0 +0x1000`, `0x1000 +0x17000`), текстуры не читались.
      Факт по логам: после установки `vicerpf_mods.dll` (18.12.2026 01:19 UTC) bbc-загрузчик
      `xinput1_4.dll` перестал срабатывать — `bbc-loader.log` не обновлялся с 01:11:53Z, `custom-radio.log`
      (перезаписывается в `bbc_mod_init`) — с 01:15:25Z, хотя запуски 01:25, 03:35, 04:08, 04:15, 04:23,
      04:34 и 05:24 UTC есть в `launcher.log`; VODKA v0.7.7 грузит `mods\*.dll` только `LoadLibraryW`
      (DllMain), без вызова `bbc_mod_init`, а инициализация `custom_radio.dll` зависит от `xinput1_4.dll`.
      Высокая уверенность (по дизассемблированию, прямого наблюдения ошибки нет): loader-notification
      `vicerpf_mods.dll` патчит entry point игры (`0x56A1EC8`) через MinHook раньше, чем `xinput1_4.dll`
      проверяет точные стоковые 14 байт в `inspect_title_image`, и bbc молча пропускает установку entry-hook.
      Собран read-only probe `native/probe/konchelga_probe.rs` (сборка `work/probe/konchelga_probe.dll`,
      SHA-256 `f3ba4782…0543`): в DllMain регистрирует `LdrRegisterDllNotification` (как vicerpf), при
      маппинге заголовка ставит in-memory detour на `InitStations` (RVA `0x01DFF060`, 14 стоковых байт) до
      entry point игры; после оригинала пишет в `VODKA\logs\konchelga-probe.log` `m_TotalStations`,
      `m_NumWheelStations`, станции с `NameHash == 0xEC536D31` (`WheelPosition`, flags, visible), UI-таблицу
      и результат `GetRadioStationUiData(0xEC536D31)`. Тесты 2/2 OK; DLL временно установлен в
      `VODKA\mods`, ждёт одного запуска игры владельцем.

### Сессия 19: лог пробы E2, найден гейт регистрации, мод v0.5.0 установлен
- [x] Владелец запустил игру с probe: `work/backup/konchelga-probe-runE2.log` (идентичен
      `VODKA\logs\konchelga-probe.log`). Результат 4-сторонней проверки: UI-запись **есть**
      (`UI[24] station_hash=0xec536d31`, `GetRadioStationUiData` вернул тот же хеш и иконку),
      но в массиве станций **нет** (`m_TotalStations=141`, `m_NumWheelStations=22`,
      `konchelga_station=false`, `station_slots_valid=141/141`). Значит PSIN/метка приняты,
      блокер — discovery/registration class-16, а не иконка и не WheelPosition.
- [x] Найдена причина в `music_common.dat86.rel` (schema 86): у всех 143 стоковых class-16
      станций есть строка `(station_hash, kind=4)` в таблице внешних ссылок; у нашей станции
      есть объект в индексе и `WheelPosition=24000`, но внешней строки нет. `native_author.py`
      создавал строки только для объектов, на которые ссылаются другие объекты; станция —
      корневой объект, на который никто не ссылается.
- [x] Исправлено в источнике: `native/tools/native_author.py` теперь дописывает корневую
      строку `(hash, 4)` для станции, `native/tools/test_native_author.py` проверяет её;
      тесты 6/6 OK. Добавлен `native/tools/fix_registration.py` — точечныйapatч v0.4.0 → v0.5.0
      точечный патч без пересборки графа: вставляет одну строку `(0xEC536D31, 4)` в конец таблицы ссылок.
- [x] Офлайн-проверено: 143/144 → 144/144 class-16 зарегистрированы; байты объектов, индекс,
      section-таблицы и таблица релокейтов не изменились; граф station → track → sound проходит
      read-back; `music_common` sha256 `56f9ae91…0017` → `049dc7c8…3ddcf3b` (+8 байт).
      `mod check`: 8 файлов, 0 ошибок, 3 ожидаемых warning.
- [x] Мод «Konchelga FM native demo» **v0.5.0** установлен в `VODKA\mods`; `music_common`
      внутри установленного `audio.rpf` совпадает с эталоном `049dc7c8…3ddcf3b`.
      `verify --deep`: `audio.rpf` 105 архивов / 7286 записей / 0 проблем (3 note),
      `data.rpf` 42 архива / 23075 записей / 0 проблем (2 note), `ttdb_ui.ttpf` 0 проблем.
      Отчёт — `native/evidence/registration-fix-e2.json`, лог установки — `work/backup/install-v0.5.0.log`.
- [x] Read-only probe временно переустановлен в `VODKA\mods` (SHA-256 `f3ba4782…0543`),
      чтобы следующий запуск доказал появление станции в массиве даже при отсутствии в колесе.

### Сессия 20: прогон v0.5.0 не помог, найдена функция реестра станций
- [x] Владелец запустил игру с v0.5.0: вторая секция `konchelga-probe.log` полностью повторяет
      диагноз E2 (`m_TotalStations=141`, `m_NumWheelStations=22`, `konchelga_station=false`, UI item
      на месте). External row `(0xEC536D31, 4)` **не sufficient** для регистрации — гипотеза
      сессии 19 опровергнута как полное решение. Лог сохранён в `work/backup/konchelga-probe-runE2-v05.log`.
- [x] Статический разбор `game_scarlett_master.exe` (Capstone, только чтение): `InitStations` (RVA
      `0x01DFF060`) форматирует имена `RADIO_STATIONS_01` и `RADIO_STATIONS_02` (формат по RVA
      `0x0677972c`), ищет соответствующие ресурсы и передаёт найденный список в функцию
      `RegisterRadioList` RVA `0x01984310`.
- [x] `RegisterRadioList` (RVA `0x01984310`) читает счётчик станций из `list+5` (u8) и массив хешей
      из `list+8` (u32, stride 4). Для каждого хеша ищет объект, требует kind 4, создаёт
      `audRadioStation` размера `0x660`, добавляет в `manager+0x40` и увеличивает `+0x840`.
      Значит настоящий реестр — отдельный список, а не только external table в `music_common`.
- [x] Офлайн-поиск этого списка в `core.metadata.rpf`, `data.rpf`, `script.rpf`, `common.rpf`,
      `appdata0.rpf` и `audio.rpf/sfx/core.script.rpf` по 4 подряд идущим хешам стоковых class-16
      не дал результата. Отчёт — `native/evidence/runtime-registry-finding.json`.
- [x] Probe расширен вторым read-only хуком на `RegisterRadioList`: логирует `count`, все хеши
      списка и наличие `0xEC536D31`. Сборка `work/probe/konchelga_probe.dll` SHA-256
      `2b2c0582…ac94`, тесты 2/2 OK; live-лог очищен после бэкапа, новая DLL установлена в
      `VODKA\mods`. Старая DLL из сессии 19 больше не используется.

### Сессия 21: дамп реестра, нативный runtime-register вместо data-only
- [x] Владелец запустил игру с расширенным probe. `RegisterRadioList #1`: `count=141`,
      `konchelga_present=false`, список содержит не joaat-хеши станций, а внутренние ID
      вида `0x0020263d`, `0x00202644`, …; вызовов #2 нет. Лог сохранён в
      `work/backup/konchelga-probe-register-list.log`.
- [x] Поиск точной последовательности ID в уже извлечённых `data.rpf`, `script.rpf`,
      `common.rpf`, `appdata0.rpf`, `audio.rpf/sfx/core.{script,system,streams}.rpf`,
      `core.metadata.rpf` и `packs.rpf` — 0 совпадений. Ресурс, из которого строится список,
      пока не найден; data-only путь остаётся заблокированным.
- [x] Сделан **нативный runtime-register** `native/runtime/konchelga_native_register.rs`:
      после оригинального `RegisterRadioList` ищет загруженный schema-86 music resource по
      сигнатуре `0x045A88EA + schema 86`, по индексу находит наш class-16 объект
      (`0xEC536D31`, `WheelPosition=24000`), создаёт `audRadioStation` размера `0x660`
      **игровым** аллокатором и **игровым** конструктором (`RVA 0x01984410`), добавляет в
      `g_RadioStationManager` и обновляет счётчики/флаг сортировки. Это не WASAPI: звук идёт
      из наших AWC через граф audio-config и игровой аудиодвижок.
- [x] DLL собрана (`work/runtime-register/konchelga_native_register.dll`, SHA-256
      `a8f53492…cb1bb8`), тесты 2/2 OK, установлена в `VODKA\mods\konchelga_probe.dll`;
      live-лог очищен после бэкапа. Инструкция и гейты — `native/runtime/README.md`.

### Сессия 22: откат зависшего runtime-register, безопасный dry-run
- [x] Две попытки владельца запустить игру с DLL `a8f53492…cb1bb8` закончились чёрным экраном:
      `work/backup/konchelga-probe-runtime-register-hang.log` обрывается сразу после дампа
      `RegisterRadioList #1`; строки `native registration:` нет ни разу. Причина — поиск ресурса
      сканировал ~25 ГБ committed-памяти в потоке загрузки, до вызова игрового конструктора.
- [x] Немедленный откат: в `VODKA\mods` восстановлен read-only probe `2b2c0582…ac94`, после чего
      игра снова запускается штатно (подтверждено владельцем до установки dry-run).
- [x] Код поиска ограничен: только приватные read/write регионы ≤64 МиБ, общий бюджет 256 МиБ,
      окно 256 КБ, логи `scan start/end`; `DO_REGISTER = false` — конструктор **не вызывается**,
      только логится найденный meta-указатель. Пересобрано:
      `work/runtime-register/konchelga_native_register.dll` SHA-256 `ed716c92…f32746`, тесты 2/2 OK.
      Dry-run DLL установлена в `VODKA\mods\konchelga_probe.dll`, лог очищен.

### Сессия 23: расшифрован ID реестра, точечный патч списка в памяти
- [x] Dry-run `ed716c92…f32746` загрузился нормально, игра дошла до мира, но лог показал
      `scan budget exhausted mid-region` / `FAILED to find ...`: resource в памяти нет одним
      contiguous-блобом. Лог сохранён в `work/backup/konchelga-probe-dryrun.log`.
- [x] Расшифрован формат ID в `RegisterRadioList`: это **(bank<<24) | external row index**
      schema-86. Проверено по первым 10 элементам: `0x0020263d` → ext row 9789 → Flash FM
      class-16; остальные 9 тоже class-16. Наша станция в v0.5.0 имеет ext row `98222 = 0x17faE`.
- [x] Переписан runtime DLL: больше нет сканирования памяти и ручного ctor. До оригинального
      `RegisterRadioList` добавляется один ID `0x00017fae` в конец списка и счётчик 141 → 142;
      игровая функция сама создаёт станцию из нашего class-16 объекта. Тесты 2/2 OK,
      сборка `work/runtime-register/konchelga_native_register.dll` SHA-256 `2b142bda…edc`,
      установлена в `VODKA\mods\konchelga_probe.dll`, лог очищен. README обновлён.

### Сессия 24: декодировка ID, безопасная DLL, подготовка контрольного запуска
- [x] Аудит без изменений: `konchelga_probe.dll` `2b142bda…edc`, `vicerpf_mods.dll` `0d09b392…`,
      `custom_radio.dll` `681bc7de…`, `mods.ini`: `custom_radio.on = 0`, мод v0.5.0 (8 файлов).
      Из установленного `audio.rpf` извлечён `music_v05` sha `049dc7c8…3ddcf3b`; `fix_registration.py check`:
      ext row **98222**, всего **98223** ext-строк, 144/144 class-16. `work/session24/audit.json`.
- [x] **Офлайн-декодировка 141 ID** (`native/tools/decode_registry.py`, `native/evidence/registry-decode.json`):
      сдвиг 16/20/21 + **0-базировка** дают 141/141, сдвиг 24 — 0/141, 1-базировка — 136/141.
      Кодировка `0x00200000 | row`; наш ID `0x00217FAE` (совпал с кандидатом ревьюера).
      `list=0x10ded7b4c` вне образа игры (base `0x7fffc5630000`, SizeOfImage `0xb06d000`) — куча,
      не статический ресурс; размер региона неизвестен. Заголовок: `0eaaaaaaaa8d00003d26200044262000`.
- [x] Поиск ресурса `RADIO_STATIONS_01/02`: **не найден** (names-индекс, joaat `0x14DA885C`/`0xE39425D0`,
      TOC всех архивов включая `levels.rpf`, exe, `radioschedule.zmt`, 57 извлечённых файлов).
      Отчёт `native/evidence/radio-stations-search.json`; data-only путь остаётся закрытым.
- [x] `native/runtime/konchelga_native_register.rs`: константа исправлена на `0x0021_7FAE` с доказательством;
      запись за границу заменена copy-on-write (`VirtualAlloc`, копия заголовка + 142 ID, оригинал не трогается);
      guard на точный список 141 ID; расширенный лог `list info`/`list patch`/`list_used`;
      удалён непроверенный эксперимент `diag_lookup` с гадаемыми RVA. `rustc --test` — **4/4 OK**.
      Новая DLL `2984b9762245170974b5e6409ed570a6b014adc91e2e52d5e122d2616ecd38c3` установлена,
      старые DLL/лог сбэкачены, live-лог очищен; README обновлён.
- [x] Подготовлены инструкция `native/runtime/SESSION24_CONTROL_RUN.md` и скрипт
      `native/runtime/capture-session24.ps1` (синтаксис проверен). Временный пакет
      `external-native-radio/round4/` (54 файла, манифест с хешами, отчёт ревьюеру) собран.

### Сессия 25: имя и иконка проверены в игре, мод v0.7.0, звук всё ещё тихий

- [x] Сняты логи запуска после сессии 24: `list patch: OK … ID=0x00217fae … count 141 -> 142`,
  `m_TotalStations=142`, `m_NumWheelStations=23`, `konchelga_station=true`, `STATION MATCH …
  WheelPosition=24000`, `UI[24] … match=true`. **Регистрация — проверено запуском.**
- [x] Активная локаль — русский (владелец подтвердил; launcher `gameLanguage: auto`). В v0.5.0
  метки были только в `american_final.rpf`, имя отсутствовало. v0.6.0 добавил 4 метки во все
  13 локалей: владелец увидел **KONCHELGA FM** в колесе. **Имя — проверено запуском.**
- [x] По просьбе владельца станция переименована в **POSHLAYA MOLLY** и получила обложку
  `packs/poshlaya-molly/icon.png`; хеш станции, ID реестра и name64 иконки сохранены. v0.7.0
  установлен; владелец подтвердил новое имя и картинку в игре. **Иконка/имя v0.7.0 — проверено запуском.**
- [x] Звук: владелец подтвердил **тишину** нашей станции в v0.6.0 и v0.7.0, стоковые станции
  играют нормально. DirectStorage-лог под VODKA v0.7.7 недоступен; запросы AWC неизвестны.
- [x] `native/evidence/station-graph-compare.json`: сравнение с Flash FM и стоковыми аналогами;
  нулевые флаги наших class-12/15/17 и `FF…FF` в class-12 `+0x4C` заменены на стоковые значения
  в `native_author.py`. Граф пересобран (`bed87f29…957c`), read-back PASS, стоки не тронуты.
  Тишина сохранилась — фикс необходим, но недостаточен. Строка расписания не добавлялась:
  RadioSim строит треклист из audio-config (`round5/evidence/schedule-report.md`).
- [x] Временный `external-native-radio/round5/` (48 файлов + MANIFEST) запушен для ревьюера;
  round4 с треками владельца оставлен. Удалён отработавший `work/konchelga-native/build-c/audio.rpf`.

### Сессия 26: тела class-16/17 исправлены, мод v0.8.0, звук по-прежнему тихий

- [x] **Проверено офлайн** (`native/evidence/station-body-fix.json`): 494 class-17 — 493 с `+0x10=0x0A00`
  и единственный ноль у нашего TL; 144 class-16 — наша станция единственная с `+0x14=0`.
  Сняты полные тела шаблонов `0x23F2399C` (84 Б) и `0x1C9B892D` (92 Б). Общие объекты
  `0x52286504` (class-21), `0x3A273640` (class-30), `0xC76F5BDA` (kind-32, только external row),
  `0xDA766FFD` (class-22), `0x2BE42A81` (class-28) определены по частоте использования полей
  как разделяемая инфраструктура; новые объекты и дубли строк не создаются.
- [x] **Исправлено в writer'е**: class-16 `+0x10 = -2.0`, refs `+0x14/+0x18/+0x30` переиспользуют
  существующие стоковые external-строки по hash, `+0x1C..+0x2C = 0xFFFFFFFF`; class-17
  `+0x10 = 0x0A00`. `verify_graph` отказывает при дубле/не-базовой строке. Тесты 6/6 OK.
- [x] **Проверено офлайн**: сборка из оригинальных base — `readback` PASS, +7 music/+4 sound,
  стоковые объекты байт-в-байт. Новый `music_common` `2d65cf224697f0bbef4f1b8dfba16b696175eaf831a2ca925798fbb6d403b5f3`,
  `sounds_common` не менялся. Мод v0.8.0 (20 файлов) установлен, music внутри `audio.rpf` совпадает;
  `mod check` 0 ошибок, `verify --deep` 0 проблем.
- [x] **Проверено запуском (владелец, 18.12.2026)**: после v0.8.0 имя/иконка на месте, registration
  142 станции, `UI[24] match=true`; **звук нашей станции отсутствует**, стоковые станции играют
  нормально. Логи — `external-native-radio/round6/logs/`. Вывод: исправление тел необходимо,
  но недостаточно. Со стоками, расписаниями и WASAPI ничего не делалось.

### Сессия 27: эталон звука, v0.9.0, Прогон 1 из 1 — тишина

- [x] **Проверено офлайн до прогонов:** `stock-radio-sound-template.json` прослеживает Flash FM
  от class-16 до AWC. Звуковая музыка использует class-8 header-форму `08 0B 00 01 02` (25 Б,
  duration `+0x0F`, `0C 01` + sref-индекс `+0x15`), class-12 звуковой leaf на 21Б с container/wave
  hash и двумя sref-индексами. У стока 0/3048 class-8 с byte1=0; у v0.7.0 — 2/3050, оба наши.
  Sound-reference table: 198193 строк в base и в v0.7.0 — writer не добавил ни одной.
- [x] **Проверено офлайн:** `schedule-linkage.json` — 0 совпадений `_0xA734530E` с hash_a/hash_b
  звуковых class-12 и stream hash_b RadioSim; `_0x6098A50E` не разрешён. Строка расписания
  **не добавлена**. План `EXPERIMENT_PLAN.md` зафиксировал ровно N=1 прогон.
- [x] **Исправлено и проверено офлайн:** `native_author.py` пишет header-форму class-8, 6 новых
  sound-reference rows по hash, class-12 на 21 Б; тесты 6/6, readback PASS, стоки байт-в-байт.
  Новый `sounds_common` `71a940cad34d79e9605d36dad7fa42723ca1c8c771c5cecf6c6ef663440fa6ad`,
  `music_common` не менялся; мод v0.9.0 (20 файлов) установлен, `mod check` 0 ошибок,
  `verify --deep` 0 проблем.
- [x] **Проверено запуском, Прогон 1 из 1:** владелец сообщил «Тишина». Registration/имя/иконка
  не сломаны (142 станции, `UI[24] match=true`). В `pack-region-reads.txt` только чтения
  `0x6A556F000` (rel `0x9000`); чтений данных AWC за пределами заголовка (rel > `0xA000`) — **0**.
  Вывод: граф звука приведён к эталону, но планировщик по-прежнему не выбирает треки. Прогон 2
  не запрашивался; стоки/расписания/WASAPI не трогались. Логи — `external-native-radio/round7/logs/`.

### Сессия 28: read-only диагностика гейта воспроизведения (один прогон)

- [x] **Проверено офлайн до прогона:** извлечены и независимо разобраны 7 tuning/metadata ZMT
  (`native/evidence/radio-tuning-surfaces.json`). Хеши станций есть только в `radiostationmetadata.zmt`;
  `0x6098A50E`/`0xA734530E` — имена полей PSIN-контейнеров, не хеши станций. Повторная проверка
  расписания (27 групп кандидатов против 79 ID и 405 song hash) дала только WWFM-совпадение;
  строка расписания **не добавлена**. Capstone: в `audRadioStation` vtable не пишется — хук без
  подтверждённой сигнатуры **не ставился** (`native/evidence/static-signature-check.json`).
- [x] **Проверено офлайн/тестами:** `native/probe/konchelga_diag.rs` = registration-патч сессии 24
  (точная проверка 141 ID, copy-on-write, без записи оригинального списка) + read-only дампы полных
  `0x660` объектов нашей станции и Flash FM каждые 2 с ×90 с. Тесты 6/6 OK. DLL
  `1ad11875d748a5909f315bc9f972e2a1b9c516f15a630247cc2e8278e0ca5544` установлена в
  `VODKA\mods\konchelga_probe.dll`; прежняя DLL `2984b976…38c3` и лог сбэкачены в `work/backup/`.
- [x] **Проверено запуском, «Прогон 1 из 1: диагностика (не фикс)»:** владелец подтвердил тишину
  нашей станции и нормальную работу стоковых. Снято 36 тактов дампа (~72 с). Регистрация/имя/иконка
  целы (142 станции, `UI[24] match=true`); settings `+0x360` и категория `+0x370/+0x378` заполнены;
  class-32 playlist-объекты `+0x020/+0x028` созданы; счётчики `+0x600/+0x60C` идут (до `0x323`).
  Но у нашей станции **никогда** нет двух class-208 объектов на `+0x030/+0x038` (у играющего
  контроля они стабильны, с vtable-указателем в образе игры), и нет ни одного чтения данных AWC
  (только rel `0x4000/0x5000/0x9000` внутри пака). Вывод: гейт локализован после выбора трека и
  запуска таймлайна — на открытии потока/создании voice-объекта. Точный отказ-вызов не доказан
  (гипотеза). Отчёт: `native/evidence/playback-gate-diagnosis.json`.
- [x] Временный `external-native-radio/round8/` собран и запушен для ревьюера (round4–7 оставлены).
  Стоки, расписание, WASAPI и второго прогона не было; фиксов в сессии не применялось.
- [x] **Сессия 29 (один прогон, регресс, откат).** Офлайн выведена конвенция class-17: 2289/2289
  стоковых радио-цепочек используют два общих definition-объекта `0xB301223E`/`0x20E07DFF`,
  а name-хеши банков/волн не имеют объектов; проверено на 3 станциях. По измеренной конвенции writer
  переведён на эти объекты, v0.10.0 собран/установлен (read-back PASS, 7/7 тестов, 0 ошибок).
  В «Прогон 1 из 1» владелец сообщил: пустая ячейка — нет имени/картинки, звука нет, сток нормален.
  Логи: `GetRadioStationUiData` вернул `0xA5A5A5A5`, UI-элемент отсутствует; class-208 и чтения
  AWC по-прежнему отсутствуют. Причинная связь смены sref на поломку UI **не доказана** (гипотеза).
  Второй прогон не запрашивался, мод откатан на v0.9.0 (sounds `71a940ca…ad`) до завершения анализа.
  Временный `external-native-radio/round9/` подготовлен для ревьюера.
- [x] **Сессия 30 (захват + офлайн-диагноз, один диагностический прогон, без фиксов).**
  Установка байт-в-байт равна проверенной v0.9.0 (21/21 файлов, deployed-ресурсы, `verify --deep`
  0 проблем) — переустановка не требовалась. Раскладка пака не изменилась: offset `0x6A556F000`,
  AWC на rel `0x1000`/`0x2C1000`; в сессиях 27/28 игра читала заголовок пака (4×4 КБ), в 29/30 —
  0 чтений внутри пака (прежняя «база 0x6A5566000» была ошибкой на 0x9000). Лог пробы содержит
  три запуска: s28 (v0.9.0, UI ок), s29 (v0.10.0, UI сломан), s30 (v0.9.0 после отката, UI
  **по-прежнему сломан**: count 24, элемент отсутствует, `0xA5A5A5A5`). **Откат не вернул UI.**
  Офлайн: у стоковых name-хешей нет sref-строк/объектов (строки 177187/177188 → общие class-17);
  v0.9.0 нарушала конвенцию (4 строки без объектов), v0.10.0 — соответствовала; BankSizes обеих
  наших записей стоковой формы (отличий нет). Диагностический прогон N=1 (DLL `e5c32e33…c13c`,
  7/7 тестов, 24 такта): playlist-объекты есть, известных хешей в них не найдено (`named_hashes=0`
  у обеих станций), class-208 у нас нет, class-13 на `+0x1A8` только на t=32/40 с.
  **Дополнение (после удаления кэша владельцем):** кэш ни при чём — UI остался пустым на чистом
  кэше. **Причина регресса UI найдена:** установка v0.10.0 и откат в сессии 29 делались релизным
  `vicerpf 0.4.0` без поддержки `.patch.json`, поэтому в `data.rpf` лежал непатченный
  `radiostationmetadata.zmt` (1808 Б, 24 строки). Исправлено: v0.9.0 переустановлен патченным
  `work/vicerpf-src/target/release/vicerpf.exe` — таблица 2416 Б, 25 записей, `0xEC536D31` на месте,
  `verify --deep` 0 проблем. Подтверждение имени/иконки в игре — после запуска владельцем.
  Временный `external-native-radio/round10/` запушен для ревьюера; `round4–round9` не удалялись.

### Сессия 31: VISE v0.8.0 как платформа, совместимость и нативный трейсер (2 прогона)

- [x] **Установлено и проверено запуском (прогон 1):** VISE v0.8.0 установлен в `C:\unreal_project\VODKA`
  из официального релиза (SHA-256 бандла `307b6ffc…84982` совпал с `SHA256SUMS.txt`), установщик
  `Install-VISE.cmd /install … -Menu none`. Прокси bbc `xinput1_4.dll` заменён прокси VISE (бэкап
  установщика `xinput1_4.dll.pre-vise.bak` `64098378…0d4b` совпал с нашим). Опциональные плагины — в
  `plugins\.disabled`, `scripts\` пуст, `vise.ini`: `[tracer] enabled=false`. Совместимость с модом:
  `vise.log` `matched target image: build='1.0.2.1' … coff_timestamp=0x6AF783D4`; 142 станции,
  `UI[24] match=true`, `GetRadioStationUiData(0xEC536D31)` вернул хеш и иконку `0x0f1bd6be66f3a428`;
  `vicerpf_mods.dll` прочитал TOC пака (`audio.rpf 0x6A556F000 +0x1000` ×4); проба сняла дампы;
  владелец подтвердил: имя/иконка на месте, сток играет, наша станция молчит.
- [x] **Низкий FPS (прогон 2, проверено запуском):** VISE core без трейсера — **41.45 fps** (фаза 0,
  30 с); нативный трейсер VISE с `unnamed_only=false` (все скриптовые native) роняет до **4.6–5.2 fps**
  (~200 мс/кадр). Виноват трейсер, не VISE core и не мод. После прогона 2 плагин трейсера удалён из
  `VODKA\plugins`, `vise.ini` с трейсером выключенным.
- [x] **Исходники VISE v0.8.0 (прочитано):** смещения и путь публикации радио-станции — в
  `research/vise-0.8.0-*` (менеджер `0x0AB5CDF8`, таблица `+0x40`, count `+0x840`, unlocked `+0x964`,
  rebuild-байт `+0x978`, UI-таблица `+0x8` с записями по 0x18 Б; alloc `0x4F97130`, ctor `0x1984410`,
  init `0x242ECB0`, lock `0xAAD44E0`/`0x4B40`, unlock `0x4D9DAB0`, parser hook `0x5B23F90`,
  vtable `0x61DA110`, reader `0x2462970`; станция `0x660`, метадата `+0x360`, class id `0x10`, key `+0x8`,
  маска категории `0x3C`). Свой `radio.station_add` у VISE заменяет стоковый слот и звук не реализует;
  в доках как рабочий референс указан ViceRadio.
- [x] **ViceRadio:** исходники `src/larp/radio.rs` / `sound.rs` публично **НЕ НАЙДЕНЫ** (GitHub 404,
  в деревьях VISE/VODKA таких файлов нет). Известно только из `docs/ui/radio.md`: станции добавляются
  после стоковых, «одна бесконечная дорожка из собственного декодера»; куда именно идёт звук
  (голос/поток игры или внешний вывод) — неизвестно.
- [x] **Живая сущность радио (проба, launch 7, прогон 2) + офлайн-анализ:** у нашей станции никогда нет
  class-208 (`+0x030/+0x038/+0x190`) и class-13 (`+0x1A8`); у стоковой Flash FM они есть (INITIAL /
  t=14 с / t=26 с). У обеих — class-32 playlist-объекты (`+0x020/+0x028`, t=14 с). **Новое офлайн:**
  наш class-16 дескриптор — 84-байтная копия единственного 84-байтного стокового шаблона `0x23F2399C`
  (невидимый, flags `0xAAA0A012`), а все 22 видимые вещательные стоковые станции — 100–1260 Б с реальным
  class-21 по `+0x14` (у нас 16-байтная заглушка `0x52286504`), 20/22 доп. class-17, 18/22 class-31
  (`+0x24/+0x28`), 16/22 class-56 (`+0x1C`) + class-3 (`+0x20`), 20/22 sound-set tracklist (class-2);
  у нас direct-track из 2 треков и kind-32 `0xC76F5BDA` (нет в базовых music/sounds). Гипотеза
  «отдельный реестр волн» не подтверждается: граф стоковой формы, движок не создаёт даже class-208.
- [x] **Нативный трейсер (прогон 2):** поведение скриптовых native одинаково у нашей и играющей
  стоковой станции (окна w7 vs w10: `DOES_PLAYER_VEH_HAVE_RADIO` 1, `GET_NUM_UNLOCKED_RADIO_STATIONS` 2,
  `GET_RADIO_STATION_NAME` 46, `_GET_RADIO_STATION_INFO` 23, `_IS_RADIO_STATION_TRACK_LIST_UNLOCKED` 21,
  `_ADD_RADIO_*_CALLBACK` по 1, `_PUSH_ENTITY_RADIO_OVERRIDE` 2). Разница только в
  `_FIND_ENTITY_RADIO_SONG_TEXT`/`_ARTIST_TEXT` (0 у нас) и индексе станции (22 vs 7). Ни один скриптовый
  native не открывает bank/wave/stream — гейт внутри аудио-объектов движка.
- [x] **Решение:** `native/evidence/audio-path-decision.json` — рекомендуется **Path A** (нативный
  stream-open: read-only `VISE register_hook` на конструкторы class-208 `0x11746D0`/`0x807D40` +
  сборка с дескриптором видимой стоковой формы); **Path B** (подача как у ViceRadio) — только как
  fallback с явного согласия владельца и после получения исходников/бинарника ViceRadio.
- [x] Временный `external-native-radio/round11/` собран и запушен для ревьюера; `round4–round10` не
  удалялись. Мод не менялся (v0.9.0), хуки на функции игры не ставились, стоки/расписание/WASAPI не
  трогались.

### Сессия 32: дескриптор видимой формы (v0.11.0) + read-only хук class-208, Прогон 1 из 1

- [x] **Фаза 0:** база снята, установленный v0.9.0 байт-в-байт равен эталону; бэкапы (`konchelga_probe.dll`,
  `mods.ini`, `vise.ini`, пакет v0.9.0) — в `work/session32/backup/`, старые логи — в `pre-run-logs/`.
- [x] **Фаза 1 (проверено офлайн + на развёрнутой установке):** собран/установлен **v0.11.0** — одна
  поведенческая переменная: class-16 дескриптор `0xEC536D31` 100 Б по форме минимальной видимой
  стоковой `0xACBC6409` (реальный class-21 `0xEAECC0F3` на `+0x14`, class-30 `0x3A273640`, kind-32
  `0xC76F5BDA`, наш треклист `0x0F1BFFD1` на `+0x40`, `+0x4C=2` литерал без релокации, хвост
  `+0x50→0x2BE42A81`, `+0x54→0xE5297253`, `+0x58→0x949F37D0`, `+0x5C→0x2C638F55`, `+0x60=0`, `+0x10=0.0`).
  Отличие от стока только в `+0x08`, `+0x0C` (24000), `+0x40`; набор полей-релокаций совпадает.
  Звуки намеренно оставлены v0.9.0 `71a940ca…440fa6ad`; `music_common` `ea3a75dc…a8976a14` (11031507 Б;
  +32 Б = +16 Б объект + 4 релокации). Тесты 7/7 OK, readback PASS, mod check 0 ошибок, установка
  патченным CLI; развёрнуто проверено: `radiostationmetadata.zmt` 2416 Б `bf5482c6…`, отдельного
  `patch.json` нет, пак на `0x6A556F000`, `verify --deep` 0 проблем.
- [x] **Фаза 2 (проверено офлайн + запуском):** прологи `0x11746D0`/`0x807D40` и xref на vtable
  `0x61DA2D0` проверены побайтно; собран read-only плагин VISE `konchelga_c208_hook.asi` v0.1.0
  (`native/vise/konchelga_c208_hook.c`, sha256 в `round12/tools/installed_artifacts.sha256`),
  установлен в `VODKA\plugins\`. Оба хука зарегистрированы `status=ok(0)`; детур логирует caller RVA
  и `rcx/rdx/r8/r9` + подсказку `class16`, вызывает оригинал без изменений. Трейсер VISE выключен.
- [x] **Фаза 3 — «Прогон 1 из 1» (N=1, проверено запуском):** владелец: игра загрузилась, fps
  нормальный, имя/иконка на месте, **наша станция по-прежнему молчит**, сток нормален.
  Регистрация цела: 142 станции, `UI[24] match=true`, `GetRadioStationUiData` вернул хеш+иконку,
  `STATION MATCH index=22 settings=0x10e57e1e3 visible=true`. Проба: у контроля Flash FM
  class-208 vtable на `+0x030/+0x038` с t=14 с по t=90 с; у нашей станции **class-208 на
  `+0x030/+0x038` так и не появился** (поля — не указатели); зато появился реальный class-13 на
  `+0x1A8` с t=34 с по t=70 с (19 тактов, ~36 с) и пропал на t=72 с — совпадает с выбором нашей
  станции и переключением на сток; `+0x380` → реальный class-21 `0xEAECC0F3`, `+0x370/+0x378` →
  `0x2BE42A81`. `+0x358` — ложное срабатывание эвристики пробы (первый qword `0x29346a3d0`, не
  vtable образа). Чтения пака: только TOC rel `0x0` ×4 (`+0x1000`), данных AWC (rel >= 0x9000) — **0**.
  Хук: 164 событий (A 83, B 81), caller RVA только `0x11742e7`/`0x807c71`, захвачен стоковый
  объект `+0x038` `0x2930fbbe0`, подсказок `class16` — 0; для нашей станции конструкторы не
  вызывались. Вывод: **гипотеза «форма дескриптора — гейт class-208» опровергнута**; дескриптор
  видимой формы необходим, но недостаточен; оставшийся гейт — между class-13 и созданием class-208.
- [x] Временный `external-native-radio/round12/` собран и запушен для ревьюера; `round4–round11` не
  удалялись. Стоки/расписание/WASAPI не трогались, второй прогон не запрашивался.

### Сессия 33: удаление не нативного пути радио; проверка внешнего материала

- [x] Прочитан весь архив `mods/konchelga radio/implement-game-radio-audio.zip` (распакован в `work/`,
      затем удалён): отдельное браузерное приложение (Vite/React/Tailwind) для сборки `custom-radios/` +
      патч `public/konchelga.patch` (`runtime/install.py --enable-radio`, `app.js`, `test_api.py`,
      CHANGELOG/PROJECT_STATE) + снимок `six/` нашего репозитория. В `six/` 40 отличий — только переводы
      строк, 5 реальных — все про Custom Radio/bbc-mods (`install.py`, `app.js`, тесты, доки).
      **Ничего нового для нативного пути в материале нет**: `native_author.py`, `konchelga_c208_hook.c`,
      `round12/` в `six/` байт-в-байт совпадают с нашими, поэтому тестировать из материала нечего.
      Патч `install.py` прогнан на временной папке: 14/14 тестов OK (но это не нативный путь).
- [x] **Не нативный путь полностью удалён из репозитория:** `mods/konchelga radio/studio/`, `packs/`,
      `runtime/`, `docs/`, `Konchelga Radio.cmd`, `dist/`, `implement-game-radio-audio.zip`,
      `tools/install-bbc-runtime.ps1`; из `work/` удалены `bbc-mods-src`, архив bbc-mods, бэкапы
      `custom_radio*.dll`, `vodka-mods.ini*`, bbc-логи и распакованный внешний материал.
- [x] **Удалено из локального VODKA:** `bbc_mods.dll`, `mods\custom_radio.dll`, `custom-radios\`,
      `mods.ini`, `character-swap.ini`, `intimacy-keys.ini`, `xinput1_4.dll.pre-vise.bak`,
      `logs\character-swap.log`, `logs\undress-log.txt`. Остались только нативный путь и VISE:
      VISE v0.8.0 + `plugins\konchelga_c208_hook.asi`, `mods\vicerpf_mods.dll`, `mods\konchelga_probe.dll`,
      нативный мод «Konchelga FM native demo» v0.11.0 (`mods\rpf\*`, `mods\vicerpf\packages\*`).
- [x] Активные документы переписаны под нативный путь: `README.md`, `AI_CONTEXT.md`, `mods/README.md`,
      `tools/README.md`, `docs/GAME_ENVIRONMENT.md`, `docs/MODDING_NOTES.md`, `docs/RADIO_RESEARCH.md`,
      `docs/ROADMAP.md`, `docs/TOOLS.md`, `mods/konchelga radio/README.md`,
      `external-native-radio/BRIEF_FOR_EXTERNAL_AI.md`, `.gitignore`. Исторические записи сессий 1–32
      в `CHANGELOG.md`/`PROJECT_STATE.md` оставлены как архив; активных инструкций и кода не нативного
      пути в репозитории нет.
- [x] Прогонов в игре в этой сессии не было; мод v0.11.0 и плагин хука остаются установленными.

### Сессия 34: интеграция Round 13 — sound-set class-2 (патч + ТЗ), офлайн A/B, установка B (v0.12.0)

- [x] Прочитан материал `implement-in-game-radio-audio.zip`: лендинг (Vite/React) + `TZ.md` (Round 13),
  `sound-set.patch`, `OFFLINE.txt`. Патч применён к коммиту `2529635…`: в `native_author.py` добавлен
  режим `playlist_sound_set` (class-17 треклист 76 Б: `+0x44 → class-2 set` 20 Б, `+0x48=0`, две
  ссылки kind 4 на class-15 треки), добавлен `native/tools/build_ab.py` (офлайн A/B, ничего не ставит).
  `TZ.md`, `OFFLINE.txt`, `sound-set.patch`, `EXPERIMENT_PLAN.md` — в `external-native-radio/round13/`;
  zip убран из репо в `work/backup/`.
- [x] **Проверено офлайн:** тесты `test_native_author.py` 7/7 OK; `build_ab.py` собрал A и B в
  `work/konchelga-ab13/`: A music `ea3a75dc…a8976a14` (11031507 Б) == v0.11.0; B music
  `9c88d107…09a03497` (11031539 Б); sounds `71a940ca…440fa6ad`; readback A/B PASS; хеши и размеры
  совпали с `OFFLINE.txt`. Граф B: добавлен class-2 `0x4A69CA61` (20 Б, `02 aaaaaaaa 000000 02000000`,
  ссылки на треки `0x29C9079D`/`0x8F405242`), треклист `0x0F1BFFD1` 76 Б (`+0x44`→set, `+0x48=0`),
  ext rows 98223→98224, ext_rel +1; class-16 структурно тот же (сдвинулся только номер строки `+0x40`).
  Доказательства: `native/evidence/sound-set-ab13.json`.
- [x] **Установлено B (мод v0.12.0):** в копии пакета v0.11.0 заменён ТОЛЬКО music на B
  (`9c88d107…`), установлено патченным `work/vicerpf-src/target/release/vicerpf.exe` (слой vodka).
  Проверено: `mod list` 0.12.0 (20 файлов), `mod check` 0 ошибок, `verify --deep` 0 проблем
  (audio 105/7286, data 42/23075, ttdb 0); извлечено из слоя: music `9c88d107…` (11031539 Б),
  sounds `71a940ca…`, BankSizes/packlist/AWC/`radiostationmetadata.zmt` (2416 Б `bf5482c6…`)/локали —
  без изменений. TOC заново: пак `0x6A556F000` (7213184 Б), AWC rel `0x1000` (2879616 Б) и
  `0x2C1000` (4325504 Б). Бэкап A (v0.11.0) — `work/session33/backup/konchelga-native-v11-package`.
- [x] **Прогон 1 из 1 (Round 13, контроль) — регресс UI, откат на A:** владелец сообщил, что наша
  станция исчезла из радиоколеса (нет слота/иконки/названия), стоковые в порядке; звук оценить не
  удалось. Проба: `list patch OK appended ID=0x00217fae`, но `post#1 m_TotalStations=141`,
  `konchelga_station=false`, `INITIAL ours: station not found in manager`; `UI[24]` в UI-таблице есть
  (`match=true`), но колесо рисует станции из менеджера. **Причина (проверено офлайн):** в probe DLL
  зашит `STATION_LIST_ID = 0x00217FAE` (`0x200000 | 98222`) — верен для A, где строка станции 98222;
  B добавляет external-строку class-2 set, строки сдвигаются: B 98221 set, 98222 tracklist,
  **98223 station** → правильный ID `0x00217FAF`; проба добавила старый ID, указывающий на class-17
  tracklist, поэтому `InitStations` создал 141 станцию без нашей. Это регресс ID пробы, а не отказ
  движка от class-2 sound-set; B в игре фактически не проверен. Чтений AWC 0, хук 160 событий
  (A 82/B 78), `class16` подсказок 0. **Откат на A (v0.11.0) выполнен** патченным CLI: `mod list`
  0.11.0, music `ea3a75dc…` (11031507 Б), sounds `71a940ca…`, metadata 2416 Б `bf5482c6…`, пакет
  равен бэкапу v0.11.0, `verify --deep` 0 проблем. Второй эксперимент без согласования не запускался.
  Отчёт: `external-native-radio/round13/REPORT_FOR_REVIEWER.md`.
- [x] **Исправление пробы (без второго прогона до фикса):** `konchelga_stream_diag.rs` теперь динамически
  вычисляет ID реестра из загруженного music-ресурса (`station_ext_row`: строка external-таблицы с
  hash `0xEC536D31`, kind 4 → `0x200000 | row`), fallback — прежняя константа. Rust-тесты 7/7 OK;
  новая DLL `e01a8791…9addf` установлена в `VODKA\mods\konchelga_probe.dll` (старая `e5c32e33…` — в
  `work/session34/backup/`). Офлайн-проверка парсера: A → row 98222 / `0x00217FAE`, B → row 98223 /
  `0x00217FAF`. B (v0.12.0) переустановлен: `mod list` 0.12.0, deployed music `9c88d107…`
  (11031539 Б), sounds `71a940ca…`, metadata `bf5482c6…` 2416 Б, `verify --deep` 0 проблем; логи
  очищены для нового прогона. Доказательства: `native/evidence/probe-dynamic-id.json`. Прогон с
- [x] **Повторный прогон с динамической пробой — снова регресс:** `native registration: scan budget
  exhausted mid-region` (скан 256 МиБ на хуке `RegisterRadioList` не нашёл music-ресурс), динамический ID
  остался 0, сработал fallback `0x00217FAE` → снова `m_TotalStations=141`, `konchelga_station=false`,
  станции нет в колесе. **Решение:** откатить динамический скан; собрать пробу с константой под B:
  `STATION_LIST_ID = 0x00217FAF` (`0x200000 | 98223`), Rust-тесты 7/7 OK, DLL `4728cf60…0018ac`
  установлена в `VODKA\mods\konchelga_probe.dll` (динамическая `e01a8791…` — в
  `work/session34/backup/`). B v0.12.0 остаётся установленным (music `9c88d107…`, 11031539 Б,
  `mod list` 0.12.0); логи очищены для нового прогона. Доказательства: `native/evidence/probe-id-b13.json`.
  Прогон с этой пробой ещё не выполнялся.

### Сессия 35: рефактор репозитория (e735238), Round 14 — кандидат C (v0.13.0), офлайн-сборка и установка

- [x] **Рефактор репозитория `e735238` (19.12.2026 01:08, запушен владельцем/другим агентом):**
  `mods/konchelga radio/native/` → `mods/konchelga_radio/`, временные бандлы `external-native-radio/`
  (round4–13) удалены из репозитория, добавлены `mods/konchelga_radio/README.md` и
  `vise/konchelga_stream.c` («VISE stream plugin», якобы решающий звук). **Проверено чтением кода:**
  `konchelga_stream.c` — пустышка (хук только пишет в лог `triggering stream...` и вызывает оригинал,
  никакого стрима не запускает); утверждение README о решённом звуке неверно. Плагин удалён
  (`git rm`), README переписан честно. Пути в активных доках обновлены на `mods/konchelga_radio/`.
- [x] **Прогон B с исправленной пробой `0x00217FAF` (выполнен владельцем после коммита `3f03bb3`,
  00:34–00:36; в отчётах сессии 34 ещё не был отражён):** станция зарегистрировалась и появилась в
  колесе — `list patch: OK appended ID=0x00217faf at index 141; count 141 -> 142`,
  `post#1 m_TotalStations=142 m_NumWheelStations=23`, `konchelga_station=true`, `visible_stations=23`,
  `max_visible_wheel_pos=24000`, `UI[24] match=true`; у нашей станции появился class-13 на `+0x1A8`
  (t=40 с, 26 замеров). **Но class-208 на `+0x030/+0x038` не создались, чтений AWC 0** (в
  `vicerpf_mods.log` только 4 чтения TOC пака `0x6A556F000 +0x1000`), звука нет; хук 239 событий
  (A 119/B 120), `class16`-подсказок 0. В 00:37 выполнен откат на A (v0.11.0) + старая проба
  `e5c32e33…` (`0x00217FAE`). Логи: `work/session34/run2/`. Вывод: регистрация sound-set B работает,
  гейт дальше; следующий кандидат меняет только sounds.
- [x] **Интегрирован ответ внешнего ИИ (Round 14, кандидат C) в новую раскладку:** сохранён
  `mods/konchelga_radio/tools/build_c.py`; `mods/konchelga_radio/konchelga.json` —
  `playlist_sound_set=true`, `awc=assets/audio/...`; ассеты владельца восстановлены из коммита
  `3f03bb3` в `mods/konchelga_radio/assets/` (`audio/*.awc` — AWC треков, `icons/*.png` — иконки,
  `demo/*` — демо-ассеты); в `mods/konchelga_radio/.gitignore` добавлены `!assets/` и `!assets/**`.
  Файла `vise/konchelga_stream.c` после рефактора — удалён (см. выше).
- [x] **Проверено офлайн:** `python "mods/konchelga_radio/tools/test_native_author.py"` 7/7 OK;
  `python "mods/konchelga_radio/tools/build_c.py"` собрал C в `work/konchelga-build-c/` и воспроизвёл
  эталон байт-в-байт: music `9c88d107…09a03497` (11031539 Б, тот же, что B), sounds
  `d38c1444…4593be3fbe` (15574603 Б), `byte_identical=true`; readback PASS. Отличие C от B только в
  sounds: 4 новых объекта, +2 sref-строки (в B/v0.9 было +6); class-12 листья `0x3a80d69f`/`0x70af47e1`
  ссылаются на стоковые общие class-17 definition-строки 177187 (`0xb301223e`) и 177188 (`0x20e07dff`),
  class-8 заголовки как у стоковых (у `0xd1449318` leaf-row 198196 → 198194). Доказательства:
  `mods/konchelga_radio/evidence/build-c-offline.json`, план — `evidence/SESSION35_CANDIDATE_C.md`.
- [x] **Собран и установлен пакет C (v0.13.0):** `work/konchelga-native/staging-v0.13.0` = пакет B
  v0.12.0 с заменённым `audio.rpf/core.metadata.rpf/eea904bacae41bbe` (sounds `d38c1444…`) и версией
  0.13.0. `mod check` 0 ошибок (2 ожидаемых warning); установка патченным CLI (слой vodka); `mod list`
  0.13.0 (20 файлов); извлечено из слоя: music `9c88d107…` (11031539 Б), sounds `d38c1444…`
  (15574603 Б); `verify --deep` 0 проблем (audio 105/7286, data 42/23075, ttdb 0); TOC: пак
  `audio.rpf/854b3f0cd21c8679.rpf` на `0x6A556F000` (7213184 Б), AWC rel `0x1000` (2879616 Б) и
  `0x2C1000` (4325504 Б). **Проба переустановлена:** `4728cf60…0018ac` (`STATION_LIST_ID=0x00217FAF`),
  т.к. после отката 00:37 на диске была старая `e5c32e33…` (`0x00217FAE`). Логи очищены; бэкапы —
  `work/session35/`. Прогон C в игре ещё не выполнялся; сценарий — `evidence/SESSION35_CANDIDATE_C.md`.

### Сессия 36: прогон C (v0.13.0) — тишина; sref-гипотеза опровергнута как полное решение; завершение рефакторинга

- [x] **Проверено запуском (владелец, 19.12.2026):** после установки C (v0.13.0: music B `9c88d107…`
      + sounds `d38c1444…`, проба `4728cf60…` / `STATION_LIST_ID=0x00217FAF`) наша станция снова
      **только иконка и название, звука нет**; стоковые станции в порядке. Регистрация/имя/иконка целы.
      **Комбинация «видимый дескриптор + class-2 sound-set + стоковая sref-конвенция» поток не открыла** —
      гипотеза сессии 35 опровергнута как полное решение.
- [x] **Телеметрия прогона C снята по логам (19.12, 02:03; логи 01:46–01:48):**
      `konchelga-probe.log`: `list patch: OK appended ID=0x00217faf at index 141; count 141 -> 142`;
      `post#1 m_TotalStations=142 m_NumWheelStations=23`, `konchelga_station=true`, `visible_stations=23`,
      `max_visible_wheel_pos=24000`, `UI[24] match=true`; у нашей станции class-13 на `+0x1A8` в t=34, 44,
      46, 48, 50, 52, 54, 56, 58 с (9 замеров), class-21 `0xEAECC0F3` на `+0x380`, class-16 `0xEC536D31`
      на `+0x360`. **Class-208 на `+0x030/+0x038` отсутствует** (у контроля Flash FM `+0x038` — class=208
      в 36 замерах); `+0x358` — ложная эвристика пробы (class=16). `vicerpf_mods.log`: 562 чтения
      `audio.rpf`, внутри диапазона пака (`0x6A556F000`, 7213184 Б) только 4 чтения TOC (`rel 0x0`,
      `+0x1000`), **чтений AWC 0** (rel ≥ `0x9000` — 0). `konchelga_c208_hook.log`: 151 событие (A 74,
      B 77), `class16`-подсказок 0; `vise.log`: плагин `konchelga_c208_hook.asi` загружен (loaded=1,
      failed=0), трейсер выключен; fps 32.5–60.2 (последний 35.3). Мод v0.13.0 оставлен установленным.
      **Логи и сводка запушены для внешнего ИИ:** `mods/konchelga_radio/evidence/run-c/`
      (`konchelga-probe.log`, `vicerpf_mods.log`, `konchelga_c208_hook.log`, `vise.log`, `launcher.log`,
      `vise.ini`, `mods.json`, `run-c-summary.json`, `install/`). В `.gitignore` — исключение
      `!mods/konchelga_radio/evidence/run-c/**`, в `.gitattributes` — `-text` для точных байт логов.
- [x] **Завершён рефакторинг, не доделанный в сессии 35:** удалены superseded-файлы (`runtime/`,
      `probe/konchelga_probe.rs`, `probe/konchelga_diag.rs`, `tools/fix_registration.py`,
      `tools/build_ab.py`, `station.json`, `round3-result/workbench/`, `round3-result/tools/round3_patch.py`,
      `round3-result/templates/`); восстановлены недостающие ассеты владельца (2 mp3 + 2 opus) и 2 demo-ogg
      в `assets/`; отчёты раундов 4–13 и research-выжимки возвращены в `research/rounds/` (полные бандлы
      с логами/бинарниками остаются в git-истории `3f03bb3364`); добавлен `evidence/refactor-audit.json`;
      починены пути в активных доках (`AUTHORING.md`, `TEST_PLAN.md`, `AUTHORING_TEST_PLAN.md`,
      `probe/README.md`, `docs/RADIO_RESEARCH.md`).
- [x] **Поворот (офлайн-анализ, не фикс):** 14 раундов одиночных правок графа звука не дали. Конкретные
      НЕисследованные аномалии из `evidence/playback-gate-diagnosis.json` (сессия 28): у нашей станции
      `+0x018` → class-96 (у играющего стока — class-16), `+0x358` не инициализирован (fill `ff06ff06…`,
      у стока реальный объект `0x3b0ec3b0`); инициализированных полей заметно меньше (50/204 против 98/204
      на InitStations; 74/204 против 116/204 после выбора). Движок инициализирует наш объект станции по
      ДРУГОМУ пути. Следующий шаг — read-only диагностика этого пути (`evidence/NEXT_DIAGNOSTIC.md`),
      а не ещё одна правка графа.

## Не проверено (честно)

- **Стена 10 закрыта прогоном 16:** у v0.25.0 станция получает 5/6 категорий, на конце первого
  трека `weighted_list=3`, `program_select` выбирает `0xaca2a0c4`, создаётся второй type-1 поток
  (`w44=0`) и через 0.125 с — class-208 (`0x2930fd6c0` на `+0x030`).
- **Звук ещё не проверен (стена 11):** class-208 в прогоне 16 жил 0.15 с при активной станции
  (переключение на `0x0d1d1def` в t=239781), чтений нашего AWC в паке 0. Прогон 17 (v0.25.0 +
  хуки v0.4.2 + новая проба): слушать POSHLAYA MOLLY ~5 минут.
- **Открытые вопросы:** заиграет ли class-208 и прочитает ли наш AWC (`rel ≥ 0x9000`); почему
  веса не-музыки у нас меньше, чем у Flash FM (advert 0.1119 против 3.0, `0x68dcf72c` 4.5 не
  попал) — вероятно, per-station per-category state `st+0x3d0`; type=2/type=3 pick/setup для
  нашей станции в прогоне 16 не попали в лог из-за троттлинга (v0.4.2 пишет их без троттлинга).
- **Опровергнуто запуском:** форма дескриптора (v0.11.0–v0.13.0), `byte1` треклиста (v0.22.0),
  имя волны = имя банка (v0.24.0, прогон 14), один wrapper-музыка (v0.24.0, прогон 15), удаление
  class-30 (v0.19.0, прогон 9), горячие хуки (прогон 13, 1 fps). Полный реестр — `docs/KONCHELGA_ROADMAP.md`.
- **Не разобрано офлайн:** `0x1174840` (type=2 объект), `0x2457d60` (type=4), `0x12deb60`
  (заполнение type=3 entry), `0x51cca70` (проверка handle), кто заполняет `st+0x3d0` (таблица
  per-category state), fallback `0x245f000`, веса `0x1cb910` (обработчики классов 35/36/38/5).

## Следующие шаги (сессия 54, после прогона 17)

1. **Прогон 17 (read-only, ~5 мин):** POSHLAYA MOLLY (слушать до конца первого трека и ≥ 60 с
   после появления class-208), затем Flash FM. Ожидание: class-208 живёт и играет; в
   `vicerpf_mods.log` — чтения нашего пака (`0x6A556F000`, `rel ≥ 0x9000`); в хуках — `stream_pick`/
   `stream_setup` type=2/type=3 для `0xec536d31`, `track_select` для `0xaca2a0c4`.
2. **Если звук есть** → стена 11 закрыта; стена 12: свои немузыкальные TL (джинглы/анонсы) вместо
   стоковой вставки `0xaca2a0c4` (track `0x10E5700E0`).
3. **Если class-208 есть, а звука/AWC нет** → разбирать цепочку class-208 → провайдер → AWC
   (наш пак, stream name/bank, class-19 RTT/RTB, class-8/leaf, BankSizes).
4. **Ускорить окно немузыки (опционально):** разобрать веса `0x1cb910` и `st+0x3d0`, чтобы
   немузыкальные вставки выбирались раньше конца трека (сейчас ~206 с).
5. Откат: данные — `staging-v0.24.0`; хуки v0.4.1 — `work/session52/backup/`; проба прежняя —
   `work/session52/backup/konchelga_probe-v0.18.0.dll`.

## Сессия 37 (19.12.2026) — substitution-тест установлен (ждёт прогон владельца) + офлайн-RE заполнения class-32

- **Substitution-тест (адаптирован под замечание владельца «на Flash FM много музыки»):** заменены не
  один слот `good_4_u`, а **все 72 музыкальных банка** пака Flash FM нашими AWC (трек «Буду твоим
  пёсиком», 196.341 с; все 4 325 504 Б, stream id = `joaat(банк)&0x1FFFFFFF`; для банка `unwitten`
  stream name `unwritten` — стоковая опечатка). Идентификаторы и DJ-болтовня (97 записей) не тронуты.
  **Прогон 1 (мод v0.2.0): исход B** — владелец: на Flash FM нет ни музыки, ни болтовни диджея; остальные
  станции в порядке; POSHLAYA MOLLY без звука. Логи сняты в `evidence/run-sub/`. **Откат выполнен и
  проверен:** в списке только v0.13.0, `good_4_u.awc` снова 2 908 736 Б sha `701f8d53…`, 169/169 записей
  пака совпали со стоком, `verify --deep` 0 проблем (`evidence/run-sub/rollback-v1/`).
- **Причина прогона 1 — ошибка конструкции теста, а не доказанный отказ AWC:** таблица `BankSizes`
  (`audio.rpf/core.metadata.rpf/85428c98e5b4a8a6`) хранит для каждого радио-банка его точный размер
  (например `good_4_u`: hash `0x819ecf49`, size `0x2C6240`=2 908 736); v0.2.0 заменил 72 файла на
  4 325 504 Б, **не обновив таблицу** → игра не находит банк по (hash, size) → тишина (в т.ч. без
  болтовни, т.к. трек не стартует). Документация vicerpf: «Such a bank must keep its size». Логи:
  пак Flash FM читался только header+TOC, но чтения AWC не попадают в этот лог и у рабочих станций.
  **Прогон 2 (мод v0.3.0) установлен и ждёт владельца:** те же 72 AWC + `BankSizes` с 72 записями
  Flash FM, size/size2 = 4 325 504 (на базе v0.13.0, 5957 записей; наши 2 банка сохранены). Проверено:
  `mod check` 0 ошибок, `mod list` 2/2, извлечённый `good_4_u.awc` sha `8a2e9661…`, 72/169 записей пака
  нашего размера, `verify --deep` 0 проблем; логи очищены (`evidence/run-sub/setup-v2/`). Если и прогон 2
  молчит — тогда чинить `make_awc.py` под стоковую музыку (`0xBD`-поток маркеров, stream1 =
  `cid|0x20000000`, header end `0x48`; стоковые отличия зафиксированы в этом же разборе).
- **Прогон 2 (v0.3.0) — чистая изоляция:** владелец: на Flash FM слышны перебивки и болтовня диджеев,
  **музыка по-прежнему молчит**; остальные станции OK; POSHLAYA MOLLY без звука. Значит `BankSizes`
  был причиной полной тишины прогона 1 (пак снова находится), а AWC из `make_awc.py` игра не играет.
  Логи — `evidence/run-sub/run2/`; откат v0.3.0 проверен (только v0.13.0, `good_4_u` sha `701f8d53…`,
  `BankSizes` 5957 записей со стоковыми размерами 72 банков, `verify --deep` 0 проблем) —
  `evidence/run-sub/rollback-v2/`.
- **`make_awc.py` переписан под стоковый музыкальный AWC:** header end `0x48`, 4 тега `0x48/0x55/0xA3/0xBD`;
  таблица потоков `(0,3)`, блок `0x200000` (`extra0`, `[0, alt]`), слова потоков `0x60000000` и
  `cid|0x20000000`; layout `A3 → 0x48 → 0xBD → 0x55` (16-выравнивание); `0xBD` = маркеры по 16 байт
  `{u32 key, u32 value, u64 pos}`: `trackid` (0x3EB), `intro`, `beat` (32.0/2.0), 4 `dj`-ключа, `outro`;
  `--markers`/`--title-id`. Наши треки пересобраны: `budu` 4 325 664 Б (9 маркеров), `rayskiye` 2 879 760 Б.
- **Прогон 3 установлен (ждёт владельца):** (1) станция **v0.14.0** — новые AWC + 6 class-19 объектов
  `RTT_/RTB_/RTDJ_` для обоих треков в `music_common` (sha `63938545…e1827`) + размеры наших 2 банков
  в `BankSizes` (4 325 664 / 2 879 760); (2) substitution **v0.4.0** — 72 банка Flash FM с новым AWC
  (маркеры скопированы из стоковых AWC по банкам, позиции подогнаны под 196.341 с; значения
  trackid/beat/dj совпадают со стоковыми class-19) + `BankSizes` по фактическим новым размерам
  (4 325 712…4 326 080). Проверено: `mod check` 0 ошибок, `mod list` 2/2, извлечённые `music_common`
  и `BankSizes` совпадают, `verify --deep` 0 проблем; логи очищены (`evidence/run-sub/setup-v3/`).
  Сценарий прогона: Flash FM ~30 с (исход A → AWC исправен), затем POSHLAYA MOLLY ~30 с (звук →
  станция работает end-to-end). После — откат substitution-мода; при регрессе станции — откат на v0.11.0.
- **Краш загрузки после установки v0.14.0 + v0.4.0 (3 попытки) — причина найдена и исправлена:**
  `0xC0000005` в `0x133af93` (парсер категорий `0x133af30`→`0xf3d620`, вызывается из `InitStations`
  через `0x133a950`→`0x133ac30`). Парсер читает dword по `[station+0x360]+0x61` — на 1 байт за
  пределами нашего 100-байтного class-16. В v0.13.0 class-16 был последним объектом data-секции и
  байт после него в памяти был 0; в v0.14.0 сразу за ним оказались добавленные class-19 объекты
  (`0x13` = класс `RTT_852BF263`) → count `0x13000000` (ровно `r12` в дампе краша) → цикл уходит в
  незамапленную память. Откат выполнен (v0.13.0, сток `good_4_u`, `music_common` `9c88d107…`,
  `BankSizes` `a1dd1fae…`, `verify --deep` 0 проблем). **Исправление:** 16 нулевых байт между нашим
  class-16 и добавленными class-19 объектами (`native_author.append_objects(pad_before=16)`,
  `author_track_meta.py`); в новом blob dword@class16+0x61 = 0. `music_common` v0.14.0-fixed:
  11 031 787 Б sha `bc4c1e80…783089`; тесты 7/7 OK. **Переустановлено (ждёт прогон 4):** v0.14.0-fixed
  + substitution v0.4.0; `mod list` 2/2, `music_common` sha `bc4c1e80…`, 6 class-19 на месте,
  `good_4_u.awc` 4 325 968 Б sha `9a63f0d4…`, `verify --deep` 0 проблем; логи очищены
  (`evidence/run-sub/crash-run3/`, `evidence/run-sub/setup-v4/`).
- **Офлайн-RE (задача 2) — гейт найден и это НЕ class-17 и НЕ radioschedule.zmt:** функцию, пишущую
  массивы class-32, нашли — RVA **0x11B0BD0** (слот 22 vtable `0x61DA120`, вызывается из `0x11B0A90` ←
  `0x245E150` ← станционный апдейт `0x2199C0`). Она берёт `id = 0x4E66270([[desc+0x18]+0x0C])` — это хеш
  звука трека (`joaat(sound_name)`, у стока `good_4_u` = `0x124EE6F9`), и ищет в audio-config **class-19**
  объекты с именами `RTT_/RTB_/RTMCI_/RTA_/RTDJ_<id>` (строки `RTT_%08X` и т.д. в `.rdata` 0x6786525…,
  поиск `0x4E7E0F0(store 2, hash, class 0x13=19)`): RTT → `+0xB8/+0xBC/+0xC0`, RTB → `+0xC8/+0xCC/+0xD0`,
  RTMCI → `+0xD8…+0xE0`, RTA → `+0xE8…+0xF0`, RTDJ → поля станции `+0x374/+0x378/+0x37C/+0x380`.
  У наших треков (`0x852BF263`, `0xD1449318`) таких объектов нет (native_author их не создаёт) — поэтому
  массивы пусты, что и видно в прогоне C. Сток: у всех 72 треков Flash FM есть RTT/RTDJ (RTB — 70/72),
  RTMCI/RTA отсутствуют и в базе (0 из 2704 class-15). Отчёт: `evidence/playlist-population-re.json`,
  инструмент `tools/track_meta_report.py`, отчёт по нашим трекам `evidence/track-meta-report.json`.
- **Подготовлен (НЕ установлен) следующий эксперимент:** `tools/author_track_meta.py` офлайн добавляет
  class-19 `RTT_`/`RTB_` нашим трекам в `music_common` (значения — плейсхолдеры: RTT key `0x3EB`, RTB
  `[{1000,0x220},{duration-1000,0x2}]`, RTDJ не добавляется). Кандидат собран в
  `work/session37/prep-v0.14.0/music_common.bin` (sha256 `c44d2827…86f6a0`), read-back PASS; в игру не
  ставился. Отчёт — `evidence/track-meta-prep-report.json`. Семантика RTT key и второго поля RTB пока не
  разобрана (честно отмечено в отчёте).
- **Расписание:** строка `radioschedule.zmt` на этом пути не читается — условный эксперимент со строкой
  расписания не готовился (условие задачи не сработало).

## Сессия 38 (19.12.2026) — прорыв: наш AWC зазвучал нативно (Flash FM); полная сетка cue-точек; v0.15.0

- **Запуск 4 (v0.14.0-fixed + substitution v0.4.0):** владелец услышал нашу музыку на Flash FM
  **нативно, мировым звуком** (в машине и из машины после выхода). Нюансы: трек играл отрывисто
  (только начало и конец), после смены трека заиграла стоковая музыка; POSHLAYA MOLLY без звука.
  Логи — `evidence/run4/`; вывод: формат AWC рабочий, «AWC отвергается» снято. У нашей станции в
  run 4 class-19 уже читались (`playlist +0xB8 count=1`, `+0xC8 count=2`, указатели непустые), но
  плейсхолдеры (2 cue-точки + RTDJ) недостаточны.
- **По спеке `evidence/NEXT_STEP_FULL_TRACK.md`:** полная 7-точечная сетка cue-точек как у стокового
  good_4_u (1704/24425/53340/76062/116531/128110/168953 мс от 169591 мс; флаги
  0x20/0x50/0x20/0x70/0x10/0x71/0x2), масштабированная на длину трека: `budu` [1973, 28278, 61753,
  88059, 134911, 148317, 195602] мс, `rayskiye` [1392, 19949, 43565, 62123, 95176, 104633, 137992] мс.
  `make_awc.py`: beat-маркеры = сетка, trackid=0x3EB, intro=0, outro≈dur-1000, dj-маркеры убраны;
  `author_track_meta.py`: RTT {0,0x3EB}, RTB = та же сетка (совпадает с AWC побайтно), RTDJ не
  создаётся, pad_before=16 сохранён. Проверено: AWC beats == RTB.
- **v0.15.0 установлена (только станция; substitution-мод снят, сток Flash FM восстановлен):**
  AWC `budu` 4 325 680 Б / `rayskiye` 2 879 776 Б (10 маркеров), `music_common` sha
  `77fc59d4…e1e0` (RTT/RTB, без RTDJ, dword@class16+0x61=0), `BankSizes` 5957 записей (наши 2 банка
  = новые размеры, 72 банка Flash FM — стоковые). `mod check` 0 ошибок, `mod list` только v0.15.0,
  извлечённые файлы совпадают, `verify --deep` 0 проблем; логи очищены (`evidence/run5/setup/`).
  Отчёт — `evidence/run5-result.json`. Ждёт прогон 5: POSHLAYA MOLLY ~40 с (полный ли трек, мировой
  ли звук, смена трека), проверить по логам class-208 на `+0x030/+0x038`, playlist `+0xB8/+0xC0`
  непустые. Откат при регрессе — `work/session33/backup/konchelga-native-v11-package`.

## Сессия 39 (19.12.2026) — запуск 5: тишина при заполненных class-19; эксперимент B-lite (class-16 клон Flash FM, v0.16.0)

- **Запуск 5 (v0.15.0):** стоковые станции в порядке; POSHLAYA MOLLY без звука. Логи — `evidence/run5/`:
  `playlist +0xB8 count=1`, `+0xC8 count=7` (полная сетка RTB), указатели непустые, class-13 на
  `+0x1A8` есть, **class-208 нет** → гейт на триггере воспроизведения, не в метаданных/AWC/сетке.
- **Эксперимент B-lite (v0.16.0):** class-16 нашей станции заменён на полную копию class-16 Flash FM
  (`0x89290E4E`, 392 Б, 47 external refs: классы 3/17/21/22/23/28/30/31/56), изменены только `+0x08`
  (`0xEC536D31`), `+0x0C` (24000) и `+0x40` (наш треклист `0x0F1BFFD1`, ext row 98222); остальные 44
  ref — стоковые строки Flash FM; объект Flash FM не тронут; class-19 RTT/RTB, AWC, `BankSizes` — как
  в v0.15.0. Сборка `work/session39/build_v0160.py`; read-back PASS (47/47 refs валидны, 47/47
  reloc, прочие объекты/таблицы не изменены), тесты 7/7 OK. `music_common` sha `e685abb9…91e7`.
  Установлено: `mod list` v0.16.0, из слоя совпадает, `verify --deep` 0 проблем; логи очищены
  (`evidence/run6/setup/`). Отчёт — `evidence/run6-result.json`. Ждёт прогон 6: POSHLAYA MOLLY ~40 с.
  Исход A (звук) → форма дескриптора = гейт; исход B (тишина) → Path A: формат строки
  `radioschedule.zmt` по стоковому образцу.
- **Первая попытка запуска 6 (v0.16.0) — краш загрузки:** `0xC0000005` в `0x133af93` (read
  `0x16dd00004`), `r12=0xb2000000`. Причина: парсер `0xf3d620` использует `(ptr+7)&~3` и требует
  **4-байтного выравнивания class-16** (все 143 стоковых class-16 — по смещениям data mod 4 == 0); наш
  клон лёг по `0x6d11c3` (mod 4 = 3) → счётчик прочитан по +0x179 = `0xb2000000` → цикл в
  незамапленную память. Логи — `evidence/run6/crash/`. **Исправлено:** 1 байт паддинга перед
  объектом → смещение `0x6d11c4` (mod 4 = 0), read-back проверяет `dword@+0x178 == 1`;
  `music_common` sha `2644d024…dd5b`; v0.16.0 переустановлена и проверена (`mod list` 1 мод,
  `verify --deep` 0 проблем), логи очищены — ждёт повторный запуск 6.

## Сессия 40 (19.12.2026) — запуск 6: звук на нашей станции пошёл (стоковый LAZY), затем тишина; v0.17.0 — треклисты музыкальной категории → наши

- **Запуск 6 (v0.16.0):** владелец: один раз играла музыка на POSHLAYA MOLLY (скриншот: «LAZY» /
  «X-PRESS 2 FT. DAVID BYRNE»), затем тишина; стоковые станции в порядке. Логи — `evidence/run6/run/`.
  Подтверждено: class-208 на `+0x030` (t=16–90 с), `playlist +0xB8 count=1` (RTT `{0,0x3EB}`),
  `+0xC8 count=7` (RTB = сетка rayskiye), class-13 на `+0x1A8`; форма дескриптора = гейт.
- **Почему LAZY:** наш class-16-клон сохранил 18 стоковых треклистов Flash FM; LAZY лежит в
  `0xd3413af0` (class-17, категория `0x2be42a81`, 1 трек) на `+0x64`; наш треклист (`+0x40`) не
  выбирался. Карта треклистов/категорий — в `evidence/run6-result.json`.
- **v0.17.0:** 7 треклистов категории `0x2be42a81` (`+0x40/+0x4C/+0x58/+0x64/+0x70/+0xD0/+0xDC`) →
  наш треклист (row 98222); остальные 12 треклистов и пары категорий — стоковые. `music_common` sha
  `c2ebf27a…03a1`. Проба пересобрана с окном **480 с** (DLL `92e15366…245d`, тесты 7/7, бэкап старой
  в `work/backup/konchelga_probe_session34.dll`). Установлено и проверено (`mod list` 1 мод, `mod check`
  0 ошибок, `verify --deep` 0 проблем, логи очищены — `evidence/run7/setup/`). Отчёт —
  `evidence/run7-result.json`. Ждёт прогон 7: POSHLAYA MOLLY ~60–120 с (наш ли трек, полный ли,
  продолжается ли после смены трека).

## Сессия 41 (19.12.2026) — причина запуска 7: форма треклиста (прямой массив class-17); v0.18.0

- **Запуск 7 (v0.17.0):** тишина; по логам (`evidence/run7/`, проба 480 с загружена, сессия ~100 с) у
  нашей станции 0 class-208 на `+0x030`. Корень: стоковые музыкальные треклисты — class-17 **прямые
  массивы** (`+0x44=0xFFFFFFFF`, `+0x48=count`, `+0x4C..` = ext rows class-15), а не class-2 set; наш
  треклист был set-формой (`+0x48=0`) → движок читает 0 треков.
- **`native_author.py`:** треклист теперь прямой (84 Б, `byte1=0x05`, `+0x08` → категория
  `0x2be42a81`, `+0x10=0x0A00`, `+0x44=FFFFFFFF`, count 2, записи → class-15 `0x29c9079d`/`0x8f405242`);
  class-2 set удалён, `playlist_sound_set` выведен; verify_graph и тесты обновлены (7/7 OK).
- **v0.18.0:** прямой треклист + class-19 RTT/RTB (pad 16) + полный клон class-16 Flash FM (392 Б,
  off `0x6d11b8`, mod4=0; 7 музыкальных слотов → наш треклист, ext row 98221); AWC/BankSizes без
  изменений. Строка class-2 set удалена → station ext row 98222 → **STATION_LIST_ID `0x00217FAE`**;
  проба пересобрана (`8c3545c8…`, 480 с) и установлена. `music_common` sha `69e0323a…69e2`.
  Установлено и проверено (`mod list` v0.18.0, `mod check` 0 ошибок, `verify --deep` 0 проблем, логи
  очищены — `evidence/run8/setup/`). Отчёт — `evidence/run8-result.json`. Ждёт прогон 8: POSHLAYA MOLLY
  ~60–120 с (наша ли музыка, полный ли трек, продолжение после смены трека). Расписание не нужно.

## Сессия 42 (19.12.2026) — прогон 8 (v0.18.0): станция активна, но выбирает advert/ident-категории; статический RE регистрации и выбора категорий

- **Прогон 8 (v0.18.0), проверено запуском:** первый Play 02:39:05–02:46:53 UTC (локально
  04:39–04:46); probe `ticks=240`, лог покрывает `t=2..374 с` (tick 1..187), без TIMEOUT.
  `RegisterRadioList #1`: 141→142 (probe дописал ID `0x00217fae` в idx 141, copy-on-write,
  буфер `0x2ce06550000`); `InitStations post#1`: `m_TotalStations=142`, `m_NumWheelStations=23`,
  UI count 25/cap 25; `STATION MATCH index=22 ptr=0x12efc13c0 settings=0x10e641908
  NameHash=0xec536d31 WheelPosition=24000 flags=0xaaaaa000 visible=true`.
  Наша станция: class-208 на `+0x030` непрерывно `t=16..374` (указатель меняется на
  t=16/52/62/160/294); категория `+0x378` — advert `0x949f37d0` (`14–52`, `62–150`,
  `160–276`, `294–374`), identfromads `0xef7ff3e4` (`52–56`, `150–156`, `276–286`),
  `0x56f6ab6f` (`56–62`, `156–160`, `286–294`); музыка `0x2be42a81` — 0 раз. Флаги:
  `+0x64E=1`, `+0x64F=0`, `+0x651=0`, `+0x652=0`; `+0x1A8` (class-13 `0x08e8ad6c`) транзиентно;
  playlist `+0x020/+0x028` появились на `t=14` (`named_hashes=0`); 0 вхождений хешей нашего
  треклиста/треков в первом сегменте. Контроль Flash FM: `+0x378` музыка `0x2be42a81`
  `t=14–238`, advert `238–340`, identfromads `340–346`, `0x56f6ab6f` `346–352`, музыка `352–374`;
  class-208 на `+0x038`. Hook class-208: 633 строки (312 A / 321 B), 28 640..462 531 мс.
  Логи первого сегмента выгружены в `evidence/run8/run/` (probe 4 876 017 Б sha `c0d614db…574f6b`,
  hook 35 775 Б sha `4912ca5c…09fc60`, launcher 300 135 Б sha `b4b9b8c4…739ef`); общие логи позже
  дописаны следующим запуском, `vise.log`/`vicerpf_mods.log` первого запуска не сохранились.
- **Статический RE (`evidence/SESSION42_RESEARCH.md`):**
  - class-16/`0xf3d620`: выравнивание `(ptr+7)&~3` (mod4==0), раскладка слотов/пар/третьего
    массива; v0.18 объект 408 Б = 392 Б ядро-клон + 16 Б нулевого паддинга (off `0x6d11b8`);
    наш TL 200 Б = 84 Б ядро (`byte1=0x05`, count 2) + 100 Б старый дескриптор с `+0x54` + 16 Б нулей.
  - все 19 слотов Flash FM (`flash-slots-base.txt`), 7 музыкальных → наш TL, 12 стоковых.
  - `0x1dff140` (цикл id 2..16) → `0x242ea80`: обходит **class-14 списки**, создаёт runtime-станции
    (`0x9c9040`, alloc `0x660` + `0x1984410`) и для слотов class-16 вызывает
    `0x14d88e0` → `0x14d8ab0`; бит активности item'а ставится только при `(byte1 TL & 3) == 1`
    (стоковые 5 → активны; LAZY 4 и Flash slot0 0 → нет; наш 5 → был бы активен).
  - **ключевое:** class-14 объект `0x14da885c` (572 Б, count 141, refs с `+8`) в base и v0.18
    идентичен и **не содержит** нашу class-16 `0xec536d31`; наш хеш только в ext row 98222.
    runtime-станция с нашим `NameHash` в прогоне 8 есть, но её wrapper'ы, вероятно, не получают
    наш TL — главный подозреваемый (нужен хук/лог `0x14d88e0`/`0x242ea80`/`0x245f090`).
  - выбор категории `0x1cb250`: `+0x368` guard; `+0x651==1` → advert; `0x1cb450(+0x64e,+0x652)`
    → music (при `+0x64e=1,+0x652=0` = 0); иначе pair-программа или default program
    `0x43623a0f` из class-30 `0x230acf1d` (10 пар категория/программа) → `0x1cb630`/`0x1cb460`
    (взвешенный выбор). При нулевых флагах объясняет advert/ident в прогоне 8 vs музыка в
    прогоне 6 (гипотеза, хук не ставился).
  - глобальная карта wrapper'ов `0x133a950` (`[0xab5cdf8]+0x860`) строится только для news
    playlists — для музыки не путь; `radioschedule.zmt` не нужен; сырой `+0x08=0xb2` — no-op
    (резолвится через ext row 178 в `(0x2be42a81,4)`).
  - `0x1d29560` (class-2 set + fallback direct TL), `0x245f090`/`0x245f180`/`0x2433f00`,
    `0xf3d4f0` (третий массив; Flash music → 0), `0x2427500`; `0x133af30`/`0x133ac30`/`0x133ad10`,
    `0x1cc4a0`, `0x1140970` — частично/не до конца проверены.
- **Документы:** `evidence/SESSION42_RESEARCH.md` (полный отчёт с метками запуск/офлайн/RE/гипотеза),
  `evidence/run8-result.json` (`run8_observed`), `evidence/README.md`; логи `evidence/run8/run/`.
  Следующий шаг: read-only хуки/логи регистрации wrapper'ов + выбор категории, затем v0.19.0
  (TZ1 дескриптор `+0x24/+0x28=FFFFFFFF`, TZ2 все слоты/пары → музыка/наш TL, TZ3 регистрация
  class-16 в class-14 или иной путь wrapper'ов), N=1 прогон 9 (~60–120 с), `evidence/run9-result.json`.

## Сессия 43 (19.12.2026) — class-14 регистрация + только наша музыка; v0.19.0, прогон 9 провален

- **Прогон 9 (проверено запуском, провал):** владелец подтвердил тишину на нашей станции, стоковое
  радио нормально. Логи `evidence/run9/run/` (probe 5 313 строк, `t=2..92 с`): `station ID already
  present at index 141`, `observed_count=142`, `m_TotalStations=142`, STATION MATCH index 22 —
  class-14 регистрация **работает**. Но `ours ptr +0x030/class-208` — 0 вхождений (в прогоне 8 — 181),
  `ours +0x378` — 0 (в прогоне 8 — 181 advert/ident), playlist-объектов и хешей нашего TL/треков нет.
  Wrapper `+0x3B8` есть, playback-объекты не созданы. Контроль Flash FM с class-208 и music
  `0x2be42a81` в норме. Разбор — `evidence/run9/ANALYSIS.md`.
- **Главные подозреваемые:** (1) снятие class-30 ref в `+0x18` — дополнительное изменение сверх
  плана «Оставить class-30», могло убрать play-trigger; (2) class-14 path создаёт станцию, но не
  class-208, который раньше создавал path патча списка; (3) 19 одинаковых слотов/10 music-пар без
  read-only хуков. Следующий шаг — `--keep-class30` + хуки `0x242ea80`/`0x14d88e0`/`0x14d8ab0`/
  `0x1cb250`/`0x245f090`. Изменения кода в этой сессии после прогона не вносились.

- **Принятая поправка (проверено офлайн/RE):** литеральная правка треклиста `+0x08=0xb2` из коммитов
  `6759305`/`6ada732` — no-op. `+0x08` — индекс external row, а не категория: у LAZY raw `0xb2`
  резолвится через row 178 в music `0x2be42a81`; у нашего TL raw — row 98218 и резолвится в ту же
  категорию. Документы `NEXT_STEP_PLUS08.md`, `NEXT_STEP_ALL_SLOTS.md`, `tracklist-plus08-fix.json`
  помечены как superseded.
- **TZ3 (проверено офлайн):** `native_author.py patch-v0190` добавляет нашу class-16 `0xec536d31`
  в class-14 `0x14da885c`: count `+5` 141→142, новая ссылка на ext row 98222 в `+0x23C`,
  релокация `8+off+0x23C`, объект 572→576 Б. Все следующие объекты/релокации сдвинуты на +4 Б,
  141 стоковая ссылка, остальные объекты, ext-таблица, tables/sections — байт-в-байт. Read-back
  PASS; новый ext row не создаётся.
- **TZ2 (проверено офлайн):** все 19 слотов клона class-16 → наш TL `0x0f1bffd1` (row 98221);
  все 10 пар → music `0x2be42a81` + music class-23 `0x27e7ef58`; class-30 ref в `+0x18` снят
  (`0xFFFFFFFF`, релокация удалена) — по static RE `0x1cb250` это даёт ветку `0x1cb2e3→0x1cb3f8`
  (music). Сами объекты class-30/31 и play-trigger инфраструктура не тронуты.
- **Проба (проверено сборкой/тестами):** `PATCH_LIST=false`, до legacy guard'а пишется наличие
  нашего ID и `observed_count`; copy-on-write патч не дублирует станцию. Тесты 7/7, DLL
  `29e4eae6…50f775e50f` установлена в `VODKA\mods\konchelga_probe.dll`.
- **Установка (проверено):** v0.19.0, `mod list` 20 файлов, `mod check` 0 ошибок (2 warning),
  `verify --deep` 147 архивов/30361 запись/0 проблем; из слоя извлечён music sha
  `f225e655…da28fc39` (совпал), логи VODKA очищены. Отчёты — `evidence/run9/setup/`.
- **Не проверено:** запуск игры; нативная регистрация через class-14, выбор music и наши треки.
  Нужны N=1 прогон 9 (~60–120 с), лог в `evidence/run9/run/` и отзыв владельца.
  Если ID не появится в списке — read-only хуки `0x14d88e0`/`0x242ea80`/`0x1cb250`/`0x245f090`.
- **Откат:** `work/konchelga-native/staging-v0.18.0`, `work/backup/konchelga_probe_v018.dll`;
  папка игры не изменялась.

## Сессия 44 (19.12.2026) — v0.20.0: откат одной переменной + обязательные хуки

- **Прогон 10 (проверено запуском, провал):** владелец: «наше радио до сих пор без звука, игровое
  в порядке». Probe: `station ID already present at index 141`, `observed_count=142`,
  `m_TotalStations=142`, STATION MATCH index 22 — class-14 registration OK. Но class-208 у нашей
  станции 0, `+0x378`/наш TL/треки отсутствуют; c208-hook без `ec536d31`. В `konchelga_runtime_hooks.log`
  только 2 из 7 хуков `ok(0)`; `0x14d88e0`, `0x14d8ab0`, `0x1cb250`, `0x1cb460`, `0x245f090`
  отклонены с `not_found(6)` из-за незаполненных до 16 Б expected-массивов в моём плагине.
  `0x1d29560` зарегистрировался, но логирует не class-17 объекты — сигнатура под вопросом.
- **Вывод:** class-30 restoration звук не вернул, но из-за неактивных хуков нельзя разделить
  причины (class-30 vs class-14 path). Сначала исправить expected bytes и сигнатуру, затем
  новый N=1 прогон. Логи — `evidence/run10/run/`; разбор — `evidence/run10/ANALYSIS.md`.

- **Причина:** прогон 9 — регресс (class-14 registration OK, но 0 class-208/категорий/playlist,
  тишина). v0.19.0 менял пять вещей разом; сессия 44 изолирует главного подозреваемого — снятие
  class-30 ref `+0x18`, которого не было в плане «Оставить class-30/31».
- **v0.20.0 (проверено офлайн):** `native_author.py patch-v0190 --keep-class30`, read-back PASS;
  music `61bb434ce0af513df14ea8c054e50fde6f58e8d7ec8fdcad4e27fe2435a6e9c0` (11 032 336 Б);
  class-30 raw `0x2865` + relocation на месте; class-14 142 refs, 19 слотов → TL `0x0f1bffd1`,
  10 пар → music. Проба `29e4eae6…775e50f` без изменений.
- **Хуки (проверено сборкой):** `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — read-only
  VISE-плагин на `0x242ea80`, `0x14d88e0`, `0x14d8ab0`, `0x1cb250`, `0x1cb460`, `0x245f090`,
  `0x1d29560`; 16 Б expected prologue; логирует аргументы/результаты и вызывает оригинал без
  изменений. ASI `96a04edcfc0638776e6c7b7c7b3dd8f89c0e937497a1219955842ec7bc08ae91`
  установлен в `VODKA\plugins\konchelga_runtime_hooks.asi`; сборка без предупреждений.
- **Установка (проверено):** `mod list` 0.20.0, `mod check` 0 ошибок, `verify --deep`
  147 архивов/30 361 запись/0 проблем; music из слоя совпал; логи VODKA и хуков очищены.
- **Не проверено:** прогон 10. Ожидаем class-208 и наши треки; если playback вернулся со стоком —
  хуки покажут slot/category; если снова 0 — нужен fallback v0.18 registration + runtime wrapper.
  Откат: `work/konchelga-native/staging-v0.18.0` + `work/backup/konchelga_probe_v018.dll`.

## Сессия 45 (19.12.2026) — обязательный pre-run gate

- **Аудит прогона 10 (`evidence/hooks-audit.json`):** подтверждены короткие prologue-массивы;
  дополнительно найдены A1 (`detour0` терял `rdx`, вызывая `orig(mgr)`), A2 (count читался как u32
  вместо u8), A3 (`0x242ea80` дал 0 вызовов), A4 (`0x1d29560` первый аргумент — контейнер, не TL).
- **Исправлено:** `detour0` → `fn2_t orig(mgr, list)`, count как u8, `detour6` разыменовывает
  контейнер; `kExp1..kExp5` заполнены 16 байтами по реальному exe (16-е: `0F`, `44`, `68`, `48`,
  `42` — gate уточнил два байта из разбора прогона 10). Сборка `/W4 /WX` без предупреждений.
- **Step 1 (проверено):** `prerun_verify.py` на реальном exe + music v0.20.0 → `PASS=true`,
  7/7 prologue match, `arity_errors=[]`, class-14 142 + ref `0x17fae`, class-30 на месте,
  class16 off mod4=0, TL `byte1=0x05`/count 2/`+0x44=FFFFFFFF`. Отчёт — `evidence/run11/setup/prerun-report.json`.
- **v0.21.0 (проверено):** данные v0.20.0 без изменений; `mod list` 0.21.0, `mod check` 0 ошибок,
  `verify --deep` 0 проблем; ASI хуков `bb78acff…8c305e` установлен; логи очищены.
- **Step 2 (ожидается):** только gate-запуск до прослушивания, лог `konchelga_runtime_hooks.log`
  должен показать 7/7 `ok(0)` и реальные `class14_walk` rows. Step 3 (прослушивание) **не запрошен**.
- Откат прежний: staging-v0.18.0 + probe v0.18. Стоковые станции не трогались.

## Сессия 46 (19.12.2026) — прогон 11: TL зарегистрирован, но исключён битом `byte1=0x05`

- **Прогон 11 (проверено запуском; владелец: «наше радио по-прежнему без звука, внутриигровое в
  порядке»):** окно 06:04:39–06:06:06 UTC (87.5 с); probe 28 тиков `t=2..56 с` (тик 28 оборван
  закрытием окна), хуки `t=17.2..84.4 с`. Логи — `evidence/run11/run/` (6 файлов, `git add -f`),
  разбор — `evidence/run11/ANALYSIS.md`, статус — `evidence/run11-result.json`.
- **Хуки:** 7/7 `status=ok(0)`. Строк: `wrapper_register_tl` 24, `wrapper_add_item` 24,
  `category_select` 67, `program_select` 68, `wrapper_enum` 67, `tracklist_enum` 68,
  `class14_walk` **0**. Лог сэмплирован (throttle 250 мс на хук).
- **`class14_walk` 0 вызовов — объяснено (RE):** скан call-site'ов: `0x242ea80` вызывается только
  из `InitStations` (`0x1dff1eb`) под guard'ом lookup'а (id 2..16), который в этом билде даёт 0.
  Wrapper'ы регистрирует соседняя `0x242ecb0` (`InitStations` → `0x1dff296`, цикл по всем 142
  станциям): серия `0x14d88e0`/`0x14d8ab0` `t=17.2..23.0 с`.
- **Наш TL в wrapper'е (проверено запуском):** `t=20984 wrapper_add_item wrapper=0x12F007D50
  ptr=0x00217faa cls=17 byte1=0x05 count=1->1 ret=0x0`; `t=21015 wrapper_register_tl
  station=0xec536d31 tl=0x00217faa tl_cls=17 tl_byte1=0x05 tl_count=2 ret=0x0`. `ret=0` — ранний
  выход `0x14d8bfb` (ptr уже в массиве), не ошибка. Гипотеза SESSION42 «wrapper не содержит наш
  TL» опровергнута.
- **Наша станция не активируется (probe):** `+0x657=1` до конца (у контроля `0` с t=10),
  `+0x14=0`, `+0x370/+0x378=0`, `+0x030/+0x038=0` (class-208), `+0x020/+0x028=0` (playlist);
  `+0x64E=1`, `+0x64C=0x10000` — как у контроля. Контроль Flash FM: `+0x378=0x10e143748`
  (music `0x2be42a81`) с t=12, class-208 и playlist с t=12/14. c208-hook: 98 строк, нашего хеша нет.
- **Фоновые задания:** `t=31.1..84.4 с` 67 `category_select`/68 `program_select` для 85 станций
  (52/58 уникальных), music 60/67, flags `0,1,0`; нашей станции среди них нет (сэмпл 250 мс).
- **Корень (RE + корреляция, запуском не доказано):** `0x14d8ab0` ставит бит item'а при
  `(byte1 & 3) == 1`; `0x245f090` и `0x93560` (через `0x4f22990` в `0x2199c0`) item'ы с
  выставленным битом **пропускают** (`bt …; jb skip`). `0x2199c0` вызывает `0x245ddb0` →
  `0x1cb250` (единственный call-site) только если `0x4f22990(station)!=0` или `[station+0x5ec]!=0`.
  У нас все 19 слотов → один TL `0x0f1bffd1` (`byte1=0x05`, бит выставлен) → item исключён →
  `0x4f22990=0` → категория/плейлист/playback не строятся. У стока 350 TL: `byte1` `0x00` 242,
  `0x04` 36, `0x01` 36, `0x05` 36; перечисляются `0x00`/`0x04`; direct music: `0x00` 21,
  `0x04` 17 (12–46 треков), `0x05` 35 (1–4 трека). LAZY `0xd3413af0` (`0x04`) играл в прогоне 6.
  Согласуется с прогонами 6, 8 (стоковый advert/ident играл), 9–11 (тишина, независимо от class-30).
  Поправка к SESSION42 внесена в начало `evidence/SESSION42_RESEARCH.md`.
- **Следующий шаг — v0.22.0 (сделано в этой же сессии):** одна переменная данных — `byte1`
  нашего TL `0x05 → 0x04` (`native_author.py patch-v0220`, изменён ровно 1 байт, read-back PASS,
  music `bc72a9b9…f2ffe9`, 11 032 336 Б); `prerun_verify.py` переворачивает проверку на
  `(byte1 & 3) != 1` + `eligible_slots >= 1`; хуки без изменений. Установлено в VODKA:
  `mod list` 0.22.0 (20 файлов), `mod check` 0 ошибок, `verify --deep` 0 проблем, music из слоя
  совпал; логи VODKA прогона 11 убраны в `work/session46/vodka-logs-run11-backup/` (копии в
  `evidence/run11/run/`). Отчёты — `evidence/run12-result.json`, `evidence/run12/setup/`,
  `evidence/run12/RUN12_INSTRUCTIONS.md`. Ожидание прогона 12: `0x4f22990=1` → `0x245ddb0` →
  `0x1cb250` (music) → `0x245f090`/`0x1d29560` (2 трека); probe: `+0x657=0`,
  `+0x378=0x10e143748`, class-208, playlist, звук. Если снова тишина — хуки на
  `0x4f22990`/`0x93560`/`0x2199c0`. Откат: `staging-v0.21.0` / `staging-v0.18.0` + probe v0.18.

## Сессия 47 (19.12.2026) — прогон 12: гейт пройден, stream не стартует; хуки v0.3.0

- **Прогон 12 (проверено запуском; владелец: «POSHLAYA MOLLY без звука, стоковые в порядке»):**
  окно 06:25:32.9–06:28:06.6 UTC (~153.7 с); probe 60 тиков `t=2..120 с`, хуки `17.5..150.5 с`.
  Логи — `evidence/run12/run/` (6 файлов), разбор — `evidence/run12/ANALYSIS.md`, статус —
  `evidence/run12-result.json`.
- **Исправление `byte1 0x05→0x04` сработало:** item нашего TL больше не исключается; для
  `station=0xec536d31` пошли `program_select`, `category_select result=0x2be42a81` (music, 383 из
  439 строк — движок крутит нашу станцию каждые ~250 мс), `wrapper_enum count=1 ret=1`,
  `tracklist_enum tl=0x00217faa byte1=0x04 count=2 ret=0x2` (376 строк). `class14_walk` — 0.
- **Probe:** у нас `+0x657=0` с t=10, `+0x020=0x2930a3a60` (class-32), `+0x378=0x10e015108`
  (music) с t=12, `+0x370` с t=16; но `+0x14` (число stream-объектов вектора `+0x10/+0x18`)
  **всегда 1**, `+0x028/+0x030/+0x038=0`; у контроля Flash FM — 4 объекта (2×class-32 + class-64/208)
  и звук. c208-hook: 117 A + 115 B конструкторов, в вектор нашей станции ничего не добавилось.
- **Место отказа (RE):** `0x2199c0` (тик станции) → `0x245ddb0` (плейлист) → `0x245e150(st, out)`
  → `0x1168860` (гейт по `out+8` type) → `0x11741b0` (пул: case1 class-32, case2 class-208) →
  `0x11b0a90(obj, st, out)` → `[vtbl+0xb0] = 0x11b13e0(obj, out)`; тот требует `out+0x10/+0x18/+0x20`
  и вызывает `[out+0x20]->vtbl+0xa8`. Ветки 2–4 (`0x53ea870`/`0x555dd80`/`0x4eddac0`) у нас
  объектов не дали.
- **Офлайн:** в паке лежат новые AWC (4-tag/0x48, cid `0x1da1805c`/`0x177c8c51`); BankSizes
  содержит оба банка (`0xcd340973`/`0x420130`, `0x7ca79c8f`/`0x2bf120`); leaf `+0x02=0xcd340973`,
  `+0x06=0x1da1805c`. Отклонение от стока: имя банка `budu_tvoim_pesikom` ≠ имя потока
  `konchelga_fm_budu_tvoim_pesikom` (у стока wave name = bank name = `joaat` в leaf `+0x06`;
  в тесте подмены наши AWC играли только с именем потока = имени банка) — **гипотеза (а)**.
  Вторая гипотеза (б) — `0x11b0a90` возвращает false (в т.ч. из-за `out+0x20`).
- **Сделано в этой сессии:** хуки **v0.3.0** — 11 read-only (`0x245e150 stream_pick`,
  `0x11b0a90 stream_setup`, `0x2199c0 station_tick`, `0x4f22990 wrapper_gate`), сборка `/W4 /WX`
  чистая, ASI `9f93ee0d5c0509883b9ea6d0f089aaa1a5e6cac241cdfbd1a521f1fb8b838d4a` установлен;
  `prerun_verify.py` — PASS (11/11 prologue, arity 0, поправлена регулярка `kExp10`); логи
  прогона 12 убраны в `work/session47/vodka-logs-run12-backup/`. Отчёты — `evidence/run13-result.json`,
  `evidence/run13/setup/`, `evidence/run13/RUN13_INSTRUCTIONS.md`.
- **Дальше:** прогон 13 (20–30 с, POSHLAYA MOLLY + переключение на Flash FM). По `stream_pick`/
  `stream_setup`/`station_tick`/`wrapper_gate` определить, валится ли тип 1/2/3/4 и из-за чего.
  Если подтвердится гипотеза (а) — v0.24.0: пересобрать AWC с именем потока = имени банка,
  leaf `+0x06 = joaat(bank)`, class-8/class-19 хеши без изменений.

## Сессия 48 (19.12.2026) — прогон 13: 1 fps из-за горячих хуков; type-1 поток работает, class-208 нет; v0.24.0

- **Прогон 13 (запуски A 06:43:17–06:46:02 и B 06:47:43–07:02:04 UTC):** 11/11 хуков v0.3.0 `ok(0)`.
  **Инцидент:** в геймплее запуска B — 0.7 fps (~1.4 с/кадр, 8.6 тыс. draws) и медленная загрузка
  мира; причина — хуки `0x2199c0`/`0x4f22990` (вызываются для всех 142 станций с job-потоков,
  тысячи раз/с; `VirtualQuery` + лог на каждом вызове). Владелец: «в 1 fps это было пыткой».
  В v0.3.1 эти два хука удалены (осталось 9); правило: не вешать хуки на per-station per-tick.
- **Диагностика (запуск B):** для `0xec536d31` `stream_pick` type=1: 405/410 — `track=0 out00=-1
  ret=0`; 5 успехов (t=60/160/299/496/693 с, треки `0x10E9549DB`/`0x10E9549EF`, `out00`
  16.94→636.33 с, интервалы 138.9 с ≈ rayskiye, 197 с ≈ budu) → `stream_setup ret=0x1`,
  obj `0x2930A3A20` (class-32). Probe: `+0x14=1`, `+0x020` class-32, `+0x370/+0x378`=music,
  `+0x657=0`; `+0x028/+0x030/+0x038=0`. У стока в `stream_pick` есть type 2/3 (→ class-208),
  `+0x14`=4–5 и три class-208; у нас type 2/3 нет. Вывод: планировщик «играет» (class-32, часы,
  чередование треков), голосовой поток не открывается → тишина. Логи — `evidence/run13/run/`,
  разбор — `evidence/run13/ANALYSIS.md`, статус — `evidence/run13-result.json`.
- **v0.24.0 (сделано):** гипотеза «имя волны = имя банка» (сток: `leaf+0x06 = joaat(bank)` —
  polk_salad_annie `0xe841f640`, angel_of_the_morning `0xb6df9bd8`, good_4_u `0x4fa36bb9`).
  AWC пересобраны `--stream <bank>` (cid `0x17082b91`/`0x08de8da2`, размеры те же 4 325 680 /
  2 879 776), два leaf в sounds `+0x06` → `0xd7082b91`/`0x08de8da2` (8 байт). Music, BankSizes,
  хеши class-8/leaf, class-19 — без изменений. Скрипт `work/session48/build_v0240.py`, staging
  `work/konchelga-native/staging-v0.24.0`.
- **Хуки v0.3.1:** 9 read-only, ASI `bed7f59b…bb9ab5`; `prerun_verify.py` PASS (9/9 prologue,
  arity 0; из `SIGNATURES` убраны 0x2199C0/0x4F22990). Установлено: mod list 0.24.0, mod check 0,
  verify --deep 0 проблем; из слоя сверены music/sounds/BankSizes/AWC (sha и stream1). Логи
  прогона 13 → `work/session48/vodka-logs-run13-backup/`. Отчёты — `evidence/run14-result.json`,
  `evidence/run14/setup/`, `evidence/run14/RUN14_INSTRUCTIONS.md`.
- **Дальше:** прогон 14 (30–60 с, POSHLAYA MOLLY; при снова медленной игре — сразу выйти).
  Если звук есть — готово; если тишина — разбирать предикаты веток 2–4 (`0x53ea870`/`0x555dd80`/
  `0x4eddac0` → `0x5103030`/`0x4eddc00`/`0x4eddcc0`), без горячих хуков.

## Сессия 49 (19.12.2026) — прогон 14 (v0.24.0 + хуки v0.3.1): 1 fps нет, звука нет; актуализация документов

- **Прогон 14 (проверено запуском; владелец: «POSHLAYA MOLLY — звука всё ещё нет, стоковые радио в
  порядке»):** окно 07:13:49–07:16:57 UTC (09:13–09:17 локально), ~188 с; probe 77 тиков `t=2..154 с`;
  хуки 9/9 `status=ok(0)`; меню 60 fps, геймплей ~17 fps — инцидент 1 fps (прогон 13) устранён
  удалением горячих хуков `0x2199c0`/`0x4f22990`. Логи — `evidence/run14/run/` (6 файлов,
  `git add -f`), разбор — `evidence/run14/ANALYSIS.md`, статус — `evidence/run14-result.json`.
- **Результат v0.24.0 (имя волны = имя банка):** не помог — состояние станции идентично прогону 13:
  `wrapper_register_tl station=0xec536d31 tl_byte1=0x04 tl_count=2`, `category_select` music
  (460 строк для `0xec536d31`), `tracklist_enum count=2 ret=2`, `stream_pick` 466 строк — **все
  type=1** (1 успех `t=33781`: track `0x10E6CE79B`, `out00=0.0`, ret `0x2930A39E0`; 465 — `track=0
  out00=-1 ret=0`); probe: `+0x14=1`, `+0x020=0x2930a39e0` (class-32), `+0x028/+0x030/+0x038=0`,
  `+0x370/+0x378` music, `+0x657=0`; class-13 `+0x1A8` транзиентно на t=50; c208-hook 289 строк
  (150 A / 133 B), в вектор нашей станции ничего не добавилось. У стока в `stream_pick`: 75 type=1
  (74 успеха), 3 type=2 (1 успех), 6 type=3 (6 успехов).
- **Вывод:** имя волны/потока не является гейтом; дальше — статический разбор без новых запусков
  (владелец: «следующий прогон не делаем»).
- **Документы:** удалены устаревшие материалы (269 файлов: `research/rounds/*`, `round3-result/`,
  `run4–7`, `run-c`, `run-sub`, старые JSON и скрипты); актуальные `tools/`, `vise/`, `probe/`,
  `templates/`, `assets/`, `evidence/run8–14` сохранены; `build_v0240.py`, `tools/patches/`,
  `vise/build-runtime-hooks.cmd` добавлены в репозиторий; README, `mods/konchelga_radio/README.md`,
  `AI_CONTEXT.md`, `evidence/README.md` переписаны под текущее состояние.

## Сессия 50 (19.12.2026) — статический RE веток тика `0x2199c0`: почему только type=1 и нет class-208

- **Метод:** capstone-дизассемблирование `game_scarlett_master.exe` (RVA) + сопоставление с логами
  прогона 14. Запусков игры не было. Полный отчёт — `evidence/SESSION50_STATIC_RE.md`.
- **Тик `0x2199c0` — 4 ветки `0x245e150`:** ветка 1 (`0x51cc9a0`) → type=1 → пул case 1 →
  class-32 (`0x11743c0`, `[+0x90]=1`); ветки 2/3 (`0x53ea870`/`0x555dd80`) → type=2 → пул case 2 →
  `0x1174840` (не class-208); ветка 4 (`0x4eddac0`) → type=3 → пул case 3 → **class-208**
  (`0x11746d0`, `[+0x90]=3`). Другой путь к class-208 — слот 0 vtable `0x61DA2D0` (`0x807c60` →
  `0x807d40`), прямых call-site нет. **class-208 создаёт только ветка 4.**
- **Гейт веток 2/3:** `0x4e66270([class16+0x1c]) >= 1`. У Flash FM и нашего клона `+0x1c = 0x2866`
  (row 10342 = `(0xee8b0571, 4)`) → гейт пройден; у 125 из 143 стоковых class-16 `+0x1c = -1`.
  Подтверждение по логам run 14: все 3 `type=2` — среди 19 class-16 с `+0x1c != -1`; все 6
  `type=3` — с `+0x1c = -1`.
- **Предикат ветки 4 (`0x4eddac0`):** нужен активный type-1 объект `rdi = 0x74630(st)` (первый,
  state != 6) **и второй type-1 объект** `rbx = 0x4eddcc0(st)` (`0x4eddd10(st, 1, mask={2})`
  возвращает именно второй); `[rbx+0x54] != 5`; при state==4 — `0x51cca70([rbx+0x50]) == 0`; если
  `0x4e66270(desc+0x1c) != 0` (наш случай) — ещё `[rdi+0x3a4]==0`, `[rbx+0x3a3]==0`, проверки
  type-2 объектов `0x80ce30(st)` (`[+0x125]==1`) и `0x74680(st)` (`[+0x126]==1`); финал —
  `0x1179a0(rdi) == [rbx+0x80]`. Если `v == 0` — остаётся только финальное сравнение.
- **`w44` и `+0x3a3/+0x3a4`:** `0x245ddb0` ставит `word [out+0x44]=0x0101`, только если
  `byte [cat+0x18] & 1`; `0x11b0bd0` пишет `[obj+0x3a3] = dword [out+0x44]` (`+0x3a3=+0x3a4=1` при
  `0x0101`). Музыкальная категория `0x2be42a81` (объект `0x10E114E68`) даёт `0x0101`; категория
  `0x68dcf72c` (объект `0x10E114F08`) — `0x0000`.
- **Наш class-32 по probe-дампу run 14 (73 дампа):** `+0x54` (state) 1 → 4 → **5** (t=20..154),
  `+0x50` handle `0xFFFF`→`0x00b0`→`0x0133`, `+0x60=0x101`, `+0x62=0`, `+0x90=1`. `0x5103030(st)`
  его находит (state==5), но `0x4eddcc0(st)` = 0 — в векторе только один type-1 объект.
- **Сток для сравнения (run 14):** Flash FM: `t=36969` music → `t=36984` type=1 `w44=0x0101`
  (`obj 0x2930BE5A0`) → `t=111203` `category_select` = **`0x68dcf72c`** (`0x10E114F08`) → `t=111234`
  type=1 **`w44=0x0000`** (`obj 0x2930A0290`, второй type-1 объект) → `t=120156` type=2. Итого у
  стока: `category_select` 538 music + 9 прочих, `program_select` 535 default `0x002000b2` + 14
  других программ; у нас — 460/460 music и 467/467 default `0x002000b2`.
- **Разбор `0x1cb250`:** `r14 = [0x5103030(st)+0x2f0]` (категория активного потока; setup пишет
  `out+0x10` → `+0x2f0`); `[st+0x651]==1` → advert `0x949f37d0`; `0x1cb450(f64e,f652) = (~f64e|f652)&1`
  (у нас и стока флаги `0,1,0` → 0); иначе class-30 `[desc+0x18]` (у нас/Flash FM `0x230acf1d`) →
  поиск пары, где категория == `r14` → парная программа; иначе default `[prog+8]` (`0x002000b2`);
  выбор — `0x1cb460` → `0x1cb630` (список категорий, доступность `0x1cb9c0` через wrapper
  `st+0x3b8`/`0x93560`, вес `0x1cb910`, ПСЧ `0x1cb5a0` по `st+0x618/+0x61a`).
- **Цепочка (гипотеза, запуском не проверена):** `category_select` у нас никогда не выбирает
  немузыкальную категорию → нет entry с `w44=0` → в векторе нет второго type-1 объекта →
  `0x4eddcc0(st)=0` → ветки 2/3/4 закрыты → только type=1 → class-208 нет → тишина. Причина в
  `0x1cb250`/`0x1cb630` (несовпадение `r14` с парой или отсев по доступности/весу) — **не доказана**.
- **Следующий шаг:** офлайн доразбор `0x1cb910`/`0x1cb9c0`/`0x230acf1d`; при необходимости один
  короткий прогон 15 с холодными хуками `0x1cb250`/`0x1cb630` (по согласованию с владельцем).

## Сессия 51 (19.12.2026) — офлайн: таблица категорий/программ и wrapper-доступность; хуки v0.4.0

- **Метод:** офлайн-разбор `music.rel` v0.24 + `game_scarlett_master.exe`, запусков игры не было.
  Дополнение к `evidence/SESSION50_STATIC_RE.md` (п. 11).
- **Таблица class-30 `0x230acf1d`** (наш клон = Flash FM): default program `0x43623a0f` (class 31) +
  10 пар `категория → программа` (музыка `0x2be42a81` → `0xc7722a9c`, advert `0x949f37d0` →
  `0x7f0412e4`, `0x68dcf72c` → `0x0c9e744e`, …). В default-программе 6 записей-категорий
  (`0x2be42a81`, `0x949f37d0`, `0xf2e0deb8`, `0x68dcf72c`, `0x2bcbae7c`, `0xaca2a0c4`) с id на
  объекты классов 33/35/36/38/5 (веса).
- **Категории (class 28):** бит 0 байта `+0x18` = 1 только у музыки `0x2be42a81` → только она даёт
  `w44=0x0101`; все прочие категории → `w44=0`.
- **Flash FM: 19 слотов → 10 категорий** (музыка 7 слотов, `0x949f37d0` — TL с 70 треками,
  `0x2bcbae7c` — 4 TL по 1 треку, ещё 7 категорий по одному TL). **Наш v0.24: все 19 слотов → наш TL
  → одна категория (музыка), все 10 пар class-16 → музыка.**
- **Wrapper'ы:** `0x14d88e0(st, tl)` резолвит категорию из `[tl+8]` и делает find-or-create wrapper
  по хешу категории (`0x14d89b0(st+0x3b8, st+0x3c0, cat)`), затем `0x14d8ab0` добавляет TL. Значит
  набор wrapper'ов станции = категории TL из её слотов class-16.
- **Доступность `0x1cb9c0(st, entry)`:** class 28 → поиск wrapper по хешу категории (глобальная
  таблица `0x1cbab0` → локальная `st+0x3b8`/`0x1cba40`) → нет wrapper'а → 0; иначе `0x93560`.
  В `0x1cb630` из 6 записей default-программы у нас проходит только музыка → взвешенный список из 1
  записи → `category_select` всегда `0x2be42a81`.
- **Сверка:** прогон 8 (v0.18.0, 12 стоковых TL оставлены) — wrapper'ы для advert/ident были →
  выбирались `0x949f37d0`/`0xef7ff3e4`/`0x56f6ab6f`, class-208 непрерывен, звук был (Flash FM
  content); наша музыка не звучала, т.к. у нашего TL `+0x08` был хеш (не row) → wrapper для него не
  создавался. Прогон 6 (v0.16.0): 6 стоковых музыкальных TL → играла LAZY (категория музыки), class-208
  t=16–90 с.
- **Не доказано:** почему при выбранной музыке и class-32 (state 5, часы идут) у нас нет class-208 и
  звука, хотя в прогоне 6 стоковый музыкальный TL в той же схеме звучал (кандидаты: нужен второй
  type-1 объект из немузыкальной категории; либо цепочка наш TL/трек/class-19/AWC).
- **Сделано для прогона 15 (read-only, данные v0.24.0 без изменений):** хуки **v0.4.0** — 11 хуков
  (9 из v0.3.1 + `0x1cb9c0 category_avail` + `0x1cb630 weighted_list`); `category_select` расширен
  полями `active_cat/active_cat_hash/active_state` (реплика `0x5103030`), `program_select` —
  `out_cat/out_cat_cls`. Сборка `/W4 /WX` чистая, ASI `411969bc…34e51d` установлен в VODKA, логи
  прогона 14 убраны в `work/session51/vodka-logs-backup/`. Гейт `prerun_verify.py` — PASS (11/11
  prologue, arity 0, music v0.24.0). Отчёт — `evidence/run15/setup/` (`VERIFICATION.md`,
  `prerun-report.json`, `hooks-sha256.txt`). Инструкций-документов не создавалось (просьба владельца).
- **Дальше:** прогон 15 (~20–30 с: POSHLAYA MOLLY + Flash FM для сравнения) → по логам подтвердить
  `category_avail`/`weighted_list` → затем эксперимент v0.25.0 (вернуть стоковые TL/пары в
  немузыкальных слотах, наш TL — в музыкальных) и проверить, звучит ли наша музыка.

## Сессия 52 (19.12.2026) — прогон 15: разбор, дорожная карта, эксперимент v0.25.0, хуки v0.4.1

- **Прогон 15 (19.12, 19:01:58–19:06:58 UTC / 21:01–21:06 локально, ~300 с; v0.24.0 + хуки v0.4.0,
  probe):** владелец — «наша радиостанция без звука, стоковые в порядке». Логи — `evidence/run15/run/`,
  разбор — `evidence/run15/ANALYSIS.md`, статус — `evidence/run15-result.json`. В `launcher.log`
  два запуска: строки 1–718 — прогон 14 (VODKA 0.8.0), 719+ — прогон 15 (VODKA 0.8.1).
- **Подтверждено запуском (главное):** у нас `category_avail` (977 проверок на категорию): музыка
  `0x2be42a81`=1, `0xf2e0deb8`=1, advert `0x949f37d0`/`0x68dcf72c`/`0x2bcbae7c`/`0xaca2a0c4`=0;
  `weighted_list` 513 строк — всегда `list_count=1`, только музыка; `category_select` 472/472 —
  музыка, `program_select` 464/464 — музыка; `stream_pick` 460 строк — все type=1 `w44=0x0101`,
  1 успех (t=185000 мс, `track=0x10EDB031B`, `out00=104.5280`, `obj=0x2930A39E0`), 459 — `track=0`;
  type=2/type=3 нет, `stream_setup` 1 строка; probe: class-32 `+0x020=0x2930a39e0` (state 1→4→5,
  t=132 — 0, затем 5), class-208 на `+0x030/+0x038` **нет**, `+0x370/+0x378` — музыка; пак —
  только 4 чтения TOC, AWC 0. Контроль Flash FM `0x89290e4e`: 5/6 категорий (без `0x2bcbae7c`),
  `weighted_list=4` (музыка 1/3, advert 3/1, `0x68dcf72c` 4.5/1, `0xaca2a0c4` 1/1), `program_select`
  → `0x68dcf72c`, `stream_pick` type=1 `w44=0x0000` (obj `0x2930A0290`) → type=2 → type=3
  (obj `0x293100120`, out20=`0x2930A0290`) → class-208 на `+0x030/+0x038`; звук есть.
- **Регрессия производительности прогона 15:** 797 hitch-предупреждений (прогон 14: 160), 397
  кадров >100 мс (53); по минутам 19:03–19:06: 1/137/203/456; лог хуков рос до ~480 строк/10 с
  (`category_avail` 5 862 строки, без троттлинга, каждая строка — `_wfopen`/`fclose`). Исправлено
  в хуках v0.4.1.
- **Открытый вопрос:** почему `stream_pick` у нас почти всегда `track=0` (459/460). Офлайн-разбор:
  `0x245e150` → гейт `0x11688a0` (при `[entry+0x18]==0` сразу 0) ← `0x245ddb0` ← `0x245e880` не
  находит трек: wrapper_enum даёт 2 записи → `0xf3d4f0`/`0xd6aea0`/`0x1cc3e0` → `0x1140970`
  (выбор: `0xbb1380(global, cat)`/`0xd6aeb0(st, cat)`; если оба 0 — пусто; перебор с историей
  `0x1140bb0`/фильтром `0x1140c40`; fallback `0x245f000(state, [desc+0x38])`). Probe: `st+0x3d0`
  (per-category state) у нас пустая (`class=0 hash=0x2f41d620`), у Flash FM заполнена (`class=32
  hash=0x2f41d440`). Не доказано; добавлен хук `track_select 0x1140970`.
- **Сделано офлайн (сборка/установка):** `tools/build_v0250.py` → `staging-v0.25.0` (слоты 0–4,12,13
  — наш TL; 5–11,14–18 — 12 стоковых TL Flash FM; 10 пар — исходные пары Flash FM; всё остальное
  как v0.24.0), read-back PASS, `evidence/build-v0250.json`; `mod check` 0 ошибок; `prerun_verify.py`
  PASS (12/12 prologue, arity 0, `eligible_slots=15`); установлено патченным CLI (`mod list` 0.25.0,
  20 файлов), развёрнутый music `85c45bc4…85439` совпал со staging; `verify --deep` — в
  `evidence/run16/setup/`. Хуки v0.4.1: 12 read-only (+`track_select`), буферизованный лог,
  `category_avail` только по изменению/раз в 3 с; ASI `10bbed06…c9fe` установлен; гейт PASS.
  Логи VODKA от прогона 15 убраны в `work/session52/vodka-logs-backup/`.
- **Документы:** создан `docs/KONCHELGA_ROADMAP.md` (цель, стены 1–13, 9 закрыто, ~65 %, реестр
  опровергнутого D1–D9, страховка от хождения по кругу); обновлены `README.md`, `docs/ROADMAP.md`
  (ссылка), `PROJECT_STATE.md`, `CHANGELOG.md`, `.gitignore`/`.gitattributes` (логи run15/run16).
- **Дальше:** прогон 16 (v0.25.0 + хуки v0.4.1) — см. «Следующие шаги».

## Сессия 53 (19.12.2026) — прогон 16: class-208 создан (ветка 4), проба/хуки v0.4.2

- **Прогон 16 (19.12, 19:27:05–19:32:04 UTC / 21:27–21:32 локально, ~300 с; v0.25.0 + хуки
  v0.4.1 + проба v0.18):** владелец — «наша станция без звука, стоковые в порядке». Логи —
  `evidence/run16/run/`, разбор — `evidence/run16/ANALYSIS.md`, статус — `evidence/run16-result.json`.
- **Подтверждено запуском (стена 10):** `category_avail` 5/6 (музыка, advert, `0xf2e0deb8`,
  `0x68dcf72c`, `0xaca2a0c4`=1; `0x2bcbae7c`=0); `weighted_list` 589 строк: 586× `list_count=1`
  (музыка 1.0/0.0 → 1.0/1.0 с t=125.6 с), 3× `list_count=3` на t=238.9–239.5 с (музыка 1.0/3.0,
  advert 0.1119/1.0, `0xaca2a0c4` 1.0/1.0); `program_select` 513: 512 музыка, 1× `0xaca2a0c4`
  (t=239469); `track_select` 598: 349 успехов (наши треки `0x10E65998B`/`0x10E65999F`), 249
  пустых; `stream_pick` 524: 333 type=1 `w44=0x0101` успех, 191 пустых; `stream_setup` 325:
  324 type=1 cat=музыка obj=`0x2930A3A20` (позиция `out00` 0→199.4187 с), 1 type=1 cat=`0xaca2a0c4`
  obj=`0x2930A2F10` track=`0x10E5700E0` `out00=337.9317` `w44=0` (t=239500). Хук c208 «A»
  t=239625 `rcx=0x2930fd6c0`; probe t=210..254 с: `+0x028=0x2930a2f10` class=32, `+0x030=0x2930fd6c0`
  class=208. Владелец переключил станцию на `0x0d1d1def` в t=239781 (через 0.3 с) — class-208 жил
  ~0.15 с, чтений AWC в паке 0 (4 чтения TOC). Контроль Flash FM: 5/6 + 7/7 class-29,
  `weighted_list=4` (t=182516: advert 3.0, `0x68dcf72c` 4.5, `0xaca2a0c4` 1.0), `program_select`
  → advert `0x949f37d0` (t=182531), `stream_pick` type=1 advert `w44=0x0000` (t=182578).
- **Производительность:** 1189 hitch (15: 797, 14: 160), 607 кадров >100 мс; лог пробы 43 450
  строк (14: 10 311, 15: 26 116) — `log_line` открывал/закрывал файл на каждой строке (~145
  строк/с). Исправлено: проба держит файл открытым (один handle + `flush`; SHA `c7601fe4…671dd`,
  тесты 7/7, установлена в `VODKA\mods`); хуки **v0.4.2** (ASI `54747113…f8a`): `stream_pick`/
  `stream_setup`/`track_select` без троттлинга для нашей станции и Flash FM; гейт PASS (12/12).
  Данные v0.25.0 без изменений; логи прогона 16 убраны в `evidence/run16/run/`. Отчёт установки —
  `evidence/run17/setup/`.
- **Документы:** обновлены `docs/KONCHELGA_ROADMAP.md` (стена 10 закрыта, 10/13, ~75 %, текущая
  стена 11), `README.md`, `PROJECT_STATE.md`, `CHANGELOG.md`, `.gitignore`/`.gitattributes`.
- **Дальше:** прогон 17 (v0.25.0 + хуки v0.4.2 + новая проба): слушать POSHLAYA MOLLY ~5 минут.

## Сессия 54 (19.12.2026) — прогон 17: до конца трека не хватило ~7 с (стена 11 не проверялась)

- **Прогон 17 (v0.25.0 + хуки v0.4.2 + буферизованная проба):** станция активна непрерывно 29.2–228.2 с;
  `stream_setup` 611× (type=1, obj `0x2930A3A60`, `out00` 0→192.68); `track_select` 612 успехов (наши
  треки); `category_avail` 5/6; `weighted_list` 560× `list_count=1`; class-208 нет; звука нет. Игра
  закрыта на t≈229.6 с — за ~6.9 с до окна немузыки (в прогоне 16 оно открылось на `out00=199.4187`,
  t=238.9 с). Стена 11 не проверялась. Перф: hitch 1216, город ~8 fps; гипотеза «лог пробы — причина
  hitch» опровергнута (D12). Офлайн: `SESSION54_STATIC_NOTES.md` (class-208 ctor `0x11746d0`, деструктор
  `0x807d40`, пул case 3). Логи — `evidence/run17/`, `run17-result.json`.

## Сессия 55 (19.12.2026) — прогон 18: class-208 создан и жил, станция переключена в момент создания

- **Прогон 18 (v0.25.0 + хуки v0.4.2):** 3 сегмента в логах VODKA; seg3 — станция логически 7:10
  (t=28.5–458.6 с, `out00` 0→424.03, obj `0x2930A39A0`, `stream_setup` 2636×); окно немузыки на t=458.66 с
  → type=1 стоковый трек → type=2 ret=0 → type=3 class-208 (A 458797, B 617109 — жил 158 с), но через
  0.1 с станция переключена радиоколесом. seg2: окно на 163.94 с, class-208 жил 53 с — станция
  переключена через 0.3 с. Вывод: class-208 у нас создаётся, но **ни разу не жил при включённой
  станции**; окно немузыки открывается не на конце первого трека (D13, D14). Улика пробы: наш type-1
  поток не держит state 5 (state 5 только t=14–28 с, затем `handle=0xffff`, state 0↔1, `+0x60=0`).
  Город ~8 fps. Логи — `evidence/run18/`, `run18-result.json`.

## Сессия 56 (19.12.2026) — офлайн-RE state-машины class-32

- `evidence/NEXT_STEP_STATE_MACHINE.md`: фокус на путь отказа (state 5 кратковременно, затем
  `handle=0xffff`, state 0↔1); «0 чтений AWC» в `vicerpf_mods.log` — не доказательство.
- `evidence/STATE_MACHINE_RE.md`: карта состояний class-32: сеттер `0x11b0bc0`, насос `0x4fd4020`
  (0→kill(1); 1→2 при `+0x60!=0` или `+0x62==1`; 2→3 `0x80ebb0`; 3→4 `0xc40e40`/`0x1fba120`/`0x80eac0`;
  4→5 `0x127220`/`0x51cca70`/`0x80ea80`; 5 → `0x126f60` → ret 1/2 → kill(7/5)). `0x11b0b30` при каждом
  `stream_setup` обнуляет `+0x60..+0x63` и ставит state 1. Конкретная ветка отказа `0x126f60` — не
  доказана. Данные/хуки не менялись; прогона не было.

## Сессия 57 (19.12.2026) — RE duration/position, хуки v0.5.0 (kill/eval/duration/position)

- Поправки к run18 (`state5-observations.json`): class-32 достигает state 5 неоднократно, провал
  t=120–424 с; `reason +0x58` в probe всегда 0.
- RE: `duration 0x4fc4550` = `max([obj+0x350], [obj+0x350] − float[[obj+0x328]+0x18])`;
  `[obj+0x350]` берётся из class-8 streaming (`0xe10050` → `[class8]` мс × 0.001);
  `position 0x51d3b90` = `[voice] − out00 + [obj+0x88]`.
- **Хуки v0.5.0** (16 read-only: +`kill 0x127320`, `state5_eval 0x126f60`, `duration 0x4fc4550`,
  `position 0x51d3b90`), ASI `01a5c669…`, гейт PASS 16/16, установлены; бэкап v0.4.2 —
  `work/session57/backup/`.

## Сессия 58 (19.12.2026) — прогон 19: state-машина исправна, тишина в доставке AWC голосу

- **Прогон 19 (v0.25.0 + хуки v0.5.0):** станция работала 27 мин, окно немузыки открывалось,
  class-208 создан 5×, `stream_setup` 332; звука нет. `duration` = `d350` = 196.341/138.513/6.0/20.2;
  `state5_eval` ret 0/1 как у стока; kill: 12× reason=7 + **318× reason=2** (`0x80ebb0` ret 2 на 2→3,
  у стока 0). Город 0.5 fps. Логи — `evidence/run19/`, `run19-result.json`.

## Сессия 59 (19.12.2026) — хуки v0.5.1 (fps), форензика run19, аудит адресации банков, D15/D16

- **Хуки v0.5.1** (16 хуков): SEH `safe_read`, кэш `obj→station hash`, ранний выход для чужих станций,
  `stats` раз в 10 с, все detour'ы считают `g_calls`, `raw340`; ASI `fd77e2b4…`, гейт PASS, установлены.
- `tools/run19_forensics.py` → `evidence/run19/forensics.json`: объект `0x2930A39A0` живёт весь прогон
  (318× kill reason=2 caller `0x12775c`, 6× reason=7); часы голоса замирают; два режима отказа.
  Поправки: duration не доказывает открытие AWC (D16); `+0x340/+0x348` — упакованные поля, не указатели.
- `tools/bank_ref_check.py` → `SESSION59_BANK_CHAIN.md`, `bank-chain-audit.json`: все поля адресации
  MATCH (container/wave/cid/BankSizes/пак).

## Сессия 60 (19.12.2026) — v0.26.0 + хуки v0.5.2 (прогон 20 готов); type-2 RE; group-тест

- **v0.26.0** (`tools/build_v0260.py`): одна переменная — 2 записи нашего TL → стоковые class-15 Flash FM
  (row 9437 `0x3FDE28E0` 213.991 с, row 9433 `0x7E1DE288` 151.590 с; 6 байт; music `216fefd5…`);
  установлено, гейт дополнен — PASS.
- **Хуки v0.5.2** (`8ef954da…`): `type2_entry` hex 0x140 + b122/b123/d128/d12c/d130, `rng_before/after`
  в category/program_select, `rng` в weighted_list; гейт PASS 16/16.
- `evidence/bank-group-test.json`: 72/72 стоковых музыкальных банка — group `0x2df83b87`, flags `0x800`,
  kind 2 = у нас (D18). RE: `SESSION60_TYPE2_RE.md` (гейт `0x1168a50`), `SESSION60_PROVIDER_RE.md`.

## Сессия 61 (19.12.2026) — прогон 20: станция зазвучала на стоковых треках (исход A)

- **Прогон 20 (v0.26.0 + хуки v0.5.2, 10.6 мин):** наш TL → стоковые class-15 (row 9437/9433); type-2
  создаётся (2×), type-3 `0x2930FF540`; kill 7× все reason=7 (reason=2 — 0). Владелец слышал музыку
  Flash FM, перебивки, диджеев ~4 мин. 116.8 с окно (`0xaca2a0c4`), 133.5 с class-29; 330.8 с kill(7)×2
  → `program_select → музыка` → с 330.86 с `track_select entries=0` до конца (632 с) → тишина.
  Город 17–20 fps. Вывод: станция/планировщик/class-208/type-2/голос исправны; гейт тишины v0.25.0 —
  наша звуковая цепочка. Логи — `evidence/run20/`.

## Сессия 62 (19.12.2026) — v0.27.0 (форма цепочки vs наши AWC) + хуки v0.5.3; аудит AWC; trackid/RTT

- **v0.27.0** (`tools/build_v0270.py`): TL entry 0 — наш class-15/class-8/leaf, но leaf → стоковый банк
  good_4_u (container `0x819ECF49`, wave `0x4FA36BB9`, duration 169591, RTT key `0x1B65`, RTB = сетка
  good_4_u); entry 1 → стоковый row 9437. Установлено, `mod check` 0 ошибок, гейт PASS.
- **Хуки v0.5.3** (`cc65a366…00f05`): `type2_entry` hex 0x140; `track_select` только по изменению/2 с.
- AWC-аудит (`tools/awc_audit.py` → `awc-audit.json`, `AWC_AUDIT.md`): `hdr[3]` — та же разница 1920,
  что у стока; trackid наш 1003 = RTT 0x3EB, сток 7013 = RTT 0x1B65 (D22); `unk8=0` vs `0xFFD7`.
- Диф цепочки (`tools/chain_diff.py`, `SESSION62_CHAIN_DIFF.md`): class-15 8 Б, class-8 6 Б, class-12
  40 Б, RTT 2 Б. Поправки к run20: D20 (обёртка не пуста), D19 (RNG исправен), D21 (type-2 создаётся).

## Сессия 63 (19.12.2026) — прогон 21: наша цепочка объектов со стоковым банком (форма исправна)

- **Прогон 21 (v0.27.0 + хуки v0.5.3, 14 мин):** entry 0 (наш class-15 → наш class-8 169.591 с → наш
  leaf → стоковый банк good_4_u) прошёл state 5, eval ret 1 на 86.2 с, kill(7) — играл; entry 1
  (2 PHONES) играл по кругу; реклама/джинглы/диджей — стоковые, слышны; мировой звук, вкл/выкл — ок;
  Flash FM — ок. Город 33–37 fps. kill: 19× reason=7, 219× reason=2. (Позже — поправка сессии 64:
  entry 0/1 перепутаны, D24.) Логи — `evidence/run21/`.

## Сессия 64 (19.12.2026) — поправка run21 (наша цепочка ломает голос), v0.28.0 (сентинел class-12 FF), хуки v0.5.4 (17)

- **Поправка run21:** `0x10E59389B` (169.591 с) = наша цепочка → стоковый банк: 218 setup → 218 kill(2)
  `handle=0xffff`; стоковый трек — 0 kill(2). Вывод «форма исправна» отозван (D24).
- Кандидат: class-12 `+0x50..+0x5F` `00`×16 vs сток `FF`×16; цензус сток 804/804 FF (`SESSION64_CHAIN_FULL.md`).
- **v0.28.0** (`tools/build_v0280.py`): FF×16 в обоих наших class-12 (32 байта, music `64bafd6c…`),
  установлено. **Хуки v0.5.4** (`893d91f1…`): 17 хуков (+`stream_ready 0x245ba80`), гейт 17/17 PASS.

## Сессия 65 (19.12.2026) — прогон 22: kill(2) исчез, музыка молчит; к концу сессии музыка пропала и на стоке

- **Прогон 22 (v0.28.0 + хуки v0.5.4):** у нас kill 12 — все reason=7 (reason=2: 0); `stream_ready`
  ret 2 — 5375 / ret 0 — 1170 (у Flash — 2: 893 / 0: 363 — не дифференциатор); музыка не звучит; к концу
  (~6 мин) на всех стоковых — только перебивки. Выводы о сентинеле отозваны в сессии 66 (D25, D27).

## Сессия 66 (19–20.12.2026) — разбор цепочки/стриминга, прогоны 23–24, v0.29.0 (не установлен)

- **Прогон 22 → `INVALID (control failed)`**; вывод о сентинеле отозван. **Прогон 23 → `INVALID
  (instrumentation)`**: хук v0.5.4 `stream_ready 0x245BA80` объявил 1 аргумент вместо 8 → потеря
  стековых аргументов → тишина у всех станций. Хуки откачены на **v0.5.3** (`cc65a366…`, 16 хуков);
  гейт: `0x245BA80` — 8 аргументов (D27).
- **Цепочка** (`SESSION66_CHAIN_FULL.md`, `chain-audit-v0280.json`): `class-8 +0x15` = u32-строка sref
  (kind 2 → leaf), 2717/2717; в v0.28.0 `+0x15`=198193 → наш leaf `0x3A80D69F`, побайтно равный
  стоковому leaf good_4_u `0x915CB173`; `class-12 +0x50..+0x5F` = 4 слота ссылок, FF×16 = нет ссылки
  (804/804); исправлен RTT в `stock-chain-9437.json` (2_PHONES — пак vcrr, RTT `0x1992C1CD`).
- **Стриминг** (`SESSION66_STREAM_RE.md`): пул 16×2048 слотов (`0xAB73AA0`, 0x8AD0), таблица хендлов 768
  (`mgr+0x608`, невалидный 0x7FFF); kill `0x127320` слот не освобождает; освобождение — `0x245AE70`/
  `0x80EAC0`/деструктор `0x807B80`. Долг: очередь блоков AWC, читатель `+0x50..+0x5F`.
- **Музыка** (`tools/run_music_health.py`, `SESSION66_MUSIC_HEALTH.md`): часы музыки не вставали ни в
  run19–22; run22 Flash FM 349.7–472.1 с — блок рекламы/джинглов, затем музыка вернулась.
- **v0.29.0** (`tools/build_v0290.py`): v0.28.0 + наша цепочка → наш банк (container `0xCD340973`/wave
  `0xD7082B91`, duration 196341, RTT `0x3EB`, наша сетка RTB, FF×16); staging-v0.29.0, `mod check`
  0 ошибок, гейт `--profile v29` PASS; **не установлен**. Откат: `staging-v0.25.0` / `staging-v0.28.0`.
- **Прогон 24 (v0.28.0 + хуки v0.5.3, 20.12 01:43–01:49): ВАЛИДЕН.** Сток звучит (Flash FM 3 музыкальных
  дека, kill 7×7). На POSHLAYA MOLLY **entry 1 (стоковый row 9437, 2 PHONES) играет слышимо** (state 5,
  kill(7), мировой звук). **entry 0 (наша цепочка → good_4_u, 169.591 с) — 209× kill(2)** (139.7–359.6 с,
  caller `0x12775c`, handle `0xffff`), в state 5 не доходит; провайдер `+0x340` пуст. FF×16 не помог
  (D25 опровергнут). Разбор — `evidence/run24/ANALYSIS.md`, `run24-result.json`.
- Гейты: `stock_integrity.py` PASS, `verify --deep` 0 problems.

## Сессия 67 (20.12.2026) — офлайн-RE номеров строк, инструменты, хуки v0.5.5, v0.30.0 (прогон 25 готов)

- **RE** (`SESSION67_ROWID_RE.md`, `SESSION67_ID_VALIDATION.md`): `0x4E66270(id)` = резолвер id → запись
  `{u32 a; u32 hash; u16 flags}` в runtime-реестре (10 сторов `0x764E3A0`, группа = id>>24, плотный
  массив `+0x94/+0x98`, граница `id & 0x7FFFF < dword[g+0x94]`); `0x4DD3330(id)` → hash;
  `0x149E6E0` → `0x4DD3330` → `0x149E720/750/820` → `0x16BB6C0(hash)` → провайдер. Пять веток ret 2
  `0x245BA80`; **поправка к ТЗ**: `r9 = [obj+0x318]`, поэтому ветка 2 — `[[obj+0x318]+0x48]==0`
  (не `[obj+0x388]`). `native_author` дописывает sref 198193/198194 (счётчик 198195) и ext 98212..98222
  (счётчик 98223) — счётчики увеличены; строки вне стокового блока/таблицы.
- **Инструменты:** `tools/sref_range_check.py` (+ `evidence/sref-range-check.json`), `tools/arity_check.py`
  (+ `evidence/hook-arity-callsites.json`; калибровка `0x245BA80` = 8 аргументов), гейт дополнен
  таблицей арности по телу/call-site и калибровкой, профиль `v30`.
- **Хуки v0.5.5** (`16254200…2755`, 16 хуков): в существующий kill-detour добавлены `kill_fields` /
  `kill_hex` (reason 2/7, наша станция + Flash FM) и read-only проба реестра id (`idreg_ours`,
  `idreg_ref97082`); новых хуков нет. Бэкап v0.5.3 — `work/session67/backup/`.
- **v0.30.0** (`tools/build_v0300.py`, `evidence/build-v0300.json`): v0.28.0 + одна правка — `class-8
  0x852BF263 +0x15..+0x18`: 198193 → 177968 (3 байта из 4); sounds `f550ba49…`, music `64bafd6c…`.
  Гейт `--profile v30` PASS, `stock_integrity.py` PASS, `verify --deep` 0 problems; установлено
  (`mod list` 0.30.0); откат — `staging-v0.28.0`.
- **Прогон 25 (v0.30.0 + хуки v0.5.5, t_max 457 с): ВАЛИДЕН, entry 0 снова без звука.**
  Контроль: Flash FM 10× kill(7), `state5_eval` 1642 (f94=2 356, p340 валиден 1256); entry 1 (2 PHONES)
  на POSHLAYA MOLLY слышим (дек `0x2930C5380`, p340 валиден, kill(7) 354.17).
  **Проба реестра id:** runtime-id = `0x200000 | ext-строка` (стор 2); наш id `0x217FA6`: cnt=98223,
  `rec=63f22b856f2e92000100` = `{hash 0x852BF263; offset 0x00922E6F; flags 1}` (offset совпал с v0.30.0
  sounds); сток `0x217B3A`: `{0x9FDF8718; 0x00893F59; 1}`. ⇒ `0x4E66270(id)!=0`, `r9_48!=0` —
  **ветки 2 и 3 проходят; H-ID1/H-R2 опровергнута.**
  **Фаза 1 entry 0** (t=29.4–139.6, дек `0x2930A3920`, out00=0.0): state 5 с 31.38, handle 0x00b0→0x013b,
  **f94=0, p340/p348 пусты** (000F07FF00000000) на всех замерах, eval ret=0 → ret=1 в 139.58 (position =
  169.591) → kill(7). `st61c=-1` на 31.38 → `0x80EBB0` пропускает `0x245BA80` → возврат 1 при пустых
  провайдерах → state 5 без провайдера → тишина. После 105.70 `st61c=3`, f94 остался 0 (`0x1511190(obj)`=0).
  **Фаза 3** (t=354.19, дек `0x2930C5380`, out00=337.1765, st61c=3): `0x245BA80` → **3× kill(2)**
  (362.58/363.58/363.61); p340 пуст → **ветка 4** (провайдер пуст после `0x149E6E0`); со стоковой
  sref-строкой 177968 → **H-ID2/H-R1 не подтверждена**. Дальше jingle `0xACA2A0C4`, 2 PHONES снова
  (368.66, p340 валиден), entry 0 в 374.64 (out00=554.1675 — ждёт, без kill/eval до 457.17).
  **Дефект локализован:** создание провайдера `0x149E6E0 → 0x149E750 → 0x149E820 → 0x16BB6C0(hash=0x00922E6F)`
  для нашего class-8. Не доказано: какое условие не выполняется. Разбор — `evidence/run25/ANALYSIS.md`,
  `run25-result.json`.
- **Дальше:** офлайн-RE `0x149E750/0x149E820/0x16BB6C0`; хуки v0.5.6 — хук на `0x245BA80` (8 аргументов,
  сначала 2-мин stock-smoke Flash FM); дискриминатор v0.31.0 (`class-15 +0x0C` → стоковая строка 94263).
  Протокол/установка прогона 25 — `evidence/run25/PROTOCOL.md`, `evidence/run25/setup/SETUP.md`.

## Сессия 68 (20.12.2026) — class-8 = good_4_u (1 байт), спутники, таблица отказов провайдера, проба v0.20.0, v0.31.0 (прогон 26 готов)

- **A1 (`SESSION68_CLASS8_IDENTITY.md`):** наш class-8 `0x852BF263` (v0.30.0) vs стоковый good_4_u
  `0x124EE6F9` — **24/25**; единственное отличие — `+0x0F..+0x12` duration **169 591 vs 169 590** (1 байт).
  Форма и sref-строка 177968 — MATCH. A3: sref[177968] = `(0x915CB173, 2)`, leaf
  `0c0049cf9e81b96ba34f00000223b4020024b40200` — обратной ссылки на хеш звука нет.
- **A2 (`tools/companion_census.py` → `SESSION68_COMPANIONS.md`, `companions.json`):** у наших хешей есть
  RTT/RTB (`RTT_852BF263` 0xA0DB2C35, `RTB_852BF263` 0x6AF066F7; `RTT_D1449318` 0x0A554F83, `RTB_D1449318`
  0x034858A1), **нет RTDJ** (у good_4_u/2_PHONES есть). Но RTDJ есть лишь у 755 из 2 697 стоковых музыкальных
  class-8 (RTT 909, RTB 803) → спутники не обязательны; RTA/RTMCI/RTS/RTW/RTM/RTC/RTP нет ни у кого.
- **B (`SESSION68_PROVIDER_RE.md`):** таблица отказов `0x149E6E0/0x149E750/0x149E820/0x16BB6C0/0x16BBBB0/
  0x4DD3390/0x45F6E0(class 8 → 0x460563)/0x1511190`. Уточнение: `dword0` записи реестра = hash (0x4E66270),
  `dword1` = **offset class-8 в data `sounds_common`** (0x00922E6F; у 2_PHONES 0x00893F59) — он идёт в
  `0x149E6E0` → `0x16BB6C0`, а не hash. H-P1: в store1 граница `off & 0xFFFFFF < dword[g+0x18]`; наш offset
  0x922E6F = ровно стоковый `data_len` (9 580 143).
- **D: проба v0.20.0** (`42a4dc5a…`, 210 432 Б, тесты 8/8, бэкап `c7601fe4…` в `work/session68/backup/`):
  `deck+0x020/0x028` (state/handle/f94/st61c/id_sound/p318/p340/p348/`prov_ok`/`prov_ptr`/`prov40`,
  `p318[0..0x60]`), `store1_offsets`, `store2_ids`; установлена.
- **C: v0.31.0** (`tools/build_v0310.py`, `evidence/build-v0310.json`): v0.30.0 + 1 байт `+0x0F` 0x77→0x76
  (duration 169590) → class-8 побайтно = good_4_u; sounds `a35bff48…`, music `64bafd6c…`. Гейт
  `--profile v31` PASS, `stock_integrity` PASS (`evidence/stock-integrity-v0310.json`), `mod check` 0 ошибок,
  `verify --deep` 0 problems; установлено (`mod list` 0.31.0). Откат — `staging-v0.30.0`.
- **Прогон 26** — `evidence/run26/PROTOCOL.md`, установка — `evidence/run26/setup/SETUP.md`.

## Сессия 70 (20.12.2026) — разбор run 27 (alias подтверждён, GOOD 4 U зазвучал; тишина = `track_select entries=0`), инструменты radio70, кандидат v0.33.0 + проба v0.20.1 установлены (прогон 28 ждёт владельца)

- **Логи run 27** сохранены в `work/session70/run27/` до любых действий; в файлах три запуска (run 25, 26, 27);
  срез launch 3 — `evidence/run27/run/{probe27,hooks27,launcher-run3}.log` (+ `boundaries.json`,
  `SHA256SUMS-*.txt`); pid пробы 25112, 01:23:24–01:32:13 UTC, 528.7 с; хуки 16/16 ok, проба v0.20.0, мод 0.32.0 alias.
- **Инструменты radio70** (из комплекта `fix-radio-music-playback.zip`, `work/session70/kit/`; SHA совпали с
  `SHA256SUMS.txt`): `tools/radio70.py` (census + сборка кандидата), `tools/timeline70.py`, `tools/test_radio70.py`;
  `unittest test_radio69 test_radio70` — **19 OK**; `check_owner_audio` — все проверки true.
- **Run 27 ВАЛИДЕН** (`evidence/run27/ANALYSIS.md`, детали — `ANALYSIS_DETAIL.md` + `analysis70.json`):
  alias 0.32.0 подтверждён — `store2 ours@98214 = f9e64e128f2c88000100`; entry 0 (GOOD 4 U, id `0x217FA6`)
  играл: state 5, f94=2, p340 валиден, `prov_ok=1 prov_ptr=0x10a67a6c0`, kill(7) 257.891; 2 PHONES (entry 1)
  слышен, kill(7) 489.875. ⇒ наша class-15 `0x29C9079D` и ext-ряд 98214 исправны; дефект v0.30.0/v0.31.0 —
  в нашем class-8 / его окружении (H-REL). Контроль direct 0.32.1 не нужен.
- **Тишина после ротации:** первая точка расхождения — `track_select entries=0` с 277.016 с (до конца хуков
  525.953: 4466 `stream_pick` с `track=0 ret=0`, 0 новых `stream_setup`) при живой категории `0x2be42a81`
  (`category_avail=1`, `program_select`/`category_select`/`weighted_list` работают). Причина — исчерпание
  2-записного TL (2 PHONES + GOOD 4 U alias) после двух выборов (фильтр истории повтора `0x1140970`;
  внутренняя ветка не дизассемблировалась); у Flash FM entries 57–77 и никогда 0. Это **не** отказ провайдера.
  Отдельный A/B (>2 валидных ссылок TL, повтор после двух ротаций) — позже, не смешивать с v0.33.0.
- **Census v0.33.0** (`evidence/census-v0330.json`, `blockers: []`): 2289 стоковых цепочек; `stream.sref`
  2289/2289 в массиве `@2347152` (bias +8), `leaf.bank` 2289/2289 `@4` (bias +8), `leaf.defA`/`leaf.defB`
  2289/2289 `@2347152` (bias +8), `leaf.wave` — 0. Append-only: `@4` +`0x922E92`; `@2347152` +`0x922E8C`,
  `0x922E9D`, `0x922EA1`.
- **v0.33.0** (`evidence/build-v0330.json`, `staging-v0.33.0` = v0.29.0 + 4 смещения в списках релокаций
  хвоста `sounds_common`, хвост +16 Б): music `d45119c4…` (без изменений), sounds `970dcf47…` → `6469fcaf…`,
  BankSizes `954192de…`, манифест `0.33.0`; TL `[98219, 9437]`; entry 0 → class-8 `0x852BF263` → `sref[198193]`
  → leaf `0x3A80D69F` (банк `0xCD340973`/wave `0xD7082B91`, 196341 мс), RTT `0x3EB`; entry 1 — 2 PHONES.
  Гейты: `prerun_verify --profile v29` PASS (16/16, `arity_errors=[]`), `stock_integrity` PASS, `mod check`
  0 ошибок / 2 предупреждения, `verify --deep` 0 problems / 3 notes; `mod install` → `mod list` **0.33.0**;
  развёрнутые music/sounds/BankSizes = staging по SHA; AWC из слоя — `deployed_bytes`/`unique_bank_signature`
  true для обоих (`evidence/run28/setup/SETUP.md`, `owner-audio-deployed.json`).
- **Проба v0.20.1** (`probe20.patch`: `DIAG_TICKS 240 → 600`; Rust-тесты 8 passed; SHA `b859c9e6…`) установлена;
  бэкап v0.20.0 (`42a4dc5a…`) — `work/session70/backup/`. Хуки v0.5.5 (`16254200…2755`) и c208-hook — без изменений.
- **Откат:** данные — `work/session69/staging-alias` (v0.32.0 alias, проверен прогоном 27); проба —
  `work/session70/backup/konchelga_probe-v0.20.0-42a4dc5a.dll`. **Прогон 28** — `evidence/run28/PROTOCOL.md`
  (Flash FM 30 с → POSHLAYA MOLLY до 8 мин; ожидаются «Буду твоим пёсиком» и 2 PHONES).

## Сессия 69 (20.12.2026) — разбор run 26 (H-P1 опровергнута), инструменты radio69, контроль alias 0.32.0 (прогон 27 готов)

- **Логи run 26** сохранены в `work/session69/run26/` до любых действий; в файлах два запуска (сегмент 1 —
  хвост run 25, сегмент 2 — run 26, 00:55:22–01:00:30 UTC, pid 27476). В `evidence/run26/run/` — сегмент 2.
- **Инструменты radio69** (`tools/audit_run26.py`, `build_control.py`, `check_owner_audio.py`,
  `test_radio69.py`; 9/9 тестов; `check_owner_audio` — все проверки true для обоих AWC).
- **Run 26 ВАЛИДЕН** (`evidence/run26/ANALYSIS.md`, `run26-result.json`, `coverage.json`): Flash FM и
  2 PHONES (дек `0x2930C4210`, `prov_ok=1 prov_ptr=0x10a594280`) звучат. **Entry 0 (GOOD 4 U, id
  `0x217FA6`, class-8 побайтно = good_4_u):** state 5 с 34.78 (handle 0x013B, f94=0, p340 пуст, st61c=-1),
  с t=38 st61c=4, p318=`0x10dd5c100`, f94=0 и p340 пуст; eval ret=0 (f94→1 → `0x80EBB0` → `0x245BA80`
  ret 2 → `0x8080A0`), 163.39 ret=1 → kill(7), `d9c=0xffffffff`; kill(2)=0; второй выборки entry 0 не было.
- **Проба v0.20.0:** `store1 g0cnt=9 580 235`, `ours@0x922e6f:in[class=8]` = наш class-8 (MATCH25) →
  **H-P1 опровергнута**; `store2` без изменений. `audit_run26` даёт `CONTROL_MISSING` из-за стоковых
  объектов (релоцированы в памяти), не из-за нас.
- **H-REL (гипотеза):** runtime-блок `sounds_common` переписывает стоковые объекты: class-8 `+0x15` →
  `0x100000|row` (`0x12B730`, `0x12BD72`), leaf `+2` container → runtime-id (`0x9DE`, `0xFDF`); наши
  дописанные объекты (offset ≥ 0x922E6F) не переписываются. Хвост sounds после sref — отсортированный
  список 363 162 смещений (макс. `0x922E4F`) записей `{u32 hash; u32 id}`.
- **Контроль alias 0.32.0** (`build_control.py alias`, `evidence/build-v0320-alias.json`): `ext[98214]`
  hash → `0x124EE6F9` (4 байта, файловое смещение 8 635 940), id `0x217FA6`, ожидаемая запись store2
  `f9e64e128f2c88000100`; music `8e657f47…`, sounds `a35bff48…`. `--verify`/гейт v31/`stock_integrity`/
  `mod check`/`verify --deep` — PASS; установлено (`mod list` 0.32.0). **Прогон 27** —
  `evidence/run27/PROTOCOL.md`, `run27/setup/SETUP.md`. Откат — `staging-v0.31.0`.

## Окружение (актуально на сессию 69)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.8.1, VISE v0.8.0.
- Установлено: мод **0.32.0 alias** (диагностика GOOD 4 U; `mod list`; music `8e657f47…`, sounds
  `a35bff48…`), `vicerpf_mods.dll` v0.1.1, хуки **v0.5.5** (`16254200…2755`, 16 хуков), c208-hook v0.1.0,
  проба **v0.20.0** (`42a4dc5a…`). Откат данных: `work/konchelga-native/staging-v0.31.0`; откат хуков:
  `work/session67/backup/konchelga_runtime_hooks-v0.5.3.asi`; откат пробы:
  `work/session68/backup/konchelga_probe-c7601fe4.dll`.
- Python 3.13 (WorkBuddy: capstone, pefile, PIL), системный 3.10; ffmpeg/ffprobe в `C:\ffmpeg\bin`;
  Rust 1.98; MSVC 14.44 (сборка хуков — `mods/konchelga_radio/vise/build-runtime-hooks.cmd`).

## Открытые вопросы к владельцу

- NVIDIA Overlay (Alt+F1) в игре не работает (оверлей в desktop-режиме, к `vodka.exe` не цепляется);
  альтернативы: Win+PrtScn, Win+Alt+PrtScn (Game Bar), фоторежим VODKA, OBS.

## Окружение (кратко)

- Игра: `C:\unreal_project\jeff_alpha_project` (Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`, слой `vodka.exe` v0.7.7.
- С сессии 31 в VODKA установлена платформа **VISE v0.8.0** (`vise_core.dll`, `ViceHook.dll`, прокси
  `xinput1_4.dll`); опциональные плагины в `plugins\.disabled`, `vise.ini` `[tracer] enabled=false`,
  плагин трейсера `konchelga_tracer_ctl.asi` после прогона 2 удалён (копия в `round11/tools/`, исходник
  `native/vise/konchelga_tracer_ctl.c`).
- **Не нативный путь удалён 18.12.2026 (сессия 33):** в VODKA больше нет `bbc_mods.dll`, `mods\custom_radio.dll`,
  `custom-radios\`, `mods.ini`, `character-swap.ini`, `intimacy-keys.ini`, `xinput1_4.dll.pre-vise.bak` и
  bbc-логов; в репозитории нет `studio/`, `packs/`, `runtime/`, `tools/install-bbc-runtime.ps1`.
- В `VODKA\mods`: загрузчик `vicerpf_mods.dll` v0.1.1, временный диагностический
  `konchelga_probe.dll` (сессия 43, SHA-256 `29e4eae61541dca3eba94e40ca4ad5f4db93795f4e09fdbc82951fa0f775e50f`:
  `PATCH_LIST=false` — class-14 регистрирует станцию нативно; `STATION_LIST_ID = 0x00217FAE`
  (`0x200000 | 98222`) только для диагностики, `DIAG_TICKS=240` (480 с); до guard'а пишется
  `station ID already present/NOT present` и `observed_count`; read-only дампы 0x660 + playlist;
  бэкапы прежних DLL — `work/backup/konchelga_probe_v018.dll`, `work/session34/backup/`,
  `work/session35/backup/`, `work/backup/`, `work/probe/konchelga_probe_v40.dll`;
  удалить после диагностики)
  и установленный мод
  «Konchelga FM native demo» **v0.25.0** (20 файлов: music `85c45bc421835d4cf0d3bcc58631672acee90af9a41f6d30941284d29a985439` (11 032 336 Б; слоты 0–4,12,13 — наш TL, 5–11,14–18 — 12 стоковых TL Flash FM, 10 пар — пары Flash FM), sounds `970dcf47…` (leaf `+0x06` = joaat(bank)), AWC cid `0x17082b91`/`0x08de8da2` —
  class-14 0x14da885c 141→142/ref `+0x23C`→row 98222, все 19 слотов → наш прямой TL `0x0f1bffd1`,
  все 10 пар → music, class-30 ref `+0x18=0x230acf1d` + релокация восстановлены; class-19 RTT/RTB
  и AWC/BankSizes без изменений; sounds `d38c1444…4593be3fbe`, метки POSHLAYA MOLLY во всех
  13 локалях, обложка владельца; откат — `work/konchelga-native/staging-v0.18.0`, пакет A v0.11.0 —
  `work/session33/backup/konchelga-native-v11-package`):
  `VODKA\mods\rpf\{audio.rpf 28.55 ГБ, data.rpf 486.0 МБ, data\ttdb\ui\ttdb_ui.ttpf 845 МБ}`.
  В `VODKA\plugins`: read-only плагин `konchelga_c208_hook.asi` v0.1.0 (class-208 A/B) и
  `konchelga_runtime_hooks.asi` **v0.4.2** (12 read-only хуков; `stream_pick`/`stream_setup`/
  `track_select` без троттлинга для нашей станции и Flash FM; буферизованный лог; `category_avail`
  только по изменению; горячие per-station `0x2199c0`/`0x4f22990` запрещены; SHA-256
  `54747113a68c98bcb433a8b75402365351aebd91b325dd07ca14b4fb24967f8a`), лог
  `VODKA\konchelga_runtime_hooks.log`); трейсер VISE выключен. Проба `konchelga_probe.dll` —
  сессия 53 (буферизованный лог, SHA-256 `c7601fe475b67342009d9c112a8b986aa88408bc55cb5e067c713d76544671dd`). Пакет v0.9.0 для отката —
  `work/session32/backup/konchelga-native-v09-package`.
- Инструменты: пропатченный `vicerpf` CLI `work/vicerpf-src/target/release/vicerpf.exe` (patch.json + наш
  патч сортировки TOC; исходник пропатчен в `work/vicerpf-src/core/src/write.rs`, diff —
  `native/round3-result/patches/vicerpf-core-toc-sort.patch`); `work/tools-src/mkpack/target/release/mkpack.exe`
  (режимы `new|mod|cat`);   `mods/konchelga_radio/tools/native_author.py` (пишет `WheelPosition`, корневую external row,
  сессия 43: `patch-v0190` для class-14 registration + music-only слотов),
  тело class-16/17, переиспользует общие external-строки, header-форму class-8 и sound-reference rows);
  `native/tools/fix_registration.py` (v0.4.0 → v0.5.0); `native/round3-result/tools/round3_patch.py`
  (сборка/проверка v0.4.0). Релизный
  `tools/bin/vicerpf/.../vicerpf.exe` 0.4.0 не умеет patch.json и пишет TOC с новой записью в конце.
- Рабочие сборки/исходники: `work/konchelga-native/` (`demo/opus`, `demo-mod*`, `build`, `build-c`,
  `meta-all`, `meta-orig`, `wheel`, `newpack`), бэкапы логов `work/backup/vicerpf_mods-run{A..D}.log`.
- Python 3.13 (WorkBuddy) / 3.10 (системный, с PIL 11.3), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`),
  Rust 1.98 (stable MSVC).
