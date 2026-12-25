# Состояние проекта

Обновлено (сессия 126, 25.12.2026): (**SIX Radio Editor 0.2.0 — компактный Release с крупными кнопками «Собрать слой»/«Установить в цель» и `closed=true` по умолчанию, быстрые действия «В сборке»/«Редактировать»/«Удалить» у станций, свой фон в настройках вместо удалённого `zaun.jpg`; `build-windows.cmd` починен, EXE в `release-dist` пересобран. Владелец проверил в игре третью станцию — слой `0.48.359212013` (v0.47.0 + KONCHELGA), 27 станций на колесе, работает (логи не снимались). План «Полный контроль над модом» записан в `docs/KONCHELGA_ROADMAP.md`. Игра и VODKA в этой сессии не менялись.**)
- **UI (сессия 126):** `Release.tsx` — компактная вёрстка, `closed=true`, заметные «Собрать слой» и «Установить в цель», вторичные действия и параметры — в `details`; `App.tsx`/`i18n.tsx` — «Мои радиостанции»: «В сборке»/«Не в сборке», «Редактировать», «Удалить» с подтверждением, пояснение про базовый слой v0.47.0 (POSHLAYA MOLLY, MOBLAND), RU/EN; фон — тёмный градиент по умолчанию, в «Настройках» «Добавить/Сменить фон» (PNG/JPEG/WebP → JPEG ≤1920 px, `localStorage.sixBackground`) и «Убрать фон», `public/zaun.jpg` удалён.
- **Сборка/EXE (сессия 126):** `build-windows.cmd` исправлен (`electron-builder` без невалидных `dir nsis`, вывод в `release-dist`, `RELEASE_DIR` для `pack-dist.mjs`). `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` — 202 700 800 Б, sha256 `14584e9194114e36bd31bbf0e9c45d835ca580bfb65835d20d897cf8d21fc8f8`; `SIX-Radio-Editor-win-x64.zip` — 189 138 919 Б, sha256 `97a20e8d95e823bb539a312c49da4f9988ad92f153e825d246aeefc62094d8cc`; `SIX-Radio-Editor-Setup.exe` — 151 091 878 Б, sha256 `aa2dd6f3fab98975d38841a013f5008c77d0c87818139f0a3d193b932afe071d`; `SHA256.txt` обновлён. Хэши сессии 125 ниже — исторические, заменены этой пересборкой.
- **Проверено (сессия 126):** `tsc --noEmit` 0; `npm run build` OK; `node --test bridge-core.test.cjs` 27/27; ручная проверка UI в браузере; в новом `app.asar` есть `sixBackground`, «Добавить фон», `entry-actions`, `rel-actions`, нет `zaun.jpg`. Новый EXE вручную не запускался. Владелец: третья станция (KONCHELGA) в установленном слое `0.48.359212013` работает.
- **План «Полный контроль над модом» (сессия 126, ступень 3):** чистая стоковая база вместо v0.47.0 (без PM/MOBLAND), шаблон `class-16` без `0xEC536D31`, импорт PM/MOBLAND/KONCHELGA в редактируемый проект, сборка «с нуля» только из включённых станций (отключение/удаление одной или нескольких, правка треков/иконки/имени без остатков), единый список станций в UI, тесты и игровой пилот. Полный текст — `docs/KONCHELGA_ROADMAP.md` («SIX Radio Editor — сессия 126»).

Обновлено (сессия 125, 25.12.2026): (**SIX Radio Editor 0.2.0 — самодостаточная папка `SIX RADIO EDITOR` без репозитория, мастер первого запуска `CONNECT SIX RADIO EDITOR` без пункта `SIX MOD MASTER`, исправлены ложные ошибки VODKA/игры, кнопки установки в 1 клик Python/Pillow, ffmpeg и списка имён, кнопка «Установить загрузчик», чистый старт без «Династии» и без иконки/названия в «Редакторе», панель «Диск и временные файлы» в «Настройках» с безопасной чисткой. Упаковано в `release-dist/` (ZIP, NSIS Setup, SHA256), Playwright-смоук упакованного EXE — `SMOKE_ALL_OK`. Игра и VODKA не трогались, игра не запускалась.**)
- **Самодостаточная раздача (0.2.0):** `scripts/prepare-runtime.mjs` собирает `build-resources/runtime/` (`tools/` —
  20 `.py` замыкания `editor_build.py`; `base-layer/` — staging v0.47.0; `vicerpf/` — официальный `vicerpf` **v0.13.0**
  по пину zip SHA-256 `9ba3f8a6…9df28` с кросс-чеком живого `SHA256SUMS`, `LICENSE`/notices; `editor_library.json`,
  `assets/icons/`, `evidence/build-v0330.json`, `runtime-manifest.json`). electron-builder `extraResources` кладёт это в
  `resources/runtime/`, `extraMetadata.version` 0.2.0, `signAndEditExecutable: true` (иконка и метаданные в EXE без
  сертификата). `editor_adapter.py`/`editor_build.py` получили env-переопределения (`SIX_GAME_DIR`, `SIX_VODKA_MODS`,
  `SIX_VICERPF`, `SIX_BASE_STAGING`, `SIX_FFMPEG`/`SIX_FFPROBE`, `SIX_VICERPF_NAMES`, `SIX_EDITOR_HOME` и др.), `MOD`
  при встроенной раскладке = `<runtime>` (ни репозиторий, ни `toolsDir` из старого конфига не нужны); поддержка нового
  `.zldbmt` JSON с именами лейблов через `_canon_label_map` (`joaat`).
- **Артефакты (`ui/six-radio-editor/release-dist/`, gitignored, SHA256 в `SHA256.txt`):**
  `SIX RADIO EDITOR/SIX Radio Editor.exe` (sha256 `ddecaeb8…4019c5`), `SIX-Radio-Editor-win-x64.zip` (~181,1 МБ, sha256
  `61f55c831134c26e70302e702df6fb96a00dd1d3e59ebe1962cd9ad247f44274` — **единственная корневая папка `SIX RADIO EDITOR`**),
  `SIX-Radio-Editor-Setup.exe` (~144,6 МБ, sha256 `d895d1e988cc745760462b73158271d1e94e6e6c3bbce77fa131628c6e418308` —
  NSIS `oneClick: false`, выбор папки установки, ярлыки, деинсталлятор). Старый portable `release/SIX-Radio-Editor.exe`
  удалён; старый `release/win-unpacked/resources/app.asar` остался залочен внешним процессом (gitignored, удалить после
  перезагрузки). `build-windows.cmd` переписан под полный цикл (`prepare:runtime` → `build` → `electron-builder dir nsis`
  → `pack:dist`, с очисткой `ELECTRON_RUN_AS_NODE`/`NODE_OPTIONS`).
- **Мастер первого запуска (`CONNECT SIX RADIO EDITOR`):** 5 шагов (`vodkaDir`, `gameDir`, `pythonPath`, `ffmpegDir`,
  `namesFile`) — **без `SIX MOD MASTER`** (`SETUP_KEYS` без `repoDir`, `repoDir` → `invalid_payload`). Блокировка первого
  запуска по `setupDone === true` в `<home>/bridge-config.json`; открывается у нового пользователя и у владельца,
  повторно — из «Настройки → Папки и подключение». Live-проверка `checkSetup(draft)` по введённым путям (debounce 320 мс)
  **не пишет конфиг** (раньше инпуты брали автоопределение, а проверялся старый конфиг — ложные ошибки VODKA/игры).
  `VODKA\mods` и путь к `.exe` нормализуются; отсутствие `vicerpf_mods.dll` — warning + кнопка «Установить загрузчик»
  (`vicerpf mod loader` → официальный `vicerpf_mods.dll` из `0x000NULL/vicerpf-modloader` с проверкой SHA-256, при закрытой
  игре). `vicerpf` обновлён с dev-билда до **официального v0.13.0** (встроен).
- **Кнопки «в 1 клик»:** Python **3.12.10** (`python.org`, пин SHA-256 `67b5635e…2b328b95fb`) per-user в `<home>/tools/python`
  + Pillow (чужие Python не трогает; проверка `pillow` в отчёте); ffmpeg/ffprobe (`gyan.dev` zip, проверка по живому
  `.sha256`) → только 2 `.exe` в `<home>/tools/ffmpeg/bin` через новый `zip-extract.cjs` (чистый Node, CRC32 с JS-фолбэком,
  защита от zip-slip); список имён — `vicerpf names build` (автоопределение `%LOCALAPPDATA%\vicerpf\names.txt` и др.).
  Исправлен найденный до запуска критический баг передачи локального пути вместо URL в `_downloadToFile`.
- **Чистый старт и «Династия»:** `app.setPath("userData", <home>/profile)` до lock/`whenReady` — IndexedDB больше не
  берётся из `%APPDATA%\SIX Radio Editor` (старая папка осиротела, можно удалить вручную). На мастере Setup и при пустой
  библиотеке `<Player>` не рендерится (`--foot: 0px`), `.onboard` без иконки и названия станции; демо-mp3 и старые
  обложки удалены из `public/` (и из git). CSS-баг съехавшей кнопки «Обзор…» и `…`-усечения подсказок (`small` перекрывался
  глобальным `nowrap`) исправлены.
- **Настройки → «Диск и временные файлы» (`StoragePanel.tsx`):** 8 карточек (`home`, `profile`, `staging-builds`,
  `cache`, `downloads`, `tools`, `state`, `backups`) с путями, размерами (без двойного учёта подпапок), пояснениями и
  бейджами «ЧИСТИТСЯ» / «НЕ УДАЛЯЕТСЯ». `cleanupTemp` чистит staging (кроме активных job), `cache`, `downloads`,
  `%TEMP%\six-plan-*`/`six-build-*`/`zmt_eb_*` и кэши Chromium + `clearWebCache()`; **никогда не удаляет** станции/музыку/
  настройки (`profile` кроме кэшей), `tools`, `state`, `backups` и `bridge-config.json`; при активной задаче — `task_running`.
- **Проверено (без запуска игры, VODKA не менялся):** `tsc` 0; `npm run build` 2 236.67 КБ; RU/EN **352/352**; node
  `bridge-core.test.cjs` **27/27**; `session.py tests` **313 OK** (`skipped=56`); интеграция `vicerpf` v0.13.0 **18 OK**.
  Playwright-смоук упакованного `release-dist/SIX RADIO EDITOR/SIX Radio Editor.exe` (`work/session125/smoke-packaged.cjs`,
  свежие `SIX_EDITOR_HOME` в `%TEMP%`) — **`SMOKE_ALL_OK`** (3 прогона, скриншоты `work/session125/smoke-*.png`). NSIS
  Setup `/S /D=<temp>` и uninstaller `/S` — rc=0, папка выбора учтена, `resources/runtime` на месте, после деинсталляции
  ярлыков/ключей HKCU не осталось. **Не проверено:** GUI Build/Install/Rollback владельцем; реальный сетевой
  `install_python` с нуля; колесо 27+ в игре; правка базовых станций (`replace` не сделан).
- **Инструменты и VISE:** редактор использует встроенный `vicerpf` v0.13.0 CLI, игровой загрузчик `vicerpf_mods.dll`
  (ставится через `vicerpf mod loader`), Python + Pillow, ffmpeg/ffprobe и системные `tasklist`/файловые операции.
  **VISE** (`letilav0/VISE`, последний `v0.9.10`) сборщиком радио **не вызывается** и в редактор не встраивается — это
  Luau/`.asi` расширитель VODKA для хуков/проб в игре; обновляется через VODKA launcher (Mods → VISE) или `Install-VISE.cmd`.

Обновлено (сессия 124, 25.12.2026): (**Доработки SIX Radio Editor по заявке владельца: выделение трека + `Del` + «Вернуть», два языка RU/EN, «Мои радиостанции» с базовым слоем (POSHLAYA MOLLY, MOBLAND), «Собрать мод» → Release без ZIP-исходников, пайплайн сборки из N станций проверен реальным `plan` в окне Electron; portable EXE пересобран — 82 682 701 Б, sha256 `ef7b19cf…091d`. Игра/VODKA/слой v0.47.0 не трогались.**)
- **UI-доработки:** плейлист — клик выделяет строку, `Del` удаляет и предлагает «Вернуть» (8 с), `Esc` снимает
  выделение, `Del`/`Esc` не работают в полях/диалогах/для скрытого фильтром трека; одиночный клик по названию больше
  не играет (▶ / двойной клик); «Мои радиостанции» (вкладка переименована) показывают «Станции проекта» и
  «В игре · базовый слой v0.47.0» (POSHLAYA MOLLY, MOBLAND — иконка, треки, карточка с хэшем/меткой/позицией/
  trackid; read-only); «Собрать мод» сразу открывает Release; вкладка «Сборки» и экспорт ZIP исходников одной
  станции удалены; RU/EN (`src/i18n.tsx`, 253 ключа, переключатель в «Настройках», `localStorage.sixLang`, по
  умолчанию `ru`); Release: чекбоксы «В сборке» у станций (Chaos FM-демо по умолчанию выключена; свежий профиль —
  пустая библиотека + онбординг), «Уже в игре (базовый слой)» / «Добавятся из проекта», подсказки проблем,
  предупреждение о колесе 27+, локализованные issue-коды; `jobId` переживает переключение вкладок
  (`sessionStorage`), пины/профиль/версия — `localStorage`; новая сборка сбрасывает прошлый job; `issues`+`warnings`
  объединяются.
- **Базовый слой:** `mods/konchelga_radio/editor_library.json` (`six.radio.library/1`: v0.47.0, `wheel_total=26`,
  `wheel_proven_total=26`, POSHLAYA MOLLY `0xEC536D31`/`radio_konchelga_fm`/24000, MOBLAND
  `0x657C50D8`/`radio_mobland`/25000, иконки 512×512, 6 треков с `trackid`); `tools/test_editor_library.py` (3 теста,
  сверка со staging v0.47.0); мост `library()` + канал `six:library` + `preload.library` (иконки data-URL, path
  traversal отсекается, Python не запускается). **Ограничение:** сборщик ступени 2 только добавляет новые станции
  поверх базового слоя — редактировать PM/MOBLAND в редакторе пока нельзя (в roadmap).
- **Проверено:** `npx tsc --noEmit` 0; `npm run build` OK (2.19 МБ); node 15/15; `session.py tests` **312 OK**
  (`skipped=56`); Playwright-смоук Electron-окна (`work/session124/ui_smoke.cjs`, изолированный профиль):
  онбординг → базовые станции → новая станция «Night Drive FM» (иконка, 3 mp3) → выделение+`Del`+undo → Release →
  **`plan` через Python: `ok`, 1013/1014/1018, wheel 26000, `wheel_capacity_unproven`** → вторая станция «Second FM» →
  `plan` двух станций (26000/27000) с переиспользованием пинов → чекбокс «В сборке» (28→27) → EN/RU; 0 ошибок
  консоли. EXE: `release/SIX-Radio-Editor.exe` 82 682 701 Б, sha256
  `ef7b19cf87d86dd9c5420d81e06507f649d00d3e305de29e4f0335dffe07091d`, `release/win-unpacked/` = байт-в-байт;
  Playwright-смоук упакованного `win-unpacked\SIX Radio Editor.exe` (3 вкладки, `sixBridge.library()`, POSHLAYA MOLLY
  + MOBLAND с иконками) — PASS.
- **Не сделано / ограничения:** реальные Build/Install/Rollback из GUI (закрытая игра, за владельцем); правка
  базовых станций (нужен «replace» в сборщике); колесо проверено до 26 станций (третья новая = 27+, только
  предупреждение); staging-сборки в `%LOCALAPPDATA%\SIX Radio Editor\staging-builds` не чистятся автоматически;
  `jobId` живёт только в памяти моста (после перезапуска редактора — собрать заново).

