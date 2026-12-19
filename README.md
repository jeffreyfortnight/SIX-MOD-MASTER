# SIX MOD MASTER

Генеральная папка — единый монорепозиторий для всех модов, инструментов и ассетов под **GTA VI**
(Xbox Series build 1.0.2.1, RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER>
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Что нужно извлечь — кладём в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты — см. `.gitignore`). В репозитории — только наши файлы: код, документация, наши ассеты.
3. **Ассеты для работы пушим временно.** Входящие материалы (архивы от внешнего ИИ, тестовые файлы, черновики, промежуточные ассеты) можно коммитить в репозиторий на время работы. После интеграции/отработки вычищаем их из репозитория и пушим только необходимое для работы (код, финальные ассеты модов, документацию).
4. **Каждая сессия заканчивается обновлением** [`PROJECT_STATE.md`](PROJECT_STATE.md) и [`CHANGELOG.md`](CHANGELOG.md): что сделано, что проверено запуском, что прочитано в коде, что дальше.
5. **Только нативный путь.** Звук радиостанции должен идти через аудиодвижок игры (world emitter, `audRadioStation`, AWC/audio-config). Внешние плееры, WASAPI-имитации и сторонние рантаймы радио не используются и удалены из проекта.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN)
├─ PROJECT_STATE.md       текущее состояние: сделано / проверено / дальше
├─ CHANGELOG.md           история изменений
├─ docs/
│  ├─ TOOLS.md            каталог инструментов GTA VI
│  ├─ GAME_ENVIRONMENT.md игра, лаунчер VODKA, слои, папки модов
│  ├─ MODDING_NOTES.md    как устроен моддинг: RPF9, загрузчики, аудио, текстуры
│  ├─ RADIO_RESEARCH.md   исследование радиостанций GTA VI
│  └─ ROADMAP.md          будущие моды: одежда, машины, пропсы, город
├─ tools/
│  ├─ README.md           локальные инструменты
│  └─ fetch-tools.ps1     скачать vicerpf в tools/bin (в git не хранится)
├─ mods/
│  ├─ README.md           список модов и правила оформления
│  └─ konchelga_radio/    ★ мод: новая радиостанция нативным путём
│     ├─ tools/           авторство audio-config (native_author.py, build_c.py), тесты, AWC
│     ├─ vise/            read-only хук class-208 (konchelga_c208_hook.c), SDK
│     ├─ probe/           read-only диагностика (Rust)
│     ├─ evidence/        JSON-доказательства сессий
│     └─ assets/          временные ассеты владельца (AWC, иконки, демо)
└─ work/                  временная папка для извлечённых файлов игры (в git не хранится)
```

## Текущее состояние

- Мод **«Konchelga FM native demo» v0.13.0 (кандидат C)** установлен в `C:\unreal_project\VODKA\mods`
  (патченый `vicerpf`, `vicerpf_mods.dll`, rebuilt `audio.rpf`/`data.rpf`/`ttdb_ui.ttpf`). Прогон C
  выполнен 19.12 в 01:46–01:48: регистрация и class-13 на `+0x1A8` есть, class-208 на `+0x030/+0x038`
  и чтения AWC отсутствуют (только 4 чтения TOC пака); логи запушены в
  `mods/konchelga_radio/evidence/run-c/`.
- В VODKA установлен VISE v0.8.0; read-only плагин `konchelga_c208_hook.asi` наблюдает конструкторы
  class-208.
- Станция регистрируется в радиоколесе (имя, иконка, категория, треклист, class-13), но **звука пока
  нет**: class-208 stream/voice объекты не создаются, данные AWC не читаются. Подробности, что
  проверено запуском и что дальше — в [`PROJECT_STATE.md`](PROJECT_STATE.md) и
  [`mods/konchelga_radio/README.md`](mods/konchelga_radio/README.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 (CLI + GUI для RPF9) в tools\bin\vicerpf
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
