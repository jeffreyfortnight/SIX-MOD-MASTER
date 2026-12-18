# Один контрольный запуск (делает владелец)

Цель: доказать, что новая DLL действительно регистрирует KONCHELGA FM игровым движком.
Агент подготовил всё; запуск и прослушивание делает владелец — агент не запускает игру сам.

## Состояние перед запуском (проверено агентом 18.12.2026)

- Мод «Konchelga FM native demo» v0.5.0, 8 файлов; `vicerpf_mods.dll` v0.1.1.
- `VODKA\mods\konchelga_probe.dll` SHA-256 `2984b976…38c3` (copy-on-write, guard на 141 ID).
- `mods.ini`: `custom_radio.on = 0`. `VODKA\logs\konchelga-probe.log` очищен.
- Игра и игровые архивы не изменялись.

## Что сделать

1. Запустить игру через VODKA как обычно, загрузить сейв **в машине**.
2. Открыть радиоколесо, прокрутить до конца: наша позиция — **24000** после стокового максимума 23000.
3. Выбрать **KONCHELGA FM**, послушать оба трека владельца.
4. Выйти из заведённой машины, отойти/обойти — звук должен идти из машины с нативным затуханием.
5. Переключиться на стоковую станцию и обратно; выключить и снова включить радио.
6. Выйти из игры, затем запустить:

```powershell
powershell -ExecutionPolicy Bypass -File "C:\unreal_project\SIX MOD MASTER\mods\konchelga radio\native\runtime\capture-session24.ps1"
```

Скрипт только читает логи VODKA и пишет копии в `work\session24\logs\` (включая `vicerpf mod reads --all`); игру он не трогает.

## Что ожидать в `konchelga-probe.log`

```
list info: list_ptr=… game_base=… inside_image=false … capacity=unknown
list patch: OK appended ID=0x00217fae at index 141; count 141 -> 142; buffer=… copied=568 bytes; original list at … untouched
RegisterRadioList #1: original returned; list_used=… replaced=true
post#1: m_TotalStations=142 …
  STATION MATCH … WheelPosition=24000 …
post#1: konchelga_station=true …
```

Плюс станция в колесе и нативное воспроизведение двух треков.

## Если не сработало

Стоп: логи сохранить, ничего не «чинить» наугад. Не трогать расписания, стоковые станции/треки, не включать WASAPI. В отчёте будет честно указано «владелец ещё не запускал» или точная строка отказа (`list patch: SKIP …`).
