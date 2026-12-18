# Контрольный запуск сессии 25 (делает владелец)

Цель: проверить **имя** KONCHELGA FM в активной русской локали и нативный звук двух треков.
Агент только готовит файлы; игру запускает и слушает владелец.

## Состояние перед запуском (проверено агентом 18.12.2026, офлайн)

- Мод «Konchelga FM native demo» **v0.6.0**, 20 файлов: пересобранный граф audio-config,
  новый пак с двумя AWC владельца, иконка и 4 метки во всех 13 локалях (в т.ч. `russian_final.rpf`).
- `VODKA\mods\konchelga_probe.dll` SHA-256 `2984b976…38c3` — тот же diagnostic DLL, что и в сессии 24;
 registration в игре уже доказана (`m_TotalStations=142`, `konchelga_station=true`, `UI[24] match=true`).
- `vicerpf_mods.dll` v0.1.1, `mods.ini`: `custom_radio.on = 0`.
- DirectStorage-лог VODKA v0.7.7 недоступен: `vicerpf mod reads --dstorage` принимает только
  лог VIctory (`VICTORY_DSTORAGE_LOG`), в VODKA такого флага нет. Побочных изменений нет.

## Что сделать

1. Запустить игру через VODKA, загрузить сейв **в машине**.
2. Открыть радиоколесо, позиция **24000** (после стокового максимума 23000).
3. **Посмотреть имя**: должно быть «KONCHELGA FM» (раньше была только иконка без имени).
   Если есть возможность — снимок колеса (Win+PrtScn или фоторежим VODKA).
4. Выбрать станцию, послушать **оба** трека владельца. Записать: играет / тишина, какой трек.
5. Выйти из заведённой машины (ожидается затухание), переключиться на стоковую и обратно,
   выключить и снова включить радио.
6. Выйти из игры, затем выполнить:

```powershell
powershell -ExecutionPolicy Bypass -File "C:\unreal_project\SIX MOD MASTER\mods\konchelga radio\native\runtime\capture-session24.ps1" -OutDir "C:\unreal_project\SIX MOD MASTER\work\session25\control-run-logs"
```

Скрипт только копирует логи VODKA и запускает `mod reads --all`; в игровую папку не пишет.

## Что фиксируем

- `konchelga-probe.log`: registration-строки те же, что и в сессии 24 (142 станции), либо отказ.
- `vicerpf_mods.log`: читались ли изменённые записи `audio.rpf` и `data.rpf`
  (особенно `russian_final.rpf/global.zldbmt`) — это доказательство для имени.
- Факт по имени и по звуку отдельно. «Иконка прочитана» не равно «звук играет».

## Если тишина

Стоп. Не трогать расписания, стоковые станции и треки, не включать WASAPI/внешний плеер.
Следующий безопасный шаг — read-only хук на выбор трека `audRadioStation` с проверкой сигнатуры,
который покажет, запрашивает ли игра наши AWC (`budu_tvoim_pesikom`, `rayskiye_tsvety`).