Обновлено (сессия 123, прогон 63): (**Прогон 63 — `CLOSED VALID`: ДУБЛИ ПОБЕЖДЕНЫ, лечение хуков v0.14.0 подтверждено запуском (11/11 `fix_commit` → предвыбор взял следующего по TL, дублей 0); слой v0.47.0 не менялся. SIX Radio Editor: renderer подключён к `window.sixBridge`, собран портативный Windows EXE `ui/six-radio-editor/release/SIX-Radio-Editor.exe` (93 028 608 Б, sha256 `88636934…bbe1`) — открывается окном «SIX RADIO EDITOR» (Electron), не браузером; двойной клик, конфиг моста `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json` прописан.**)
- **Прогон 63 (`evidence/run63/ANALYSIS.md`, `summary.json`, `scripts/run63_metrics.py`):** владелец прошёл короткий
  сценарий, закрыл игру сам (`session 123 CLOSED`, `archive_unchanged=true`, `audio.rpf` `54db809d…3ef6`); хуки
  v0.14.0 — 26/26 `ok(0)`, шапка `# fix early_commit=1`, проба v0.42.0, VISE `loaded=2, failed=0`; запись
  `6 344→471 047` мс (464.7 с, 361 804 строки). **Владелец: «Мы победили дубли. Картина выглядит идеальной».**
  Логи: MOB foggy (окно `45 813`–`113 985`, слышал ~35 с) → **lust_for_life** `113 860`–`413 953` (300.093 с ≈ полная
  300.141) → starburster (57 с до закрытия); PM (переключение ≈2:00): rayskiye (окно `95 219`–`233 922`, 138.703 с ≈
  полная 138.513, слышал ~35 с) → **beamer_boy** `233 735`–`413 860` (180.125 с ≈ полная 180.094) → budu (с 5:38 до
  закрытия 6:35). Сдвиг часов владельца относительно хуков ≈76 с (последняя строка `471 047` мс ↔ 6:35).
- **Исполнение лечения:** 11 строк `fix_commit` (PM 6, MOB 5): в каждой `f3ab=0`, `cat_h=0x2be42a81`, `p310→0`,
  голова кольца `ringT` переехала на стартовавший трек, `seq_pick` через 15–265 мс выбрал `list[(i+1)%3]` TL —
  `successor_ok 11/11`, **дублей 0** (run 62: 10 из 16). Двойного коммита нет: 3 поздних вызова `0x1733E70` у MOB
  (`caller=0x1270e6`) уже с `p310=0` → no-op; `caller_by_cat.effective`: `2be42a81` — 11 × `0xb27246bf` (наш фикс) +
  25 × `0x1270e6` (сток с той же категорией); `d74f5bb8`/`b90d8504` — `0x126f94`. `kill(7)` 10/10, `kill(2)`=0,
  `track_select` наших = 0. Стартовые короткие окна 4.9/2.8/2.9 с и первый слот foggy 68.2 с — штатная перестройка
  потоков движка при тюнинге (не дубли; после стабилизации все треки полной длины).
- **SIX Radio Editor к использованию:** `npx tsc --noEmit` 0 ошибок, `npm run build` OK (single-file 2.15 МБ),
  `node --test bridge-core.test.cjs` 12/12; `npx electron-builder --win --x64` (env `ELECTRON_RUN_AS_NODE`/`NODE_OPTIONS`
  сняты) → **`ui/six-radio-editor/release/SIX-Radio-Editor.exe`** (portable, 93 028 608 Б, sha256
  `8863693459938bd5e10ea704f48da7d8a18c0a99a5b932b559fe408e567bbbe1`; `release/SHA256.txt` обновлён; `win-unpacked/`
  и portable exe в `.gitignore`). Смоук: portable EXE и `win-unpacked\SIX Radio Editor.exe` открывают окно
  «SIX RADIO EDITOR» (`Responding=True`), закрытие чистое. Конфиг моста
  `%LOCALAPPDATA%\SIX Radio Editor\bridge-config.json` (`toolsDir` = `mods\konchelga_radio\tools`, `pythonPath` =
  Python 3.10) — проверено из чужого cwd: `info` `toolsReady=true, pythonReady=true`, `targets` `ok, installed 0.47.0,
  game_running=false, base staging v0.47.0`. Реальные Build/Install из GUI не запускались (нужен закрытый клиент).
- **Не сделано:** GUI-прогон Build/Install/Rollback владельцем; перевод старых русских подписей наброска на
  английский; свой `.rpf` пак; другие лаунчеры; опционально — ровный старт с полного трека (отдельная тема).

Обновлено (сессия 123, до прогона 63): (**Прогон 62 — `CLOSED VALID`; причина дублей доказана (поздний коммит истории вне whitelist `0x245B170`), лечение встроено в хуки v0.14.0 и установлено; `session 123 READY` для короткого проверочного прогона 63; слой v0.47.0 не менялся, игра после подготовки не запускалась.**)
- **Прогон 62 (`evidence/run62/ANALYSIS.md`, `summary.json`, `scripts/run62_metrics.py`):** владелец закрыл игру сам
  (`session 122 CLOSED`, `archive_unchanged=true`); хуки v0.13.0 26/26 `ok(0)`, проба v0.42.0, VISE `loaded=2, failed=0`;
  запись хуков 5.8 с → **1 263.2 с (20:57)**, 550 487 строк. Слух владельца (MOBLAND: foggy → снова foggy ~1 мин →
  lust 4:10 → starburster 9:05 → foggy 13:30 → PM 14:30 beamer → 16:00 beamer снова → 19:00 budu) сошёлся с логами.
  На обеих станциях **10 дублей предвыбора из 16** `type=1` окон (PM 7/9 — сплошная цепочка beamer `40 172→1 213 953`;
  MOB 3/7 — первые два foggy `40 203`/`45 125` и запланированный lust-дубль `1 077 110`, не прозвучавший).
- **Причина (код + логи):** `0x11B0BD0` пишет `+0x3AB = 0x245B170(cat)` (whitelist 15 категорий; наш `0x2BE42A81` ∉);
  сеттер `0x127320`/`FUN_140127220` пишет `state=5` и синхронно зовёт `state5_eval 0x126F60`; тот под замком
  `stream+0x2D0` коммитит `0x1733E70` сразу только при `+0x3AB==1`, иначе — поздно в ветке `f94==2 &&
  station+0x61C==stream+0x9C && провайдер` (`caller=0x1270e6`; у нас все коммиты — оттуда: PM 4 вызова/3 с узлом,
  MOB 15/5; первый коммит MOB `71 094`, PM `946 360`). Предвыбор `0x245E880` (`flags_byte=3`, `list[(i+1)%3]`) идёт
  через **16–265 мс** после `4→5` и читает ещё старую голову кольца → выбирает тот же трек. Контроль стока: категории
  `0xb90d8504`/`0xd74f5bb8`/`0xdf102503` коммитятся немедленно (`caller=0x126f94`), `0x2be42a81`/`0xd4f555bd` и др. —
  только `0x1270e6`.
- **Лечение — хуки v0.14.0** (`fc59bed25f8792ca3a1c62a18e67ecf831a5cf7ad21f447afb7f57345846116a`, 214 016 Б, `/W4 /WX`):
  в `detour13` до оригинала для потоков `OUR_STATION`/`MOBLAND_STATION` при `state==5`, `type==1`,
  `cat_h==0x2BE42A81`, `f3ab==0`, `(+0x308|+0x310)!=0` — штатный `0x1733E70` под замком `0x4B40`/`0x4D9DAB0`; сток,
  Flash FM и `type=3` не трогаются; `KONCHELGA_NO_FIX=1` → снова 100 % наблюдатель. Новые строки лога: шапка
  `# fix early_commit=1 …`, `fix_commit …` (до/после `p308/p310`, `ringT` до→после), `# summary fix_early_commit
  enabled=1 commits=N`. Офлайн-реплей run 62 (`summary.json` `fix_replay`): дублей **0** из 16 (PM 0/9, MOB 0/7).
  Это **первая намеренная запись в память игры** — осознанное исключение по требованию владельца, обосновано в
  `run62/ANALYSIS.md` §4.
- **Гейты/установка:** `prerun_verify --profile v47` (источник хуков) → `rc=0`, `PASS: true`, 26/26 прологов,
  `arity_errors: []` (`work/session123/gates/prerun_v47_v0140.json`); `session.py prepare --closed --id 123 --probe
  work/probe/konchelga_probe_v0.42.0.dll` → `work/session123/session.json` `state=READY`, hooks runtime `fc59bed2…116a`,
  probe `7626b598…19ce3`, c208 `68cb67ce…7f24`, слой v0.47.0 не переустанавливался (`audio.rpf` `54db809d…3ef6`);
  `session.py check` → `STATUS: OK`. Бэкап — `work/session123/backup/`, логи run 62 — `work/session123/prior/` и
  `work/session122/logs/`. Владельцу: перезапустить лаунчер VODKA и пройти короткий сценарий `evidence/run63/PROTOCOL.md`
  (один чистый переход на MOBLAND; по желанию PM) — ждать полный круг не нужно.
- **SIX Radio Editor — renderer подключён к `window.sixBridge` (сессия 123):** новые `ui/six-radio-editor/src/
  bridge.ts` (типизированный клиент `window.sixBridge`; в браузере `null`), `src/Release.tsx` — вкладка
  **Release** (цель `VODKA (mods/rpf)` / `Custom folder` + статус `targets`, чекбокс «keep original loudness» с
  предупреждением, пины `trackid` из последнего `plan`/`build`, версия слоя, кнопки Check (plan) / Build layer /
  Verify installed / Install to target / Rollback / Cancel job с галочкой «The game is closed», таблица плана,
  issues, сырой JSON, лог `six:event`); `studio.ts`: `LOCALES` (13), `Station.nameLocales` /
  `keepOriginalLoudness`, `projectBundle(stations)` → ZIP `six.radio.project/1` (`project.json` +
  `stations/<k>/station.json`, `icon.png` 768×768, `audio/NNN.<ext>`); `App.tsx`: 4-я вкладка Release, модалки
  «Translations & loudness» (13 локалей + оригинал громкости) и «Icon from URL» (`iconFromUrl` моста → 768×768 PNG),
  «Собрать мод» ведёт на Release; CSS-блок `.rel-*`/`.locales` в `index.css`. Проверено: `npx tsc --noEmit` — 0
  ошибок; `npm run build` — OK (`dist/index.html` 2.15 МБ); `node --test bridge-core.test.cjs` — 12/12; ZIP по
  структуре `projectBundle` прогнан `editor_build.py plan --project` → `ok: true` (`trackid 1013`, `nameLocales`
  приняты, `original_loudness`, `pins`). **Игра/VODKA не трогались; GUI-запуск Electron и реальные
  build/install из интерфейса не выполнялись.** Язык: новый блок — английский, перевод старых русских подписей
  наброска — отдельным шагом.
- **Не сделано:** прогон 63 (за владельцем); GUI-проверка Electron-редактора (Check/Build/Install/Rollback на
  закрытой игре) и перевод подписей наброска на английский; свой `.rpf` пак; другие лаунчеры.

Обновлено (сессия 121/122): (**Прогон 62 — инструментация v0.13.0/v0.42.0 собрана, проверена гейтами и установлена;
`session 122 READY` для прогона 62; игра не запускалась, слой v0.47.0 в VODKA не менялся.**)
- **Хуки `konchelga_runtime_hooks.asi` v0.13.0** (`838f7afc…a35e`, 217 600 Б, `/W4 /WX`): **26 read-only хуков**.
  В фильтры добавлена MOBLAND (`0x657C50D8`, TL `0x45E3F4FD`, треки `0x034A3480`/`0x61C25322`/`0x727BC545`) — все
  станционные строки логов теперь идут и по ней (`stream_pick/setup`, `tracklist_enum`, `wrapper_enum`, `program_select`,
  `category_select`, `weighted_list`, `track_select`, `kill`, `state_wr`, `state5_*`, `duration`, `position`,
  `release_eval`, `state_set`, `bundle_dtor`); `scan_targets`/`mark_ours` — маска `0x20/0x40/0x80/0x100/0x200`.
  Новые read-only наблюдатели цепочки гонки: `detour22 resched` (`0x808300`, 4 арг.), `detour23 sched_fire`
  (`0x807870`, 2 арг.), `detour24 commit` (`0x1733E70`, 1 арг.; пишется при `+0x308/+0x310 != 0`, иначе троттлится),
  `detour25 seq_pick` (`0x245E880`, 3 арг.) — логируют голову кольца истории на обеих картах (`T`/`S`) до/после,
  `f94`/`d9c`/`st61c`/`st650`, список потоков станции, выбранный трек и caller. Прологи 14/16/19/16 Б сверены.
- **Проба v0.42.0** (`7626b598…19ce3`, 342 016 Б): MOBLAND — третья цель наблюдения `mob` в `leafwatch`/`handle`/
  `INITIAL`/`PERIODIC` (`mob_ptr=…`) и `known_hash_label`; `BANKMAP_KEYS` 11→14 (`mob1 0xBA0E6C42`, `mob2 0xFEA5F498`,
  `mob3 0x4A1B5BC6`); новых смещений наблюдателя нет.
- **Проверено:** Rust-тесты пробы **35/35** (34 + `v0420_mobland_watch_target_and_bankmap_keys`); `probe_offset_audit`
  **89/89 PASS**; `prerun_verify --profile v47` **PASS** (26/26 прологов, `arity_errors: []`; новые: resched 2 call-site,
  sched_fire 1, commit 2, seq_pick 3; отчёт `work/session121/gates/prerun_v47_v0130.json`); `evidence/hook-arity-callsites.json`
  перегенерирован (26 функций); `session.py tests` (Python 3.10: PIL/capstone) **309 OK** (`skipped=56`, 175 с;
  `work/session121/session_tests.log`).
- **Установлено (сессия 122):** `session.py prepare --closed --id 122 --probe work/probe/konchelga_probe_v0.42.0.dll`
  без `--staging` (слой v0.47.0 не переустанавливался: `audio.rpf` `54db809d…3ef6`); `session.py check` → `STATUS: OK`;
  проба v0.42.0 и хуки v0.13.0 (+ c208 `68cb67ce…`) активны, VISE активен, loader активен. `work/session122/session.json`
  `state=READY`. Бэкап — `work/session122/backup/` (вкл. прежнюю пробу v0.41.0), логи run 61 — `work/session122/prior/`.
- **Прогон 62 (за владельцем, `evidence/run62/PROTOCOL.md`):** полное прослушивание обеих станций (PM все 3 трека +
  переходы; MOBLAND полный круг 3 треков; возврат на PM); логи MOBLAND (ожидание: `d350` 264.824/191.913/300.141,
  банки `0x1381`–`0x1383`, `bankmap_key mob1..3 found size=loaded`), снятие гонки дублей `sched_fire`/`resched`/`commit`/
  `seq_pick` (видно `ringT/ringS` до→после). После закрытия — `session.py finish --closed --id 122`, разбор `radio81.py`
  + новые типы строк, `evidence/run62/ANALYSIS.md`.
