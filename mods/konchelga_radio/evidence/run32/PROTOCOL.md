# Прогон 32 · POSHLAYA MOLLY · v0.35.0 + проба v0.23.0 + хуки v0.5.5

**Что проверяется:** есть ли наш контейнерный ключ `0x4309e344` в runtime-таблице контейнеров
(store 0 реестра `0x764E3A0[0]`, строки — 10-байтовые записи) и как выглядит её строка. По модели
прогона 31 `leaf.bank` = `(store 0 << 20) | row`, где `row` — первый номер ключа в списке релокаций
`tail+4`; у стока 4990 строк, у нас ожидается либо 4990 (ключа нет → H-TABLE1), либо 4991
(ключ есть, но relocation пишет `-1` → другая причина).

## Состояние (сессия 79, подготовлено `session.py prepare`)

- Мод: **0.35.0** (`work/session76/staging-v0.35.0`) уже установлен, слой не переустанавливался:
  `audio.rpf` SHA-256 `6ebe15a9517f753ddf563456b4cebb0ea609eaf947e801ace34c87092a2088d3`.
- Проба: **v0.23.0** (`work/probe/konchelga_probe_v0.23.0.dll`, SHA-256 `8f265ceaaf3de9445c12fb006fcf435d3d5fdc1effa0812144fd12817fdd76bd`),
  Rust-тесты 10/10. К v0.22.0 добавлены `regstore`, `store0`, `store0_key`.
- Хуки: **v0.5.5** (`16254200…2755`), c208-hook v0.1.0 (`68cb67ce…`); загрузчик `vicerpf_mods.dll` активен
  (`0d09b392…`).
- Python-тесты: `python mods/konchelga_radio/tools/session.py tests` → все OK.
- Состояние сессии: `work/session79/session.json` → `READY`; резерв — `work/session79/backup/`, старые логи — `work/session79/prior/`.

## Что делает владелец (короткий запуск, 1–2 минуты)

1. Запустить игру как обычно (`C:\unreal_project\VODKA\vodka-launcher.exe`).
2. Дождаться загрузки, войти в игру, включить **POSHLAYA MOLLY** и послушать ~30 секунд (контроль: должен
   зазвучать 2 PHONES или перебивка; стоковые станции не трогать).
3. Закрыть игру и написать: «Игра закрыта» + коротко, что услышал.

## Что ожидается в логах (после `session.py finish --closed`)

- `INITIAL regstore: idx=0..9 store=… groups=… g0[flag=… cnt=… arr=…]` — 10 сторанов, у store 0 виден
  `cnt` (ожидание: 4990 → нашего ключа нет; 4991 → ключ есть).
- `INITIAL store0_row: 0..3, cnt-2..cnt-1` — 10-байтовые строки `{u32 hash; u32 off; u16 flags}`.
- `INITIAL store0_key: good4u … row=2526 …`, `2phones … row=4063 …`, `f1901 … row=2498 …`,
  `wild … row=2569 …`, `first_a4 … row=0 …` (проверка, что строка = первый номер ключа),
  `new 0x4309e344 row=4990 …` **или** `absent scanned=4990`, `old 0xcd340973 absent`.
- `PERIODIC … store0` — только если `cnt` изменится.
- `bankmap`/`store1_full`/`ours deck` — как в прогоне 31 (наш `leaf.bank` снова ожидается `ffffffff`).

## Критерии

- **H-TABLE1 подтверждается:** `store0 g0cnt=4990`, `store0_key: new … absent` → таблица контейнеров
  не обновляется нашим тулом (ищем источник/формат pre-index таблицы или другой способ регистрации).
- **H-TABLE1 опровергается:** `g0cnt=4991`, `new … row=4990` → ключ в таблице есть, значит `-1` пишет
  сам relocation-проход по другой причине (разбираем условие отказа).
- **Невалидно:** проба не запустилась (`store0: store=0`), нет `INITIAL`, или контроль молчит.

## Откат

```powershell
# вернуть проверенную v0.33.0 и выключить диагностику (игра закрыта)
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 80 `
  --staging "work\session70\staging-v0.33.0" --no-hooks
# либо вручную: вернуть бинарники из work\session79\backup\; слой не менялся
```
