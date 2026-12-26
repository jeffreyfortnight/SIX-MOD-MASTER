# Состояние проекта

Живой снимок «сейчас» (без истории); история по сессиям — [CHANGELOG.md](CHANGELOG.md) (свежие) и
[CHANGELOG_ARCHIVE.md](CHANGELOG_ARCHIVE.md) (сессии 1–129), стены и реестр опровергнутого —
[docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md), техническая картина —
[docs/RADIO_FULL_PICTURE.md](docs/RADIO_FULL_PICTURE.md), индекс прогонов —
[mods/konchelga_radio/evidence/README.md](mods/konchelga_radio/evidence/README.md).

## Сейчас (сессия 130, 26.12.2026)

- **Дубли вернулись на чистом стоке (26.12, `0.48.360030440`) — причина найдена чтением файлов/логов
  (в игре не перепроверялось):** в `VODKA\plugins` были только `locales` и `.disabled` — хуки v0.14.0
  лежали выключенными (`vise.log` последнего запуска: `loaded=0`), а сам фикс v0.14.0 охватывал только
  `OUR_STATION 0xEC536D31`/`MOBLAND_STATION 0x657C50D8`, которых на чистом стоке нет (единственная наша —
  KONCHELGA `0x14F52D80` — вне scope). Тот же механизм, что run 62 (D81). Run **63** (v0.47.0-база):
  11/11 `fix_commit` (PM 6, MOB 5), дублей 0 — `evidence/run63/ANALYSIS.md`; **D81 закрыт** для тогдашних
  станций, но рецепт не был встроен в сборщик.
- **Хуки v0.15.0 (сессия 130, `4ee6493b…da9d2e`, 216 576 Б, MSVC `/W4 /WX`):** встроенный scope
  `OUR_STATION|MOBLAND_STATION|KONCHELGA_STATION` + `<VODKA>\konchelga_runtime_hooks.scope.txt` (hex-хеши
  станций, читается один раз при attach; нет файла — только встроенные; стоковые не затрагиваются);
  фикс в `detour13` по `is_ours_station(sh)`. Развёрнуто в VODKA: `plugins\konchelga_runtime_hooks.asi`
  (sha `4ee6493b…`), `.disabled`-копия удалена, scope `0x14f52d80`; старый лог run 63 убран в
  `work\logs-archive\`; c208/probe остаются `.disabled`. **В игре v0.15.0 ещё не проверялся** —
  ожидание: 25 станций, KONCHELGA без дублей, в свежем `konchelga_runtime_hooks.log` шапка v0.15.0,
  `# fix scope … loaded=1`, строки `fix_commit` с `station=0x14f52d80` и `successor_ok`.
- **Правильный рецепт в сборщике (`editor_build.py`):** `custom_station_hashes` (class-16 staging минус
  чистый сток) + `deploy_duplicate_fix_hooks` (fail-closed: `hooks_no_plugin_dir`/`hooks_vise_inactive`/
  `hooks_binary_missing`; атомарная запись ASI и scope, read-back); `install_layer(profile="vodka")`
  вызывает это до касания цели, отчёт/состояние получают `duplicate_fix` (`active`, станции, sha),
  журнал `install_failed_hooks`; профиль `custom` — `skipped_non_vodka`. Установка в VODKA без активного
  фикса дублей теперь невозможна. `prepare-runtime.mjs` кладёт `runtime/hooks/konchelga_runtime_hooks.asi`
  v0.15.0 (+ манифест `hooks`), `Release.tsx` показывает `hint` и `duplicate_fix`; `release-dist`
  пересобран: ZIP `dee2f2cd…f3e`, Setup `5dd82780…c56`, EXE `b44c8b10…9889`.
