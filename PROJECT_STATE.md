# Состояние проекта

Живой снимок «сейчас» (без истории); история по сессиям — [CHANGELOG.md](CHANGELOG.md) (свежие) и
[CHANGELOG_ARCHIVE.md](CHANGELOG_ARCHIVE.md) (сессии 1–122), стены и реестр опровергнутого —
[docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md), техническая картина —
[docs/RADIO_FULL_PICTURE.md](docs/RADIO_FULL_PICTURE.md), индекс прогонов —
[mods/konchelga_radio/evidence/README.md](mods/konchelga_radio/evidence/README.md).

## Сейчас (сессия 127, 25.12.2026)

- **Радио работает, дубли побеждены.** Прогон **63** — `CLOSED VALID` (сессия 123): хуки **v0.14.0**
  (`fc59bed2…116a`, 26/26 `ok(0)`, `# fix early_commit=1`), проба v0.42.0, VISE `loaded=2, failed=0`;
  **11 строк `fix_commit`** (PM 6, MOB 5) переставили голову истории на стартовавший трек до
  предвыбора, `seq_pick` через 15–265 мс выбрал следующего по TL — `successor_ok 11/11`, **дублей 0**
  (в прогоне 62 было 10 из 16); `kill(7)` 10/10, `kill(2)=0`, двойного коммита нет. Владелец:
  «Мы победили дубли. Картина выглядит идеальной». Разборы:
  `evidence/run63/ANALYSIS.md`, `evidence/run62/ANALYSIS.md`; **D81 закрыт**.
- **Установлено в VODKA:** слой **`0.48.359212013`** (41 файл) — собран владельцем из SIX Radio Editor
  в сессии 126 (база v0.47.0 [POSHLAYA MOLLY, MOBLAND] + своя станция KONCHELGA); третья станция
  подтверждена владельцем в игре, всего **27 станций на колесе** (логи не снимались). `audio.rpf` SHA
  `b6a4028268b86a20ed99c2ecefde59ae204f92108d6e161b79defb5d6d24153c`. `session.py check` →
  `STATUS: OK`; проба и хуки после `finish` прогона 63 выключены (`.disabled`), loader и VISE активны.
- **Базовый слой v0.47.0** (`work/base-layer-v0.47.0`, 38 файлов манифеста) — проверенный прогонами
  61–63 слой: **POSHLAYA MOLLY** (`0xEC536D31`, `radio_konchelga_fm`, колесо 24000, 3 трека: budu
  `1003` 196.341 с → rayskiye `1005` 138.513 с → beamer_boy `1006` 180.094 с) и **MOBLAND**
  (`0x657C50D8`, `radio_mobland`, колесо 25000, 3 трека: starburster `1008` 264.824 с → foggy_dew
  `1010` 191.913 с → lust_for_life `1012` 300.141 с). Обе — `flags_byte=3` (живой вход + строгий
  циклический порядок `list[(i+1)%N]`), своя music-only программа, громкость стока −10.3 LUFS.
  `class-14` 143 станции, колесо 26/26 (`max_visible_wheel_pos` 25000), ZMT 26 записей, метки 13
  локалей (`trackid` 1715). Иконки 512×512 PNG в `ttdb_ui.ttpf`, AWC — в `flash_fm.rpf` (временный
  хост).
- **SIX Radio Editor 0.2.0** (`ui/six-radio-editor/`): самодостаточная папка `SIX RADIO EDITOR` (12
  Python-модулей сборщика, базовый слой v0.47.0, официальный `vicerpf` v0.13.0); мастер
  `CONNECT SIX RADIO EDITOR` (5 шагов, live-проверка, установка Python 3.12.10 + Pillow, ffmpeg/ffprobe
  и списка имён в 1 клик, установка загрузчика); «Мои радиостанции» (свои станции + read-only
  карточки базового слоя из `editor_library.json`); плейлист (выделение, `Del`, «Вернуть»); Release
  («Собрать слой», «Установить в цель», «Проверить (план)», «Проверить установленное», «Откатить»);
  RU/EN (371 ключ); свой фон; панель «Диск и временные файлы» (8 позиций, безопасная чистка). Готовые
  артефакты — `release-dist/` (не в git): EXE `14584e91…1fc8f8`, ZIP `97a20e8d…94d8cc`, Setup
  `aa2dd6f3…e071d`; `SHA256.txt`. Базовые станции пока read-only (сборщик умеет только `add` поверх
  базового слоя).
- **Уборка и защита от регресса (сессия 127):** из git и репозитория удалены мёртвые скрипты
  (`radio70–81`, `build_v0360/370/380/400/420`, `author_track_meta`, `prep_mobland_audio`,
  `decode_registry`, `awc_audit`, `bank_ref_check`, `chain_diff` и др.), 326 устаревших evidence-файлов,
  аудио-бинарники (`assets/audio/` теперь локально), устаревший конфиг станции, лишние шаблоны и документы
  (`MODDING_NOTES`, `PLAN_B_DECODER`, `RADIO_PRIOR_ART`, `RADIO_RESEARCH`, два RE-чекпоинта сессии 116).
  `native_author.py` получил `intern_ids`/`reloc_keys` (перенесены из удалённого анализатора), сборки
  переведены на `--src` (обязательный) и `work/build/staging-*`, `work/base-layer-v0.47.0` заменил
  staging-путь в `editor_library.json`/`editor_build.py`/`bridge-core.cjs`/`prepare-runtime.mjs`.
  Добавлены `tools/repo_guard.py` (+ `test_repo_guard.py`), `.github/workflows/ci.yml`,
  `test_stock_integrity.py`, `test_work_hygiene.py`; `work_hygiene.py` переписан (защищает
  `base-layer-*`, `cache`, `build`, последнюю сессию). Документы сокращены до лимитов guard'а,
  история сессий 1–122 — в `CHANGELOG_ARCHIVE.md`.
