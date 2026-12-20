# Прогон 26 — протокол (сессия 68): v0.31.0 + хуки v0.5.5 + проба v0.20.0

**Установлено:** данные **v0.31.0** (`mod list` 0.31.0; sounds `a35bff48…`, music `64bafd6c…` без изменений),
хуки **v0.5.5** (`16254200…2755`, 16 хуков — без изменений), проба **v0.20.0** (`42a4dc5a…`: добавлены
строки `deck+0x020/0x028` с `prov_ok/prov_ptr/prov40`, `p318[0..0x60]`, `store1_offsets`, `store2_ids`).

**Одна переменная:** `class-8 0x852BF263 +0x0F` (duration): 169591 → **169590** (1 байт `0x77`→`0x76`).
Наш class-8 теперь **побайтно идентичен** стоковому good_4_u `0x124EE6F9` (25/25). Всё остальное как в
v0.30.0: sref-строка 177968 → стоковый leaf `0x915CB173` → банк good_4_u; entry 1 = стоковый row 9437
(контроль); RTT key `0x1B65`; FF×16 у наших class-12.

## Шаги (≤ 5 минут, контроль всегда первым)

1. Запуск → мир → машина. **Сначала Flash FM, 60 секунд** — музыка обязана звучать. Нет → стоп,
   `INVALID (control failed)`, выводов нет.
2. Колесо → **POSHLAYA MOLLY**, **2,5 минуты не трогать**. Записать: какие названия на экране и **под каким
   есть звук**: `GOOD 4 U — OLIVIA RODRIGO` = entry 0 (наша цепочка, 169.590 с), `2 PHONES — KEVIN GATES`
   = entry 1 (контроль, 213.991 с).
3. Колесо → **Flash FM**, 30 секунд — музыка есть?
4. Прислать 3 строки + **скриншот в момент, когда на экране «GOOD 4 U»**.
5. Закрыть игру.

## Что смотрим в логах после прогона

- **Проба** (`konchelga-probe.log`): `store1_offsets: … g0cnt=… g0base=… ours@0x922e6f:in[class=8]=…`
  (или `OUT(off>=cnt)`) — прямой ответ на H-P1 (покрывает ли store1 дописанные объекты);
  `store2_ids` — запись нашего id; `deck+0x020/0x028 … prov_ok=… prov_ptr=… prov40=…` и `p318[0..0x60]`.
- **Хуки** (`konchelga_runtime_hooks.log`): `kill` reason 2/7, `kill_fields`/`kill_hex`, `state5_eval`,
  `duration`, `position`.

## Вердикты

| что видно | вердикт |
|---|---|
| entry 0 («GOOD 4 U») **зазвучал** (state 5, провайдер непустой, kill(7)) | **причина была в 1 мс длительности class-8** (кандидат №1 A1) → дальше `v0.29.0` (наш банк) → прогон 27 → наша музыка |
| entry 0 снова kill(2), в пробе `store1_offsets … OUT(off>=cnt)` | **H-P1 подтверждена**: store1 не покрывает дописанные объекты (offset `0x922E6F` = стоковый `data_len`) → план: правильная регистрация/размещение объектов в store1 (v0.32.0) |
| entry 0 kill(2), `store1 … in[class=8]`, `prov_ok=0`/`slot_mismatch` или `prov_ok=1` при ret 2 | отказ внутри `0x45F6E0` class-8 case / `0x8404B0` → хук `stream_ready 0x245BA80` (8 аргументов, v0.5.6, сначала 2-мин stock-smoke Flash FM) |
| entry 0 снова state 5 без провайдера (st61c=-1) | фаза 1 как в run 25; смотреть вторую выборку (после возврата на станцию) |
| сток молчит | `INVALID (control failed)` — стоп, разбор инструментации |

**Откат:** данные — `vicerpf.exe mod install "C:/unreal_project/jeff_alpha_project" "work/konchelga-native/staging-v0.30.0" --mods "C:/unreal_project/VODKA/mods" --layer vodka`;
проба — `work/session68/backup/konchelga_probe-c7601fe4.dll` → `VODKA\mods\konchelga_probe.dll`;
хуки не менялись.