- **Установлено в VODKA (сессия 129, без изменений в 130):** слой **`0.48.360030440`** (36 файлов) —
  чистый сток 1.0.2 + KONCHELGA (5 треков, `0x14F52D80`, trackid 1003/1005/1006/1008/1010). Точка
  отката — `0.48.359212013` (v0.47.0 + PM/MOBLAND + KONCHELGA, 27 станций), бэкап
  `backups/…/20261226_010636_1f2814_0.48.360030440/package`; read-back **`ALL_PASS`**. В игре слой
  ещё не проверялся (25 станций, PM/MOBLAND нет); loader и VISE активны.
- **Краш `0.48.360022722` на загрузке (сессии 37/39; исправлено в 129):** `0xC0000005` в
  `larp-image+0x133af93`, `r12=0xb2000000` — `class-16` лёг по `0x6d157f` (mod 4 = 3; сток
  `data_len % 4 == 3`), парсер `0xF3D620` (`(ptr+7)&~3`) прочитал счётчик пар как `0xB2000000`.
  Фикс: нулевой паддинг appended-области до 4 байт (`pad_head=1`), read-back `off % 4 == 0`,
  `+0x178 == 1`, `class16_align`/`data_off` в отчёте, проверки в тестах.
- **Сбой установки из GUI (129):** `vicerpf mod install` rc=1 — папку пакета держало окно Проводника
  (закрыто). `_vicerpf_failure_summary`: `code` `target_locked`/`vicerpf_failed`, `error`, `hint`;
  `Release.tsx` показывает `hint`; тест `test_vicerpf_failure_summary_…`.
- **Ступень 3 «полный контроль над модом» (сессии 128–130):** `stock_base_layer.py` собирает из игры
  (только чтение) `work/base-layer-stock` — 30 стоковых файлов, `class-14` 141, колесо 24, ZMT 24,
  ноль AWC/PNG/наших объектов; `editor_library.json` — 24 стоковые станции. `editor_build.py`:
  `class-16` синтезируется `build_station_class16` (408 Б, 19 слотов, `flags_byte=3`, пары
  (178, 10485), без PM-шаблона), music-only class-30/31 на чистом стоке; `DEFAULT_BASE_STAGING =
  work/base-layer-stock`; 0 станций → `project_empty`. `import-layer` находит не-стоковые class-16,
  копирует AWC в `<home>/state/imported-awc`, `retarget_awc` меняет cid/sid/MK_TRACKID без
  перекодирования; `list-import-candidates`, `awc-preview`. Мост/UI: импорт, порядок (= колесо),
  «В сборке X из Y», прослушивание, Release на чистом стоке. `prepare-runtime.mjs` кладёт сток,
  иконки и хуки v0.15.0; `release-dist` пересобран 26.12 (ZIP `dee2f2cd…f3e`, Setup `5dd82780…c56`,
  EXE `b44c8b10…9889`); EXE сессии 128 владелец запускал — сборка из GUI прошла.
- **Проверено запуском (130):** `test_editor_build.py` — 23 OK; `test_stage3_stock.py` — 17 OK;
  `node --test bridge-core.test.cjs` — 30/30; `tsc --noEmit` — 0; `npm run build` — OK;
  `prepare:runtime` — OK (self-check видит `runtime/hooks/konchelga_runtime_hooks.asi`);
  `release-dist` пересобран; `session.py tests` — **Ran 207 tests, OK (skipped=56)**; `repo_guard` —
  PASS; хуки v0.15.0 развёрнуты в VODKA (`deploy_duplicate_fix_hooks`: sha совпал, scope `0x14f52d80`).
  В игре не проверялось.
- **Проверено ранее (128–129):** `session.py tests` 203 OK (skipped=56); `build`/`install`/
  `rollback`/`verify` — `ALL_PASS`; причина сбоя `vicerpf mod install` воспроизведена; импорт v0.47.0
  + сборка (CLI) — OK.
- **Цель:** новые радиостанции (не замена стоковых), играющие через нативный аудиодвижок игры; с
  сессии 128 редактор собирает мод только из выбранных станций на чистом стоке.

## Проверено запуском в игре

