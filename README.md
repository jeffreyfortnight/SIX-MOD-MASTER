# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Прогон 56 READY (сессия 110, 23.12.2026) — слой v0.42.0, игра не запускалась.** Прогон 55 (сессия 109,
23.12.2026) — **CLOSED, VALID**: наш трек впервые доигран до конца (196.341 с, 3 захода подряд);
**A1 снят** data-рычагом v0.41.0 (D67 подтверждён; `decseek` 5525 строк — 0 `vta8_len`, `seek0 max=320`);
A2 (D66) не залип (4 окна `r1_before=2` закрыты штатной записью). Выяснено, что «диджейские перебивки» —
**стоковые категории программы станции** (D68).

**Слой v0.42.0** (`work/session110/staging-v0.42.0`, `audio.rpf` `47685345…a6fe9`, чистый — не dbg-TL1):
- **Своя программа эфира (D68):** class-16 `0xEC536D31` — все 19 слотов → наш TL (`98221`), все 10 пар
  категорий → `(music 178, wrapper 10361)`; стоковые `dj_banter`/`ident`/`advert`/`news` у нашей станции
  отключены — в эфире только наш плейлист.
- **Второй трек (D69):** `TL 0x0F1BFFD1 = [98219 «Буду твоим пёсиком», 98220 «Райские цветы»]`;
  table1 4992-е имя (`0x7CA79C8F`); `BankSizes 0x7CA79C8F` 2879776 → 4768224.
- **Качество:** оба AWC — Opus CBR **256k/20 мс = 640 Б** payload (гейт `len < 0x281` проходит):
  budu 6 754 800 Б, rayskiye 4 768 224 Б; `BankSizes 0x4309e344` 3379664 → 6754800.
- Гейты: Python **171 OK / 4 skip**, `prerun_verify --profile v42` PASS (22/22), `vicerpf mod check`
  0 ошибок / 3 предупреждения, развёрнутые AWC = SHA ассетов, `session.py check` OK, **READY**
  (`work/session110`). Инструментация та же: хуки **v0.12.0**, проба **v0.40.0**.
- Протокол — [`run56/PROTOCOL.md`](mods/konchelga_radio/evidence/run56/PROTOCOL.md), сборка —
  [`run56/build-v0.42.0.json`](mods/konchelga_radio/evidence/run56/build-v0.42.0.json); полная картина и
  лимиты — [`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md).

**Итог run 55:** CLOSED, VALID — [`run55/ANALYSIS.md`](mods/konchelga_radio/evidence/run55/ANALYSIS.md).
Данные контейнерно валидны (openRAGE v0.9.0, D58); PLAN B отложен до прогона 100
([`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md)). Живой снимок — [`PROJECT_STATE.md`](PROJECT_STATE.md);
история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0); 4991-е имя контейнера (v0.37.0) + BankSizes
  (v0.40.0) → валидный провайдер.
- [x] **Полное звучание трека (v0.41.0, run55):** A1 снят data-рычагом (D67) — Opus CBR 320 Б,
  `AWC_DEFECT.md`; трек доигран до конца, 3 захода.
- [ ] **Прогон 56 (READY):** своя программа эфира (D68) + второй трек (D69) + качество 256k (CBR 640 Б) —
  ждёт запуска; критерии — `run56/PROTOCOL.md` §5.
- [ ] **Название трека в UI (v0.45.0):** `trackid`/RTT-ключ → таблица названий (D26); нужны скриншоты
  стока и нашей станции из run56.
- [ ] Свои джинглы/перебивки; вторая станция (проверить ёмкость UI 25/25; список станций — до 255);
  адаптер SIX Radio Editor; покрытие `VOICE_WATCH`; A2 (D66) при рецидиве.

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
   `tools/work_hygiene.py` (сначала dry-run, затем --apply). Архивный бэкап остаётся один.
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
│  ├─ RADIO_FULL_PICTURE.md полная картина по радио после run 55: перебивки, треки, лимиты, качество, UI
│  └─ ROADMAP.md          будущие моды: пропсы, одежда, машины, город
├─ tools/                 общие скрипты (fetch-tools.ps1, аудит AWC/банков/цепочек)
├─ mods/
│  ├─ README.md           список модов
│  └─ konchelga_radio/    ★ мод «POSHLAYA MOLLY» (нативная радиостанция)
│     ├─ tools/           генератор, сборки, гейты, session.py, тесты
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.12.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.40.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты: 156 OK / 4 skip; Rust 33/33 отдельно
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\session108\staging-dbg-TL1-v0.41.0 --probe work\probe\konchelga_probe_v0.40.0.dll
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
