# Прогон 50 · ПРОТОКОЛ (сессия 101, READY → ждём прогонов)

> **Статус:** инструментация установлена и проверена; `session.py prepare --closed --id 101`
> → **READY**. Владельцу: выполнить сценарий ниже и отчитаться; разбор после закрытия игры — шаг 5–6.
> Слой **v0.40.0**, сток и AWC **не менялись**; v0.41.0 **не ставится** (нет `AWC_DEFECT.md`, D45).
> **Единственная переменная — инструментация, всё read-only.**

## 1. Что установлено (проверено гейтами)

| Компонент | Значение |
|---|---|
| Слой | `0.40.0`, audio SHA `4ba237434535fd8667058be08e1ceef69d2f62acd37a3d73f439279014ea01c4` (тот же, что run41–49) |
| Хуки | `konchelga_runtime_hooks.asi` **v0.10.0** `1ad9caca7807432d544ef589780ed322fa7b70deb5b6e0d101e168658e793576` (20/20 read-only, `detour19 state_set`) — **без изменений** (новый хук не ставился: писатель бита `FUN_144de2a30` имеет RIP-relative во 2-й инструкции пролога — небезопасно для трамплина VISE) |
| Доп. хук | `konchelga_c208_hook.asi` `68cb67ce4c82bacda3cd8aef305469714d2c2d1d8491007b0ff7c7bb54d27f24` |
| Проба | `konchelga_probe.dll` **v0.34.0** `f366eba942f809b1437d20f6e376fd22574935c04f7edc73318e70857e887fb0` (**25/25** Rust-тестов; leafwatch 220 мс + `wave` + `slot16 s0..s3` + **`bitflip`** + `t48/nowtbl` + `wavevt`) |
| VISE | прокси `xinput1_4.dll` **active**, `session.py` check → `vise: active=True` |
| Откат | `work/session101/rollback/` (копии хуков v0.10.0 и пробы v0.33.0 — сняты в backup при prepare) |

**Ключевые исправления RE этой сессии (влияют на чтение логов):**
1. Стоп-бит — это **`provider+0xF8 & 0x10`**, а не `+0x1F` (декомпилятор печатал `param_1 + 0x1f` для
   `longlong*` = `+0xF8`; дизассемблер: `test byte [rsi+0xf8], 0x10`). Поле `p1f` в `hooks.log` к делу не
   относится; смотреть **`pf8`** и строки `bitflip`/`f8=`/`f7=`/`f9=`/`t48=`/`nowtbl=`.
2. `caller=0x4ddafd9` в `state_set` = **`vtable+0x70 == 0`** (обычный тик сказал «всё»), а
   `caller=0x4ddafc8` = ветка бита `+0xF8 & 0x10` (нет живого ребёнка / истёк таймаут `0xea61` = 60 001 мс).
   В run49 у нашего провайдера был `0x4ddafd9` при `pf8=0x3a` (бит стоял) → стоп от `vtable+0x70`.
3. Единственный писатель бита: `FUN_144de2a30` (`p[+0x48] = DAT_14aa31a7c[(p[+0x7F]&0x1F)*0x20]; p[+0xF8] |= 0x10`),
   вызывается в ветке `f7 & 0x40` (release) + `FUN_144de1120()==0` + `(f9&8)==0`.
4. Писатель `s1` в `.text` не найден (перечислены все 9 обращений к таблице slot16); кандидат — методы
   wave-объекта (vtable RVA `0x60645A0`, регион в файле зашифрован/упакован) → проба пишет `wavevt`.

## 2. Сценарий для владельца (дословно)

1. Запустить игру. Сначала **Flash FM ~1 мин** (stock-smoke), затем **POSHLAYA MOLLY**.
2. Если играет 2 PHONES — дать доиграть (~3:35) и после перебивки подождать **~30–60 с**
   (окно нашей entry, ловим A2). Если играет **наш трек** — слушать до конца (~196 с)
   или до обрыва; запомнить: сколько секунд музыка, сколько тишина, что заиграло потом.
3. Если наша entry не выбралась — закрыть игру и перезапустить.
4. **Контрольная точка после запуска 1:** закрыть игру после первого запуска и сообщить агенту.
   Дальше — **стоп-проверка логов** (§3). Только после неё делать запуски 2–4.
5. Всего **до 3–4 запусков**. После каждого: секунды нашей музыки/тишины, что играло
   до/после, перебивки, краши. Закрыть игру, отчитаться.

## 3. Стоп-проверка после запуска 1 (fail-fast)

