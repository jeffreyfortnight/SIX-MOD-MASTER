# Прогон 40 · POSHLAYA MOLLY · v0.39.0 (секционные маркеры в обоих AWC)

**Что проверяется:** устранение главной причины из прогона 39 — наша дека имеет
`sect_count=0`, контроль `sect_count=10`. Добавление секционных маркеров в AWC должно
заставить движок построить непустую таблицу секций и продолжить воспроизведение.

## Подтверждённая причина

`evidence/run39/SECT39.json`: наша дека `d350=196.3410`, 157 тиков, `sect_count=0`,
`sect_ptr=0x0`, `f88=0.0000`; контроль `d350=213.9910`, 63 тика, `sect_count=10`,
`sect_cap=13`. Offset и длительность не причина: RTT-правка v0.38.0 сработала.

## Одна переменная — маркеры

В оба AWC добавлены три стоковых ключа, масштабированных с `2_phones.awc` (213992 мс)
на нашу длительность (`stock/value` сохраняются):

| Ключ | kind секции | RVA ветки |
|---|---:|---|
| `0x3a423fe8` | 3 | `0x1871dc0` |
| `0x74e06fac` | 2 | `0x1871d76` |
| `0x08dba0f8` | — (парсер пропускает) | `0x1871d4c` |

`intro 0xda8f5f53 → kind4`, `outro 0x5d40b28d → kind5`, `kind6` — sentinel движка на `d350`.
Позиции: `budu` 11 маркеров (1394…194072 мс), `rayskiye` 11 (983…136912 мс).
Маркеры в `0xBD` — 21 на трек (было 10). Кодек/контейнер/имя/duration/RTT=1/sounds
не тронуты. Metadata: `build-v0.39.0.json`, `budu_sections.json`, `rayskiye_sections.json`,
`marker_survey.json`, `SECT39.json`; RE-рецепт — `../run38/READPATH.md`.

## Состояние (сессия 90, `session.py prepare`)

- Мод **0.39.0**, установлен; хуки v0.5.5 и проба v0.27.0 активны; `session.py check` STATUS OK.
- `work/session90/session.json` → `READY`; audio.rpf SHA
  `588cb96294a6fff7499a4601c27bbc7f7905ff1c0cbc13712460d2c75addb50b`.
- Установка пошла через `--prepacked`: обычный `mod install` упёрся в диск (11 МБ свободно),
  архивы были заранее собраны `vicerpf mod pack` и скопированы в `VODKA\mods\rpf`.
  Устаревший `work/session88/packed-v0.38.0` удалён как временный артефакт.
- Гейты: stock_integrity PASS, chain_audit, sref_range_check, prerun_verify v37 PASS,
  vicerpf mod check 0 ошибок, verify --deep audio 7285 / data 23075 и 0 проблем,
  check_owner_audio green, кодек round-trip True/True, 129 Python-тестов OK, 12 Rust-тестов OK,
  read-back стока без изменений, SHA слоя совпадает с собранным.

## Что делает владелец

1. В лаунчере вкладку **МОДЫ** не трогать. Нажать **ИГРАТЬ**.
2. Включить **POSHLAYA MOLLY**, слушать **до 2–3 минут**. При необходимости повторить
   2–3 запуска: выбор entry 0/1 случаен, в прогоне 39 наша entry не выбиралась ни разу
   (`track_select` по нашему хешу = 0).
3. Сообщить: сколько секунд играл наш трек (если зазвучит), играет ли 2 PHONES,
   была ли перебивка/тишина, краша нет.

## Объективный гейт в логах

- `probe.log`: у нашей деки (`d350=196.3410`) **`sect_count>0`** — независимо от того,
  выбралась ли наша entry. Это главный признак сработавшей правки.
- Сравнить `readpath_sect[i]` с эталоном 2 PHONES (`kind4/3/2/3/2/3/2/3/5/6`).
- `hooks.log`: `f88=0.0000`, позиция/provider/kill — на предмет продолжения звука.

## Откат

```powershell
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 91 `
  --staging "work\session88\staging-v0.38.0" --no-hooks
```