- **Лечение гонки:** в этой сессии данные не менялись (одна переменная на прогон: сначала миллисекундная цепочка в логах).
  Офлайн-разбор: `stream+0x3AB` = `0x245B170(cat)` — жёсткий whitelist **15** хешей категорий (декомпил `0x245B170`;
  все 15 class-28 объектов есть в `music_common`, `analyze_whitelist.py`/`analyze_st16.py`), нашего `0x2BE42A81` в нём нет,
  ни один class-16-пара не ссылается на эти строки напрямую → рычаг в данных возможен только через чужую class-28
  категорию из whitelist (рискованно: чужие wrapper'ы/треки); решение — после логов run 62.
- **Не сделано:** renderer (`src/`) к `window.sixBridge`, свой `.rpf` пак, другие лаунчеры, рычаг/решение по гонке.

Обновлено (сессия 120): (**SIX Radio Editor — ступень 2 (сборка слоя) и Electron-мост готовы на уровне кода;
игра не запускалась, VODKA и слой v0.47.0 не трогались.**)
- **Сборщик слоя `mods/konchelga_radio/tools/editor_build.py`** (2788 строк): `targets | plan | build | verify |
  install | rollback` (stdout — только финальный JSON, прогресс в stderr). Вход — N станций `six.radio.source/1`
  или проектный бандл `six.radio.project/1` (`project.json` + `stations/<k>/…`); база по умолчанию —
  `work/session117/staging-v0.47.0`. Конвейер: ffmpeg → Opus CBR 256 kbps / 20 мс (пакеты 640 Б) → нормализация
  EBU R128 до −10.3 LUFS ±0.3 / TP ≤ −1.0 dBTP (или `keepOriginalLoudness` с предупреждением) → `make_awc.py`
  (`MK_TRACKID`); кэш AWC по ключу содержимого (исходник + stream + trackid + режим + версия конвейера). Объекты:
  `music_common` (class-14 +4*K, tag/title/track/RTT/RTB, **чистый** class-17 TL стоковой формы, class-16 с
  `flags_byte=3`, пары `(178, 10485)`, `WheelPosition < 99000`), `sounds_common` (class-8+leaf, sref, секция 1,
  table1 b43), `BankSizes`, ZMT (pack → XML → append → pack + сверка), иконка 768×768 → **512×512** RGBA PNG
  (**768×768 vicerpf отклоняет** — проверено в сессии 120; 512×512 как у PM/MOBLAND принимается), метки 13 локалей
  (`nameLocales` с откатом на базовое имя). Гейты fail-closed: read-back бинарников, diff дерева, манифест,
  `vicerpf mod check` (0 ошибок; иконка `is added as <name64>`). Установка: профили `vodka` / `custom`, `--closed`
  + `tasklist`, отказы при пересечении с игрой/репозиторием/staging/защищёнными путями, бэкап **вне** `mods_dir`,
  журнал/state на цель, post-install read-back (`ALL_PASS`), `rollback` (restore_package или uninstall).
- **Адаптер `editor_adapter.py`** расширен до ступени 2: необязательные `nameLocales` (13 локалей + псевдонимы) и
  `keepOriginalLoudness`; `validate-project` / `plan-project` (бандл `six.radio.project/1`, стабильные
  `track_slug` при перестановке, заголовок `<slug>_title_<track_slug>`, `WheelPosition` = max(<99000)+1000k,
  `class14_limit`, `wheel_capacity_unproven` > 26, пины `trackid` из `{stationId:{trackId:trackid}}` или
  предыдущего отчёта); `pins_from_report` читает секции `identity`/`project`/`pins` и отвергает bool/0/>15102.
- **Electron-мост `ui/six-radio-editor/`**: `bridge-core.cjs` (чистый Node: белые списки IPC-нагрузок,
  `install` только по `jobId` проверенной сборки с повторной сверкой SHA манифеста, блокировка цели
  `target_busy` до проверки состояния задания, таймауты/отмена, `iconFromUrl` с SSRF-проверками),
  `preload.cjs` (sandboxed `window.sixBridge`), `desktop.cjs` (каналы `six:info|targets|status|plan|build|verify|
  install|rollback|cancel|icon-from-url`, события `six:event`). Renderer (`src/`) ещё не подключён.
- **Проверено (сессия 120):** `test_editor_adapter.py` — 50 OK (+21); `test_editor_build.py` — 17 OK (вкл.
  интеграционный build + rebuild с кэшем: попадания/промахи 3/2, неизменные AWC байт-в-байт, trackid 1020/1022);
  `session.py tests` — **309 OK** (`skipped=56`, 0 fail/error); `node --test bridge-core.test.cjs` — **12/12**;
  изолированный smoke установки настоящим vicerpf (профиль `custom`, 2 станции / 4 трека, `work/session120`):
  install `0.48.359114526` → upgrade `0.48.359114551` → rollback `0.48.359114526` → повторный rollback отказ
  `no_rollback_point` → install + rollback-удаление; 7 негативных проверок (без `--closed`, `mods_dir` = игра/
  репозиторий, неизвестный профиль, нет точки отката) — отказы с кодом 2; реальный VODKA-фингерпринт не изменился.
  Реальный smoke моста (main-процесс): `info` (`toolsReady=true, pythonReady=true`), `targets` (`custom`),
  `plan(null)` → `invalid_payload`.
- **Не сделано:** renderer (`src/`) к `window.sixBridge`; свой `.rpf` пак вместо хоста `flash_fm.rpf`
  (`AWC_HOST`/`TABLE1_PREFIX`); профили других лаунчеров; прогон 62 (хуки v0.13.0 / проба v0.42.0 с `0x657C50D8`
  и лечение гонки — сессия 119). Документ — `docs/EDITOR_ADAPTER.md`, `ui/README.md`.

Обновлено (сессия 119): (**прогон 61 на v0.47.0 — `CLOSED VALID`: две станции на колесе (26/26), `MOBLAND` с
именем/иконкой, `POSHLAYA MOLLY` — музыка без перебивок и все треки до естественного EOF; но гонка предвыбора
жива (4 `repeat_of_started` из 9 `type=1` setup на PM: rayskiye×2, budu×2, ещё один rayskiye запланирован), а
`MOBLAND` пробыла в эфире 112–117 с, и её покадровая жизнь вне фильтров хуков v0.12.0 / пробы v0.41.0.
Повтор прогона сейчас не требуется; для лог-доказательства цикла MOBLAND нужна новая инструментация
v0.13.0/v0.42.0. Следующий шаг — UI: адаптер ступень 2 + Electron-мост. После закрытия игра не запускалась;
в VODKA слой v0.47.0 (сессия 117 `CLOSED`), откат — `work/session116/staging-v0.46.0`.**)

**Дополнение (сессия 119, ответы владельца на вопросы по UI, 25.12.2026):** дубли он тоже слышал; в следующем
прогоне готов слушать обе станции и оба плейлиста от начала и до конца со всеми таймингами — прогон планируется
после инструментации (хуки v0.13.0 / проба v0.42.0 с `0x657C50D8` в фильтрах) и попытки лечения гонки. Ответы
по UI: проект — несколько станций (любое количество, добавление позже = пересборка); установка из редактора
(сейчас VODKA `mods\rpf`, в планах другие лаунчеры → профили целей); плеер и порядок перетаскиванием — как в
наброске; иконка из любой картинки (приводим к 768×768 PNG; в игре BC7 sRGB, 512×512 работает); громкость —
нормализация под сток по умолчанию + чекбокс «оставить оригинал» с предупреждением; форматы/лимиты наброска
остаются; имя станции — базовое + переводы по 13 локалям (интерфейс английский); по умолчанию музыкальная
программа без перебивок. Сводка — `ui/README.md` «Ответы владельца», `docs/EDITOR_ADAPTER.md` «Дальше (ступень 2)».

**Прогон 61 (сессия 117, v0.47.0; `evidence/run61/ANALYSIS.md`, `summary.json`, `logs/*.log.gz`, скриншот) — проверено запуском:**
- **Сессия 117 закрыта:** `finish --closed --id 117`, `closed=2026-12-25T10:10:48+02:00`, `archive_unchanged=true`,
  `audio_sha256=54db809d…3ef6`. Один запуск 15 мин 21.5 с (`07:50:58.192Z` → `08:06:19.711Z` → `TerminateProcess`),
  хуки v0.12.0 22/22 `ok(0)` (t 5 969…918 859 мс), проба v0.41.0 1 attach (344 родительских сэмпла `leafwatch`,
  привязка `t_hooks = t_probe − 105033350`, ошибка < 0.2 с), VISE `loaded=2, failed=0`.
- **Колесо/UI 26/26:** `m_TotalStations` 142→143, `m_NumWheelStations` 23→24, `m_UIStations.m_Count`/`ui_cap`
  25→26/26, `visible_stations` 23→24, `max_visible_wheel_pos` 24000→25000; `UI[24]` — PM (`match=true`),
  `UI[25]` — `0x657c50d8` иконка `0x9854bafe287adcc5` (`radio_mobland`). Скриншот владельца 10:02:28 (UTC+2, ~9 с
  после входа в MOBLAND): колесо с выбранной MOBLAND и её иконкой, HUD «MOBLAND / STARBURSTER / FONTAINES D.C.».
- **PM (0xEC536D31):** 7 окон звучания (плюс 5 тихих `type=3` по 0 мс в `state=5`); все 5 окон с `5->6` доиграны
  до естественного EOF (`kill(7)` 10/10, caller `0x4fd405c`, экстраполяция позиции = `d350` ±0.34 с);
  `kill(2)` на наших станциях = 0; `weighted_list` 9/9 музыка (`prog_entries=1, list_count=1`), `track_select` = 0,
  `program_select` 5, `category_select` 5. Вход в эфир с середины (`f88=97.72`, `position ret=99.07`), реинит 42.640 →
  повторный вход с 98.09.
- **Гонка предвыбора (та же, что run 60, теперь и в середине):** из 9 `type=1` setup — 4 `repeat_of_started`
  (39.078 rayskiye — слот заменён реинитом; 43.359 rayskiye после rayskiye; 402.406 budu после budu; 795.094
  rayskiye после rayskiye, слот на 933.575 с не дошёл), 3 `correct_next` (83.875 beamer, 222.469 budu, 598.750
  rayskiye), 2 `direct_start` (35.797, 42.640). Цепочка `out00`: 45.175 → 183.688 → 363.782 → 560.123 → 756.464 →
  894.977; дубли в цепочке `budu→budu` и `rayskiye→rayskiye`. Слышимая последовательность PM: rayskiye (хвост) →
  rayskiye (полный) → beamer → budu → budu (до перехода на MOBLAND ~79 с) → [MOBLAND] → rayskiye (123.8 с до конца).
- **MOBLAND (0x657C50D8):** ровно 6 строк в 677.812 (`program_select`, `category_select` `active_state=5`,
  `tracklist_enum count=3`, `wrapper_enum count=1`, `stream_setup type=1 obj=0x2930F8790 track=0x10E7DAE28
  out00=903.8554`, `stream_pick w44=0x0101`); программа/категория те же, что у PM (`0x002000b2` / `0x2be42a81`).
  В эфире 112.235 с до реинита PM (790.047) / 117.25 с до звука PM (795.062) — **117 с < 264.8 с**, все 3 трека
  на MOBLAND физически не могли прозвучать. Её `state_wr`/`duration`/`position`/`kill`/`weighted_list`/банки
  (`0x1381`–`0x1383`: 0 сэмплов в пробе) — вне фильтров v0.12.0/v0.41.0. Во время MOBLAND проба видит PM-деку
  `0x2930F83E0` в `state=5` (budu, `d170` 124.77→154.32, 25 сэмплов, 723.4–752.9 с).
- **Решение:** прогон 61 валиден для слоя двух станций; повтор «как есть» не нужен (не даст логов MOBLAND и не
  лечит гонку). Для чистого лог-доказательства цикла MOBLAND — сначала хуки v0.13.0 / проба v0.42.0 с
  `0x657C50D8` в фильтрах, затем один прогон с полным прослушиванием обеих станций. Сейчас — UI (адаптер ступень 2).

Обновлено: 2026-12-25 (**сессия 118: в репозиторий добавлен набросок интерфейса SIX Radio Editor 0.1.0 —
`ui/six-radio-editor/` (36 файлов побайтно из `C:\unreal_project\UI\arcane-style-radio-builder (2)`,
4,6 МБ; только UI и локальный ZIP `six.radio.source/1`, установки в игру нет) — и сделана ступень 1
адаптера редактора: `mods/konchelga_radio/tools/editor_adapter.py` (`validate`/`plan`: строгая проверка
ZIP/манифеста/иконки 768×768/треков и лимитов, детерминированные игровые имена/хеши/`trackid`,
проверка коллизий по staging v0.47.0; 29 новых тестов, `session.py tests` 271 OK / skipped 56; контракт —
`docs/EDITOR_ADAPTER.md`). Генерация слоя (AWC/объекты/`BankSizes`/ZMT/иконка/локали → staging) —
ступень 2, после прогона 61. Игра не запускалась; в VODKA по-прежнему v0.47.0 READY к прогону 61
(сессия 117).**)

Обновлено (сессия 117): (**v0.47.0 СОБРАН, гейты зелёные и УСТАНОВЛЕН — `work/session117/session.json`
`state=READY`, `version="0.47.0"`, `audio_sha256=54db809d58289f27827703fdf94614de32644c40a80e5bb8a0a586efbf687ef6`,
`session.py check` `STATUS: OK`; игра после установки НЕ запускалась — прогон 61 за владельцем по факту.**)
- **Прогон 60 закрыт (`CLOSED VALID`):** сессия 116 закрыта `finish --closed --id 116` (`archive_unchanged=true`).
  1 запуск ~15 мин 11 с: `POSHLAYA MOLLY` (`flags_byte=3`) дала 5 полных + 1 частичный трек всех 3 треков, со 2-го
  трека строгий цикл `beamer → budu → rayskiye → beamer → budu` (дальше `rayskiye`), `kill(7)` 10/10, `kill(2)=0`,
  `track_select` на нашей станции = 0, `weighted_list` 100 % музыка, 0 слышимых перебивок, `beamer` играл с банком
  `0x1380` (4992). Единственная аномалия — трек №1 `beamer` (62.26 с) повторился полным 2-м: гонка перепланирования
  тюнинга до коммита в историю (`0x808300`, `+0x90==1` → `0x807870`). Разбор: `evidence/run60/ANALYSIS.md` +
  `summary.json` + `logs/*.log.gz` (SHA проверены).
- **Состав v0.47.0 (`tools/build_v0470.py`):**
  - Станция №1 `POSHLAYA MOLLY` (`0xEC536D31`) и её TL (`0x0F1BFFD1`) и все старые объекты `music_common`, кроме
    `class-14`, **побайтно идентичны содержимому v0.46.0** (`class-14` 142→143: вставка `p32(98242)` в `0x11201C`, `b[5]=143`).
  - Вторая станция **MOBLAND** (`radio_mobland`, `0x657C50D8`, `name64` `0x9854BAFE287ADCC5`, `WheelPosition=25000`):
    `class-16` клон `OUR_STATION` (`flags_byte=3`, 19 слотов → TL `0x45E3F4FD`), `mobland_music_tracklist` (3 строки):
    1) **Starburster — Fontaines D.C.** (опенинг MobLand, trackid **1008**, `d350` **264.8240**, банк **4993/`0x1381`**, container `0xBA0E6C42`, ключи HUD `0x8B7D242C`/`0x09C2A04D`, title-key `0xD6B3D465`),
    2) **The Foggy Dew — The Young Dubliners** (trackid **1010**, `191.9130`, банк **4994/`0x1382`**, container `0xFEA5F498`, ключи `0x6D26F1BF`/`0xDDC652DC`, title-key `0xB392D9E4`),
    3) **Lust For Life (The Prodigy Remix) — Iggy Pop** (trackid **1012**, `300.1410`, банк **4995/`0x1383`**, container `0x4A1B5BC6`, ключи `0xB043F5B8`/`0x02B41A77`, title-key `0x77699C8A`).
    Все 3 AWC — Opus CBR 256k/20 мс (640 Б), −10.3 LUFS, пик ≤ −1.0 dBTP; 3 разных тега (`0x3257A260`, `0xD8C0DBF3`, `0xB1E2A0F4`).
  - Метаданные: `music_common` `+17` объектов (86 734→86 751), ext +14 (98 243), ext_rel +69 (599 176), размер файла
    +2 012 Б (SHA установленного `fd3f8603…6bf93`); `sounds_common` 3 пары class-8/leaf, секция 1 51 816→51 819,
    sref 198 199, ext_rel 363 180, table1 4993→4996 (SHA `6dac0c88…1c7f6`); `BankSizes` строки 5958–5960 (`count` 5961,
    SHA `2aa7444f…d1291`); ZMT `radiostationmetadata.zmt` **26 станций** (2 432 Б, SHA `5a207de2…7a4c7`); иконка Mobland
    в `ttdb_ui.ttpf` (ключ `9854bafe287adcc5`, `verify` 0 problems, BC7 декодирование совпадает с исходником); метки
    13 локалей: `trackid` 1715 ключей, `global` ровно +10 на локаль (точные per-locale числа в `prerun_verify v47`).
