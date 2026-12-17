# Konchelga Radio — рантайм (игровая часть)

Здесь живёт всё, что отвечает за появление станций **в игре**. Сейчас в папке — рабочий мост к
существующему рантайму и проект собственного.

## Статус

| Слой | Состояние |
|---|---|
| Сторонний рантайм **Custom Radio** (bbc-mods v0.7.52, GPL-3.0, только модуль `custom_radio`) в VODKA | **Установлен 18.12.2026** в `C:\unreal_project\VODKA` скриптом `tools/install-bbc-runtime.ps1` (SHA-256 сверены с `catalog.json`): `xinput1_4.dll`, `bbc_mods.dll`, `mods\custom_radio.dll`, `mods.ini` (`custom_radio.on = 1`), доки в `custom-radios\`. **Загрузка игрой не проверена** |
| `install.py` — раскладка станции для Custom Radio: `<VODKA>/custom-radios/<Станция>/` | **Работает, проверено** тестами на временной папке VODKA |
| Станция «Konchelga FM» | **Установлена** в `C:\unreal_project\VODKA\custom-radios\Konchelga FM\` (2 демо-трека OGG + `icon.png`); в игре **не проверялась** |
| Свой рантайм `konchelga_radio.dll` — нативная регистрация станций в радиоколесе игры | **Не реализован.** Ниже — что известно и план |

### Как проверить в игре

1. Запустить игру через `C:\unreal_project\VODKA\vodka-launcher.exe`.
2. Сесть в машину, открыть радиоколесо — среди станций должна появиться **Konchelga FM** с нашей иконкой
   (станции Custom Radio добавляются в колесо; по данным bbc-mods — до 32 штук).
3. Если станции нет: смотреть `C:\unreal_project\VODKA\logs\launcher.log` и логи bbc-mods рядом с
   `vodka.exe`; проверить, что `mods.ini` содержит `custom_radio.on = 1`, а папка
   `VODKA\custom-radios\Konchelga FM\` — плоская (`*.ogg` + `icon.png` без вложенных папок).
4. Снять рантайм (станции останутся): `tools\install-bbc-runtime.ps1 -Uninstall`.

## Как это работает сейчас (мост)

Сторонний мод **Custom Radio** (в составе [bbc-mods](https://github.com/fxceless/bbc-mods), GPL-3.0,
v0.7.51) добавляет станции в игру так (по README и исходникам мода — **прочитано в коде, нами в игре
не проверялось**):

- каждая папка внутри `<папка запуска VODKA>/custom-radios/`, в которой есть аудиофайлы, становится
  станцией; **имя папки = название станции**;
- `icon.png` / `icon.jpg` внутри папки становится иконкой станции в радиоколесе;
- поддерживаются MP3, WAV, FLAC, M4A, AAC, OGG (OPUS/WMA — только с ffmpeg);
- станции регистрируются нативно в `g_RadioStationManager` (до 32 штук), звук играет собственный
  декодер мода.

Поэтому `install.py` просто копирует `dist/<slug>/bbc-custom-radio/<Станция>/` (плоская папка:
`*.ogg` + `icon.png`) в `C:\unreal_project\VODKA\custom-radios\<Станция>\`.

**Важно:** если сам мод Custom Radio в VODKA не установлен, папка `custom-radios` игрой не читается —
файлы просто лежат. Студия честно предупреждает об этом при установке (ищет маркеры
`xinput1_4.dll`, `bbc_mods.dll`, `mods\custom_radio.dll` рядом с `vodka.exe`).

### CLI

```powershell
cd "mods\konchelga radio\runtime"

python install.py --status
python install.py --dist "..\dist\konchelga-fm" --dry-run
python install.py --dist "..\dist\konchelga-fm"
python install.py --uninstall "Konchelga FM"
```

Папка VODKA по умолчанию — `C:\unreal_project\VODKA`; переопределяется `--vodka` или переменной
`KONCHELGA_VODKA_DIR`.

## Свой рантайм `konchelga_radio.dll` (план)

Цель: Konchelga Radio работает **без сторонних модов** — читает наши паки `packs/<slug>/` (или
собранные `dist/<slug>/`) и добавляет станции в игру.

### Что известно из исследования (см. `../../docs/RADIO_RESEARCH.md`)

- В игре 78 аудио-паков станций `audio.rpf/sfx/core.radiostation.*.rpf` (AWC-файлы: песни, джинглы,
  болтовня диджеев) и `data.rpf/data/audio/radiostationmetadata.zmt` — 24 записи (u32, u32, u64, u32).
- Сторонний Custom Radio регистрирует станции в `g_RadioStationManager` (RVA `0x0AB5CDF8` для
  build 1.0.2.1) через хуки `InitStations`, `GetUIData`, `StationUpdate`, функций времени трека; объект
  станции — `0x660` байт, метаданные по смещению `0x360`; до 32 станций; иконки — свои хеши. Это
  **референс** (GPL-3.0), не наш код.

### Варианты реализации

1. **Плагин VISE (`.asi`, C++ или Luau)** — VISE даёт 6 829 нативов, UI-кит, Phone App API, оверлей и
   работает под VODKA. Для регистрации станции всё равно нужны хуки/память (нативных «добавить станцию»,
   судя по базе, нет) — т.е. C++ `.asi` с SDK VISE/ViceHook.
2. **Самостоятельный `.asi`** (ViceHook-совместимый загрузчик тоже подхватит) — больше контроля, больше
   своей обвязки.
3. **Данные (RPF9-мод через vicerpf)** — дописать `radiostationmetadata.zmt`, добавить AWC-пак и метки.
   Формат не документирован; отложено в исследование.

### Этапы

- [ ] M0. Прототип-разведка: найти `g_RadioStationManager` по паттерну, прочитать список станций,
      залогировать 24 записи (сверить с `radiostationmetadata.zmt`).
- [ ] M1. Регистрация пустой тестовой станции с названием и иконкой (без звука) — проверить в игре.
- [ ] M2. Свой аудиоплеер (Ogg Vorbis/Opus → WASAPI) + управление громкостью/паузой по состоянию радио.
- [ ] M3. Чтение паков Konchelga Radio (`packs/<slug>/` и `dist/<slug>/`), выбор станции, плейлист.
- [ ] M4. Иконки из `icon.png` (загрузка в игру / подмена текстуры колеса), метки названий.
- [ ] M5. Установщик: `runtime/` кладёт DLL в `C:\unreal_project\VODKA\mods\`.

### Что нужно для проверки в игре

- Запуск игры через `vodka-launcher.exe` (VODKA v0.7.7) с установленным в `VODKA\mods\` тестовым
  плагином; лог `VODKA\logs\launcher.log` и скриншот радиоколеса.
- Для M0–M1 достаточно пустой станции с названием и иконкой.
