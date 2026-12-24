# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Прогон 58 READY (сессия 112, 23.12.2026) — слой v0.44.0 уже установлен, `prepare` вручную не нужен.**
`work/session112/session.json` = `READY`, `audio.rpf` в `VODKA\mods\rpf` SHA `4cca042e…f39efbc7`,
`session.py check` → `STATUS: OK`. Протокол владельца — [`run58/PROTOCOL.md`](mods/konchelga_radio/evidence/run58/PROTOCOL.md)
(1 запуск 10–12 мин на POSHLAYA MOLLY, ~30–60 с FLASH FM в конце для контроля, закрыть игру штатно и
сообщить агенту — `finish` и разбор делает агент).

**Прогон 57 (сессия 111, v0.43.0) — CLOSED, VALID** ([`run57/ANALYSIS.md`](mods/konchelga_radio/evidence/run57/ANALYSIS.md),
[`логи`](mods/konchelga_radio/evidence/run57/logs/)):
- **Громкость = сток** (подтверждено на слух владельцем; оба AWC −10.3 LUFS).
- **Новости, подкасты/джинглы и реклама побеждены в программе 100 % (D70 подтверждён вживую):**
  72/72 `category_select` и 72/72 `program_select` — только музыка `0x2BE42A81`; 81/81 `weighted_list`
  `prog_entries=1, list_count=1` `[music w=1.0]`. На наших деках звучала только музыка (`196.341 с` и
  4 попытки `138.513 с` rayskiye).
- **«Буду твоим пёсиком»** играл полностью 4 круга подряд по 196.34 с (`kill(7)` по штатному EOF).
- **Почему «Райские цветы» не звучали — найдено точное место (D72):** перенос AWC внутрь `flash_fm.rpf`
  (D71) **сработал** — банк в памяти (`bankmap_key: ray found size=loaded=4768224`, ключ `0x5AD782C9`),
  планировщик выбрал трек 191 раз. Но при дописывании class-8 rayskiye в v0.42.0 **3 смещения его полей
  (`0x922EBA`, `0x922ECB`, `0x922ECF`) не попали в `ext_rel`** (`sounds_common`). Загрузчик переписывает
  сырые индексы `sref` в runtime-хендлы только для смещений из `ext_rel` → в памяти осталось сырое
  `198194` (у budu `198193` переписан) → движок читает его как `(store 0, строка 198194)` при
  `store0 count = 112077` → граница не проходит → провайдер не создаётся → `kill(reason=2)` через 15 мс
  (`p1c0=0x137f` = 0 строк в логе).
- **Что за короткие «диджейские перебивки» перед новым кругом (D73):** это **не** категории программы,
  а отдельный планировщик переходов **`type=3`**: 5 `stream_pick type=3` и 5 `stream_setup type=3` на
  отдельном потоке `THIRD` (`class-208 type=3`, `track=MAIN`, `out20=NEXT`, класс-22 `cat`), начинаются за
  1.1–1.5 с до EOF трека и перекрывают стык (`RE/BREAKS_TYPE3.md`).

**Слой v0.44.0 — одна переменная относительно v0.43.0 (правка D72):**
- В `sounds_common` в отсортированный `ext_rel` добавлены ровно **3 смещения** (`0x922EBA`, `0x922ECB`,
  `0x922ECF` — ровно как у budu): `n_rel` 363165 → 363168 (`+12 Б`), файл `+12 Б`; байты объектов,
  `music_common`, AWC и `BankSizes` не менялись, сток не тронут.
- Все гейты зелёные, включая проверку **извлечённых из установленного архива** метаданных
  (`post_install_verify` `ALL_PASS: true`, `prerun_verify --profile v44` PASS, Python 193 теста 0 fail).
- Что тестируем в run 58: звучание «Райских цветов» (`bundle p1c0=0x137f p188=138513`, провайдер у NEXT,
  отсутствие `kill(2)` на rayskiye) и чередование двух треков. Попутно смотрим, влияет ли здоровый
  `NEXT` на `type=3` перебивки (D73). **Название трека в UI пока не ожидается** — план на v0.45.0 (D26).
- Откат на v0.43.0 — сохранён `work/session111/staging-v0.43.0` (проба та же v0.41.0).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0); 4991-е имя контейнера (v0.37.0) + BankSizes
  (v0.40.0) → валидный провайдер.
- [x] **Полное звучание трека (v0.41.0, run55):** A1 снят data-рычагом (D67) — Opus CBR 320 Б,
  `AWC_DEFECT.md`; трек доигран до конца, 3 захода.
- [x] **Своя программа music-only (D70):** v0.43.0 (`cls16+0x18` → новый class-30/31, 1 категория music
  вес 1.0) — **проверено прогоном 57** (100 % music, 0 новостей/рекламы/подкастов в программе).
- [x] **Перенос AWC rayskiye внутрь `flash_fm.rpf` + громкость стока (D71):** v0.43.0 — банк грузится в
  память (`0x5AD782C9`), громкость = сток (прогон 57).