- **Гейты (все зелёные):** `test_build_v0470.py` 18/18 OK; `session.py tests` **242 OK** (skipped 56);
  `prerun_verify --profile v47` PASS (staging и извлечённое из установленных архивов), негативы `v47→v46` и `v46→v47` FAIL,
  регрессия `v46→v46` PASS; `vicerpf mod check` **0 errors**, 38 files, 8 ожидаемых added-entry warnings (6 AWC + 2 иконки);
  `probe_offset_audit` 89/89, Rust-тесты пробы 34/34 (проба v0.41.0 `805f2ecb…` и хуки v0.12.0 не менялись);
  post-install read-back (`work/session117/verify_installed.py`) **`ALL_PASS: true`** (`evidence/run61/post-install-verify.json`).
- **Протокол прогона 61:** `mods/konchelga_radio/evidence/run61/PROTOCOL.md` (по факту, 1 запуск, этапы A/B/C:
  старт `POSHLAYA MOLLY` без правок → колесо 25/25 и MOBLAND → возврат на `POSHLAYA MOLLY`). После закрытия игры
  владельцем — `session.py finish --closed --id 117`, разбор `ANALYSIS.md` + `summary.json`.
- **Боковая задача владельца (выполнена и проверена):** `C:\unreal_project\VODKA\vodka-launcher.exe` полностью заблокирован
  от интернета двумя правилами брандмауэра Windows по пути `.exe` (`VODKA Launcher - Block ALL Outbound` /
  `... Inbound`, Block, Any protocol/IP/port, все профили); доменная привязка не обойдёт, другие процессы не затронуты.
- **Гигиена `work/`:** `work_hygiene.py` dry-run 0 лишних верхнеуровневых папок; через PowerShell .NET удалены только
  scratch-подпапки `work/session117/{zmt_tmp,verify_zmt_tmp,build,src}` (~1.5 ГБ временных WAV/mp4/тестовых RPF); скрипт
  подготовки аудио и provenance сохранены в git (`tools/prep_mobland_audio.py`, `evidence/run61/audio_prep.json`).
  Сохранены `work/session117`, rollback `work/session116/staging-v0.46.0`, тестовая база `work/session113/staging-v0.45.0`,
  `work/probe`, `work/vicerpf-src`, `work/re`.

### История (сессия 116, сборка v0.46.0 — слой уже заменён на v0.47.0)

**Сессия 116 — сборка v0.46.0 (вечер, 24.12.2026):**
- `build_v0460.py` → `work/session116/staging-v0.46.0` (34 файла манифеста): `music_common` `f3ab51b2…0213`
  (+464 Б; TL count 3, строка 3 `+0x54` = ext 98228 → class-15 `0x2852675A`; новые class-7 теги `0xE53E38CB`
  и `0x95E3B5A7`, title `0xB417AB3E` «BEAMER BOY», RTT `0xC5EC0C89` `{1,1,1006}`, RTB `0x6CA04A1D`, ext
  98225–98228, ext_rel +4; `flags_byte 2→3`; старые данные изменены на 6 байт); `sounds_common` `21b40066…fc32`
  (+130 Б; class-8 `0x575808A4` + leaf `0x42B453EF` в `0x922ECB..0x922EF9`, sref 198 196, секция 1 51 816
  (`0x922EEE` → ID 4992), ext_rel 363 171, table1 4993 `Core.RadioStation.flash_fm\beamer_boy`);
  `BankSizes` `8b720067…420c` (+24 Б, строка 5957 `0xB1FA7D86` 6 195 696 Б, count 5958); AWC в `flash_fm.rpf`;
  метки 13 локалей: trackid 1709 (1006S/1006A), global + `0xB417AB3E` «Beamer Boy».
- Гейты: `test_build_v0460.py` 16/16; `session.py tests` 224 OK (skipped 44 → после гигиены 56);
  `prerun_verify --profile v46` PASS на staging и на извлечённых из установленного `audio.rpf` файлах;
  v45 на v0.46.0 FAIL, v46 на v0.45.0 FAIL, v45/v44 регрессия PASS; `vicerpf mod check` 34 files, 0 errors,
  4 warnings; `probe_offset_audit` 89/89; Rust-тесты пробы 34/34; `verify_installed.py` **`ALL_PASS: true`**.
- Установка: `session.py prepare --closed --id 116` → READY (loader active, VISE active, проба v0.41.0 и хуки
  v0.12.0 включены, `session.py check` STATUS OK); установленный `audio.rpf` SHA `f5960d59…5cac6`.
- **Ждёт прогона 60 (владелец):** вход на любой трек → строгий цикл 1→2→3→1, отсутствие стойла после `kill(7)`,
  звучание beamer (`p1c0=0x1380`), HUD «Beamer Boy» / `POSHLAYA MOLLY`, без перебивок.

**Хронология сессии 116 (до сборки):** (**сессия 116, вечернее продолжение: v0.46.0 НЕ собран и НЕ установлен;
в VODKA по-прежнему v0.45.0; игра не запускалась.** Новый документ — `docs/RE_O1_SESSION116_ADDENDUM2.md`
(исправления к чекпоинту, разбор последовательного пути `0x245E880`, проверка ассетов Beamer Boy, план
билдера). Ключевое: `desc+0x38 = 6` (не 0 — тег-фильтр реально активен; парсер `0xF3D620` сходится на
сырых байтах), флаги записей списка = 0 при `u2=0` (`cand+0x10=0`, проверка 3 идёт в ext[0] class 68 и
не срабатывает), `[S]=S`, TL-раскладка без сдвига (3-я строка `+0x54`, объект 200 Б). Решение O1:
`flags_byte=3` включает последовательный путь `0x245E880` (`list[(i+1)%N]` по `ring[head]`-треку после
коммита `0x1733E70`), который обходит `track_select`; плюс развести общий class-7 тег `0x2EEBD017` у
budu/rayskiye на разные объекты. **Ассеты Beamer Boy проверены:** opus 9006 пакетов по 640 Б (CBR 256k/
20 мс), 180.100 с, LUFS −10.3, peak −1.5 dBFS; `beamer_boy.awc` 6 195 696 Б, cid `0x1c520ddd =
joaat("beamer_boy")`, ns 17 289 022 (180.094 с), 12 блоков, 21 маркер, `MK_TRACKID 1006.0`, data/A3
байт-в-байт = opus; правка `make_awc.py` (`granule*2`) рабочая. Скрипты RE — `evidence/re_session116/
Session116O1ZQ..ZY.java`.**).

**Сессия 116 (вечер, 24.12.2026):**
- Проверено (дизасм + данные): `desc+0x38 = 6`; флаги записи списка = биты тетрады байта `u2` над
  `DAT_14615bbe0 = 08 04 02 01` → при `u2=0` флаги 0 → `cand+0x10 = 0`; `0x242ecb0` ставит `*S = S`
  (`0x0f2130`); сырая и рантайм-раскладка TL совпадают (`+0x44=-1`, `+0x48=count`, строки `+0x4c..`);
  `0x808300` case 1: `out00 = stream.out00 + (duration − f88)` (4.9120+111.1236=116.0356).
- O1: при `flags_byte=3` (`+0x184`) последовательный путь берёт `list[(i+1)%count]` из `ring[head]`-трека
  (коммит `0x1733E70` при `f94==2`, `[S+0x61c]==[stream+0x9c]`, живом провайдере) без `track_select`;
  тег-фильтр (`0x1140C40/0x1140CB0/0x1140D60`, глубина 6) сравнивает указатели class-7 тегов — у budu и
  rayskiye это ОДИН объект `0x2EEBD017` → в v0.46.0 развести.
- Данные для билдера: `music_common` 86 728 объектов / ext 98 225 / ext_rel 599 103; RTT/RTB =
  `RTT_/RTB_<joaat("konchelga_fm_sound_<id>")>` (RTB = cue_grid; у budu 134911 vs 134912 — округление);
  `sounds_common` 242 003 объекта, tail 3 799 836 Б, звуки `konchelga_fm_sound_<id>`/`...__wave`,
  section1 = file-offset листа (D72), table1 имён 4992; BankSizes 0xDB84788C (class 27) 5957×24 Б — строки
  для beamer нет; метки 13 локалей 1707 ключей (нужны 1006S/1006A). План билдера — addendum2 §5–6.

**Сессия 116 (промежуточно, 24.12.2026):**
- Восстановлена незакоммиченная работа прерванной сессии: `make_awc.py` (правка `total_units - granule*2`, НЕ проверена тестом), `beamer_boy.opus` (5 795 881 Б) и `beamer_boy.awc` (6 195 696 Б) в `mods/konchelga_radio/assets/audio/` — **НЕ проверены** (Opus CBR/размер пакетов, `MK_TRACKID 0xA6D93246`, декод openRAGE, LUFS beamer −10.5 против −10.3 у budu/rayskiye — решить, пересобирать ли с +0.2 дБ). Исходный mp3 перенесён из корня в `mods/konchelga_radio/assets/audio/`.
- RE O1 (Ghidra, сессия 116): доказаны `track_select 0x1140970`, fallback `0x245F000`, захват/возврат узлов истории (`0xD6AF90`, `0x808260`, `0xD6AE60`, `0xBB1340/0xBB1390`, `0x808120`), что `0x219B80` удаляет state-6 потоки через `0x14794A0`, `0x126F60` (`state5_eval`), `0x1733E70/0x1733F00/0x1733F70/0x1733FB0`; перезапись `stream+0x308/+0x310` в `0x11B0BD0` без освобождения — утечка узлов; `flags_byte=3` без коммита истории не даст циклический порядок. Скрипты `Session116O1S..ZA/ZF/ZN` — в `evidence/re_session116/` (часть) и `work/re/scripts/`.
- План v0.46.0 (не начат): beamer chain по образцу rayskiye (`trackid 1006`, 4 ключа ×13 локалей → 1 709 ключей, RTT/leaf/ext_rel, section1 `sounds_common` 51815→51816, контейнер 4992 `0x1380`, TL 3 строки [budu, rayskiye, beamer], таблица 1 — 19 слотов и 10 пар class-16 сохранить), `build_v0460.py` + тесты + профиль `v46`, staging в `work/sessionNN/staging-v0.46.0`, все гейты, установка, read-back, протокол run 60.

Обновлено (сессия 115): (**прогон 59 на v0.45.0 — CLOSED, VALID; все три правки D72/D73/D26
подтверждены вживую; открыты O1–O3/D76; ответы владельцу по числу станций и треков — `docs/RADIO_FULL_PICTURE.md`
§15; следующий шаг — RE O1 → пилот v0.46.0 на 3–4 треках → прогон 60**).

**Прогон 59 (v0.45.0, 3 запуска по протоколу «по факту», без Flash FM; `evidence/run59/ANALYSIS.md` +
`summary.json`; сырые логи — `work/session113/logs/`, в git не коммитятся) — проверено запуском,
`CLOSED_VALID`, повтор НЕ нужен:**
- **Валиден:** `session.py finish --closed --id 113` выполнен (`work/session113/session.json`
  `state="CLOSED"`, `closed=2026-12-24T06:36:55+02:00`, `audio_sha256_after=0916eca3…e97e9cd`). 3 чистых
  запуска/закрытия, хуки v0.12.0 **22/22 `ok(0)`** ×3, проба v0.41.0 (3 attach; в каждом `INITIAL`
  `bankmap_key: ray key=0x5ad782c9 … loaded=4768224`), VISE `loaded=2, failed=0`; наша станция — только
  `kill(7)` (1/1/3), **`kill(2)` = 0**; программа 100 % music (584/609/616 `weighted_list`, все
  `prog_entries=1, list_count=1`).
- **Отчёт владельца:** L1 — с 1-й с ~1 с «райские цветы» (?), название на экране, затем ~2 мин тишины,
  закрыл ~2:00. L2 — «Буду твоим пёсиком» с 1-й с (с середины), название видно (скриншот `061953`),
  закончился ~1:25, тишина, закрыл ~2:00. L3 — «Буду твоим пёсиком» (название и исполнитель), на ~1:20–1:25
  **без перебивок обычным переходом начались «Райские цветы»**, прозвучали **полностью до конца** (~3:40),
  название видно (`062439`), закрыл ~4:00.
- **Все три правки v0.45.0 подтверждены [запуск]:** **D72** — rayskiye получил провайдера и прозвучал
  полностью 138.5 с в L3 (`0.18 → 138.73 с`), в L1 доигран до EOF, `kill(2)` = 0; **D73** — в L3 `type=3`
  с одним тихим `cat` `0x0DE3B6F4` без окна `state=5` (`4→5` и `5→6` в `149156`, `kill(7)` сразу), перебивки
  и приглушения нет; **D26** — владелец видел оба названия + `POSHLAYA MOLLY` (2 скриншота).
- **L3 хронология:** MAIN-дек `0x930F8360` (budu, `track_select` 37.5 с, провайдер `0x2446` с `62109`,
  `kill(7)` `149344`) → NEXT-дек `0x93116A20` (rayskiye, `track_select` 38.4 с `entries=1` из истории,
  `out00=116.0356`, `4→5` `149156`, провайдер `0xE446`, `kill(7)` `287875`, `handle=0x0110`). Выборы:
  rayskiye → budu → rayskiye.
- **Открытые наблюдения (O1–O3; D76 — «двухтрековый мод крутит по кругу» НЕ подтверждено):** **O1** — после
  `kill(7)` последнего потока движок не запросил новый поток до закрытия игры (L1 123 с, L2 43 с, L3 25 с
  тишины; `stream_pick type=1` → `ret=0`, `category_select/program_select/weighted_list` идут, реальных
  `track_select` только 2/2/3 на старте, остальные 82/86/86 — холостой `entries=0`); непрерывная ротация
  2 треков по кругу в run 59 не показана (круги run 57/58 шли только из-за мгновенной смерти rayskiye).
  **O2** — в L1/L2 оба стартовых `track_select` выбрали один и тот же трек, пока станция не «текущая»
  (`0x1140970` сравнивает с `[current+0x2F8]+8`), второй `stream_setup` — на тот же дек; в L3 чередование.
  **O3** — провайдер стартует в момент фактического включения станции (L1 `82656` ≈ позиция 136 с, L2 `63678`,
  L3 `62109`), а не в момент предварительного `stream_setup`.
