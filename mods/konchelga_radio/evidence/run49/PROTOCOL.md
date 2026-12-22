# Прогон 49 · ПРОТОКОЛ (сессия 100, READY → ждём прогонов)

> **Статус:** инструментация установлена и проверена; `session.py prepare --closed --id 100`
> → **READY** (22.12.2026, 15:54). Владельцу: выполнить сценарий ниже и отчитаться; разбор
> после закрытия игры — шаг 5–6 ТЗ. Слой **v0.40.0**, сток и AWC **не менялись**;
> v0.41.0 **не ставится** (нет `AWC_DEFECT.md`, D45). **Единственная переменная —
> инструментация, всё read-only.**

## 1. Что установлено (проверено гейтами)

| Компонент | Значение |
|---|---|
| Слой | `0.40.0`, audio SHA `4ba237434535fd8667058be08e1ceef69d2f62acd37a3d73f439279014ea01c4` (тот же, что run41–48) |
| Хуки | `konchelga_runtime_hooks.asi` **v0.10.0** `1ad9caca7807432d544ef589780ed322fa7b70deb5b6e0d101e168658e793576` (20/20 read-only, `detour19 state_set` на `FUN_144de1600`) — **без изменений** |
| Доп. хук | `konchelga_c208_hook.asi` `68cb67ce4c82bacda3cd8aef305469714d2c2d1d8491007b0ff7c7bb54d27f24` |
| Проба | `konchelga_probe.dll` **v0.33.0** `a3ae031242911d09f39d09ee6e0b1da80844543c3dce27394b81999c444895e7` (20/20 Rust-тестов; leafwatch 220 мс + `wave` + `slot16 s0..s3`) |
| VISE | прокси `xinput1_4.dll` **active** (SHA `75fbb1ace…0b712d` = install manifest), `vise` restored+guarded в `session.py` |
| Загрузчик | `vicerpf_mods.dll` активен `0d09b392…`, 21 файл, `mod list` 0.40.0 |
| Откат | `work/session100/rollback/konchelga_runtime_hooks-v0.9.0.asi` (`7ffdd1a8…abc0a94`); probe v0.32.0 (`7678a193…`) удалён гигиеной, остаётся в git-истории |

**Гейты READY:** arity **20/20 PASS** (`0x4DE1600`: declared=2, 7 call-sites, пролог
`0f b6 81 fe 00 00 00 41 89 c0 41 83 e0 03 41 39`), `prerun_verify --profile v37` **PASS**
(20/20 прологов + music checks на v0.40.0), `session.py tests` без регрессий (134 OK / 4 skip),
`session.py check` → **STATUS: OK**, включая `vise: active=True off=False`.
Отчёты — `work/session100/gates/`, `work/session100/session.json`.

## 2. Сценарий для владельца (дословно)

1. Запустить игру. Сначала **Flash FM ~1 мин** (stock-smoke), затем **POSHLAYA MOLLY**.
2. Если играет 2 PHONES — дать доиграть (~3:35) и после перебивки подождать **~30–60 с**
   (окно нашей entry, ловим A2). Если играет **наш трек** — слушать до конца (~196 с)
   или до обрыва; запомнить: сколько секунд музыка, сколько тишина, что заиграло потом.
3. Если наша entry не выбралась — закрыть игру и перезапустить.
4. **НОВОЕ — контрольная точка после запуска 1:** закрыть игру после первого запуска и
   сообщить агенту. Дальше — **стоп-проверка логов** (§3). Только после неё делать запуски 2–4.
5. Всего **до 3–4 запусков**. После каждого: секунды нашей музыки/тишины, что играло
   до/после, перебивки, краши. Закрыть игру, отчитаться.

## 3. Стоп-проверка после запуска 1 (fail-fast)

Агент, **не закрывая сессию**, проверяет:

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log | Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "^# hook"
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "leafwatch thread started|leafwatch.*role=wave" | Select-Object -First 3
```

**Критерии прохождения:**
- все три лога **свежие** (время после запуска 1);
- **20/20 `ok(0)`**, включая `# hook 19 state_set rva=0x4de1600`;
- в `vise.log`: `loaded=…` с нашими плагинами (не `loaded=0`);
- в probe-логе: `leafwatch thread started … version=0.33.0`, есть `leafwatch` и `wave`.

