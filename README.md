# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Run 51 разобран (сессия 102 CLOSED, 3 запуска, 23.12.2026; сессия 103 — уборка репозитория,
без запусков игры).** Слой **v0.40.0** (`4ba23743…01c4`, не менялся), хуки **v0.10.0** (20 read-only,
60/60 `ok(0)`), проба **v0.35.0** `dedd6fe7…2594` (26/26 Rust-тестов), Python-тесты 144 OK / 4 skip.
Контроль — любой слышимый сток: 2 PHONES достаточно, Flash FM не обязателен (решение run51).
Слух: зап.1–2 2 PHONES с 1 с (A2), зап.3 **наш трек 1 с → 10 с тишины → 2 PHONES**.
**Итог:** цепочка данных работает (провайдер создаётся с v0.37.0), но открыты два неизвестных:
(1) **сталл `s1`** — позиция замирает через ~250–265 мс при валидных полях wave, стоп-бит `0x10`
на нашем провайдере не поднимается, наш провайдер умирает через `vtable+0x70==0` (H-DECODE —
рабочая гипотеза); (2) **ветка `4→5`** — A2 R1′ опровергнута (D55): наша `state=4` дека в массиве
deck станции (`st28`), но `4→5` не происходит (`FUN_140127220`, `g2=FUN_1451cca70`,
R4 `FUN_140279ff0`). Полного звучания нет, v0.41.0 не ставится (D45).
Живой снимок — [`PROJECT_STATE.md`](PROJECT_STATE.md); разбор —
[`mods/konchelga_radio/evidence/run51/ANALYSIS.md`](mods/konchelga_radio/evidence/run51/ANALYSIS.md),
история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0): `sref`/`defA`/`defB` переписываются.
- [x] Runtime разрешает `leaf.bank`: 4991-е имя контейнера (v0.37.0) + BankSizes (v0.40.0) дают
  валидного провайдера; `0xffffffff` больше не наблюдается.
- [ ] **Текущая стена — полное звучание «Буду твоим пёсиком»:** A1 (сталл `s1`: позиция замирает
  при валидных wave-полях, провайдер умирает не по EOF — H-DECODE, нужен путь до `decoder+0x100`)
  и A2 (наша `state=4` дека в массиве станции `st28`, но `4→5` не происходит — ветка
  `FUN_140127220`). Реестр опровергнутого — `docs/KONCHELGA_ROADMAP.md`; v0.41.0 не ставится (D45).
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
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.10.0, c208)
│     ├─ probe/           read-only проба (Rust, v0.35.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты: 144 OK / 4 skip; Rust 26/26 отдельно
python mods\konchelga_radio\tools\session.py prepare --closed --id 103 --probe work\probe\konchelga_probe_v0.35.0.dll   # перед запуском
python mods\konchelga_radio\tools\session.py finish --closed --id 103                                                  # после закрытия игры
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