- **RE сессии 115 (Ghidra, `work/re/scripts/out/s116_initstations.txt`, `s116_ui_table.txt`):** `InitStations`
  `0x1DFF060` читает `RADIO_STATIONS_%02u` 1..16 (`0x1984310` создаёт станции из набора, `0x242EA80`
  добавляет категории существующим), `0x133A950` строит карты категорий/истории (`station+0x848`, `+0x860`
  для категорий с `+0x18 & 2`), `0x242ECB0` per-station init; UI-таблица колеса — `atArray {ptr, count u16,
  cap u16}` 25/25 (`m_NumWheelStations=23`, `m_TotalStations=142`), рост при 26-й станции не проверен.


**Прогон 58 (v0.44.0, 1 запуск ~9 мин 30 с на POSHLAYA MOLLY без Flash FM, `evidence/run58/ANALYSIS.md` +
`RUN58_OBSERVATION.md` + `summary.json` + `logs/`) — проверено запуском, `CLOSED_VALID`:**
- **Валиден, повтор НЕ нужен:** `session.py finish --closed --id 112` выполнен (`work/session112/session.json`
  `state="CLOSED"`). 1 запуск, хуки v0.12.0 **22/22 `ok(0)`**, проба v0.41.0 attached, VISE `loaded=2, failed=0`,
  штатный `TerminateProcess` / `Play finished` без краша. Часы владельца и логов синхронны **< 1 с**
  (`t_owner ≈ t_hooks − 103.2 с`): перебивки `1:55`, `5:11`, `8:28` = окна `THIRD B state=5` `4.125 / 6.406 /
  4.890 с` (`217.0`, `413.5`, `610.4 с`), закрытие `9:30` совпало с последним `t = 674.05 с`. **Переключение на
  Flash FM не обязательно** (решение владельца, подтверждено этим прогоном).
- **Громкость = сток (на слух подтверждено), программа 100 % music:** `category_select` 48/48 `0x2be42a81`,
  `program_select` 47/47, `weighted_list` 53/53 `prog_entries=1 list_count=1`.
- **Планировщик НЕ застрял на budu:** `track_select` выбрал **rayskiye 75 раз против 4 budu** (`stream_setup
  type=1` на D1/D2: rayskiye 139 против budu 5). Первый слышимый заход budu вошёл **с `pos = 52.44 с`** (не с
  0:00 — живой эфир работает). «Райские цветы» падали через ~15 мс (`1->2` → `2->6`, `kill reason=2`
  `caller=0x12775c` **137 раз** на нашей станции, `bundle p1c0=0x137f` = **0 строк**), движок откатывался на budu
  (4 круга: `144.19 с` с 52.44, `196.34 с`, `196.44 с` и финальный фрагмент до 62.05 с).

**Прогон 57 (v0.43.0, 1 запуск 13 мин 18 с, `evidence/run57/ANALYSIS.md` + `summary.json` + `logs/`) —
проверено запуском:**
- **Громкость = сток** (подтверждено владельцем; оба AWC −10.3 LUFS с v0.43.0).
- **Новости, подкасты/джинглы и реклама в программе побеждены полностью (D70 подтверждён вживую):**
  72/72 `category_select` = `0x2be42a81`, 72/72 `program_select` `out_cat=0x2be42a81`, 81/81
  `weighted_list` `prog_entries=1, list_count=1` `[music w=1.0]`. `category_avail` спрашивал только
  music (11/11 `ret=1`). На наших деках звучали только длительности `196.3410 с` (budu, 65 сэмплов
  duration) и `138.5130 с` (rayskiye, 4); news `73.566` и dj/ident `6.87/10.69` — 0.
- **budu звучал без обрывов:** 4 полных цикла `state=5` длительностью 196.375 / 196.375 / 196.406 с
  (+ финальный фрагмент до 26.68 с на момент закрытия лога), все завершения — штатный `kill reason=7`
  после `state5_eval ret=1`.
- **rayskiye выбирался, но был тихим (причина найдена — D72):** банк перенесён верно (D71 работает:
  `bankmap_key: ray key=0x5ad782c9 found handle=0x1ce20 size=4768224 loaded=4768224`), `track_select`
  выбрал его 191 раз, `stream_setup type=1` на rayskiye — 367 (364 на NEXT + 3 на MAIN). На NEXT 363
  раза `state 1->2` → `2->6` (ни одного `2->3`) и `kill reason=2` через ~15 мс, `bundle p1c0=0x137f`
  = **0 строк**. Причина в `sounds_common` `ext_rel`: у budu смещения полей `0x922E8C`, `0x922E9D`,
  `0x922EA1` в `ext_rel` есть, а у дописанной пары rayskiye — `0x922EBA` (сырой `198194`, строка `sref`
  `(0x70AF47E1, 2)`), `0x922ECB` (`177187`), `0x922ECF` (`177188`) **отсутствовали** (`n_rel` 363165
  вместо `363162+6=363168`). Загрузчик (`0x43D3210`) переписывает в runtime-хендлы только смещения из
  `ext_rel`; нерелокированное `198194` читается как `(store 0, row 198194)` при `store0 count=112077` →
  bounds check `0x4E662D0` fail → `0x4DD3330`/`0x149E6E0` NULL → `0x245BA80` ret 2 → `kill(2)`.
  Перепись 2 836 class-8 и 2 756 leaf показала: эта пара — единственная с пропущенной тройкой `ext_rel`.
- **Короткие перебивки перед следующим кругом — отдельный механизм `type=3` (D73, не программа эфира):**
  5 `stream_pick type=3` → `THIRD` (`0x2931552A0` в этом запуске, адрес кучи не хардкодить), 5
  `stream_setup type=3` (`track=MAIN`, `out20=NEXT`, `cat` класса 22 `0x16`, `out00` ≈ `140.76 + n*196.4`).
  Перед каждым — 2 `stream_pick type=2` (`cat=0`, `ret=0`). 4 окна `THIRD state=5` открываются за
  1.08–1.45 с до `kill(7)` MAIN и закрываются через 3.1–4.9 с после `4->5` следующего budu; 4 `kill(7)`
  на `THIRD`. Офлайн-RE — `evidence/run57/RE/BREAKS_TYPE3.md`.
- **Название трека в UI** по-прежнему не отображается (D26, RTT-заглушка `0x3EB`, запланировано на v0.45.0).

**Слой v0.45.0** (`work/session113/staging-v0.45.0`, установлен в `VODKA\mods\rpf\audio.rpf` SHA
`0916eca3f1df402c6993d24235be8ea6b3ae03391aa29dcf81736dce3e97e9cd`, **33 файла** манифеста;
`work/session113/session.json` → `state=READY, id=113, version="0.45.0"`; `session.py check` → `STATUS: OK`):
- **Три data-правки по прямому указанию владельца «победить эти три проблемы»** (осознанное исключение из
  правила одной переменной — правки физически не пересекаются и имеют раздельные маркеры):
  1. **D72 («Райские цветы»), `sounds_common` (`eea904bacae41bbe`):** `ext_rel` из v0.44.0 сохранён; в **секцию 1**
     хвоста (список файловых смещений полей `leaf.bank` `+2`, релокуемых в плотные ID контейнеров) добавлено
     смещение **`0x922EC0`** последним после `0x922E92` (`count` **51 814 → 51 815**, файл `+4 Б` до 15 574 735 Б).
     Ключ `0x5AD782C9` теперь релокируется в ID **`4991` (`0x137F`)**, все существующие ID `0..4990` (весь сток +
     budu `4990 = 0x137E`) **неизменны**; `data`/`tables`/`index`/`ext_rel` побайтно прежние, секция 2 и `sref`
     сдвинуты на `+4 Б` без изменений (прямых указателей на их начала в заголовке/tables/index нет). SHA
     `1ea57fa6897ddda46fcd52edbe21cd0a240b255358957b1ddd7bd56f7813d580`.
  2. **D73 (перебивки), `music_common` (`721304c4e3b39fd6`):** 10 полей `+0x12C+8*i` нашего `class-16`
     `0xEC536D31` (`10361 → 10485`) — все 10 уже в `ext_rel`, размер файла (`11 032 576` Б), `ext`, `ext_rel`,
     `index`, `tables` неизменны. Теперь `pick_cat` возвращает напрямую стоковый **тихий class-22 `0xE8110925`**
     (`0xE38FCF16`: движок не создаёт голос, нет окна перебивки; все 7 слотов огибающих `0xFFFFFFFF` → нет
     приглушения/фильтров музыки; `+0x1C=0` → сдвиг часов 0 мс). Общие `0x27E7EF58`/`0x292FC1F6`/6 джинглов и
     стоковые станции не тронуты. SHA `5840656f3da802d37489c8e95253f005a236435f451874d1b599535026bf0a34`.
  3. **D26 (название/исполнитель), `music_common` RTT + AWC rayskiye + локали:** у budu `trackid = 1003` (RTT
     `0xA0DB2C35` и AWC не менялись), у rayskiye **`trackid = 1005`** (RTT `0x0A554F83` по файловому смещению
     `7 147 899`, `ms_pos=1` не тронут + float `MK_TRACKID` в `rayskiye_tsvety.awc` `1003.0 → 1005.0`, размер
     `4 768 224` Б и `BankSizes` неизменны). В **`trackid.zldbmt`** (не только `global` — таблица названий треков
     именно там) всех 13 локалей взят полный сток (все **1 703** ключа сохранены) и добавлены 4 ключа:
     `0x6AFEAE2D` → «Буду твоим пёсиком», `0xF0FBBA4D` → `POSHLAYA MOLLY`, `0x6EA6EDA0` → «Райские цветы»,
     `0xAEAAED9F` → `POSHLAYA MOLLY` (по **1 707** ключей; страховочно те же 4 ключа и в `global.zldbmt.json`).
     Пока одинаковые строки во всех 13 локалях. Оба AWC аудиопотоком Opus CBR 256k не менялись.
- **Пост-установочные гейты (сессия 113, проверено на установленных архивах VODKA):**
  - `post_install_verify` → **`ALL_PASS: true`** (`evidence/run59/post-install-verify.json`): SHA `audio.rpf`
    = `session.json`, `packlist_rel.txt` = сток (`2d39123d…67c`), корень 103 = сток, `flash_fm.rpf` 171 запись,
    `sounds_common`/`music_common`/`BankSizes`/оба AWC побайтно = staging; **бинарные** `trackid.zldbmt` всех 13
    локалей сконвертированы обратно из установленного `data.rpf` через `vicerpf convert --exe` → по **1 707**
    ключей, все 1 703 стоковых и 4 новых строки на месте (`labels_all_locales_ok: true`); `prerun_verify
    --profile v45` на извлечённых из установленного архива файлах **PASS**.
  - До установки: `session.py tests` → **208 тестов OK (0 fail / 0 error, `skipped=29` исторических)** (в т.ч. 15
    новых `test_build_v0450.py`); `prerun_verify --profile v45` PASS на staging, `v45` на v0.44.0 FAIL, регрессия
    `v44` на v0.44.0 PASS; `vicerpf mod check` **0 ошибок / 3 известных warning**; `probe_offset_audit.py`
    **89/89 PASS**; Rust-тесты пробы **34/34 OK**.
- **Инструментация без изменений:** проба **v0.41.0** (`805f2ecb…513b`), хуки **v0.12.0** (`44783a5d…df3a`),
  c208 `68cb67ce…`; loader/VISE активны. Сборщик `tools/build_v0450.py`, тесты `tools/test_build_v0450.py`,
  профиль `prerun_verify.py --profile v45`.
- **Ожидание run 59 (не факт до запуска):** rayskiye звучит и чередуется с budu (`p1c0=0x137f` > 0, циклы ~138.5 с,
  нет серий `kill(2)`), на стыках нет диджейских перебивок и приглушения (`type=3` `distinct_cat ≤ 1`, нет окон
  `state=5` 3–6.5 с на `THIRD`), на HUD видны названия и `POSHLAYA MOLLY`.
- **RE модели эфира и порядка плейлиста (прочитано в коде, Ghidra — сессия 113):** выбор трека идёт через
  `0x245E880`: либо штатная последовательная ветка **`list[(i+1) % count]`** (флаг `0xF3D4F0` и per-category
  история `0xD6AEB0`), либо случайный `0x1140970` (запрет повтора текущего трека, история глубиной `entries − 2`).
  Список `list` строится по порядку записей TL (`0x245F090`/`0x1D29560`, без перемешивания). **Байт `flags` по
  `+8` записи music `178` в 3-й inline-таблице `class-16`** управляет обоими битами сразу: бит 0 (`& 1`) =
  последовательный порядок, бит 1 (`& 2`, читается в `0x1BE0D70`) = **случайный выбор первого трека при пустой
  истории** (иначе `list[0]`). Сейчас там `2` (random shuffle). Для 2 треков ничего менять не надо — уже
  чередуется строго budu ↔ rayskiye с живой точкой входа. **Для плейлистов N > 2** кандидат = **`flags_byte = 3`**
  (`2 | 1`, только наш `class-16`, без hot-хуков) → точная модель владельца «вход в любой момент эфира, дальше
  строго по порядку плейлиста». Полностью описано в `docs/KONCHELGA_ROADMAP.md` («Принцип эфира и порядка
  плейлиста») и `docs/RADIO_FULL_PICTURE.md` §14.5.
- **Безопасность RE (инцидент прошлой сессии):** зависание ОС в конце сессии 112 вызвано линейной дизассембляцией
  всей `.text` (~99.6 МБ) в Python Capstone двумя параллельными процессами (исчерпание RAM/swap). **Запрещено
  навсегда** (`AI_CONTEXT.md` п. 10, роадмап п. 15 страховки): только `bytes.find` + `.pdata` бинарный поиск и
  точечный Ghidra headless `-readOnly -noanalysis` с **одним** `-postScript` за запуск.
- **Рабочий набор `work/` после гигиены сессии 113 (правило «один rollback-staging»):** `work/session113` (READY
  v0.45.0: `staging-v0.45.0` + `backup/` для `finish` + `gates/` + `session.json`), единственный rollback-слой
  **`work/session112/staging-v0.44.0`** (только сам стейджинг; остальной `work/session112` удалён гигиеной —
  скрипты разбора run 58 предварительно сохранены в `evidence/run58/scripts/`; `SRC_STAGING` в
  `test_build_v0450.py` ссылается именно на этот стейджинг, поэтому тесты v0.45.0 идут без skip), активная
  проба `work/probe/konchelga_probe_v0.41.0.dll`, `work/vicerpf-src` (с `vicerpf.exe`), `work/re` (Ghidra
  `game87`, скрипты и выводы `s113_*`). Старые стейджинги `work/session111/staging-v0.43.0` и
  `work/session110/staging-v0.42.0` удалены гигиеной (v0.44.0 строго их покрывает для отката). Гигиена
  выполнена в сессии 113 через dry-run + PowerShell .NET `Delete()` (освобождено **0,36 ГБ**, повторный
  dry-run — **0 dead entries**): после неё `session.py check` → `STATUS: OK`, `session.py tests` →
  **208 тестов OK (`skipped=44`: 29 старых + 15 фикстур `test_build_v0430`/`test_build_v0440`, 0 fail/error;
  все 15 `test_build_v0450` — 0 skip)**.
- **Откат на v0.44.0:** `session.py prepare --closed --id <следующий_NN> --staging
  work\session112\staging-v0.44.0 --probe work\probe\konchelga_probe_v0.41.0.dll` (подробности — §6
  `run59/PROTOCOL.md`).