| Что | Итог | Где |
|---|---|---|
| Станция в радиоколесе (142), имя POSHLAYA MOLLY, иконка, треки в списке | работает | v0.11+ |
| Стоковый контент на нашей станции (2 PHONES), class-15/alias 0.32.0, релокации хвоста `sounds_common` | работает | прогоны 24–39 |
| Таблица контейнеров `keys[]` = `joaat` имён table1, 4991-е имя, `BankSizes` | работает; v0.36.0 (count без данных) крашил старт 6/6 (D45) | прогоны 34–41 |
| Полное звучание трека: A1 = гейт 640 Б (D65) → data-рычаг Opus CBR 320 Б (D67) | трек доигран до конца (196.341 с), 0 `vta8_len` | прогон 55, v0.41.0 |
| Своя music-only программа (D70), громкость = сток (D71) | 100 % music, 0 новостей/рекламы | прогон 57, v0.43.0 |
| D72 (`ext_rel` + секция 1 `0x922EC0` → ID 4991), D73 (тихий `class-22`), D26 (`trackid.zldbmt`) | все три подтверждены: rayskiye 138.5 с, чистый переход, HUD-названия | прогон 59, v0.45.0 |
| Пилот N=3 + `flags_byte=3`: живой вход, цикл `list[(i+1)%3]` без `track_select`, стойла после `kill(7)` нет | O1 закрыт; одна стартовая аномалия — дубль трека №1 | прогон 60, v0.46.0 |
| Вторая станция MOBLAND: колесо 26/26, вход, музыка без перебивок, треки PM до EOF | колесо выросло 25/25 → 26/26; гонка предвыбора жива (4/9), цикл MOBLAND вне фильтров | прогон 61, v0.47.0 |
| Причина дублей: поздний коммит истории `0x1733E70`; хуки v0.13.0 + проба v0.42.0 | 10 дублей из 16 `type=1` окон; цепочка `0x245E880` читает старую голову | прогон 62 |
| Лечение: ранний коммит истории на входе `state5_eval` (хуки v0.14.0) | **11/11 `successor_ok`, дублей 0**, `kill(2)=0`; владелец: «победили дубли» | прогон 63 |
| Сборка и установка из GUI редактора (слой `0.48.359212013`: база v0.47.0 + KONCHELGA) | третья станция работает, 27 на колесе (логи не снимались) | сессия 126, владелец |
| Чистый сток `0.48.360030440`: `0.48.360022722` упал на загрузке (class-16 mod 4 = 3) → выравнивание; `0.48.360030440` загрузился, но дубли (хуки были выключены, KONCHELGA вне scope v0.14.0) | краш исправлен; дубли — лечение v0.15.0 развёрнуто, ждём запуск владельца | сессия 129–130 |

Закрытые ранние загадки (A1/A2, class-8, sref, streaming pool, `state 4→5` и т.д.) — в реестре
D1–D81 (`docs/KONCHELGA_ROADMAP.md`); повторно не проверять.

## Прочитано в коде и данных (офлайн, не проверено запуском)

- **Реестр id:** `0x764E3A0[i]` (i=0..9) — 10 сторанов; `0x4E66290(id)`: store = биты 20..23;
  `0x4E662D0`: store `+0x60` u16 число групп, `+0x58` группы (шаг `0xF8`), `+0x94` count, `+0x98`
  массив строк по 10 Б `{u32 hash; u32 off; u16 flags}`. `sref/defA/defB` `0x100000|row` = store 1.
- **Карта `BankSizes`:** строится `0x1D28790` из строк (schema 26, obj `0xdb84788c`): 12 Б заголовок +
  строки `{key,size,loaded,0x800,group,flag}`; lookup `0x8EADB0(key)`. В runtime — 8192 корзины.
- **Pre-index `sounds_common`:** table0 и table1 `[u32 len][u32 count][offsets][strings]`;
  `keys[i] = joaat(name_i)`; в файле блок table1 закодирован (декодер в exe не найден, `native_author`
  копирует как есть); у `music_common` таблицы пустые. Хвост `sounds_common`: `tail+4` — смещения
  полей `leaf.bank` (+2), секция 1 — список ключей `leaf.bank` для релокации в ID контейнеров;
  `tail+207260` — sref, `tail+2347136` — sref/defA/defB; релокация только по `ext_rel`.
