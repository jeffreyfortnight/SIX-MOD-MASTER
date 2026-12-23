# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Прогон 54 CLOSED, VALID (сессия 108, 23.12.2026, 3 запуска).** Слух: ~5 с / ~3 с / тишина с
перебивкой на 25-й с. **A1 подтверждён (D65):** наш декодер встаёт на гейте размера пакета
`FUN_144e64710` — `stop_branch=vta8_len`, `seek0=762 > 640`; страницы с первым пакетом ≤ 640 Б
проходят (`space`/`pass`), кольцо наполняется; у стока `seek0` не превышает 320 Б. Это
data-рычаг: перекодировать оба трека в Opus CBR 128k/20 мс (320 Б), пересобрать AWC,
`AWC_DEFECT.md`, слой v0.41.0. **A2 (D66):** штатный путь `4→5` работает (все 17 переходов
после `v_writer r1 1→0`), но на рестарте провайдера intermittent-залипание: релиз с
`r1_before=2` на слоте с `w=0x7fff, v=0` оставляет деку в `state=4` навсегда. Разбор —
[`run54/ANALYSIS.md`](mods/konchelga_radio/evidence/run54/ANALYSIS.md). Инструментация: слой
**v0.40.0** (`4ba23743…01c4`), **dbg-TL1** (`c7d21510…5d19`), хуки **v0.12.0**
(`44783a5d…df3a`, 22 read-only, `detour21 v_writer` + бридж `Local\KonchelgaVWriterBridge.v1`),
проба **v0.40.0** `c7b3ec42…44ef` (**33/33** Rust), `radio81.py` schema `run54-radio81/6`,
Python-тесты **148 OK / 4 skip**, аудит offset’ов **89 PASS**. Гейт надёжности пробы (анти-INVALID
D59–D63): `prepare` запрещён без зелёных синтетических тестов и аудита (`probe/README.md`,
`docs/WORK_HYGIENE.md`).
**Итог:** данные контейнерно валидны (openRAGE v0.9.0, D58), но фрейминг VBR не влезает в лимит
движка (D65); v0.41.0 готовится по `AWC_DEFECT.md`; PLAN B отложен до прогона 100
([`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md)). Живой снимок —
[`PROJECT_STATE.md`](PROJECT_STATE.md); история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0): `sref`/`defA`/`defB` переписываются.
- [x] Runtime разрешает `leaf.bank`: 4991-е имя контейнера (v0.37.0) + BankSizes (v0.40.0) дают
  валидного провайдера; `0xffffffff` больше не наблюдается.
- [ ] **Текущая стена — полное звучание «Буду твоим пёсиком»:** A1 подтверждён (D65: гейт
  размера пакета `FUN_144e64710`, `len > 640 Б` → data-рычаг: CBR 128k/20 мс, AWC,
  `AWC_DEFECT.md`, v0.41.0); A2 — intermittent-залипание `state=4` при релизе `r1=2→1` (D66).
  Реестр опровергнутого — `docs/KONCHELGA_ROADMAP.md`.
- [ ] Добавить второй трек («Райские цветы») в TL и проверить ротацию.
- [ ] Перенести проверенную правку в генератор с тестами; две полные ротации, затухание/возврат, другие станции.
- [ ] Собственные джинглы, реклама, нагрузка и выпуск только после слуховой приёмки.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Другие моды](docs/ROADMAP.md)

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
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты: 148 OK / 4 skip; Rust 33/33 отдельно
python mods\konchelga_radio\tools\session.py prepare --closed --id <NN> --staging work\session92\staging-v0.40.0
python mods\konchelga_radio\tools\session.py finish --closed --id <NN>
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
