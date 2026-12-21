# Прогон 36 · разбор (сессия 84)

## Статус

- Сессия 84 уже была `CLOSED` до начала этой работы (`work/session84/session.json`,
  `closed=2026-12-21T08:06:10+02:00`, `archive_unchanged=true`). Повторный
  `session.py finish --closed` корректно вернул `STOP: no READY session found` (exit 2) —
  повторный запуск не создаёт и не перезаписывает артефакты. Диагностика снята (`probe=false`,
  `hooks=[]`), загрузчик активен.
- `radio78.py`/`radio80.py` уже произвели `work/session84/report.json` и `scan.json` в 08:06;
  повторный запуск отказался перезаписывать (`FileExistsError`, exit 1), SHA файлов не изменились.
  Оба файла скопированы в `evidence/run36/` с нормализацией переводов строк (LF, финальный перевод
  строки); содержимое JSON не менялось.

## Вердикт пробы

**`names: not_found`.** На тиках 3, 4, 5 (`t=6s`, `8s`, `10s`) проба v0.26.1 трижды начинала поиск
и не нашла сигнатуру `core.script/cooking`. `VODKA\logs\konchelga_names.bin` отсутствует; файл не
создавался и не выдумывался. Дословно из `work/session84/logs/probe.log`:

```
PERIODIC t=4s tick=2 scan: scanned_bytes=12887580672 regions=5715 skipped_committed_bytes=1945239552 skipped_committed_regions=6 hits_sig=1 hits_new=2 hits_good4u=8 hits_2phones=7
PERIODIC t=6s tick=3 names: not_found scanned_bytes=8590802944 regions=4202
PERIODIC t=8s tick=4 names: not_found scanned_bytes=8592175104 regions=4220
PERIODIC t=10s tick=5 names: not_found scanned_bytes=8592842752 regions=4220
```

## Контроль — VALID

Слова владельца (дословно): *«Βключил наше радиο,︂ c первой секунды cлышу 2 рhones.‎ Примepнo нa тридцaтой ceкунде диджeйcкая перебивка и cpaзу продoлжaeт играть 2 рhоnеѕ.⁬ Слушал 2 минуты и закрыл игpу.︈»*

- `launcher.log`: нет `Crash`/`unhandled`, есть `[launcher] Play finished`.
- `report.json`: `2phones` — два окна с `next_bank=0x00000fdf`, 4 + 44 = 48 сэмплов;
  `all_slots["0x217b3a state5_f94_2_prov1"] = 44` (валидный провайдер у 2 PHONES).
- `hooks.log` (2 PHONES): `39813	22948	state5_eval	obj=00000002930A0250	station=0x89290e4e	ret=0x0	f94=0	p340=000F07FF00000000	p348=000F07FF00000000	raw340=00000000ff070f0000000000ff070f00	st61c=-1	st650=0	handle=0x012a	state=5	d350=213.5710	out00=3.8560	f88=27.7991`
- Entry 1 выбран первым случайно; наша entry 0 могла не попасть в окно прослушивания — это не дефект.
- Прогон **VALID по контролю**: 2 PHONES слышен с валидным провайдером, джингл/перебивка на ~30 с,
  затем продолжение.

## Наша entry 0

- `report.json`: `windows.ours` — 48 сэмплов, `next_bank=0xffffffff`, `next_wave=0xd7082b91`,
  `duration_ms=196341`; `ours_banks=["0xffffffff"]`, `model_id=0x137e`, `matches_model=false`.
- `hooks.log`: `36000	22972	state5_eval	obj=00000002930A39A0	station=0xec536d31	ret=0x0	f94=0	p340=000F07FF00000000	p348=000F07FF00000000	raw340=00000000ff070f0000000000ff070f00	st61c=-1	st650=0	handle=0x00b0	state=5	d350=196.3410	out00=0.0000	f88=156.3085`
- Состояние и провайдер — как в прогоне 35: state 5, `st61c=-1`, `f94=0`, пустой провайдер, тишина.

## Дамп имён и кросс-чек

- `konchelga_names.bin` отсутствует → `keys_crosscheck` не выполнялся; `names_report.json` и
  `codec_probe.json` содержат честный статус `not_found` / `NOT_RUN`.
- Для справки: в `evidence/run35/scan.json` `keys_array_head[0].keys[0] = 0xfde2c994`, что совпадает
  с `joaat("core.script/cooking")`. Это подтверждает, что ожидаемая пробой сигнатура корректна.
- В `work/session84/` до начала работы лежал `table1.decoded.bin` (250744 Б, SHA-256
  `7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec`). В сессии 85 он был ошибочно
  принят за «не таблицу контейнеров»: `names36.py` ожидал уже нормализованное имя
  `core.script/cooking`. Сессия 86 опровергла это: `table1_check.py` дал
  **`identity_confirmed=true`, `slash` 4990/4990** — файл содержит сырую форму таблицы контейнеров
  (`core.script\Cooking`, регистр смешан, `\` → `/` при загрузке). Дампом пробы он не является
  (создан вне пробы, provenance `UNKNOWN`); в git не коммитится. Подробности — `TABLE1.md`.

## UNKNOWN

- Причина, по которой проба не нашла декодированный блок (адрес/регион/формат строки) — `UNKNOWN`.
- Кодек on-disk блока имён по-прежнему `UNKNOWN`: decoded-блок теперь есть, но known-plaintext
  анализ дал stream-cipher/PRNG-like keystream, ключ/сид не восстановлены (см. `TABLE1.md`).
- Provenance `work/session84/table1.decoded.bin` — `UNKNOWN`.
- Ветка `ai-test/intellect-4` удалена; в `git branch -a` остались три предсуществовавшие локальные
  ветки (`backup/session35-old-layout`, `backup/session35-run-c-logs`, `session69`) — не удалялись,
  так как в ТЗ предписано удалять только тестовую ветку.