**RE сессии 108 (`evidence/run54/RE/`, прочитано в коде; подтверждено запуском в прогоне 54 —
см. `evidence/run54/ANALYSIS.md`):**
- **A1 — `A1_TRANSFER.md`:** помпа `FUN_144e641f0` встаёт на **гейте размера пакета**
  `FUN_144e64710` (`0x4E64710`): `local_34==1 && bytes-2 < 0x281` (len ≤ 640 Б = размер
  XApu-слота `0x280`), иначе return 0 и `block+0x10` не сдвигается → **вечный стоп декодера**.
  Наши Opus-пакеты VBR до **796 Б** (310/9818 > 640; 299/2095 страниц), у стока ровно 320 Б
  (CBR 128k, 20 мс) — совпадение с логом run53 точное (стоп на стр. 83/88/45 с `seek0=713/682/705`).
  `blk_st` пишут только помпа (`0/1`) и `stream_setup` (`0`); потребитель blkq —
  `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0` (кадровый менеджер, поэтому `blkq≈0`
  — норма); `loadq` — другая очередь. Это **data-рычаг** (перекодировать ≤ 640 Б), не рантайм-баг.
  **Применён (D67, `evidence/AWC_DEFECT.md`):** оба трека перекодированы в Opus CBR 128k/20 мс/48 кГц/
  стерео (`-application audio`, `pre_skip=312`): budu 9818×320 и rayskiye 6926×320 (0 пакетов > 640),
  AWC пересобраны (`make_awc.py`: budu 3 379 664 Б, rayskiye 2 384 336 Б), BankSizes синхронизирован;
  слой v0.41.0 собран и установлен (dbg-TL1-v0.41.0).
- **A2 — `A2_VINIT.md` + D63:** `DAT_14a924088` — **указатель** на кучный dev (0x3DD90 Б),
  `mgr = dev+0x1660`, `limit = u32[dev+0x1548]` (счётчик кадров); проба v0.37–v0.39 читала BSS
  без deref → **все `v/w/r1/r2/limit/g1/g2` в run52–53 невалидны (D63)**. Гейт `FUN_144da4540` =
  `(w&0x7fff)!=0x7fff && v<=limit` (u32). `v` пишет только `FUN_140035c50` при `r1→0` и
  `param_4>=limit` (дедлайн); при жизни хендла (`r1>0`) `v/w` не пишутся (свежий слот v=0 → гейт
  проходит); sweep `FUN_144ecea30` освобождает при `r2=0 && r1=0` три визита. Общего корня с A1 нет.

**Итог повтора run53 (сессия 107, VALID, `run53/ANALYSIS.md` §5):** A1 все ветки (a)/(b)/(c)
опровергнуты (кэш `state=4`/`refcount=1..2`, гейты помпы открыты, помпа пишет 1–3 с затем
`fill→0`); A2 — хендл не закрепляется (числа A2 из run53 сняты D63). Данные валидны (D58).

Живой снимок «сейчас» (без истории); история по сессиям — [CHANGELOG.md](CHANGELOG.md), стены и
реестр опровергнутого — [docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md), индекс прогонов —
[mods/konchelga_radio/evidence/README.md](mods/konchelga_radio/evidence/README.md).

## Сейчас

- **Активное состояние (сессия 115, 24.12.2026):** прогон **59 закрыт — CLOSED, VALID**
  (`work/session113/session.json` `state=CLOSED`, `audio_sha256_after=0916eca3…e97e9cd`, слой **v0.45.0**
  установлен; `session.py check` → `STATUS: OK`). Проверено запуском: **D72/D73/D26 подтверждены**, оба
  трека звучат полностью, переход чистый, названия на HUD есть. **Открыто:** O1 (нет нового потока после
  здорового `kill(7)` — 123/43/25 с тишины), O2 (дубль выбора на старте, пока станция не «текущая»), O3
  (провайдер стартует при фактическом включении), D76 (непрерывная ротация 2 треков не показана).
  **Ответы владельцу** (свои станции; сколько треков в станции; когда UI) — `docs/RADIO_FULL_PICTURE.md`
  §15.3–15.6. **Дальше:** RE O1 → пилот v0.46.0 на 3–4 треках с `flags_byte=3` → прогон 60 → вторая
  станция (ёмкость UI 25/25) → прогон 61 → адаптер SIX Radio Editor (UI-работу можно начинать сейчас).
  Откат — `work/session112/staging-v0.44.0` + проба `work/probe/konchelga_probe_v0.41.0.dll`.
- **Цель:** заставить POSHLAYA MOLLY (`0xEC536D31`) играть наши два трека («Буду твоим пёсиком»,
  «Райские цветы») через нативный аудиодвижок игры. Наша станция — отдельная (не копия Flash FM);
  стоковые станции не трогаем, рантайм-подмену PCM и внешние плееры не используем. Пакет
  `core.radiostation.flash_fm.rpf` в v0.35.0 — лишь временный хост для нашего AWC (не финальная схема).
- **Историческая справка — сессия 108 → прогон 55 READY (сессия 109, 23.12.2026):**
  - **Data-рычаг A1 (D67) применён, слой v0.41.0:** исходные mp3 → Opus CBR 128k/20 мс/48 кГц/стерео
    (`libopus -application audio -b:a 128k -vbr off -frame_duration 20`; 320 Б/пакет ≤ 640 Б);
    `budu_tvoim_pesikom.awc` 3 379 664 Б `965e0d93…2161a` (7 блоков, 1637 страниц), `rayskiye_tsvety.awc`
    2 384 336 Б `a4c9e447…2751e` (5 блоков, 1155 страниц); `cid/ns/маркеры(21)/длительность (196341/138513 мс)`
    = v0.40.0; BankSizes `0x4309e344` size/loaded `4325856 → 3379664` (строка rayskiye `0x5ad782c9`
    в BankSizes отсутствует — не выдумывалась). `AWC_DEFECT.md` (код гейта + байтовая таблица) снимает
    запрет D45/D58 для v0.41.0.
  - **Сборки:** `work/session108/staging-v0.41.0` (чистый v0.41.0, не устанавливался) → **dbg-TL1-v0.41.0**
    (`work/session108/staging-dbg-TL1-v0.41.0`, `audio.rpf` `a37cadbf…52de`: тот же dbg-TL1 — наш TL
    `0x0F1BFFD1` count 2→1, music `395982c0…3e72` = run54). Отчёт `evidence/run55/build-v0.41.0.json`.
  - **Гейты:** Python **156 OK / 4 skip** (`test_build_v0410.py` +8), `probe_offset_audit.py` 89 PASS,
    `prerun_verify --profile dbg-tl1` PASS (22 хука), arity 22/22, `vicerpf mod check` 21 файл 0 ошибок /
    3 предупреждения; байты AWC в развёрнутом `VODKA\mods\rpf\audio.rpf` (записи хешевые) = SHA ассетов
    (`vicerpf cat --exe`, оба `true`).
  - **Run 55 READY:** `session.py prepare --closed --id 109` → READY (`work/session109`, `version 0.41.0`,
    audio `a37cadbf…52de`, хуки v0.12.0, проба v0.40.0, c208 `68cb67ce…`). Протокол `evidence/run55/PROTOCOL.md`:
    1–3 запуска на POSHLAYA MOLLY (Flash FM не обязателен), слух по секундам, fail-fast §4, решающая
    таблица §5. Ожидание: `decseek` `len_ok=1`, `stop_branch ∈ {pass,consume,space,eof}`, 0 строк
    `vta8_len`/`seek0>640`, `ring_fill` растёт; A2 (D66) без изменений.
- **Состояние на сессию 108 (прогон 54 CLOSED, VALID, 23.12.2026, 3 запуска):**
  - **A1 = D65 (подтверждено запуском, `run54/ANALYSIS.md` §2):** у нашего декодера `decseek`
    `stop_branch=vta8_len`, `seek0=762 > 640`, `len_ok=0`, `gate=4 gate_b8=1 vta8_ok=1` (зап.1:
    13 строк `song=4990` + 12 `song=?` на наших деках; зап.2: 126/126 `vta8_len`). Страницы с
    первым пакетом ≤ 640 Б (`seek0=73/68`) проходят (`space`/`pass`), и кольцо наполняется (`fill`
    до 9954, `pos` растёт) — точное совпадение с гейтом `FUN_144e64710` (`len ≤ 640 Б`). Сток:
    `seek0 max=320`, строк > 640 — 0 во всех 3 запусках (1660/2581/1594). Зап.3 — пробел покрытия
    пробы (кольцо бриджа 16 слотов, burst до 61 `voice_start`/мс), но `leafwatch`/`cache`
    подтверждают нашу волну (`song=4990`, `loaded=1`, `prov=0x2551` с 25-й с = перебивка).
    **Data-рычаг:** перекодировать оба трека в CBR 128k/20 мс (320 Б/пакет), пересобрать AWC,
    `AWC_DEFECT.md`, слой v0.41.0 (D65 — основание для правки данных; D58 про контейнерную
    целостность не отменяется).
  - **A2 = D66 (подтверждено запуском + код, `run54/ANALYSIS.md` §3):** штатный путь — все 17
    наших переходов `4→5` в логах имеют предшествующий `v_writer` `r1 1→0` (`v=param_4`,
    `w=param_3`, `gate_ok=1`); в зап.1 13 циклов провайдера ~10 с → `state5_eval ret=1` → `kill(7)`.
    Intermittent: релиз с `r1_before=2` на свежевыделенном слоте с сентинелем `w=0x7fff, v=0`
    (зап.2 `h=0x00c3` @76422, зап.3 `h=0x0115` @86344) → `FUN_140035c50` ничего не пишет
    (`r1_after=1`), гейт `w&0x7fff!=0x7fff` закрыт, sweep не освобождает (`r1=1`) → `state=4`
    навсегда (`r2` 5↔6, `ep=0`). Источник лишней ссылки не установлен (гипотеза — повторный
    `take_ref` в окне ~16–23 мс).
  - **Инструментация run54:** стейджинг **dbg-TL1** (`work/session104/staging-dbg-TL1`, не менялся),
    хуки **v0.12.0** (`44783a5d…df3a`, 22 read-only, `detour21 v_writer`), проба **v0.40.0**
    (`c7b3ec42…44ef`, 33/33 Rust), `radio81.py` schema `run54-radio81/6`. Логи — `evidence/run54/logs/`.
  - **Гейт надёжности пробы (анти-INVALID):** `probe/README.md`, `docs/WORK_HYGIENE.md`, `AI_CONTEXT.md`
    п. 11 — `prepare` запрещён, пока синтетические unit-тесты и `probe_offset_audit.py` не зелёные.
  - **PLAN B:** [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md) — только документ, решение
    владельца: **отложен до прогона 100**, не тронут.
  - **Данные (офлайн, openRAGE v0.9.0, D58):** AWC декодируются целиком (196.341/138.513 с,
    0 обрывов, RMS = исходные opus), метаданные согласованы — контейнерного дефекта нет; дефект
    фрейминга (VBR-пакеты > 640 Б) подтверждён run54 (D65) и исправлен data-рычагом (D67).
    Полного звучания нет; v0.41.0 собран, проверяется прогоном 55.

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
| Прогон 42 (v0.40.0 + проба v0.28.0) | 1 запуск ~2 мин: только 2 PHONES до 1:50, нашей музыки не было; живое подтверждение триггера не получено (entry 0 не выбрана); на деке с нашим банком `f88=0`, `prov=0x1589d`, `state=4` 20 тиков | прогон 42, `run42/RUN42_OBSERVATION.md`, `run42/report.json`, `run42/scan.json`, `run42/logs/` |
| Прогон 43 (v0.40.0 + проба v0.28.0 + хуки v0.6.0, `f88_fix`) | 1 запуск ~6:39: 2 PHONES с первой секунды ~3 мин (215.2 с до EOF) → диджейская перебивка → тишина; Flash FM — порядок. `f88_fix` 8 строк только для `0xec536d31` (105.8297→0, 31.6332→0). **Наша entry 0:** попытка 1 — `state=5`, `f88=0`, `st61c=-1`, провайдера нет; попытка 2 — провайдер `0x37260` создан, но дека застряла в `state=4` (тики 75–129). Наш трек не звучал; успех не объявлен, вывод сессии 93 о предикате ревизован (`p348` пуст) | прогон 43, `run43/RUN43_OBSERVATION.md`, `run43/ANALYSIS.md`, `run43/report.json`, `run43/scan.json`, `run43/logs/` |
| Прогон 44 (v0.40.0 + хуки v0.7.0 + проба v0.29.0) | 3 запуска, контроль валиден, краша нет: зап.3 наш трек **~10 с** → тишина → 2 PHONES. **A1 подтверждён:** провайдер `0x3756` убит `kill(7)` на позиции 159.9175 из 196.341 с при уже нулевой таблице pool-слота; кто обнулил — не пойман (`release_eval` watch=0). A2 сужен: `g1=1`, `v=w=limit=0` у нас и у стока; в зап.3 наша дека прошла `4→5` | прогон 44, `run44/ANALYSIS.md`, `run44/logs/` |
| Прогон 45 (v0.40.0 + хуки v0.8.0 + проба v0.30.0) | 3 запуска, контроль валиден: зап.3 наш трек **~5 с** → ~10 с тишины → 2 PHONES. **Q1 caller релиза:** `release_eval v2` за 15 мс до `kill(7)` дал `caller=0x18370` (`FUN_140018350` → `FUN_144dde700`) для `0x2bb8`; **Q2:** 43/43 `4→5` с `caller=0x1272d8`; триггер деструктора не найден (`prov_tick` вернул константы) | прогон 45, `run45/ANALYSIS.md`, `run45/logs/` |
| Прогон 46 (v0.40.0 + хуки v0.9.0 + проба v0.31.0) | 3 запуска, контроль валиден: зап.2–3 наш трек **~1 с** → 9–12 с тишины → 2 PHONES; зап.1 2 PHONES до EOF 2:15 → тишина (рецидив A2). `bundle_dtor` 334 события: caller `0x42e96a` 331/334 → `FUN_14042e750 → FUN_144dda430` (хвостовой `jmp` в `(*vtable+0x50)(p,1)` при `(p+0xFE&3)==3`); наш провайдер удалён на 85.56/111.47 с (не EOF), звук пропадает раньше (~64.3 с); H-BLOCK не подтверждается | прогон 46, `run46/ANALYSIS.md`, `run46/RE/` |
| Прогон 47 (v0.40.0 **без диагностики**: хуки v0.10.0 не установлены, пробы нет) | 3 запуска, контроль жив, краша нет; **невалиден для Q1/Q2/H-BLOCK** (`vise.log` → `loaded=0`): зап.1–2 2 PHONES → перебивка ~2:30/~1:35 → тишина (A2); зап.3 наш трек **~10–15 с** → тишина → 2 PHONES | прогон 47, `run47/ANALYSIS.md`, `run47/logs/` |
| Прогон 48 (v0.40.0 + проба v0.32.0; хуки v0.10.0 не загрузились — VISE не стартовал) | 4 запуска, контроль валиден: зап.2 наш трек **5 с** → 10 с тишины → 2 PHONES; ни одно из 4 условий `FUN_140017050` не сработало, но `u120=56993` и счётчик `slot16` замерли на ~6.4 с после `f94=2` (за ~10 с до смерти); H-BLOCK опровергнут; зап.1/3/4 — A2 (`state=4`, `u120=d20=d30=0`, `4→5` нет) | прогон 48, `run48/ANALYSIS.md`, `run48/logs/` |
| Прогон 49 (v0.40.0 + хуки v0.10.0 80/80 `ok(0)` + проба v0.33.0) | 4 запуска, контроль валиден: зап.2 наш трек **1 с** → 10 с тишины → 2 PHONES; `s1`/`u120` замерли через 250 мс после `f94=2` на 74 290 мс при валидных wave-полях; `state_set 2→3 caller=0x4ddafd9` (errata run50: это `vtable+0x70==0`, не бит), затем `bundle_dtor`, `kill(7)` ~6 с позже; A2: `state=4`, `g1=1`, `4→5` нет у конкретных дек | прогон 49, `run49/ANALYSIS.md`, `run49/logs/`, `run49/RE/` |
| Прогон 50 (v0.40.0 + хуки v0.10.0 + проба v0.34.0: `bitflip`, `t48/nowtbl`, `wavevt`) | 3 запуска, контроль валиден: зап.3 наш трек **1 с** → 10 с тишины → 2 PHONES. `bitflip` 0/40 `bit10 0→1` → порядок «сталл `s1` → бит» не установлен; `wavevt` (3/3) опроверг упакованный регион `0x60645A0`; писатель `s1` в `.text` не идентифицирован; стоп-бит `+0xF8 & 0x10`, писатель `FUN_144de2a30` (прочитано в коде); errata caller-таблицы run49 | прогон 50, `run50/ANALYSIS.md`, `run50/RE/` |
| Прогон 51 (v0.40.0 + хуки v0.10.0 60/60 `ok(0)` + проба v0.35.0) | 3 запуска, контроль валиден по 2 PHONES (Flash FM не запускался по выбору владельца): зап.3 наш трек **1 с** → 10 с тишины → 2 PHONES. Негейтованный `pf8` всех 6 наших parent = `0x00`/`0x22` → бит `0x10` на нашем провайдере не поднимался; `bit10 0→1` ×4 — только control → писатель `FUN_144de2a30` подтверждён на стоковом голосе; `s1` замер через 265 мс на `u120=183350` (не EOF); **A2 R1′ опровергнута** (`state=4` дека == `st28`, `3→4` но не `4→5`, D55) | прогон 51, `run51/ANALYSIS.md`, `run51/RE/` |

