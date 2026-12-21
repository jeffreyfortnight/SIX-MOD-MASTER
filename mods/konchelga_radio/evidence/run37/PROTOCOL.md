# Прогон 37 · POSHLAYA MOLLY · v0.37.0 (4991-е имя контейнера) + проба v0.26.1 + хуки v0.5.5

> **Прогон выполнен 21.12.2026.** Наш трек услышан ≈1 с в начале; `keys[4990]=0x4309e344`,
> `leaf.bank=0x137e`, провайдер создаётся. Контроль 2 PHONES/реклама жив. Разбор —
> [`ANALYSIS.md`](ANALYSIS.md). Ниже сохранён протокол подготовки.

**Что проверяется:** v0.36.0 падал на старте, потому что `count` table1 был увеличен, а сам блок
имён остался старым (D45). В v0.37.0 блок **реально пересобран**: добавлено имя
`Core.RadioStation.flash_fm\budu_tvoim_pesikom` (нормализуется в `core.radiostation.flash_fm/budu_tvoim_pesikom`,
joaat `0x4309E344`), весь payload заново закодирован восстановленным 6-раундовым XTEA-like кодеком.
Ожидаемый эффект: контейнерная таблица получает `keys[4990] = 0x4309e344` (id `4990 = 0x137e`),
наш `leaf.bank` уже содержит этот ключ → должен инициализироваться провайдер и зазвучать наш трек.

## Состояние (сессия 87, подготовлено `session.py prepare`)

- Мод: **0.37.0** (`work/session87/staging-v0.37.0`), установлен в слой; `audio.rpf` SHA-256
  `edef52d9eab05f274904356990139f9bba6fbbd4d027b0f7332852bbfeb8a63b`; `sounds_common` SHA-256
  `b084d5e34c2be95dd7351953030345d424d795a02b27064657de4c255e240471`; `count = 4991`,
  `len = 250800` (payload 250796 Б). Сдвиг относительно v0.35.0 — **+52 байта**, а не +50:
  кодек поко Word'овый (`len >> 2`), поэтому после имени добавлены ещё 2 байта паддинга, как в стоке.
- Кодек: `FUN_145541720` RVA `0x5541720`, ключ `f261d3db 06a8b9ba 4f0ca747 8070b780`
  (callbacks `0x14585f3f0` → данные `0x1465f92a0` по hash `0xac9e7e35`). Round-trip на известной паре
  зелёный: `decode` → `7610ede6…680ec`, `encode` → `5b1cc610…53d2b`.
- Проба: **v0.26.1** (`work/probe/konchelga_probe_v0.26.1.dll`, SHA-256 `2e944805…4026f`).
  В прогоне 36 у неё было `names: not_found` — это отдельная задача, на проверку `keys[4990]` не влияет.
- Хуки: `konchelga_runtime_hooks.asi` (`16254200…2755`) и `konchelga_c208_hook.asi` (`68cb67ce…`),
  загрузчик `vicerpf_mods.dll` (`0d09b392…`) активны. Бэкапы — в `work/session87/backup/`.
- Гейты: `stock_integrity`, `chain_audit`, `sref_range_check`, `prerun_verify --profile v37`,
  `vicerpf mod check` (0 ошибок), `vicerpf verify --deep` (audio 7285 записей / data 23075,
  0 проблем) — все пройдены. `session.py check` → STATUS OK.
- Состояние сессии: `work/session87/session.json` → `READY`. Старые логи не трогались.

## Что делает владелец (короткий запуск, 1–2 минуты)

1. В лаунчере вкладку **МОДЫ** не трогать (переключатели уже в нужном положении, дублей нет).
   Нажать **ИГРАТЬ**.
2. Дождаться загрузки, включить **POSHLAYA MOLLY** и послушать ~1–2 минуты. Контроль: **2 PHONES**
   должен зазвучать сразу (если упал или стих — это регрессия, а не «просто тишина»).
3. Закрыть игру и написать «Игра закрыта» + что услышал (наш трек / 2 PHONES / тишина / краш).

## Что ожидается в логах (после `session.py finish --closed`)

- `launcher.log`: нет `Crash (0xC0000005 …)`, загружены `konchelga_probe` и `vicerpf_mods`.
- `probe.log`: `keys[4990] = 4309e344`, `scan_sig_tail` находит наш ключ, окна `ours` с валидным
  `next_bank = 0x137e` вместо `0xffffffff`; `names: not_found` у пробы допустим.
- `hooks.log`: `track_select`/`state5_eval`/`position` на станции `0xec536d31`; наш entry 0 с
  валидным провайдером; 2 PHONES продолжает играть в контроле.

## Критерии

- **Успех:** игра стартует, 2 PHONES жив, `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, наш провайдер
  создан и трек слышен.
- **Краш/молчащий контроль:** откат на v0.35.0 (сессия 83/84) и разбор логов; новую правку не ставить.

## Откат

```powershell
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 88 `
  --staging "work\session76\staging-v0.35.0" --no-hooks
```