**Если хуки не встали — стоп, НЕ жечь запуски.** Чинить VISE, перезапуск в той же сессии;
если бинарники менялись — `finish` + новый `prepare`.
**Если встали** — владелец делает запуски 2–4, owner-отчёт → `RUN49_OBSERVATION.md`.

## 4. Что смотрим в логах (для разбора)

| Сигнал | Формат | Вопрос |
|---|---|---|
| `state_set` (detour19) | `prov=… vtbl=… pool=… slot=… state=old->new caller=0x… p1f=… pd4=… pfe=old->new` | автор и ветка `state 3` — **таблица caller → ветка в [`RE/STATE3_CALLSITES.md`](RE/STATE3_CALLSITES.md)** |
| `leafwatch` | `t_abs \t leafwatch \t ours/control \t deck=… \t state=… \t f94=… \t prov/slot/pool \t role=parent/cont/leaf/wave \t ptr=… \t <поля>` | каденс ≤400 мс; `u120`/`s1` и разрыв звука; `slot16 s0..s3`; `d20/d30` A2-деки |
| `wave` | `role=wave … wave=… w+0x00=… w+0x840=… w+0xd0=… d0+0x08/0x10/0x16/0x19=… w+0x120=…` | H-DECODE vs H-VOICE: валидность wave при замершем `s1`/`u120` (**поля — [`RE/WAVE_FIELDS.md`](RE/WAVE_FIELDS.md)**) |
| `s4_gate` / `state_trace` | как в run48 | A2: `state=4`, `gate_v/w/b/limit`, `g1`; отличающие поля — [`RE/GATE2_FIELDS.md`](RE/GATE2_FIELDS.md) |
| `bundle` / `bundle_child` / `bundle_wave` / `bundle_raw` | гейт: новый провайдер, смена `state/+0xFE`, не чаще раза в 30 с | полный снимок бандла на границах состояний без голодания leafwatch |
| `kill` / `position` / `bundle_dtor` / `state5_delta` | как в run45–48 | EOF контроля, `kill(7)`, смерть провайдера |

## 5. Решающая таблица run49

| Наблюдение | Вывод / следующий шаг |
|---|---|
| `state_set →3` у наших: caller = `0x4ddb0a2` (steal-check) | Голос украден → читать политику `FUN_1425a8640` (приоритет/лимиты), кандидат точечной правки — отдельная сессия |
| caller = `0x4ddafc8` (`vtable+0x70 == 0`), и до этого встали wave-поля/счётчик | Сталл ридера/декодера → маппинг вставшего поля на код ридера; при подозрении на данные — только через `AWC_DEFECT.md` (код+байты+прогноз) |
| caller = `0x4ddafd9` (бит `+0x1F & 0x10`) | Внешний стоп-флаг → найти писателя бита |
| caller вне таблицы (хвостовой JMP `FUN_144de2690`/`0x17720`) | Не классифицировать по догадке; уточнить caller из вызывающего |
| Wave-поля встали, счётчик `slot16.s1` ещё тикает (или наоборот) | Локализация: сторона ридера vs сторона голоса; зафиксировать порядок событий с точностью 220 мс |
| Точки замирания кластеризуются у структурного офсета AWC ([`RE/FREEZE_CENSUS.md`](RE/FREEZE_CENSUS.md)) | Зацепка на дефект данных → байт-аудит региона, без правок; v0.41.0 не ставится |
| A2: поле из `GATE2_FIELDS.md` отличается у нашей `state=4` деки от стоковой промоутнутой | Блокер промоции найден → дизайн read-only подтверждения, правка — отдельная сессия |
| Наш трек доиграл до EOF ~196 с (слух + лог) | **УСПЕХ** (только так объявлять) |
| Хуки не встали в зап.1 / entry не выбрана / контроль молчит | Стоп-чинить / INVALID / INVALID (control failed) |

Калибровка прежняя: `state 5 ≠ звук`, эталон — слышимый контроль в том же прогоне.
Успех сессии = получен `state_set caller` (автор `state 3`), локализовано замирание
`u120`/`s1` (H-DECODE vs H-VOICE) и охарактеризована A2-дека; полное звучание **не объявлять**
без живого EOF и слухового подтверждения.
