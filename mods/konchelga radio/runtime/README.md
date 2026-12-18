# Konchelga Radio — рантайм (игровая часть)

Здесь живёт всё, что отвечает за появление станций **в игре**. Сейчас в папке — рабочий мост к
существующему рантайму и проект собственного.

## Статус

| Слой | Состояние |
|---|---|
| Сторонний рантайм **Custom Radio** (bbc-mods v0.7.52, GPL-3.0, только плагин `custom_radio.dll` v0.2.6) в VODKA | **Установлен и проверен в игре 18.12.2026** (VODKA v0.7.7): `bbc-loader.log` — загружены `bbc_mods.dll` и `custom_radio.dll`; `custom-radio.log` — иконка загружена, зарегистрировано 2 нативных станции, выбор в колесе, `now playing [Konchelga Studio - Neon Drift (demo)]`; в радиоколесе видна **KONCHELGA FM** с нашей иконкой |
| `install.py` — раскладка станции для Custom Radio: `<VODKA>/custom-radios/<Станция>/` | **Работает, проверено** тестами и в игре |
| Станции «Konchelga FM» (2 демо-трека) и «POSHLAYA MOLLY» (2 трека владельца) | **Установлены** в `VODKA\custom-radios\`; обе в игре ещё не прослушаны в машине (см. ниже про звук) |
| Свой рантайм `konchelga_radio.dll` — нативная регистрация станций в радиоколесе игры | **Не реализован.** Ниже — что известно и план |

### Что выяснилось в первом запуске в игре (18.12.2026, 01:37–01:44)

- Название и иконка станции в колесе есть, но **музыки не было слышно, потому что игрок был пешком**.
  В логе `custom-radio.log`: для Spotify — `playing while it must be paused (radio off / on foot): pausing`,
  а для папки — `now playing [...]` (трек выбран, но на пешем ходу звук глушится: в исходнике
  `radio.rs` условие `vehicle_ok = player_ready && (in_vehicle || on_foot_ok || set_gain.is_some())`,
  где `on_foot_ok = play_on_foot`).
- В `custom-radios\stations.ini` по умолчанию `play_on_foot = 0`. Мы поставили `play_on_foot = 1`
  (Headphones mode — радио играет и пешком). В машине радио играет и при `0`.
  Переключается в игре: **Pause Menu → Mod Settings → Custom Radio → Headphones (Play on Foot)**,
  либо на пешем ходу **RB + D-Pad Down** / play в приложении Radio на телефоне.
- `bbc_mods.dll` — это хост с встроенными модулями, он грузит их сам, даже если установлен только
  `custom_radio.dll`: **Undress / Character Swap / Wardrobe** (`on = true`), **Classic Mode** (выкл),
  **First Person** (выкл), **VISF / Intimacy** (выкл, без паков), плюс пункт **Mod Settings** в меню паузы.
  Ненужные отключаются в `VODKA\mods.ini` (например, `undress.on = 0`).
- Мод при первом запуске сам создал `custom-radios\stations.ini`, пустую папку `custom-radios\My Custom Station\`
  и `VODKA\character-swap.ini`, `VODKA\intimacy-keys.ini`.

### Как проверить звук в игре

1. Запустить игру через `C:\unreal_project\VODKA\vodka-launcher.exe`.
2. **Сесть в машину** (или включить Headphones на пешем ходу: `RB + D-Pad Down`), открыть радиоколесо —
   выбрать **KONCHELGA FM** или **POSHLAYA MOLLY** (в колесе теперь две наши станции).
3. Если станции нет: смотреть `VODKA\logs\custom-radio.log` (там же `bbc-loader.log`, `bbc-mods.log`) и
   `VODKA\logs\launcher.log`; проверить `mods.ini` (`custom_radio.on = 1`) и плоские папки
   `VODKA\custom-radios\<Станция>\` (`*.ogg` + `icon.png`).
4. Снять рантайм (станции останутся): `tools\install-bbc-runtime.ps1 -Uninstall`.

## Как это работает сейчас (мост)

Сторонний мод **Custom Radio** (в составе [bbc-mods](https://github.com/fxceless/bbc-mods), GPL-3.0,
v0.7.52) добавляет станции в игру так (проверено в игре 18.12.2026 и по исходникам мода):

- каждая папка внутри `<папка запуска VODKA>/custom-radios/`, в которой есть аудиофайлы, становится
  станцией; **имя папки = название станции**;
- `icon.png` / `icon.jpg` внутри папки становится иконкой станции в радиоколесе;
- поддерживаются MP3, WAV, FLAC, M4A, AAC, OGG (OPUS/WMA — только с ffmpeg);
- станции регистрируются нативно в `g_RadioStationManager` (до 32 штук), звук играет собственный
  декодер мода; на пешем ходу без Headphones mode звук приглушается.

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