- **Контейнеры:** ID = порядок первого появления ключа в `tail+4` (`intern_ids(reloc_keys)`);
  модель подтверждена 9/9 и сборками v0.46.0/v0.47.0 (ID 4992 `0x1380`, 4993–4995 `0x1381–0x1383`).
- **Имена:** контейнер = `joaat("<pack>/<bank>")`, wave = `joaat("<bank>")`, AWC-запись RPF =
  `joaat("<bank>.awc")` + `name64("<bank>.awc")` (MurmurHash3 x64_128 low64, seed 0), cid = `wave &
  0x1FFFFFFF`.
- **Стриминг:** пул 16×2048 (stride `0x8AD0`), таблица хендлов 768 (`0x7FFF` невалид), kill `0x127320`
  слот не освобождает; освобождает асинхронный деструктор через `FUN_144dde700`.
- **Помпа `FUN_144e641f0`:** порядок ветвей return 0: `gate_b8` → `blk_st==1` → `block_fill` →
  `FUN_144e64480` (EOF) → space-гейт `cap-fill <= 2*frames` → **`FUN_144e64710`: `len ≤ 640 Б`**
  (слот XApu `0x280`). VBR-пакеты > 640 Б (до 796) вечно стопорили помпу (D65); лечится Opus CBR
  256k/20 мс = 640 Б ровно (v0.42.0+, `AWC_DEFECT.md`).
- **Голос и декодер:** `voice_start FUN_14007fc70` (vtable `0x65F4F10[0]`, 1 арг, hookable) —
  `voice+0x60` декодер, `+0x68` sid, `+0xAC` pos, `+0xDC` total; мост `detour20 →
  Local\KonchelgaVoiceBridge.v1`. `v`-писатель `FUN_140035c50` — `detour21` → `...VWriterBridge.v1`.
- **Гейт `state 4→5`:** `FUN_144fd4020` → `FUN_140127220` → `vtable+0x48 = FUN_14080ea80` (дека
  `0x61DA120`; у провайдеров `+0x48` = `FUN_144f22a30`, 4 арг) → `FUN_144da4540(v,w)`: `(w&0x7fff)
  !=0x7fff && v<=limit`; менеджер голосов `DAT_14a924088+0x1660` (`+0x608+h*8 {v,w,b}`, `+0x1548`
  limit). При отказе — молчаливый return (`state=4` навсегда, A2/D66).
- **A2 (D66):** штатный путь — `v_writer r1 1→0` пишет `v=param_4`, `w=param_3`; залипание — релиз с
  `r1_before=2` на свежем слоте (`w=0x7fff, v=0`) → писатель молчит, гейт закрыт. Источник лишней
  ссылки не найден; в прогонах 55–63 не проявлялось как блокер.
- **Программа и плейлист:** `class-16` `+0x18` → class-30 `0xEB1CEDD0` → class-31 `0x08316417`
  (1 music entry cat 178 weight 1.0) — music-only (D70). `flags_byte` (`+0x184`): бит 0 → `0xF3D4F0`
  последовательный `list[(i+1)%N]` в `0x245E880`, бит 1 → `0x1BE0D70` случайный первый трек; у нас 3.
  `class-16` пары `(178, 10485)` указывают на стоковый тихий `class-22` `0xE8110925` (D73). `class-16`
  обязан лежать по смещению data `mod 4 == 0` (парсер `0xF3D620`, `(ptr+7)&~3`; иначе счётчик пар
  читается как `0xB2000000` → краш `0x133af93`; сессии 37/39, 129).
