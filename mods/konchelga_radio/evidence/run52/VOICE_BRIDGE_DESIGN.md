# VOICE_BRIDGE_DESIGN — как `decoder*` из detour20 попадает в rolling-пробу (сессия 104, шаг 5)

Статус: **дизайн-нота до/для хуков v0.11.0 + пробы v0.36.0** (read-only). Игра не запускалась.
Метки: **прочитано в коде** / **проверено сборкой/тестами** / **гипотеза**.

## Задача

Хук `detour20` (`voice_start FUN_14007fc70`, `voice+0x60 = decoder`) видит указатель декодера
только в момент старта голоса. Пробе v0.36.0 нужен этот указатель в rolling-потоке leafwatch
(каждые 220 мс), чтобы читать кольцо `decoder+0x100` (`cap/fill/write/arr`, A1_CACHE.md).
Обе DLL (`konchelga_runtime_hooks.asi` VISE-плагин и `konchelga_probe.dll` загрузчик VODKA)
живут в **одном процессе игры**, но не линкуются друг с другом и не экспортируют символы.
Правила: хуки/проба read-only, память игры не пишут, game-функции не вызывают, новых
per-station/per-tick detour'ов нет.

## Рассмотренные варианты (выбор до кода)

| Вариант | Почему не подходит |
|---|---|
| Файл-лог хука → проба читает файл | проба не знает путь лога; лишний I/O и задержка, гонка «файл переписан/не создан», парсинг текста; хрупко |
| Экспорт из `.asi` / `GetProcAddress` | неявная ABI-связка DLL, зависит от порядка загрузки/имён; лишний код |
| Скан памяти пробой в поисках `vtable 0x65F4730` | широкий дамп памяти (уже есть scan, но дорогой/неприцельный); не даёт связи `voice↔decoder` |
| detour внутри пробы на `voice_start` | проба — телеметрия без хуков движка (D-правила); второй detour не нужен |
| **Именованная разделяемая память Win32** | **выбрано**: один процесс, один пользователь/сессия; штатный API `CreateFileMappingA`/`OpenFileMappingA`; никаких символов и записи в память игры |

## Выбранный механизм: `Local\KonchelgaVoiceBridge.v1` (4096 Б)

- Создаёт **хук** при первом `voice_start`:
  `CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, "Local\\KonchelgaVoiceBridge.v1")`
  + `MapViewOfFile` (один раз на процесс; дальше только запись).
- Открывает **проба** лениво, read-only:
  `OpenFileMappingA(FILE_MAP_READ=0x0004, FALSE, "Local\\KonchelgaVoiceBridge.v1")` (имя в файле —
  UTF-8 с NUL) + `MapViewOfFile(FILE_MAP_READ)`. Если секции нет (хук не установлен/старая версия
  хуков) — `BRIDGE_TRIED`/`BRIDGE_BASE=0`, строки `voice`/`ring` просто не появляются; проба
  работает как раньше, без падений.
