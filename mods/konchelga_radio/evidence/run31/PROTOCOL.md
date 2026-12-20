# Прогон 31 · POSHLAYA MOLLY · v0.35.0 + проба v0.22.0 + хуки v0.5.5

**Что проверяется:** разрешается ли контейнер `0x4309e344` (`joaat("core.radiostation.flash_fm/budu_tvoim_pesikom")`)
в runtime, когда наш AWC лежит в стоковом паке Flash FM, а ключ контейнера в `sounds_common`/`BankSizes` обновлён.
Проба v0.22 дополнительно снимает карту `BankSizes` (RVA `0x9AB7D80`/`0x9AB7D88`) и 10 окон `class-8 + leaf`
(3 наших/контрольных + 7 стоковых треков Flash FM), чтобы установить, откуда берётся runtime-id банка
(`0x9de`/`0xfdf` у контролей) и почему у нашей цепочки был `0xffffffff`.

## Состояние (сессия 78, подготовлено `session.py prepare`)

- Мод: **0.35.0** (`work/session76/staging-v0.35.0`), `mod list` → `0.35.0`, `audio.rpf` SHA-256 `6ebe15a9517f753ddf563456b4cebb0ea609eaf947e801ace34c87092a2088d3`.
- Проба: **v0.22.0** (`work/probe/konchelga_probe_v0.22.0.dll`, SHA-256 `38027a64d9b45528e594b5fc50e4f04cad2a1746aafac09aab061ff3a548d136`), Rust-тесты 9/9.
- Хуки: **v0.5.5** (`16254200…2755`), c208-hook v0.1.0 (`68cb67ce…`); загрузчик `vicerpf_mods.dll` активен (`0d09b392…`).
- Python-тесты: `python mods/konchelga_radio/tools/session.py tests` → 94 OK.
- Состояние сессии: `work/session78/session.json` → `READY`; резерв — `work/session78/backup/`, старые логи — `work/session78/prior/`.

## Что делает владелец (один запуск)

1. Запустить игру как обычно (`C:\unreal_project\VODKA\vodka-launcher.exe`).
2. Включить **Flash FM** и слушать ~30 секунд (контроль: сток звучит).
3. Переключить на **POSHLAYA MOLLY** и слушать до **10 минут** (или до конца первой песни, если пойдёт наша).
   Ничего не нажимать в консоли, игру не сворачивать.
4. Закрыть игру и написать: «Игра закрыта» + коротко, что слышно (Flash FM; на нашей станции — 2 PHONES /
   наша песня «Буду твоим пёсиком» / тишина / перебивки; примерное время).

## Что ожидается в логах (после `session.py finish --closed` и `radio78.py`)

- `bankmap: nbuckets=512 ptr=…`; `bankmap_key` для `good4u`/`2phones`/`f1901`… — найдены ли ключи и их handle
  (офлайн-прогноз при 512 корзинах: `good4u=0x1283`, `2phones=0x17f6`, `new=0x131e`).
- `store1_full: ours@0x922e6f` — `next_bank`: либо handle (разрешился), либо `ffffffff`.
- `store1_full: good4u@0x882c8f` — `next_bank` `000009de` (как в прогоне 29), `2phones` — `00000fdf`.
- `cross_check` в `work/session78/report.json`: совпадает ли наблюдаемый `next_bank` у стоковых окон с handle из карты `BankSizes`.
- Хуки: `track_select`/`stream_setup` по entry 0, `state5_eval`, `prov_ok=1` у нашей цепочки → провайдер создан;
  `joint_valid>0` у кандидата entry 0 и `status=PROVIDER_OBSERVED` у `radio73.inspect`.

## Критерии

- **Успех:** владелец слышит «Буду твоим пёсиком» на POSHLAYA MOLLY, Flash FM/сток в порядке.
- **Частичный успех:** своя песня не слышна, но `next_bank` у `ours` ≠ `ffffffff` или `prov_ok=1` — тогда
  анализируем, почему нет звука/выбора.
- **Диагностика:** `next_bank` снова `ffffffff` — сравниваем `bankmap_key` и `cross_check`, уточняем схему
  runtime-id банка (10 стоковых пар container→id) и готовим точечную правку.

## Откат

```powershell
# вернуть проверенную v0.33.0 и выключить диагностику (игра закрыта)
python "mods\konchelga_radio\tools\session.py" prepare --closed --id 79 `
  --staging "work\session70\staging-v0.33.0" --no-hooks
# либо вручную: переустановить staging и вернуть бинарники из work\session78\backup\
```