Агент, **не закрывая сессию**, проверяет:

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log, C:\unreal_project\VODKA\logs\konchelga-probe.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "^# hook"
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "leafwatch thread started|bitflip|role=wavevt" | Select-Object -First 5
```

**Критерии прохождения:**
- все четыре лога **свежие** (время после запуска 1);
- **20/20 `ok(0)`**, включая `# hook 19 state_set rva=0x4de1600`;
- в `vise.log`: `loaded=…` с нашими плагинами (не `loaded=0`);
- в probe-логе: `leafwatch thread started … version=0.34.0`, есть `leafwatch` и `wave`, появились строки
  `bitflip` (хотя бы одна смена флагов) и `role=wavevt` (один раз на vtable).

**Если хуки не встали — стоп, НЕ жечь запуски.** Чинить VISE, перезапуск в той же сессии;
если бинарники менялись — `finish` + новый `prepare`.
**Если встали** — владелец делает запуски 2–4, owner-отчёт → `RUN50_OBSERVATION.md`.

## 4. Что смотрим в логах (для разбора)

| Сигнал | Формат | Вопрос |
|---|---|---|
| `bitflip` | `t_abs \t bitflip \t ours/control \t deck=… \t prov=… \t slot=… \t pool=… \t role=parent/cont/leaf \t ptr=… \t f8=old->new \t f7=old->new \t f9=old->new \t f1f=old->new \t bit10=0/1->0/1 \t s1=… \t u120=… \t t48=0x… \t nowtbl=… \t wait_elapsed=… \t expired=…` | **когда именно** появляется бит `0x10` (`f8`) относительно замирания `s1`/`u120`; с точностью 220 мс; у parent/cont/leaf |
| `leafwatch` parent | `… role=parent … f7= f8= f9= f1f= t48= nowtbl=` | release-флаг `f7&0x40` и метка ожидания у родителя |
| `leafwatch` cont/leaf | `… f7 f8 f9 f1f t48 nowtbl … u120 … slot16 s0..s3` | `s1`/`u120` и таймер ожидания |
| `wavevt` | `… role=wavevt ptr=<vtable> vt0=rva=0x… … vt7=…` (один раз на vtable) | куда указывают методы wave-класса (`.text` или распакованный регион) |
| `state_set` (detour19) | `… state=old->new caller=0x… pf7= pf8= pf9= pfe=…` | caller: `0x4ddafd9` = `vtable+0x70==0`; `0x4ddafc8` = ветка бита/таймаут; `0x4ddb0a2` = steal; `0x4de26c6`/`0x17cdc`/`0x4ddafbb` = хвостовые JMP |
| `wave` | как run49 | H-DECODE: валидность wave при замершем `s1` |
| `s4_gate` / `state_trace` | как run49 | A2: `state=4`, `gate_v/w/b/limit`, `g1` |
| `kill` / `position` / `bundle_dtor` / `state5_delta` | как run45–49 | EOF контроля, `kill(7)`, смерть провайдера |

## 5. Решающая таблица run50

| Наблюдение | Вывод / следующий шаг |
|---|---|
| `bitflip` с `bit10 0->1` у листа/контейнера **до** замирания `s1` | Бит — причина (release-путь), корень в `FUN_144de2a30`/`f7&0x40`; искать, кто ставит `f7&0x40` |
| `bitflip 0x10` **после** замирания `s1` (или его нет до `state 3`) | Стоп — следствие `vtable+0x70 == 0`; фокус на `s1`/контракт декодера (`DECODER_CONTRACT.md`) |
| `bitflip 0x10` **до/без** замирания `s1`, `expired=1` | Сработал таймаут ожидания (`>60 001 мс`) → искать, почему `s1` стоял 60 с |
| `state_set 2→3 caller=0x4ddafc8` у нашего листа/контейнера | Стоп через ветку бита (нет живого ребёнка / таймаут) |
| `state_set 2→3 caller=0x4ddafd9` у parent | `vtable+0x70` вернул 0: wave невалиден или дети мертвы/вернули 0 |
| `wavevt` указывает в распакованный регион (не `rva=0x…` в образе) | Кандидат на read-only дамп региона в следующей сессии |
| Контракт kunaiss указывает поле, которого нашему провайдеру не хватает | Кандидат config/data-правки — отдельная сессия, только с байт-доказательством |
| openRAGE проиграл наш AWC 196 с чисто | Данные независимо валидны → баг рантаймовый (усиливает вывод) |
| A2: `GATE2_PLAN.md` — R1 подтверждена (`st+0x20/+0x28`) | Подтверждение A2 — следующий прогон |
| Наш трек до EOF ~196 с (слух+лог) | УСПЕХ (только так объявлять) |
| Хуки не встали / entry не выбрана / контроль молчит | Стоп-чинить / INVALID / INVALID (control failed) |

Калибровка прежняя: `state 5 ≠ звук`, эталон — слышимый контроль в том же прогоне.