- [x] **Правка D72 (`ext_rel` для rayskiye):** собрана и установлена в **v0.44.0** (сессия 112, 3 offset
  в `sounds_common` `ext_rel`), все гейты включая post-install read-back пройдены.
- [ ] **Прогон 58 (READY, сейчас):** проверить звучание «Райских цветов» и чередование budu/rayskiye на
  v0.44.0 — [`run58/PROTOCOL.md`](mods/konchelga_radio/evidence/run58/PROTOCOL.md).
- [ ] **Короткие переходные перебивки `type=3` (D73):** офлайн-RE начат
  ([`run57/RE/BREAKS_TYPE3.md`](mods/konchelga_radio/evidence/run57/RE/BREAKS_TYPE3.md)), решение — после
  результата run 58 (не смешивать переменные).
- [ ] **Название трека в UI (v0.45.0):** `trackid`/RTT-ключ → таблица названий (D26); наш `0x3EB` —
  заглушка; скриншоты стока и нашей станции — из run 58 (по желанию владельца).
- [ ] Свои джинглы/перебивки (осознанно, своим контентом); вторая станция (проверить ёмкость UI 25/25;
  список станций — до 255); адаптер SIX Radio Editor; покрытие `VOICE_WATCH`; A2 (D66) при рецидиве.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Полная картина](docs/RADIO_FULL_PICTURE.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты — см. `.gitignore`). Исключение —
   ассеты владельца в `mods/konchelga_radio/assets/` (AWC/opus/mp3 и иконки): модовый `.gitignore`
   осознанно возвращает их (`!assets/`, `!assets/**`), они лежат в git; остальные `*.awc` и
   игровые файлы игнорируются.
3. **Временные материалы** (архивы от внешнего ИИ, черновики) можно коммитить на время работы; после
   интеграции они удаляются, в репозитории остаются только код, финальные ассеты и документация.
4. **Каждая сессия** обновляет `PROJECT_STATE.md` (снимок «сейчас») и `CHANGELOG.md` (запись о сессии).
5. **Только нативный путь.** Звук — через аудиодвижок игры (world emitter, `audRadioStation`,
   AWC/audio-config). Внешние плееры, WASAPI-имитации и сторонние рантаймы радио исключены.
6. **Не выдавать гипотезу за факт.** «Проверено запуском» и «прочитано в коде» — разными словами;
   неизвестное помечается как неизвестное.
7. **work/ не копится.** В `work/` держим только рабочий набор: текущая сессия + её активный
   staging, ОДИН rollback-бэкап (staging + его сессия), активная проба, патченный vicerpf и
   RE-проект, пока его задача открыта. Всё отработанное (старые staging, старые сессии, prior/,
   старые бэкапы, downloads, prep, извлечённые файлы) удаляется в конце каждой сессии через
   `tools/work_hygiene.py` (сначала dry-run, затем удаление; в среде WorkBuddy `--apply` заменяется
   удалением того же списка через PowerShell/.NET — см. примечание про safe-delete shim в
   `docs/WORK_HYGIENE.md`, факт сессии 112). Архивный бэкап остаётся один.
   Папку игры, VODKA, git и assets/ не трогаем. Подробно — docs/WORK_HYGIENE.md.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN)
├─ PROJECT_STATE.md       текущее состояние: проверено / прочитано / гипотезы / дальше
├─ CHANGELOG.md           история сессий и прогонов
├─ docs/
│  ├─ TOOLS.md            каталог инструментов GTA VI
│  ├─ GAME_ENVIRONMENT.md игра, лаунчер VODKA, слои, папки модов
│  ├─ MODDING_NOTES.md    RPF9, загрузчики, аудио/AWC, текстуры, PSIN
│  ├─ RADIO_RESEARCH.md   как устроено радио GTA VI и нативный путь
│  ├─ RADIO_PRIOR_ART.md  обзор чужих радио-модов GTA VI (кто что сделал, что взять)
│  ├─ KONCHELGA_ROADMAP.md стены, реестр опровергнутого, страховка от кругов
│  ├─ RADIO_FULL_PICTURE.md полная картина по радио через run 57 / сессию 112: перебивки, треки, лимиты, качество, UI
│  └─ ROADMAP.md          будущие моды: пропсы, одежда, машины, город
├─ tools/                 общие скрипты (fetch-tools.ps1, аудит AWC/банков/цепочек)
├─ mods/
│  ├─ README.md           список модов
│  └─ konchelga_radio/    ★ мод «POSHLAYA MOLLY» (нативная радиостанция)
│     ├─ tools/           генератор, сборки, гейты, session.py, тесты
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.12.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.41.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты (после гигиены work/: 193 теста OK, 29 исторических skip)
# Для run 58 prepare НЕ нужен (v0.44.0 уже READY). Для новой сборки NN:
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\session<NN>\staging-vX.Y.Z --probe work\probe\konchelga_probe_vX.Y.Z.dll
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
