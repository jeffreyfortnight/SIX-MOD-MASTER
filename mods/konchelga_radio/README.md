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
| Второй трек «Райские цветы»: объекты/AWC готовы, в эфире **нет** — не в TL; строка BankSizes `0x7ca79c8f` устарела (2879776 вместо 2384336), нет имени в table1 | Прочитано в коде (D69); план — v0.43.0 |
| Название трека в UI | **Не отображается:** заголовок идёт от `trackid`/RTT-ключа → таблица названий (D26), наш `0x3EB` — заглушка; RE-задача (v0.45.0) |
| AWC-формат: наши AWC звучат нативно (подмена стокового банка Flash FM, прогон 4) | **Проверено запуском** |
| Планировщик, class-32 (type=1), class-208 (голос), state-машина, kill(7) | **Проверено запуском** (прогоны 13–24) |
| Стоковый entry 1 «2 PHONES» звучит на нашей станции (в т.ч. мировой звук) | **Проверено запуском** (прогоны 24, 27–31, 34 зап. 1) |
| Наша class-15 `0x29C9079D` и ext-строка 98214 (alias 0.32.0 → good_4_u) | **Проверено запуском** (прогон 27) |
| **Наша цепочка entry 0** (свой class-8 `0x852BF263` → sref 198193 → leaf `0x3A80D69F` → наш банк) | **Провайдер создаётся, полного звучания нет.** С v0.37.0 ключ `0x4309e344` в таблице контейнеров (`keys[4990]`), `leaf.bank=0x137e`; v0.39.0 — 10 секционных маркеров; v0.40.0 — BankSizes `size=loaded=4325856`, `sect_count=10`. Прогон 51: зап.3 — наш трек слышен **1 с** → 10 с тишины → 2 PHONES; `s1` замер через 265 мс при валидных wave-полях (H-DECODE — рабочая гипотеза); стоп-бит `0x10` на нашем провайдере не поднимался; провайдер умирает через `vtable+0x70==0`, не по EOF. Данные валидны (openRAGE v0.9.0, сессия 104) |
| Причина обрыва (сессия 108; **A1 снят в run 55**) | **A1 = D65 (подтверждено запуском, `run54/ANALYSIS.md` §2), data-рычаг применён (D67):** наш декодер вставал на гейте размера пакета `FUN_144e64710` — `stop_branch=vta8_len`, `seek0=762 > 640`, `len_ok=0`; страницы с первым пакетом ≤ 640 Б (`seek0=73/68`) проходят (`space`/`pass`), кольцо наполняется (`fill` до 9954); у стока `seek0 max=320`. **Слой v0.41.0:** оба трека перекодированы в Opus CBR 128k/20 мс (320 Б/пакет, 0 > 640), AWC пересобраны (`budu_tvoim_pesikom.awc` 3 379 664 Б `965e0d93…2161a`, `rayskiye_tsvety.awc` 2 384 336 Б `a4c9e447…2751e`), BankSizes `0x4309e344` size/loaded `4325856 → 3379664`, `AWC_DEFECT.md`; ожидание — `decseek len_ok=1`, полный трек. **A2 = D66 (подтверждено запуском + код, §3):** штатный путь `4→5` работает (все 17 наших переходов после `v_writer r1 1→0`); intermittent-залипание в `state=4` при релизе `r1_before=2` на свежем слоте с сентинелем `w=0x7fff, v=0` (зап.2 `h=0x00c3` @76422, зап.3 `h=0x0115` @86344); источник лишней ссылки открыт |
| Откат v0.35.0 после краша v0.36.0 | **Проверено запуском:** 1 запуск ~3 мин, контроль 2 PHONES с валидным провайдером; наш дек state 5 с пустым провайдером (прогон 35). Краш v0.36.0 (D45) больше не воспроизводится |
| **run 54 (CLOSED, VALID, сессия 108)** — dbg-TL1 + хуки **v0.12.0** + проба **v0.40.0** | **3 запуска, слух ~5 с / ~3 с / тишина + перебивка на 25 с; 22/22 `ok(0)` ×3, крашей нет.** A1 = D65 (`stop_branch=vta8_len`, `seek0=762`, `len_ok=0`; сток max 320; зап.3 — пробел покрытия бридж-кольца), A2 = D66 (17/17 `4→5` штатно после `v_writer r1 1→0`; залипание `state=4` при `r1_before=2`). Логи — [`evidence/run54/logs/`](evidence/run54/logs/), разбор — [`evidence/run54/ANALYSIS.md`](evidence/run54/ANALYSIS.md), наблюдение — [`evidence/run54/RUN54_OBSERVATION.md`](evidence/run54/RUN54_OBSERVATION.md). run 53 повтор (сессия 107) — **VALID**, ветки A1 (a)/(b)/(c) опровергнуты; run 52 повтор (сессия 105) — VALID, H-DECODE |
| **run 55 (CLOSED, VALID, сессия 109, 23.12.2026, 1 запуск ~7 мин 51 с)** — dbg-TL1-**v0.41.0** (`a37cadbf…52de`) + хуки v0.12.0 + проба v0.40.0 | **A1 снят data-рычагом D67 — трек впервые доигран до конца:** слух — трек с 1-й с (не с начала) ~2.5 мин → перебивка → полный трек с 0 до конца (196.341 с) → перебивка → третий круг (прерван на 74.4 с); 1 attach, 22/22 `ok(0)`, крашей нет; `decseek` 5525 — 0 `vta8_len`, `seek0 max=320`; `d170` 49.70→196.26 / 0.31→195.11 / 0.976→74.358. **A2 (D66)** не залип: 4 окна `r1_before=2` (4.4–5.6 с; `h=0x00be/0x0113/0x00cb/0x00f2`) закрыты записью `v_writer r1 1→0` → `gate_ok=1` → `4→5`. **Перебивки = стоковые категории программы** `0x002000b2`: `dj_banter` `q1c0=0xa1f` (2591, 6.869 с, cat `0x68dcf72c`) и `ident` `q1c0=0xa51` (2641, 10.693 с, cat `0xaca2a0c4`); 9 из 10 пар class-16 ведут на стоковые TL Flash FM; вес музыки 1.0 против 9.5 (`D68`). Пробел покрытия: наши 3 декодера не в `VOICE_WATCH` → 0 `decseek`/`ring` по ним, `cache` 459× `wave_not_found` | [`evidence/run55/ANALYSIS.md`](evidence/run55/ANALYSIS.md), [`run55/RUN55_OBSERVATION.md`](evidence/run55/RUN55_OBSERVATION.md), [`run55/logs/`](evidence/run55/logs/), [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md) |
| **run 56 (READY, сессия 110, 23.12.2026, игра не запускалась)** — чистый слой **v0.42.0** (`work/session110/staging-v0.42.0`, `audio.rpf` `47685345…a6fe9`) + хуки v0.12.0 + проба v0.40.0 | Три data-правки: **(1) своя программа (D68):** class-16 `0xEC536D31` — 19/19 слотов → наш TL `98221`, 10/10 пар → `(178, 10361)`; стоковые `dj_banter`/`ident`/`advert`/`news` отключены; **(2) второй трек (D69):** `TL 0x0F1BFFD1 = [98219 budu, 98220 rayskiye]`, table1 4992 (`0x7CA79C8F`), `BankSizes 0x7CA79C8F` 2879776→4768224; **(3) качество:** оба AWC — Opus CBR **256k/20 мс = 640 Б** (budu 6 754 800 Б, rayskiye 4 768 224 Б; 0 > 640; гейт `len < 0x281` проходит), `BankSizes 0x4309E344` 3379664→6754800. Гейты: Python 171 OK / 4 skip (`test_build_v0420.py` +15), `prerun_verify --profile v42` PASS (22/22), `mod check` 21 файл 0 ошибок / 3 предупреждения, развёрнутые AWC = SHA ассетов, `session.py check` OK / READY | [`evidence/run56/PROTOCOL.md`](evidence/run56/PROTOCOL.md), [`run56/build-v0.42.0.json`](evidence/run56/build-v0.42.0.json), [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md) |

