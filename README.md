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
│  ├─ KONCHELGA_ROADMAP.md  дорожная карта радио: стены, %, реестр опровергнутого
│  └─ ROADMAP.md          будущие моды: одежда, машины, пропсы, город
├─ tools/
│  ├─ README.md           локальные инструменты
│  └─ fetch-tools.ps1     скачать vicerpf в tools/bin (в git не хранится)
├─ mods/
│  ├─ README.md           список модов и правила оформления
│  └─ konchelga_radio/    ★ мод: новая радиостанция нативным путём
│     ├─ tools/           native_author.py, make_awc.py, author_track_meta.py,
│     │                   prerun_verify.py, build_v0240.py, build_v0250.py, decode_registry.py, тесты
│     ├─ vise/            read-only хуки VISE (konchelga_runtime_hooks.c, konchelga_c208_hook.c)
│     ├─ probe/           read-only диагностика (Rust)
│     ├─ evidence/        отчёты, JSON-доказательства, логи прогонов 8–17
│     └─ assets/          ассеты владельца (AWC, opus/mp3, иконки)
└─ work/                  временная папка для извлечённых файлов игры (в git не хранится)
```

## Текущее состояние

- Мод **«Konchelga FM native demo» v0.25.0** установлен в `C:/unreal_project/VODKA/mods`
  (патченый `vicerpf`, `vicerpf_mods.dll`, rebuilt `audio.rpf`/`data.rpf`/`ttdb_ui.ttpf`); хуки
  `konchelga_runtime_hooks.asi` v0.4.2 (12 read-only) и `konchelga_c208_hook.asi` v0.1.0; проба
  `konchelga_probe.dll` (сессия 53, буферизованный лог).
- Станция **POSHLAYA MOLLY** (`0xEC536D31`) регистрируется в радиоколесе (имя, иконка, категория,
  треклист), планировщик выбирает музыку и создаёт type-1 поток; **прогон 16 (v0.25.0) пробил
  стену class-208**: у станции 5/6 категорий, на конце первого трека выбирается немузыкальная
  `0xaca2a0c4` → второй type-1 поток (`w44=0`) → ветка 4 тика `0x2199c0` создаёт class-208
  (`0x2930fd6c0`). Звука пока не слышно: class-208 жил 0.15 с (станция переключена), AWC не читался.
- **Прогон 17 (сессия 54):** станция работала 199 с, `out00` дошёл до 192.68 — до окна конца
  первого трека (`199.42`, где в прогоне 16 создавался class-208) не хватило ~7 с; class-208 не
  создавался, AWC не читался. Стена 11 не проверялась, v0.25.0 не опровергнута. **Прогон 18:**
  тот же build — держать POSHLAYA MOLLY включённой ≥ 4:30–5:00 после включения (первый трек
  кончается ~3:26 после включения станции, class-208 ~3:27). Дорожная карта, стены, процент
  готовности и реестр опровергнутого — [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md),
  состояние — [`PROJECT_STATE.md`](PROJECT_STATE.md).

## Инструменты

```powershell
# скачать vicerpf v0.4.0 (CLI + GUI для RPF9) в tools\bin\vicerpf
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