- **Проверено в сессии 127 (запуском):** `tools/repo_guard.py` — PASS; `python -m unittest discover -s
  tools -p "test_*.py"` — 9 OK; `session.py tests` (Python 3.10) — **Ran 184 tests, OK (skipped=56)**;
  `node --test bridge-core.test.cjs` — 27/27; `npx tsc --noEmit` — 0; `npm run build` — OK;
  `probe_offset_audit.py` — 89/89 PASS; `rustc --test konchelga_stream_diag.rs -D warnings` — 35
  passed; `session.py check` — `STATUS: OK`.
- **Цель:** новые радиостанции (не замена стоковых), играющие через нативный аудиодвижок игры; теперь
  ещё и «полный контроль над модом» из редактора (ступень 3).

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
  `class-16` пары `(178, 10485)` указывают на стоковый тихий `class-22` `0xE8110925` (D73).
- **История и гонка предвыбора (сессии 121–123):** `0x11B0BD0` (`stream_setup`) пишет `stream+0x2F0`
  cat, `+0x2F8` track, `+0x3AB = 0x245B170(cat)` (whitelist 15 категорий, нашего `0x2BE42A81` нет),
  `+0x308/+0x310` — узлы отложенной истории. `0x126F60` (`state5_eval`) коммитит `0x1733E70` сразу
  при `+0x3AB==1`, иначе поздно при `f94==2 && [S+0x61C]==stream+0x9C && provider(+0x340)`.
  `0x245E880` (`seq_pick`) читает `ring[head]` (`0x1CC3E0`) через 16–265 мс после `4→5` → старая
  голова → дубль. Лечение v0.14.0: в `detour13` до оригинала для наших станций (`0xEC536D31`,
  `0x657C50D8`), `state==5`, `type==1`, `cat_h==0x2BE42A81`, `f3ab==0`, `(+0x308|+0x310)!=0` —
  вызвать `0x1733E70(stream)` под замком `0x4B40(stream+0x2D0)` (та же операция, что немедленная
  ветка); оригинал видит `p310==0` → no-op. Opt-out `KONCHELGA_NO_FIX=1`.
- **HUD-названия (D26):** `"RTT_%08X"` → `joaat("<trackid>S")`/`"<trackid>A"` в `trackid.zldbmt` (13
  локалей); `trackid` заняты 1003/1005/1006/1008/1010/1012; свободные после 1012 — 1013, 1014, 1018…
- **Колесо/UI:** `atArray {ptr, count u16, cap u16}`; в прогоне 61 `m_TotalStations` 143,
  `m_NumWheelStations` 24, `ui_cap` 26/26, `max_visible_wheel_pos` 25000; class-14 счётчик — байт
  (формально до 255). Колесо > 27 не проверено (предупреждение `wheel_capacity_unproven`).
- **Редактор:** `editor_library.json` (`six.radio.library/1`) — база для карточек; `editor_build.py`
  собирает слой из N станций/бандла `six.radio.project/1`, кэширует AWC, гейты fail-closed
  (`vicerpf mod check`, read-back, diff), установка в `vodka`/`custom` с бэкапом вне `mods_dir`.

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
- **Колесо > 27 и правка/отключение базовых станций** — не проверялись; нужен пилот ступени 3.

## Артефакты и откат

- `work/base-layer-v0.47.0` — проверенный базовый слой (PM + MOBLAND, 38 файлов манифеста); вход
  сборщика редактора и тестов (`SIX_BASE_STAGING`). `work/stock-base` — стоковый baseline для
  `stock_integrity.py`. `work/probe/` — `konchelga_probe_v0.41.0.dll` и `v0.42.0.dll` (+ pdb/lib).
  `work/vicerpf-src/target/release/vicerpf.exe` — патченный vicerpf. `work/re/` — Ghidra-проект и
  копия exe. `work/build/` — промежуточные сборки хуков.
- **Откат:** в редакторе — `backups/` в `<home>` (`%LOCALAPPDATA%\SIX Radio Editor`), кнопка
  «Откатить»; вручную — `session.py prepare --closed --id <NN> --staging <staging> --probe <dll>`;
  снятие мода — `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods
  --layer vodka`.
- **Сборки/отчёты:** `evidence/run60/build-v0.46.0.json`, `evidence/run61/build-v0.47.0.json`,
  `post-install-verify.json`; тесты `test_build_v0410/430/440/450/460/470.py`, `test_editor_*.py`.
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

1. **Ступень 3 «Полный контроль над модом»** (план — `docs/KONCHELGA_ROADMAP.md`, сессия 126):
   чистая стоковая база вместо v0.47.0 (PM/MOBLAND не попадают в слой по умолчанию); шаблон
   `class-16` без `0xEC536D31`; импорт PM/MOBLAND/KONCHELGA в редактируемый проект; сборка только из
   выбранных станций (отключение/удаление/правка треков, иконки, имени без остатков); единый список
   станций в UI; тесты и игровой пилот.
2. **Игровой пилот:** чистая сборка только с KONCHELGA (без PM/Mobland), отключение/удаление одной из
   трёх, правка трека/иконки существующей; колесо > 27 (27 подтверждено владельцем).
3. **По желанию/позже:** свой `.rpf` пак вместо временного хоста `flash_fm.rpf`; профили других
   лаунчеров; подпись кода (Authenticode); свои джинглы/перебивки; перевод названий на 13 локалей.
