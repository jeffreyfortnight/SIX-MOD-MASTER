# SIX MOD MASTER

Единый монорепозиторий для модов, инструментов и ассетов под **GTA VI** (Xbox Series build 1.0.2.1,
RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (`main`)
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Сейчас · POSHLAYA MOLLY

**Своя музыка пока не подтверждена на слух.** Станция, UI, контейнер, `leaf.bank=0x137e`, провайдер
(`0x38BA`/`0x37260`) и секции работают; на слух слышен только стоковый entry 1 (2 PHONES). По
состоянию на **прогон 43** (сессия 94 `CLOSED`, 1 запуск ~6:39): 2 PHONES на нашей станции отыграл
полную ротацию (215.2 с до настоящего EOF), Flash FM в порядке, краша нет; наша entry 0 выбиралась
дважды, но **ни разу не попала в `state=5` с провайдером и нашим треком** — попытка 1: `state=5`,
`f88=0`, `st61c=-1`, провайдер не создан; попытка 2: провайдер `0x37260` создан, но дека застряла
в `state=4`. Write-хук `f88=0` (v0.6.0) откачен (D46: предикат с `f88` мёртв, `p348` пуст во всех
замерах).

**Два UNKNOWN (сессия 95):** (1) кто освобождает провайдера в `state5_eval f94==2` (прогон 41:
`0x38BA` умер на первом же eval, 2 PHONES/Flash FM живут до EOF); (2) кто переводит деку
`state 4 → 5` и почему наша entry 0 с провайдером застревает в `state=4`. RE-ответы (офлайн):
`evidence/run44/RE/{DIFF41_43,RELEASE_BLOCK,STATE4_TO_5,PROVIDER_LIFECYCLE}.md`. Подготовлен
**прогон 44** (сессия 95, `READY`): хуки **v0.7.0** (17 хуков, все read-only: `state5_delta` +
`release_eval` на `0x4DDE700`) и проба **v0.29.0** (`s4_gate`, `state_trace`). Протокол:
[`evidence/run44/PROTOCOL.md`](mods/konchelga_radio/evidence/run44/PROTOCOL.md). Состояние и
следующий шаг — [`PROJECT_STATE.md`](PROJECT_STATE.md), история — [`CHANGELOG.md`](CHANGELOG.md).

## ROADMAP · POSHLAYA MOLLY

- [x] Зарегистрировать станцию в радиоколесе, проверить штатный контроль 2 PHONES.
- [x] Проследить попытку своей цепочки до state 5; доказать исправность class-15/ext-id (alias 0.32.0).
- [x] Закрыть релокации хвоста `sounds_common` (v0.33.0): `sref`/`defA`/`defB` переписываются.
- [ ] Установить, как runtime разрешает `leaf.bank` (контейнер) и почему наш ключ даёт `0xffffffff`.
- [ ] Добиться валидного активного провайдера для «Буду твоим пёсиком» без изменения стока.
- [ ] Добавить второй трек («Райские цветы») в TL и проверить ротацию.
- [ ] Перенести проверенную правку в генератор с тестами; две полные ротации, затухание/возврат, другие станции.
- [ ] Собственные джинглы, реклама, нагрузка и выпуск только после слуховой приёмки.

[Дорожная карта и стены](docs/KONCHELGA_ROADMAP.md) · [Другие моды](docs/ROADMAP.md)

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Извлечённое — в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты, AWC/opus/mp3 владельца — см. `.gitignore`).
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
│     ├─ vise/            read-only хуки VISE (runtime hooks v0.5.5, c208)
│     ├─ probe/           read-only проба (Rust, v0.22.0)
│     ├─ evidence/        отчёты, JSON, протоколы и логи прогонов
│     ├─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
│     └─ templates/       шаблоны патчей
└─ work/                  временная папка (извлечённое, стейджинги, логи; в git не попадает)
```

## Рабочий цикл (кратко)

```powershell
cd "C:\unreal_project\SIX MOD MASTER"
python mods\konchelga_radio\tools\session.py check     # мод, загрузчик, диагностика, SHA слоя
python mods\konchelga_radio\tools\session.py tests     # все Python-тесты (сейчас 94 OK)
python mods\konchelga_radio\tools\session.py prepare --closed --staging <staging> --probe <dll>   # перед запуском
python mods\konchelga_radio\tools\session.py finish --closed                                      # после закрытия игры
```

Подробности — [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 в tools\bin\vicerpf (релизный; патченный с .patch.json — work\vicerpf-src\target\release\vicerpf.exe)
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