Подробности — [`evidence/run55/PROTOCOL.md`](evidence/run55/PROTOCOL.md),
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

## После run 55 — что дальше (полная картина — [`docs/RADIO_FULL_PICTURE.md`](../../docs/RADIO_FULL_PICTURE.md))

- **v0.42.0 собрана (сессия 110) и установлена для прогона 56 (READY):** своя программа эфира (D68),
  второй трек в TL (D69), оба AWC в Opus CBR 256k/20 мс = 640 Б. Критерии приёмки —
  [`evidence/run56/PROTOCOL.md`](evidence/run56/PROTOCOL.md) §5.
- **v0.45.0 — название трека в UI:** `trackid`/RTT-ключ → таблица названий (D26); наш `0x3EB` —
  заглушка; нужны скриншоты стока и нашей станции из run56.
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
  `build_v0410.py`, `build_dbg_tl1.py`, `radio70.py`, `build_control.py`), гейты (`prerun_verify.py`, `stock_integrity.py`, `arity_check.py`,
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
- `probe/` — `konchelga_stream_diag.rs` **v0.40.0** (read-only, **33/33** Rust-тестов; каждый
  `*_fields` парсит через `Mem`/`FakeMem`, синтетические тесты на все поля; гейт —
  `tools/probe_offset_audit.py`): станция/плейлист, дек/провайдер, store1/store2, карта `BankSizes`,
  `s4_gate`/`state_trace`/`trigger`/`readpath`, бандл, leaf-watch 220 мс (`parent/cont/leaf` +
  `slot16 s0..s3`), `wave`, `bitflip`, `wavevt`, негейтованные `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`,
  `d60..d62`, `voice`/`ring` (из бриджа `detour20`), `cache`/`decseek`/`handle` (v0.39.0: D61/D62
  fixed) и **новое в v0.40.0:** D63 deref (`dev/mgr/limit` в `handle` и `s4_gate`), `decseek`
  + `ring_cap/ring_fill/ring_free/blkq/free_xapu/len_ok/stop_branch`, `handle` + `vw_*`, строки
  `v_writer` (из бриджа `detour21`); `c7b3ec42…44ef`, подробности — [`probe/README.md`](probe/README.md).
- `evidence/` — индекс в [`evidence/README.md`](evidence/README.md): `run4`…`run54` (отчёты, JSON,
  протоколы, логи), `run55/` (`PROTOCOL.md` READY, `build-v0.41.0.json`), `AWC_DEFECT.md`, `session77/`,
  тематические `SESSION*.md`, `build-v*.json`.
- `assets/` — ассеты владельца (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/icon-poshlaya-molly.png`).
- `templates/` — шаблоны патчей (`global.zldbmt.json`, `radiostationmetadata.zmt.patch.json`,
  `vicerpf-mod.json.example`, `native-audio-gates.example.json`).
- `konchelga.json` — конфиг станции и треков.

## Рабочий цикл

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check
python mods\konchelga_radio\tools\session.py tests          # 156 OK / 4 skip (Python); Rust 33/33 отдельно
# гейт анти-INVALID перед prepare: синтетические тесты Rust + аудит offset'ов
python mods\konchelga_radio\tools\probe_offset_audit.py
# перед запуском (игра закрыта); хуки v0.12.0 — work\build\hooks\konchelga_runtime_hooks.asi:
python mods\konchelga_radio\tools\session.py prepare --closed --id 109 `
  --staging work\session108\staging-dbg-TL1-v0.41.0 --probe work\probe\konchelga_probe_v0.40.0.dll
# после закрытия игры:
python mods\konchelga_radio\tools\session.py finish --closed --id 109
# разбор логов (основной анализатор — radio81.py; radio80.py — скан памяти; radio78.py — legacy):
python mods\konchelga_radio\tools\radio81.py work\session109\logs --out work\session109\radio81.json
python mods\konchelga_radio\tools\radio80.py work\session109\logs --out work\session109\scan.json `
  --sounds work\session92\staging-v0.40.0\audio.rpf\core.metadata.rpf\eea904bacae41bbe `
  --banksizes work\session92\staging-v0.40.0\audio.rpf\core.metadata.rpf\85428c98e5b4a8a6
# в конце сессии (после finish и разбора): гигиена work/ — сначала dry-run, затем --apply
python tools\work_hygiene.py --keep work\session109 --keep work\session108 --keep work\jdk `
  --keep work\probe\konchelga_probe_v0.40.0.dll --rollback work\session92\staging-v0.40.0 `
  --keep-re --keep-vicerpf
python mods\konchelga_radio\tools\session.py check     # STATUS OK
```


`session.py` сам: бэкапит активные бинарники в `work/sessionNN/backup/`, ставит стейджинг
(`vicerpf mod install`), **включает загрузчик** (если он оказался `.disabled`), включает пробу и хуки,
уносит старые логи в `prior/`, пишет `session.json`; `finish` — снимает диагностику (в `.disabled`),
копирует логи в `work/sessionNN/logs/` и сверяет SHA слоя. Без `--closed` команды не выполняются.

`session.py prepare` плодит `backup/` в каждой сессии: после `finish` оставляем рабочий `backup/`
текущей сессии и **один** архивный rollback — `work/session102/backup/` (бинарники: хуки v0.10.0,
c208, `xinput1_4.dll`, `vicerpf_mods.dll`, проба v0.34.0); в `work/` остаются активный
`work/session108/staging-dbg-TL1-v0.41.0`, чистый `work/session108/staging-v0.41.0` и rollback-слой
`work/session92/staging-v0.40.0` (плюс старые ассеты AWC v0.40.0 в `work/session108/backup_audio/`).
Всё остальное в `work/` (старые сессии, superseded staging, `prior/`, старые DLL/test-exe,
`downloads/`, `prep/`, извлечённые файлы) удаляется инструментом гигиены в конце каждой сессии.
Подробности и таблица keep/delete — [`docs/WORK_HYGIENE.md`](../../docs/WORK_HYGIENE.md).
Авто-prune внутри `session.py` пока не делаем, чтобы не рисковать жизненным циклом прогона.

Сборка пробы и хуков:

```powershell
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o work\probe\konchelga_probe_v0.40.0.dll mods\konchelga_radio\probe\konchelga_stream_diag.rs
rustc --edition=2021 --test mods\konchelga_radio\probe\konchelga_stream_diag.rs -o work\probe\probe_tests_v0400.exe
& work\probe\probe_tests_v0400.exe   # 33/33
mods\konchelga_radio\vise\build-runtime-hooks.cmd
copy work\build\hooks\konchelga_runtime_hooks.asi C:\unreal_project\VODKA\plugins\
```


## Установленные версии и откат

- Текущее состояние (после сборки v0.42.0, сессия 110, 23.12.2026): установлен чистый слой
  **v0.42.0** (`work/session110/staging-v0.42.0`, `audio.rpf` SHA `47685345…a6fe9`), `session.py check`
  → OK, `prepare --closed --id 110` → **READY** (`work/session110/session.json`); хуки v0.12.0
  (`44783a5d…df3a`, 22 read-only) и проба v0.40.0 (`c7b3ec42…44ef`) включены; протокол —
  [`evidence/run56/PROTOCOL.md`](evidence/run56/PROTOCOL.md). Игра не запускалась.
- Данные v0.42.0: своя программа (class-16 — 31 u32), 2-й трек (TL/table1/BankSizes), AWC CBR 256k
  (budu 6 754 800 Б `807850bf…`, rayskiye 4 768 224 Б `17cbfffc…`), `BankSizes` 6754800 / 4768224;
  отчёт — [`evidence/run56/build-v0.42.0.json`](evidence/run56/build-v0.42.0.json). Ассеты v0.41.0
  (128k) — `work/session110/backup_audio_v0410/`; чистый v0.41.0 — `work/session108/staging-v0.41.0`.
- Данные v0.41.0 (D67,- Данные v0.41.0 (D67, [`evidence/AWC_DEFECT.md`](evidence/AWC_DEFECT.md)): оба AWC — Opus CBR
  128k/20 мс (320 Б/пакет, 0 > 640, гейт `FUN_144e64710`): `budu_tvoim_pesikom.awc` 3 379 664 Б
  `965e0d93…2161a`, `rayskiye_tsvety.awc` 2 384 336 Б `a4c9e447…2751e`; BankSizes `0x4309e344`
  size/loaded `4325856 → 3379664` (история; в v0.42.0 заменено на 256k).
- Rollback-слой v0.40.0 не менялся: `work/session92/staging-v0.40.0` (`audio.rpf` SHA
  `4ba23743…01c4`); старые ассеты AWC v0.40.0 — `work/session108/backup_audio/`.
- Прогон 54 (сессия 108) — CLOSED, VALID: `work/session108/session.json`.
- **v0.36.0** (старый билд с `count` 4990 → 4991 без данных) — **крашил старт 6/6**
  (`0xC0000005` в `joaat`), не использовать (`evidence/run35/CRASH.md`, D45).
- Откат: `session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0 --probe
  work\probe\konchelga_probe_v0.40.0.dll`; старые ассеты AWC v0.40.0 — `work/session108/backup_audio/`;
  бинарники — `work/session109/backup/` (текущий), `work/session104/backup/` (хуки v0.11.0 `7b539c81…`,
  проба v0.39.0 `3df7eae7…`, c208, `xinput1_4.dll`, `vicerpf_mods.dll`) / `work/session108/backup/` или
  архивный `work/session102/backup/`.
- Снять мод полностью: `vicerpf.exe mod uninstall "Konchelga FM native demo" --mods "C:/unreal_project/VODKA/mods" --layer vodka`,
  плагины из `VODKA\plugins` убрать в `VODKA\plugins\.disabled`, пробу — в `.disabled`.
- Резервы: только `work\session102\backup\` (единственный архивный бэкап; остальные сессии убраны
  гигиеной `work/`).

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
