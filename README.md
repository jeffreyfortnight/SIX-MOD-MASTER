# SIX MOD MASTER

Генеральная папка — единый монорепозиторий для всех модов, инструментов и ассетов под **GTA VI**
(Xbox Series build 1.0.2.1, RAGE 9 / RPF9).

- Репозиторий: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER>
- Локальная папка: `C:\unreal_project\SIX MOD MASTER`
- Игра (только чтение): `C:\unreal_project\jeff_alpha_project`
- Лаунчер: `C:\unreal_project\VODKA\vodka-launcher.exe`

## Правила

1. **В папке с игрой не мусорим.** `jeff_alpha_project` — только чтение. Что нужно извлечь — кладём в `work/` (в git не попадает).
2. **Файлы игры в git не коммитим** (`.rpf`, извлечённые ассеты — см. `.gitignore`). В репозитории — только наши файлы: код, документация, наши ассеты (музыка и картинки станций в `packs/`).
3. **Ассеты для работы пушим временно.** Входящие материалы (архивы от внешнего ИИ, тестовые файлы, черновики, промежуточные ассеты) можно коммитить в репозиторий на время работы. После интеграции/отработки вычищаем их из репозитория и пушим только необходимое для работы (код, финальные ассеты модов, документацию).
4. **Каждая сессия заканчивается обновлением** [`PROJECT_STATE.md`](PROJECT_STATE.md) и [`CHANGELOG.md`](CHANGELOG.md): что сделано, что проверено запуском, что прочитано в коде, что дальше.
5. **Внешний ИИ / ревьюер** начинает с [`AI_CONTEXT.md`](AI_CONTEXT.md) → [`PROJECT_STATE.md`](PROJECT_STATE.md) → `docs/`.

## Структура

```
SIX MOD MASTER/
├─ README.md              этот файл
├─ AI_CONTEXT.md          бриф для внешнего ИИ и ревьюера (EN)
├─ PROJECT_STATE.md       текущее состояние: сделано / проверено / дальше
├─ CHANGELOG.md           история изменений
├─ docs/
│  ├─ TOOLS.md            каталог инструментов GTA VI (проверено на 2026-12-17)
│  ├─ GAME_ENVIRONMENT.md игра, лаунчер VODKA, слои, папки модов
│  ├─ MODDING_NOTES.md    как устроен моддинг: RPF9, загрузчики, аудио, текстуры
│  ├─ RADIO_RESEARCH.md   исследование радиостанций GTA VI
│  └─ ROADMAP.md          будущие моды: одежда, машины, пропсы, город
├─ tools/
│  ├─ README.md           локальные инструменты
│  ├─ fetch-tools.ps1     скачать vicerpf в tools/bin (в git не хранится)
│  └─ install-bbc-runtime.ps1  поставить сторонний рантайм Custom Radio (bbc-mods) в VODKA
├─ mods/
│  ├─ README.md           список модов и правила оформления
│  └─ konchelga radio/    ★ первый мод: свои радиостанции + студия drag & drop
│     ├─ studio/          десктоп-приложение (локальный сервер + веб-интерфейс)
│     ├─ packs/           станции: station.json, аудио, иконки (наши ассеты)
│     ├─ runtime/         установка станций в игру (мост к рантайму)
│     ├─ docs/            исследование и заметки мода
│     └─ dist/            собранные пакеты (в git не хранится)
└─ work/                  временная папка для извлечённых файлов игры (в git не хранится)
```

## Быстрый старт: Konchelga Radio

1. Дважды кликнуть `mods\konchelga radio\Konchelga Radio.cmd` (или `python run.py` в `mods\konchelga radio\studio`).
2. В браузере откроется студия: создать станцию, перетащить музыку и картинку станции, настроить порядок треков.
3. «Собрать» — пакет станции появится в `mods\konchelga radio\dist\<станция>\`.
4. «Установить» — файлы станции копируются в `C:\unreal_project\VODKA\custom-radios\<Станция>\`.

Подробности и честный статус (что уже работает, а что пока требует рантайма) — в
[`mods/konchelga radio/README.md`](mods/konchelga%20radio/README.md).

> Сейчас в `C:\unreal_project\VODKA` установлен сторонний рантайм **Custom Radio** (bbc-mods v0.7.52:
> `xinput1_4.dll`, `bbc_mods.dll`, `mods\custom_radio.dll`, `mods.ini` → `custom_radio.on = 1`) и две станции
> в `VODKA\custom-radios\`: **Konchelga FM** (2 наших демо-трека) и **POSHLAYA MOLLY** (треки владельца).
> Проверено в игре 18.12.2026: станция видна в радиоколесе с названием и иконкой. В машине радио играет
> сразу; при выходе из заведённой машины наш патч затухает с расстоянием. `play_on_foot = 0` (
> штатное значение), режим наушников включается выбором станции в колесе на пешем ходу или в Mod Settings.

## Инструменты

```powershell
# скачать vicerpf v0.4.0 (CLI + GUI для RPF9) в tools\bin\vicerpf
powershell -ExecutionPolicy Bypass -File tools\fetch-tools.ps1
```

Каталог проверенных инструментов и рекомендации «что для чего» — [`docs/TOOLS.md`](docs/TOOLS.md).