- **История и гонка предвыбора (сессии 121–123):** `0x11B0BD0` (`stream_setup`) пишет `stream+0x2F0`
  cat, `+0x2F8` track, `+0x3AB = 0x245B170(cat)` (whitelist 15 категорий, нашего `0x2BE42A81` нет),
  `+0x308/+0x310` — узлы отложенной истории. `0x126F60` (`state5_eval`) коммитит `0x1733E70` сразу
  при `+0x3AB==1`, иначе поздно при `f94==2 && [S+0x61C]==stream+0x9C && provider(+0x340)`.
  `0x245E880` (`seq_pick`) читает `ring[head]` (`0x1CC3E0`) через 16–265 мс после `4→5` → старая
  голова → дубль. Лечение v0.15.0: в `detour13` до оригинала для наших станций (`is_ours_station`:
  `0xEC536D31`, `0x657C50D8`, `0x14F52D80` + `<VODKA>\konchelga_runtime_hooks.scope.txt`), `state==5`,
  `type==1`, `cat_h==0x2BE42A81`, `f3ab==0`, `(+0x308|+0x310)!=0` — вызвать `0x1733E70(stream)` под
  замком `0x4B40(stream+0x2D0)` (та же операция, что немедленная ветка); оригинал видит `p310==0` →
  no-op. Opt-out `KONCHELGA_NO_FIX=1`.
- **HUD-названия (D26):** `"RTT_%08X"` → `joaat("<trackid>S")`/`"<trackid>A"` в `trackid.zldbmt` (13
  локалей). На чистом стоке `trackid`-метки `<n>S/A` уже заняты у 1001, 1002, 1004, 1007, 1009,
  1011, 1015–1017, 1019, 1021, 1025 … 1703 …; первые свободные — 1003, 1005, 1006, 1008, 1010,
  1012, 1013, 1014, 1018, 1020 (в v0.47.0 1003–1012 занимали PM/MOBLAND).
- **Колесо/UI:** `atArray {ptr, count u16, cap u16}`; в прогоне 61 `m_TotalStations` 143,
  `m_NumWheelStations` 24, `ui_cap` 26/26, `max_visible_wheel_pos` 25000; class-14 счётчик — байт
  (формально до 255). Колесо > 27 не проверено (предупреждение `wheel_capacity_unproven`).
- **Редактор:** `editor_library.json` (`six.radio.library/1`) — 24 стоковые станции для справки;
  `editor_build.py` собирает слой с нуля на чистом стоке (N станций / бандл `six.radio.project/1`,
  треки с `awcRef` без перекодирования), кэширует AWC, гейты fail-closed (`vicerpf mod check`,
  read-back, diff), установка в `vodka`/`custom` с бэкапом вне `mods_dir`; `import-layer` /
  `list-import-candidates` / `awc-preview` — импорт и прослушивание готовых AWC.

## Гипотезы и открытые вопросы

- **A2 (D66):** кто берёт лишнюю ссылку (`r1 1→2`) в окне ~16–23 мс после `state 3→4` и почему иногда
  не приходит повторный `v_writer` — не установлено; в свежих прогонах не наблюдалось. Кандидаты —
  `FUN_14007b2c0`/`FUN_14007b300` (read-only detour, arity проверена).
- **D44:** почему строка `BankSizes` в памяти имеет `{0x803e392c, 1}` вместо файловых `{0x2df83b87, 2}` —
  открыто, на звук не влияет.
- **Писатель `s1` (D53):** не идентифицирован; кандидат — методы wave-объекта, vtable `0x60645A0`.
- **O2/O3 (D76):** дубль стартовых `track_select`, пока станция не «текущая», и старт провайдера в
  момент фактического включения — наблюдения run 59; после `flags_byte=3` и лечения v0.14.0 не
  воспроизводились как проблема, отдельно не перепроверялись.
- **Колесо > 27 и ступень 3** (сборка на чистом стоке, импорт/отключение/удаление/правка станций) в
  игре не проверялись; `0.48.360030440` загружается, но с выключенными хуками давал дубли — лечение
  v0.15.0 развёрнуто, нужен запуск владельца (свежий `konchelga_runtime_hooks.log`).

