# Прогон 38 · POSHLAYA MOLLY · v0.38.0 (RTT start-offset 0 → 1)

**Что проверяется:** устранение обрыва звука после ≈1 с. В прогоне 37 гипотеза H1 подтвердилась:
у нашего трека `f88=[obj+0x88]` (стартовый offset class-32) был **155.8955 с** на первом setup
и **101.5598 с** на втором, тогда как у 2 PHONES он `0.0000`. H3 опровергнута (`duration=196.341`
совпадает с AWC, RTB outro 195602 мс совпадает с маркером), H2 не подтверждена (AWC полон,
ошибок чтения нет). Разбор — [`run37/POSITION.md`](../run37/POSITION.md).

## Одна переменная

- `RTT_<h>` для обоих наших треков: entry `value` **0 → 1** (≈0.001 с). Всё остальное байт-в-байт
  v0.37.0: sounds/table1/кодек/контейнеры/AWC/duration/cue-grid/sref/релокации.
- Причина: `FUN_1411b0bd0` (RVA `0x11B0BD0`) при `value <= 0` уходит в fallback и может оставить
  унаследованный ненулевой `[obj+0x88]`; `value = 1` заставляет setup явно записать `≈0.001 с`.
- Генератор обновлён: `tools/author_track_meta.py` теперь пишет `RTT = [(1, title_id)]`.
- Сборка: `tools/build_v0380.py` → `work/session88/staging-v0.38.0`, отчёт `evidence/build-v0380.json`.
  Music SHA-256 `80ec42d3d073beac6f7345afa4a4f320d815b99895abb305d021ea1526553856`,
  `audio.rpf` SHA-256 `f084dfbb23a6e2511832b5b3cdfb725369e224319d0b76d10214540d53a6130f`.

## Состояние (сессия 88, `session.py prepare`)

- Мод: **0.38.0**, установлен, `session.py check` → STATUS OK.
- Проба: v0.26.1 (`2e944805…4026f`), хуки v0.5.5 активны.
- Гейты: `stock_integrity`, `chain_audit`, `sref_range_check`, `prerun_verify --profile v37`,
  `vicerpf mod check` (0 ошибок), `vicerpf verify --deep` (audio 7285 / data 23075, 0 проблем),
  129 тестов OK. Кодек v0.37.0 не менялся и остаётся зелёным.
- Сессия: `work/session88/session.json` → `READY`.

## Что делает владелец

1. В лаунчере вкладку **МОДЫ** не трогать. Нажать **ИГРАТЬ**.
2. Включить **POSHLAYA MOLLY**, слушать **до 2 минут**. Цель: наш трек играет **дольше ~1 с**
   (в идеале — полную ротацию ~196 с), контроль 2 PHONES/Flash FM жив, без краша.
3. Закрыть игру, написать «Игра закрыта» + что услышал (сколько секунд наш трек, какой из двух,
   был ли фолбэк на 2 PHONES).

## Что смотрим после

- `hooks.log`: `f88` на первом `stream_setup` нашего трека ≈ **0.001** вместо 155.8955;
  `position` растёт с ~0; `state5_eval` не убивает трек на 1-й секунде.
- `probe.log`: `prov_ok=1` дольше 5 сэмплов (эталон 2 PHONES — 90).
- Владелец слышит наш трек дольше 1 с; CONTROL OK.

## Откат

```powershell
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 89 `
  --staging "work\session87\staging-v0.37.0" --no-hooks
```
