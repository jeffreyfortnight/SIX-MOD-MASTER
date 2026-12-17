# Konchelga Radio

Первый мод проекта: **свои радиостанции для GTA VI** — новые, не вместо существующих.
Станция = название + картинка + плейлист. Вся работа в студии с drag & drop.

## Статус (честно)

| Что | Состояние |
|---|---|
| Студия (интерфейс, drag & drop музыки/картинки, порядок треков, предпросмотр, сборка, установка) | **Работает, проверено** автотестами API (13 тестов) и браузерным сквозным тестом (13 проверок, Edge headless) |
| Формат пака `konchelga-radio/1` и сборка (`dist/<slug>/`, zip, `playlist.m3u8`, `bbc-custom-radio/`) | **Работает, проверено** тестами |
| Установка файлов станции в `C:\unreal_project\VODKA\custom-radios\<Станция>\` | **Работает, проверено** (на тестовой папке VODKA; реальную папку VODKA тесты не трогают) |
| Звучание станции в игре | **Не проверялось в игре.** Файлы читает сторонний рантайм *Custom Radio* (bbc-mods), если он установлен в VODKA. Без него папка `custom-radios` игрой не используется |
| Собственный рантайм `konchelga_radio.dll` (нативная регистрация станции в радиоколесе) | **Спроектирован, не реализован** — см. [`runtime/README.md`](runtime/README.md) |

## Запуск

Двойной клик по `Konchelga Radio.cmd` в этой папке (или `python run.py` в `studio/`).
Откроется окно-приложение (Edge/Chrome в режиме `--app`) с локальным сервером на `127.0.0.1`.

Нужны: Python 3.10+ и `ffmpeg`/`ffprobe` в PATH (у владельца — `C:\ffmpeg\bin`). Pillow — опционально
(без него картинки обрабатываются через ffmpeg).

## Что умеет студия

- **Станции**: создать, переименовать, слоган, жанр, описание, цвет (палитра или свой), удалить.
- **Картинка станции**: перетащить PNG/JPG/WEBP/BMP/GIF на квадрат станции (или кликнуть по нему) →
  сохраняется `icon.png` 512×512 RGBA без обрезки.
- **Плейлист**: перетащить музыку (MP3, WAV, FLAC, OGG, OPUS, M4A, AAC, WMA, AIFF) файлами или папкой →
  треки добавляются по порядку; перетаскивание строк и кнопки ↑/↓ меняют порядок; названия/исполнители
  редактируются на месте; удаление трека.
- **Предпросмотр**: встроенный плеер (play/pause, перемотка, громкость, следующий/предыдущий).
- **Сборка**: формат OGG Vorbis (по умолчанию), OPUS или MP3 → пакет в `dist/<slug>/` + zip.
- **Установка**: копирует станцию в `C:\unreal_project\VODKA\custom-radios\<Станция>\`
  (путь VODKA можно переопределить переменной `KONCHELGA_VODKA_DIR`).

## Структура

```
mods/konchelga radio/
├─ Konchelga Radio.cmd   запуск студии двойным кликом
├─ studio/
│  ├─ run.py             локальный сервер + открытие окна
│  ├─ server.py          HTTP API (stdlib) + статика
│  ├─ core/
│  │  ├─ config.py       пути (packs/, dist/), формат
│  │  ├─ store.py        станции, треки, иконка (packs/<slug>/station.json)
│  │  ├─ audio.py        ffprobe/ffmpeg: длительность, теги, конвертация
│  │  ├─ images.py       картинка → icon.png 512×512
│  │  └─ builder.py      сборка пакета, плейлист, манифест, zip
│  ├─ web/               интерфейс (index.html, style.css, app.js, favicon.svg)
│  └─ tests/test_api.py  13 сквозных тестов API на временных папках
├─ packs/                станции (НАШИ ассеты, попадают в git)
│  └─ konchelga-fm/      стартовая станция-пример (icon.png + station.json, без музыки)
├─ runtime/
│  ├─ install.py         установка пакета в custom-radios (+ CLI, --status)
│  └─ README.md          архитектура рантайма и что дальше
├─ docs/                 заметки мода (ссылки на общее исследование)
└─ dist/                 собранные пакеты (в git не хранится)
```

## Формат пака

`packs/<slug>/station.json`:

```json
{
  "format": "konchelga-radio/1",
  "slug": "konchelga-fm",
  "name": "Konchelga FM",
  "tagline": "…", "description": "…", "genre": "Synthwave", "color": "#ff3d81",
  "icon": "icon.png",
  "tracks": [
    { "id": "t1a2b3c4d5", "file": "audio/t1a2b3c4d5 - Artist - Title.mp3",
      "original_name": "…", "title": "…", "artist": "…", "duration": 213.4, "size": 3456789 }
  ],
  "last_build": { "at": "…", "format": "ogg", "dir": "…", "zip": "…", "warnings": [] }
}
```

Сборка `dist/<slug>/`:

```
konchelga-radio.json     манифест (станция, треки по порядку, файлы, рантайм)
audio/NN - Artist - Title.ogg
icon.png                 512×512 (если задана)
playlist.m3u8            для VLC/плееров
README.txt               инструкция внутри пакета
bbc-custom-radio/<Название станции>/   плоская папка: *.ogg + icon.png (для custom-radios)
dist/<slug>.konchelga.zip
```

## API (для интеграций и внешнего ИИ)

Все ответы — JSON `{ok: true, ...}` или `{ok: false, error: "…"}`.

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/state` | список станций + статус окружения (VODKA, custom-radios, рантайм) |
| POST | `/api/stations` | создать станцию `{name, tagline?, genre?, description?, color?}` |
| GET / PATCH / DELETE | `/api/stations/<slug>` | получить / изменить поля / удалить |
| POST | `/api/stations/<slug>/tracks?filename=…` | загрузить аудио (сырое тело запроса) |
| PATCH / DELETE | `/api/stations/<slug>/tracks/<id>` | изменить `title`/`artist` / удалить трек |
| POST | `/api/stations/<slug>/order` | `{ids: [...]}` — новый порядок |
| GET | `/api/stations/<slug>/tracks/<id>/audio` | аудио с поддержкой `Range` |
| POST / DELETE | `/api/stations/<slug>/icon?filename=…` | загрузить картинку / убрать |
| POST | `/api/stations/<slug>/build` | `{format: "ogg"\|"opus"\|"mp3"}` — собрать пакет |
| POST | `/api/stations/<slug>/install` | собрать (если нужно) и установить в `custom-radios` |
| POST | `/api/stations/<slug>/uninstall` | убрать станцию из `custom-radios` |
| GET | `/api/stations/<slug>/download` | скачать zip пакета |

## Тесты

```powershell
cd "mods\konchelga radio\studio"
python tests\test_api.py        # 13 тестов, временные папки, реальные packs/ и VODKA не трогаются
```

## Ограничения и заметки

- Имя папки станции в `custom-radios` = название станции (недопустимые в Windows символы заменяются;
  студия предупреждает об этом при сборке).
- Переименование станции после установки не переименовывает уже установленную папку — нажмите
  «Установить в игру» ещё раз (старая папка останется, удалите её вручную при необходимости).
- Формат по умолчанию — OGG Vorbis: его Custom Radio проигрывает без ffmpeg. OPUS/MP3 — на будущее
  (OPUS — формат музыкальных потоков самой игры).
- Больше 32 станций Custom Radio не покажет (лимит стороннего рантайма).
- Общее исследование радио в GTA VI: [`../../docs/RADIO_RESEARCH.md`](../../docs/RADIO_RESEARCH.md).