## Артефакты и откат

- `work/base-layer-stock` — чистый стоковый базовый слой 1.0.2 (30 файлов; вход сборщика и тестов,
  `SIX_BASE_STAGING`), `work/stock-base` — кэш стоковых бинарников/ZMT, `work/stock-icons` — 24
  иконки. `work/base-layer-v0.47.0` (PM + MOBLAND, 38 файлов) — только локальный источник для
  проверки импорта, сборщиком не используется. `work/probe/` — `konchelga_probe_v0.41.0.dll` и
  `v0.42.0.dll` (+ pdb/lib).
  `work/vicerpf-src/target/release/vicerpf.exe` — патченный vicerpf. `work/re/` — Ghidra-проект и
  копия exe. `work/build/` — промежуточные сборки хуков.
- **Откат:** в редакторе — `backups/` в `<home>` (`%LOCALAPPDATA%\SIX Radio Editor`), кнопка
  «Откатить»; вручную — `session.py prepare --closed --id <NN> --staging <staging> --probe <dll>`;
  снятие мода — `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods
  --layer vodka`.
- **Сборки/отчёты:** `evidence/run60/build-v0.46.0.json`, `evidence/run61/build-v0.47.0.json`,
  `post-install-verify.json`; тесты `test_build_v0410/430/440/450/460/470.py`, `test_editor_*.py`,
  `test_stage3_stock.py`.
- **RE-скрипты:** `evidence/run57/RE/ghidra_scripts/`, `evidence/re_session116/` (сессия 116, O1).
- **Документы:** `docs/RADIO_FULL_PICTURE.md` (техническая картина), `docs/KONCHELGA_ROADMAP.md`
  (стены, D-реестр, план ступени 3), `docs/EDITOR_ADAPTER.md` (контракт и сборщик).

## Окружение

- Игра: `C:\unreal_project\jeff_alpha_project` (GTA VI Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`; VODKA **0.9.0-rc.1**; моды `VODKA\mods`,
  плагины `VODKA\plugins` (VISE; выключенные — `.disabled`). Лаунчер заблокирован брандмауэром.
- Python 3.10 с Pillow/capstone (`C:\Users\ItcyP\AppData\Local\Programs\Python\Python310\python.exe`) —
  для `session.py tests`; системный `python` 3.13 без Pillow. Rust 1.98, MSVC, Node 22, ffmpeg
  `C:\ffmpeg\bin`.
- RE: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), JDK 25
  (`C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2`, задавать `JAVA_HOME` на процесс), проект
  `work/re/ghidra_projects/game87`.
- WorkBuddy: снимать `ELECTRON_RUN_AS_NODE` и `NODE_OPTIONS` перед node/Electron; `SIX_EDITOR_HOME` в
  `%TEMP%` для изолированных смоуков; Git Bash `tar` не умеет zip — `C:\Windows\System32\tar.exe`.

## Следующий шаг

1. **Игровой пилот ступени 3 (владелец):** слой `0.48.360030440` (сток 1.0.2 + KONCHELGA, 5 треков)
   установлен; хуки v0.15.0 активны (`plugins\konchelga_runtime_hooks.asi`, scope `0x14f52d80`).
   Запустить игру и проверить: 25 станций на колесе (24 стоковых + KONCHELGA), все 5 треков
   music-only, **дублей нет**; в `VODKA\konchelga_runtime_hooks.log` — шапка v0.15.0, `# fix scope …
   loaded=1`, строки `fix_commit` с `station=0x14f52d80`; при проблеме — «Откатить» в редакторе
   (вернёт `0.48.359212013`). Дальше — правка трека/иконки, импорт станций, возврат PM/MOBLAND.
2. **По желанию/позже:** свой `.rpf` пак вместо временного хоста `flash_fm.rpf`; профили других
   лаунчеров; подпись кода (Authenticode); свои джинглы/перебивки; перевод названий на 13 локалей;
   колесо > 27.
