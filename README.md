# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Прогон 55 CLOSED, VALID (сессия 109, 23.12.2026): наш трек звучит нативно и доигрывает до конца.**
Слух: трек с 1-й секунды (не с начала) ~2.5 мин → перебивка → полный трек с начала до конца (196.341 с)
→ перебивка → третий круг (прерван закрытием на 74 с). Один запуск ~7 мин 51 с, 1 attach, хуки
v0.12.0 — 22/22 `ok(0)`, крашей нет. **A1 снят data-рычагом v0.41.0 (D67 подтверждён):** `decseek`
5525 строк — 0 `vta8_len`, `seek0 max=320`. **A2 (D66)** не залип: 4 окна `r1_before=2` (4.4–5.6 с)
закрылись штатной записью `v_writer r1 1→0` → `4→5`. Разбор —
[`run55/ANALYSIS.md`](mods/konchelga_radio/evidence/run55/ANALYSIS.md), наблюдение —
[`run55/RUN55_OBSERVATION.md`](mods/konchelga_radio/evidence/run55/RUN55_OBSERVATION.md), логи —
`run55/logs/`.

**Что выяснилось в run55 (новое):** «диджейские перебивки» — это **стоковые категории программы
станции** (`0x002000b2`, 6 категорий): в class-16 нашей станции 9 из 10 пар «категория → плейлист»
ведут на стоковые TL Flash FM; в эфир вышли `dj_banter` (`q1c0=0xa1f`, 6.869 с) и `ident`
(`q1c0=0xa51`, 10.693 с). Вес музыки 1.0 против 9.5 у остальных категорий. Полная картина и план —
[`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md) (перебивки/реклама, второй трек,
лимиты станций и музыки, название трека в UI, качество 128k→256k, UI-прототип).

**Слой v0.41.0** — `work/session108/staging-v0.41.0` (оба AWC: Opus CBR 128k/20 мс = 320 Б,
0 пакетов > 640; BankSizes `0x4309e344` 4325856 → 3379664; `AWC_DEFECT.md`); для run55 ставился
dbg-TL1-v0.41.0 (`a37cadbf…52de`), хуки **v0.12.0** (`44783a5d…df3a`, 22 read-only), проба
**v0.40.0** `c7b3ec42…44ef` (**33/33** Rust), Python-тесты **156 OK / 4 skip**. Диагностика после
`finish` снята, загрузчик остаётся активным. A2 (D66) — редкое окно ~5 с, отдельный открытый вопрос.

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0); 4991-е имя контейнера (v0.37.0) + BankSizes
  (v0.40.0) → валидный провайдер.
- [x] **Полное звучание трека (v0.41.0, run55):** A1 снят data-рычагом (D67) — Opus CBR 320 Б,
  `AWC_DEFECT.md`; трек доигран до конца, 3 захода.
- [ ] **Своя программа эфира (v0.42.0):** убрать стоковые `dj_banter`/`ident`/`advert`/`news`
  (9 пар class-16 → музыка), в эфире только наш контент.
- [ ] **Второй трек («Райские цветы») в TL (v0.43.0):** TL count 1→2 (row 98220), имя контейнера в
  table1 (`0x7CA79C8F`), строка BankSizes `0x7CA79C8F` 2879776 → 2384336 (устарела в v0.41.0).
- [ ] **Качество 256k (v0.44.0):** Opus CBR 256k/20 мс = 640 Б (в пределах гейта) — почти исходник.
- [ ] **Название трека в UI (v0.45.0):** `trackid`/RTT-ключ → таблица названий (D26), нужна RE.
- [ ] Свои джинглы/перебивки; вторая станция (проверить ёмкость UI 25/25); адаптер SIX Radio Editor.
- [ ] Две полные ротации, затухание/возврат, другие станции; A2 (D66) при рецидиве.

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