| Прогон 52 (сессия 104, dbg-TL1 + хуки v0.11.0 + проба v0.36.0) | 3 запуска, хуки/bridge штатно (21/21 `ok(0)`, 36546 `voice_start`, Flash FM в порядке, без крашей), но **INVALID — инструментальный отказ**: `ring`-строк 0 (D59), `gate_mgr=0`/`g1=0` во всех 446 `s4_gate` (D60). Наш трек 1 с / 10 с / 1 с; 2 PHONES не звучал (убран из TL) | прогон 52, `run52/ANALYSIS.md`, `work/session104/logs/` |

| Прогон 52 повтор (сессия 105, dbg-TL1 + хуки v0.11.0 + проба v0.37.0) | 3 запуска, только наша станция (Flash FM не включался), **VALID**: fail-fast PASS (`version=0.37.0`, `dec_ok=1` 23265, `ring` 14573, `gate_mgr=0x7ffd7e7d56e8`), слух ~12 с / тишина / ~1 с. **A1 H-DECODE подтверждён:** у нашего `song=0x137e` `fill→0`/`write=0`/`free=cap=23040`/`pos` замер при `fill>0` у контроля → space-гейт исключён, причина A1_CACHE. **A2:** `g1=0` на входе в 42/47 (`gate_v=0x7fffffff`, `gate_r2=-1`, `g2=0`) → A2-a. | прогон 52, `run52/ANALYSIS.md` §5, `RUN52_OBSERVATION.md`, `run52/logs/`, `work/session105/` |

| Прогон 53 (сессия 106, dbg-TL1 + хуки v0.11.0 + проба v0.38.0) | 3 запуска, только наша станция (тишина / ~1 с / тишина), **INVALID (D61/D62)**: `cache`-строк 0, `decseek` blk_* мусор; хуки/bridge/ring/handle/s4_gate валидны (21/21 `ok(0)`, 19070 `voice_start`), H-DECODE 3-й раз, A2: хендл `0x0114` выдан `r1=r2=1`, но `v=0x80000001 > limit` → `g1=0`, `g2=0x0100` → kill(3) | прогон 53, `run53/ANALYSIS.md`, `run53/logs/`, `work/session106/` |
| Прогон 53 повтор (сессия 107, dbg-TL1 + хуки v0.11.0 + проба v0.39.0) | 3 запуска, только наша станция (слух ~3 с / ~1 с / ~1 с + перебивка на 25 с), **VALID**: fail-fast PASS (`cache` 935/527 `owns=1`, `decseek` валиден, `handle` 1532, `ring` 10043). **A1 все ветки (a)/(b)/(c) опровергнуты:** кэш `state=4`/`refcount=1..2`/`evicted=0`/`free=0`, гейты помпы открыты, помпа пишет 1–3 с (`fill` до 20568) затем `fill→0` → подача встаёт после старта, не голодание кэша. **A2:** хендл не закрепляется (`v=0x7fffffff`/`0x80000001`, `r2=-1`/`-32768`, `g1=0`, `g2=0x0100/0x0101` → kill(3)) | прогон 53, `run53/ANALYSIS.md` §5, `run53/logs_repeat/`, `work/session107/` |

| Прогон 54 (сессия 108, dbg-TL1 + хуки **v0.12.0** + проба **v0.40.0**, 3 запуска) | **CLOSED, VALID**: слух ~5 с / ~3 с / тишина + перебивка на 25 с; 3 attach, крашей нет, 22/22 `ok(0)` ×3. **A1 = D65:** `stop_branch=vta8_len`, `seek0=762`, `len_ok=0` у наших дек (13+12 / 126/126), страницы ≤ 640 Б проходят (`seek0=73/68`, `fill` до 9954); сток `seek0 max=320`, >640 — 0; зап.3 — пробел покрытия бриджа. **A2 = D66:** все 17 переходов `4→5` после `v_writer r1 1→0`; залипание в `state=4` при релизе `r1_before=2` на слоте с `w=0x7fff, v=0` (зап.2 `h=0x00c3`, зап.3 `h=0x0115`) | `run54/ANALYSIS.md`, `run54/RUN54_OBSERVATION.md`, `run54/logs/`, `run54/PROTOCOL.md`, `run54/RE/` |

| Прогон 55 (сессия 109, **CLOSED, VALID**, 1 запуск ~7 мин 51 с): dbg-TL1-v0.41.0 + хуки **v0.12.0** + проба **v0.40.0** | Слух: трек с 1-й с (не с начала) ~2.5 мин → перебивка → полный трек 196.341 с с 0 до конца → перебивка → третий круг (закрыт на 74.4 с); 1 attach, 22/22 `ok(0)`, крашей нет. **A1 снят (D67 подтверждён):** `decseek` 5525 — 0 `vta8_len`, `seek0 max=320`; `leafwatch` `d170` 49.70→196.26, 0.31→195.11, 0.976→74.358; `duration ret=196.3410`; `total=18848696`. Пробел покрытия: наши 3 декодера (`0x109e97520/0x109ecab80/0x109d3af40`) не в `VOICE_WATCH` → 0 `decseek`/`ring` по ним; `cache` 459× `wave_not_found`. **A2 (D66)** не залип: 4 окна `r1_before=2` (4.4–5.6 с; `h=0x00be/0x0113/0x00cb/0x00f2`) закрыты записью `v_writer r1 1→0` (`gate_ok=1`) → `4→5`. **Перебивки = стоковые категории программы:** `dj_banter` `q1c0=0xa1f` (2591, 6.869 с, prov `0x5110b`, cat `0x68dcf72c`), `ident` `q1c0=0xa51` (2641, 10.693 с, prov `0x52842`, cat `0xaca2a0c4`) | `run55/PROTOCOL.md`, `run55/ANALYSIS.md`, `run55/RUN55_OBSERVATION.md`, `run55/logs/`, `run55/build-v0.41.0.json`, `docs/RADIO_FULL_PICTURE.md` |
| Прогон 56 (сессия 110, v0.42.0, 2 запуска, CLOSED) | budu полностью на Opus CBR 256k (0 `vta8_len`), A2 60/60; news `0xf2e0deb8` остался `ret=1` и вышел в эфир; rayskiye крутился 138.5 с без провайдера (AWC был в корне `audio.rpf`); названия нет (D26) | `run56/ANALYSIS.md` |
| Прогон 57 (сессия 111, v0.43.0, 1 запуск 13 мин 18 с, **CLOSED, VALID**) | громкость = сток; программа 100 % music (D70); budu 4 полных круга; rayskiye: банк загружен, но 0 `p1c0=0x137f` (D72 — пропуск `ext_rel`); перебивки — пул джинглов `type=3` (D73) | `run57/ANALYSIS.md`, `run57/RE/BREAKS_TYPE3.md` |
| Прогон 58 (сессия 112, v0.44.0, 1 запуск ~9:30, **CLOSED, VALID**) | `ext_rel` сработал, но `0x922EC0` не было в секции 1 → rayskiye 137× `kill(2)` (D72); перебивки = 6 джинглов Flash FM (D73); ключей `1003S/A` нет в `trackid.zldbmt` (D26) → слой v0.45.0 | `run58/ANALYSIS.md`, `run58/RUN58_OBSERVATION.md` |
| Прогон 59 (сессии 113/115, v0.45.0, 3 запуска, **CLOSED, VALID**) | **D72/D73/D26 подтверждены:** rayskiye прозвучал полностью 138.5 с (L3) и доигран в L1; переход budu → rayskiye чистый, окна `state=5` у `type=3` нет; на экране оба названия + `POSHLAYA MOLLY`; `kill(2)` = 0, хуки 22/22 ×3. **Открыто:** O1 (после `kill(7)` нет нового потока: 123/43/25 с тишины), O2 (дубль выбора на старте), O3 (провайдер стартует при включении) | `run59/ANALYSIS.md`, `run59/summary.json` (логи — `work/session113/logs/`) |

**run 59 (v0.45.0) CLOSED, VALID; игра после прогона не запускалась; следующий шаг — RE O1 → пилот v0.46.0 (3–4 трека, `flags_byte=3`) → прогон 60.**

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
- **Блок релиза `f94==2` (сессия 95, уточнено сессией 96, `evidence/run44/RE/RELEASE_BLOCK.md` /
  `RELEASE_INITIATOR.md`):** `FUN_140b182f0` (громкость/3D), `FUN_141733e70`, `FUN_1418718e0`
  (секции), `FUN_14245b240` (бит), `FUN_140869ba0` (подписи/`d388`), `FUN_14053c060` (категория)
  провайдера **не освобождают**; блок лишь констатирует мёртвый слот. `ret=1` = оба геттера
  `FUN_144da31b0` вернули 0: сырой `p340` в деке остаётся (`0005000B000038BA`), но таблица
  `[pool*0x8AD0 + DAT_14ab73aa0 + 0x6208 + slot*4]` уже не равна id. Слот освобождает
  **асинхронный деструктор** через `FUN_144dde700(provider, pool)` (0x4DDE700, 2 арг.: битсет
  `+0x6000`, таблицы `0x6208/0x7608` → 0, free-list `+0x8AC8/+0x5600`) — вызывается
  деструкторами провайдеров через vtable+0x50 (`0x4DE13E0`/`0x523AE60`/`0x4DDE6D0`);
  переиспользование — `FUN_1450c1550` (0x50C1550).Caller для нашего `(pool=5,slot=0x3c)` не пойман.
  (`FUN_140017840`… `FUN_144de13e0`, `FUN_144de50e0`, `FUN_145445440`, …); асинхронно. `FUN_1404a7a60`
  (через `FUN_14245ae70`/`FUN_14080eac0`) — 3D/параметры (`FUN_14501fd90`), не освобождение; `0x807B80` —
  общий пул памяти, не аудио. Кандидат (д): `FUN_14245ba80` (`stream_ready`, 8 арг.) до создания берёт
  `position(obj)` (= elapsed + f88) и пишет стартовый офсет в дескриптор (`FUN_144ead250`).
- **Гейт `state 4 → 5` (сессия 95, `RE/STATE4_TO_5.md`):** диспетчер `FUN_144fd4020` (hot) зовёт для
  state=4 `FUN_140127220` (hot): `h=u16[deck+0x50]`; `FUN_144ddb170(h)=(h!=0xffff)`; `FUN_1451cca70(h)` =
  `FUN_144da4540(v,w)` в голосовом менеджере `DAT_14a924088+0x1660` (`v=u32[mgr+0x608+h*8]`,
  `w=u16[mgr+0x60c+h*8]`, `v <= u32[DAT_14a924088+0x1548]`, `(w&0x7fff)!=0x7fff`); при 0 —
  `FUN_140279ff0(h)` (`((h>>8)<<8|u8[mgr+0x60e+h*8])&0xff01`, !=0 → kill(3)); vtable+0x48; повторный
  `FUN_1451cca70`; при 0/state==6 — **молчаливый return (state=4 навсегда)**; иначе vtable+0x20,
  `FUN_1411b0bc0(obj,5)`. Единственный писатель state — `FUN_1411b0bc0` (9 байт, монотонный max).
  `st61c` (`station+0x61c`): по логам — часть блока активации станции; `-1` = станция деактивирована
  (уход со станции), писатель статически не изолирован.
- **Провайдер (сессия 95, `RE/PROVIDER_LIFECYCLE.md`):** создание `0x245BA80` → `0x149E6E0` →
  `0x149E720/750/820` → `0x16BB6C0` → `0x4A7AD0` (init слота) → `0x513CCB0` (упаковка handle: id из
  таблицы, slot=(prov-base)/stride, pool=prov+0x7e&0xf; provider==0 → сентинел `000F07FF00000000`);
  готовность `0x8404B0` (флаги `D+0x63a/0x630/0x618/0x639`, `D = *(pools+pool*0x8AD0+0x8AC0)+slot*0x8AD0`);
  `D+0x626`, `D+0x633`, `D+0x63b`, `D+0x3d6`.
- **Стоп-бит, `s1`, помпа и ветка `4→5` (сессии 101–104, `run50/RE/BIT1F_WRITERS.md`,
  `run51/RE/{S1_WRITER,PUMP_STOP,VOICE_CHAIN,A2_R1}.md`, `run52/RE/{A1_CACHE,A2_BRANCH,KUNAISS_CONTRACT}.md`):**
  стоп-бит — `provider+0xF8 & 0x10` (`test byte [rsi+0xf8],0x10`), единственный писатель `FUN_144de2a30`
  (`p[+0x48] = DAT_14aa31a7c[(p[+0x7F]&0x1F)*0x20]; p[+0xF8] |= 0x10`) при `f7&0x40` и
  `FUN_144de1120()==0` и `(f9&8)==0` — маркер ожидания (таймаут `0xea61`, живой ребёнок
  `FUN_144de2290`); `caller=0x4ddafd9` = `vtable+0x70==0`, ветка бита — `0x4ddafc8`.
  `s1` (slot16+4): все 9 сайтов таблицы перечислены, `FUN_144e38600` пишет только `s2.hi`
  (`inc word [rdx+0xa]`), после init `+4` никто не пишет → писатель не идентифицирован (D53).
  Помпа `0x4e641f0` (`vtable[5]` `0x65F4730`) возвращает 0 по gate `vtable+0xb8`, space-гейту
  `cap-fill <= 2*frames`, cache-miss; кольцо `decoder+0x100` (`cap=u32[+0xC]`, `sections=u32[+0x34]`,
  `arr=u64[+0x38]`, `fill=i32[*(arr)+8]`, `write=i32[*(arr)+4]`), запись `FUN_144e64f00`.
  `FUN_144d9fb90` — аксессор секции кольца (не cache get, D57); block-cache get =
  `FUN_1411ca840 → FUN_1411ca900` (запись `0xB0`: `+4` u64 key=`block<<32|song`, `+0xC` state,
  `+0x8C` refcount), `song=u32[[slot+0xC0]+4]`, `slot=0xA9246E8+sid*0x868`; заголовок `w+0xD0`.
  **Голос `voice_start FUN_14007fc70`** (vtable `0x65F4F10[0]`, 1 арг `rcx=voice`, пролог 12 Б
  без RIP-relative, hookable — `detour20`): `voice+0x60` = декодер, `+0x68` sid, `+0x78` channels,
  `+0xAC` pos, `+0xDC` total, `+0x114` flags (бит 27 streamed); `FUN_14007fc70` вызывает
  `FUN_144ee95f0` (ctor декодера) и `(*dec+0x20)(dec, desc)`; мост `detour20 → проба` —
  `Local\KonchelgaVoiceBridge.v1` (read-only для игры). `FUN_144fd4020` — per-deck диспетчер;
  `FUN_140219b80` итерирует `*(st+0x18)[0..count-1]` (`st+0x14` count, `st+0x20`/`st+0x28` — элементы).
  **Ветка `4→5` (`FUN_140127220`):** `(*vtbl+0x48)(deck) = FUN_14080ea80` (vtable деки `0x61DA120`,
  а не `FUN_144f22a30` — тот 4-арг метод провайдеров, D56); `FUN_14080ea80 → FUN_14080ebb0`
  (`stream_ready` `0x14245ba80` + `0x144da31b0`), `FUN_14080eac0` (привязка хендла голоса:
  `FUN_144ddb0e0` + `FUN_1404a7a60`); между `g1` и `g2` не пишутся `h` (`deck+0x50`), таблица
  `mgr+0x608+h*8`, `limit` (`mgr+0x1548`), `state` (`deck+0x54`) → R2 в прежней формулировке
  опровергнута кодом; менеджер голосов `mgr = DAT_14a924088+0x1660`: `+0x608+h*8` `{v u32, w u16,
  b u8}`, `+0x1e08+h*2` refcount#1, `+0x2408+h*2` refcount#2, `+0x2a08+h*2` epoch, `+0x1548` limit.