- `Local\` — namespace текущей logon-сессии; для пары DLL в одном процессе имя разрешается
  штатно (проверка совместной работы — в run52: `voice`/`ring` строки при `hooks 21/21`).
  Права: тот же пользователь, что запускает игру; `Local\` без `Global\`.

### Layout (little-endian, 4096 Б)

| Offset | Size | Поле |
|---|---|---|
| 0 | u32 | magic `0x4B564231` (`KVB1`) |
| 4 | u32 | version `1` |
| 8 | u32 | count — `InterlockedIncrement` на каждый захват (1-based) |
| 12 | u32 | pad |
| 16 + slot*64 | 64 B | запись захвата (slot = `(count-1) & 15`, 16 слотов) |

Запись (64 Б): `+0 u32 seq` (0 = пишется, иначе номер захвата), `+4 sid` (`u16[voice+0x68]`
как u32), `+8 flags` (`u32[voice+0x114]`), `+12 pos` (`u32[voice+0xAC]`), `+16 total`
(`u32[voice+0xDC]`), `+20 cap` (`u32[dec+0x100+0xC]`), `+24 fill` (`i32[*(arr)+8]`),
`+28 t_ms` (`GetTickCount`), `+32 voice u64`, `+40 dec u64`, `+48 arr u64`, `+56 caller u64`
(RVA возврата detour20).

**Протокол записи:** `InterlockedExchange(seq, 0)` → запись остальных полей → `InterlockedExchange(seq, n)`.
**Чтение пробой:** на каждом leafwatch-тике (220 мс) для каждого слота: `seq = read_u32(e)`; если
`seq != 0 && seq != seen[i]` — это новый захват: `seen[i] = seq`, читаем поля, пишем одну строку
`voice` и, если `dec_vt_ok` (low24 vtable == `0x5F4730`), добавляем/обновляем запись в ring-watch.
Переиспользование слота после 16 захватов даёт новый `seq` → снова одна строка `voice`.
Гонка «писатель переиспользует слот во время чтения 64 Б» теоретическая (один захват на старт
голоса, слот живёт 16 захватов; seq пишется последним); допустимый риск телеметрии, не игры.

### Rolling-проба (`ring`)

- `VOICE_WATCH`: ≤4 записей `{voice, dec, sid}` (наш + контроль; дубли по `dec` обновляются).
- `poll_ring_rows` вызывается на каждом leafwatch-тике после `poll_voice_bridge` и до обхода станций.
- Для каждого watch: `ring = dec+0x100`; `cap = u32[ring+0xC]`, `sections = u32[ring+0x34]`,
  `arr = u64[ring+0x38]`, `fill = i32[arr+8]`, `write = i32[arr+4]` (только если `arr` читаем);
  `pos/total/vflags` из `voice+0xAC/+0xDC/+0x114`; `song = u32[[slot+0xC0]+4]`,
  `hb_state = u32[[slot+0xC0]+0xC]`, `dsmp = u32[[slot+0xD0]+0x10]`, где
  `slot = 0xA9246E8 + sid*0x868`; `free = cap - fill` (pure `ring_space`); `dec_ok` по vtable.
- Неизвестное/нечитаемое → `?`; значения не выдумываются. Бюджет: ≤4 строки/тик (220 мс) —
  ~18 строк/с максимум, ровно как у leafwatch-потока, без новых потоков.

## Что это даёт и чего не делает

- **Даёт:** прямую связку `voice ↔ decoder` из `voice_start` и периодические замеры кольца для
  нашего и контрольного декодеров (A1: `fill→0`/`free<=0` у нас при `fill>0` у контроля → H-DECODE;
  `fill>0`, но `pos/s1` стоят → проблема ниже кольца).
- **Не делает:** не пишет в память игры, не вызывает game-функции, не добавляет хуков в пробу
  (detour20 остаётся единственным новым хуком, 1 аргумент, пролог проверен в A1_CACHE.md и
  `prerun_verify`/`arity_check`), не меняет слой v0.40.0.
- **Известные ограничения:** разделяемая секция живёт, пока жив процесс игры; после выхода игры
  данных нет (строки уже в `konchelga-probe.log`). Если хук не загрузился, бридж не появится —
  протокол run52 проверяет `21/21 ok(0)` и `# hook 20 voice_start` до выводов.

## Проверка

- Rust pure-тесты (`probe_tests_v0360.exe`): `bridge_slot`, `dec_vt_ok`, `ring_space`,
  `ring_fields_txt`, `wave_fields_txt` (w+0xc0/c0+4/c0+0xc), версия `0.36.0` — **27/27 OK**.
- `radio81.py`: `parse_voice`/`parse_ring`/`ring_summary`, `WAVE_FIELDS` +3, `s4_gate`
  `gate_r1/r2/ep`, schema `run52-radio81/4`; Python **146 OK / 4 skip**.
- Гейты: `arity_check` **21/21 PASS** (`voice_start declared=1`, call-site=0, тело ≤4);
  `prerun_verify --profile v37` **PASS** (21/21 прологов, `arity_errors=[]`).
- Боевая проверка — в run52 (`evidence/run52/PROTOCOL.md`): строка `voice` + `ring` строки,
  version=0.36.0, `21/21 ok(0)`.