- **Передача блока, помпа, `v`-инициализация (сессия 108, `run54/RE/A1_TRANSFER.md`,
  `run54/RE/A2_VINIT.md`; сверено с дизассемблером `0x4E641F0..0x4E643A2`):**
  помпа `FUN_144e641f0` порядок ветвей return 0: `gate_b8` (`FUN_144e64420`) → `blk_st==1`
  (`gate_c0=FUN_144e644c0`; иначе consume `FUN_144e64b10`+`FUN_144e64570`, `blk_st=0`) → `blk_st∉{0,1}`
  → `block_fill FUN_144e644e0` → `FUN_144e64480` (len=0 → `blk_cnt++`, `>=blk_lim` → EOF
  `FUN_144e65070`, иначе `FUN_144e64af0` стр. +0x800) → space-гейт `cap-fill <= 2*local_34*d4`
  → `FUN_144e64710` (`local_34==1 && bytes-2 < 0x281`, т.е. **len ≤ 640 Б**) → иначе return 0,
  `block+0x10` не сдвигается (вечный стоп). Потребитель blkq (`0x9AE8C70/80`) — кадровый
  `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0` (слот XApu `0x280` Б); `loadq`
  (`0x9AB8170`) — отдельная очередь. `blk_st` пишут только помпа (`0/1`) и `stream_setup`
  (`block[dec+0xf0]+0x20=0`); значений `∉{0,1}` не пишет никто. Наш AWC: 310/9818 пакетов > 640
  (max 796), сток 8451×320 Б. **`v` (A2):** `DAT_14a924088` — указатель на dev; `FUN_144da4540(v,w)`
  = `(w&0x7fff)!=0x7fff && v<=limit` (u32, `limit` — счётчик кадров `dev+0x1548`); `v` пишет только
  `FUN_140035c50` при `r1→0` и `param_4>=limit`; при `r1>0` `v/w` не пишутся; sweep `FUN_144ecea30`
  освобождает при `r2==0 && r1==0` три визита (`FUN_14006ff90`).
- **Дефект фрейминга AWC (сессия 108 data-рычаг, `evidence/AWC_DEFECT.md`, D67):** гейт `FUN_144e64710`
  (`0x4e64723–0x4e6473d`, вызовы `0x4e64369/387/38a/38f`, XApu-слот `0x280` = 640 Б); VBR-пакеты AWC
  v0.40.0: budu 9818 пакетов min 256 max 796 mean 390.6, 310 > 640 (137 страниц, первый пакет 762);
  rayskiye 6926 min 289 max 776 mean 367.1, 12 > 640 (7 страниц); сток `good_4_u.awc` 8451×320 + 31×3
  (0 > 640). v0.41.0: budu 9818×320 (1637 страниц, 7 блоков, 3 379 664 Б, data_off `0x1d0`), rayskiye
  6926×320 (1155 страниц, 5 блоков, 2 384 336 Б) — 0 > 640, у страниц первый пакет max 320; `make_awc.py`,
  `build_v0410.py`, `test_build_v0410.py`.

## Гипотезы и открытые вопросы

- **Закрытые гипотезы** (H-TABLE1, H-CODEX, H-BLOCK, «4 условия листа», H-DURATION и др.) — см.
  реестр D в [docs/KONCHELGA_ROADMAP.md](docs/KONCHELGA_ROADMAP.md); повторно не проверять.
- **A1 (подтверждено запуском, D65; data-рычаг применён — D67):** помпа вставала на `FUN_144e64710`
  (`len > 640 Б`, `stop_branch=vta8_len`, `seek0=762`) — у AWC v0.40.0 VBR-пакеты до 796 Б.
  В v0.41.0 оба трека перекодированы в Opus CBR 128k/20 мс (320 Б) и AWC пересобраны
  (`AWC_DEFECT.md`, BankSizes 4325856 → 3379664); проверка — прогон 55 (`decseek len_ok=1`,
  0 строк `vta8_len`, полный трек). Контейнерно данные валидны (D58). Прежняя H-DECODE (декодер
  не забирает) снята как объяснение причины: `ring`/`pos` замирают потому, что помпа уже не
  ставит запросы.
- **Писатель `s1`:** в `.text` не идентифицирован (D53); кандидат — методы wave-объекта, но
  vtable `0x60645A0` не в упакованном регионе (D51).
- **Ветка `4→5` (A2, D66):** R1′ (D55), R2 (D56) опровергнуты; числа A2 прогонов 52–53 сняты (D63).
  Run54: штатный путь работает (17/17 переходов `4→5` после `v_writer r1 1→0`, `v=param_4`,
  `w=param_3`); intermittent-залипание — релиз с `r1_before=2` на свежевыделенном слоте
  (`w=0x7fff, v=0`) → писатель не срабатывает (`r1_after=1`), гейт закрыт, sweep (`r1=1`) не
  освобождает → `state=4` навсегда. **Открыто:** кто берёт лишнюю ссылку (`r1=1→2`) в окне
  ~16–23 мс после `state 3→4` (гипотеза: повторный `take_ref` через `FUN_14007b2c0`/`FUN_14007b300`).
- **H-CLASS8:** даже при разрешённом банке отказ может быть в `0x45F6E0`/`0x16BB6C0` для нашего
  class-8 (прогон 26: class-8 побайтно = good_4_u, но сырой sref из-за отсутствия релокации).
- **D44:** почему строка 5955 в массиве rows в памяти имеет `{0x803e392c, 1}` вместо файловых
  `{0x2df83b87, 2}` при файловых значениях в карте `BankSizes` — открыто.
- **Неизвестно:** кто и зачем переписывает group/kind строки в массиве rows; зачем в памяти две
  копии массива rows и сырые leaf-копии `sounds_common`; почему в запусках 2/3/5 прогона 34
  2 PHONES не получил провайдера (в запуске 1 — получил); причина обработанных `first-chance`
  исключений `konchelga_runtime_hooks.asi+0x1d41d` (на игру не влияют).

## Артефакты и откат

- **Установленный и проверенный слой v0.45.0 (прогон 59 CLOSED, VALID):** `VODKA\mods\rpf\audio.rpf` SHA
  `0916eca3f1df402c6993d24235be8ea6b3ae03391aa29dcf81736dce3e97e9cd`; staging `work/session113/staging-v0.45.0`
  (33 файла манифеста); `work/session113/session.json` — `state="CLOSED"`, `id=113`, `version="0.45.0"`,
  `closed=2026-12-24T06:36:55+02:00`, `audio_sha256_after` совпадает с установленным; сырые логи run 59 —
  `work/session113/logs/` (`hooks.log` 217 483 строки, `probe.log`, `vise.log`; в git не коммитятся),
  сводка — `mods/konchelga_radio/evidence/run59/summary.json`, разбор — `run59/ANALYSIS.md`.
- **Сборка/гейты v0.45.0:** `evidence/run59/build-v0.45.0.json`, `post-install-verify.json` (`ALL_PASS: true`),
  `tools/build_v0450.py`, `tools/test_build_v0450.py`, профиль `prerun_verify.py --profile v45`.
  Компоненты: `sounds_common` `1ea57fa6…d580`, `music_common` `5840656f…0a34`, AWC budu `3da2be11…37f6`
  (trackid 1003), AWC rayskiye с `MK_TRACKID=1005.0`; `trackid.zldbmt`/`global.zldbmt` 13 локалей по 1 707 ключей.
- **Единственный rollback-слой:** `work/session112/staging-v0.44.0` (он же `SRC_STAGING` в `test_build_v0450.py`)
  + проба `work/probe/konchelga_probe_v0.41.0.dll` (`805f2ecb…513b`). При сборке v0.46.0 rollback-слоем
  становится `work/session113/staging-v0.45.0`, а `SRC_STAGING` тестов v0.45.0 переносится на него (иначе
  тесты v0.45.0 уйдут в skip после удаления v0.44.0).
- **Инструментация (без изменений с run 57):** проба **v0.41.0** (`805f2ecb…513b`, 34/34 Rust, исходник
  `mods/konchelga_radio/probe/konchelga_stream_diag.rs`), хуки **v0.12.0** (`44783a5d…df3a`, 22 read-only,
  `detour21 v_writer`), c208 `68cb67ce…7f24`; сборка `vise/build-runtime-hooks.cmd`; в VODKA активны
  loader, VISE, проба и хуки.
- **Патченный `vicerpf`:** `work/vicerpf-src/target/release/vicerpf.exe` (`.patch.json` + сортировка TOC;
  патч — `mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch`).
- **RE:** проект `work/re/ghidra_projects/game87`, копия exe `work/re/game_scarlett_master.exe`, скрипты
  `work/re/scripts/*.java` (в сессии 115 — `Session116Ui.java`, выводы `out/s116_initstations.txt`,
  `out/s116_ui_table.txt`), JDK 25 — `C://Users//ItcyP//.jdks//jdk-25.0.5.1+2` (вне `work/`, задавать
  `$env:JAVA_HOME` на процесс). Проект держится, пока открыта RE-задача O1.
- **Откат данных:** `python mods/konchelga_radio/tools/session.py prepare --closed --id <NN> --staging
  work\session112\staging-v0.44.0 --probe work\probe\konchelga_probe_v0.41.0.dll`; снятие мода полностью —
  `vicerpf mod uninstall "Konchelga FM native demo" --mods C:/unreal_project/VODKA/mods --layer vodka`.
- **Документы:** карта и ответы — `docs/RADIO_FULL_PICTURE.md` §15 (прогон 59, O1–O3, ответы про станции/треки,
  RE сессии 115, когда UI), `docs/KONCHELGA_ROADMAP.md` (D-реестр, D76, план), `evidence/run59/{PROTOCOL.md,
  ANALYSIS.md,summary.json}`, `evidence/run59/{build-v0.45.0.json,post-install-verify.json}`.

## Окружение

- Игра: `C:\unreal_project\jeff_alpha_project` (GTA VI Xbox Series 1.0.2.1, RPF9) — только чтение.
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`; VODKA **0.9.0-rc.1** (build
  `a9189406079d-20261220213810`, обновилась в ходе прогона 34). Моды `VODKA\mods` (`vicerpf_mods.dll`
  v0.1.1, `konchelga_probe.dll`, `rpf\`), плагины `VODKA\plugins` (VISE v0.8.0; `.disabled` — выключенные).
- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC; ffmpeg `C:\ffmpeg\bin`.
- RE-инструменты: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), JDK 25 —
  `work/jdk/jdk-25.0.5.1+2` (рабочая копия; вторая установка — `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2`),
  проект `work/re/ghidra_projects/game87`, скрипты `work/re/scripts/*.java`.
  Копия exe для RE — `work/re/game_scarlett_master.exe` (игровая папка не трогалась).

## Следующий шаг

1. **RE O1 (сессия 116, без запуска игры):** почему после здорового `kill(7)` последнего потока станция не
   просит следующий (`stream_pick type=1` → `ret=0`, новых `stream_setup` нет: L1 123 с, L2 43 с, L3 25 с до
   закрытия). Смотреть тик планировщика `0x2199C0` и условие выдачи заявки, состояние после `kill(7)`
   (`0x127320`), историю/флаги. Только `bytes.find` + `.pdata` и точечная Ghidra headless `-readOnly
   -noanalysis` (один `-postScript`), hot-хуки не ставить. Результат — D-запись и план правки data/хука для
   непрерывной ротации (нужна до больших плейлистов и пилота).
2. **Пилот v0.46.0 (N = 3–4 трека) → прогон 60:** на базе v0.45.0 добавить 3–4 трека (AWC Opus CBR 256k
   640 Б, банк в `flash_fm.rpf`, `BankSizes`, имена/ID контейнеров, строки TL, уникальные `trackid` + 2 ключа
   × 13 локалей + RTT/`MK_TRACKID`), включить `flags_byte = 3` (бит 1 — случайный первый трек при пустой
   истории, бит 0 — строгий `list[(i+1) % N]` по порядку TL), собрать `build_v0460.py`, профиль
   `prerun_verify --profile v46`, тесты + `probe_offset_audit`. Протокол run 60 «по факту»: вход в любой
   момент эфира, далее строго по порядку плейлиста (№4 → №5), названия на HUD, без перебивок. Если RE O1
   покажет, что нужна отдельная правка — включить её в тот же слой с раздельными маркерами (по указанию
   владельца) или отдельным прогоном.
3. **Вторая станция → прогон 61 (после пилота):** доказать создание 2-й станции (своя запись в наборе
   станций, свой `class-16`/TL/music-only программа) и измерить рост UI-таблицы колеса (сейчас `atArray`
   `{ptr, count u16, cap u16}` 25/25, запас 0) и счётчик станций class-14 (байт, до 255). Это даст точный
   ответ «сколько станций» — формально до 255, реально решит пилот.
4. **UI / SIX Radio Editor 0.1.0** (исходники — в репозитории, `ui/six-radio-editor/`, сессия 118; исходная
   папка `C://unreal_project//UI//arcane-style-radio-builder (2)`): UI, адаптер формата `station.json`
   (`six.radio.source/1`) и валидатор можно начинать **сейчас**; обещание «собрать
   мод в редакторе» — после шагов 1–3 (RE O1, пилот N=3–4, вторая станция). Лимиты редактора: 5000 треков,
   500 МБ/файл, 2 МБ манифест, 8 МБ PNG — согласуются с практическими стенами (§15.4).
5. **По желанию/позже:** свои джинглы/перебивки; перенос AWC из временного хоста `flash_fm.rpf` в финальный
   собственный пак; покрытие `VOICE_WATCH`; A2 (D66) при рецидиве; перевод строк названий на 13 локалей.
6. Откат на проверенный v0.44.0: `session.py prepare --closed --id <NN> --staging
   work\session112\staging-v0.44.0 --probe work\probe\konchelga_probe_v0.41.0.dll`. Hot-хуки не ставить
   (правило 2). PLAN B — не раньше прогона 100.
