# Прогон 47 · ПРОТОКОЛ (фактически проведён без диагностики)

> **Статус:** 3 запуска проведены (22.12.2026), владелец отчитался; сессия 98 прервана до
> установки инструментации. Разбор — [`ANALYSIS.md`](ANALYSIS.md), наблюдение —
> [`RUN47_OBSERVATION.md`](RUN47_OBSERVATION.md), логи — `logs/`.

## Фактическое состояние во время прогона

- Слой **v0.40.0** (без изменений): audio SHA
  `4ba237434535fd8667058be08e1ceef69d2f62acd37a3d73f439279014ea01c4`.
- Загрузчик `vicerpf_mods.dll` активен (3 rebuilt файла в каждом запуске).
- **Хуки и проба не активны:** `vise.log` → `loaded=0`; в `VODKA\plugins\.disabled` лежит
  v0.9.0 `7ffdd1a8…abc0a94`, а собранный в сессии 98 `.asi` v0.10.0 (`1ad9caca…`) в VODKA не
  копировался. `session.py prepare` для сессии 98 не выполнялся, протокола для владельца не
  существовало.

## Подготовка сессии 98 (готова к установке, в прогоне 47 не использовалась)

| Артефакт | Состояние |
|---|---|
| Хуки v0.10.0 (`detour19 state_set` на `FUN_144de1600`) | исходник + `.asi` `1ad9caca…` собраны, 20/20 read-only |
| `arity_check.py` (20/20) | PASS (`0x4DE1600`: 7 call-sites, declared=2) |
| `prerun_verify.py` (прологи, hooks-only) | 20/20 PASS, `arity_errors=[]` |
| Проба v0.32.0 «leaf watch» | **не написана** |
| `session.py prepare` / PROTOCOL для владельца | **не выполнялись** |

Гейты сохранены в `gates/{hook_arity_callsites,prerun_hooks_only}.json`.

## Итог валидности

- Контроль (Flash FM / 2 PHONES) звучит, крашей нет → прогон валиден как слуховое наблюдение
  (3 запуска), но **невалиден для TARGET-вопросов** Q1/Q2/H-BLOCK: нет ни одного события хуков
  или пробы за прогон 47. Слушаемые логи `konchelga_runtime_hooks.log` / `konchelga-probe.log`
  от 09:21 относятся к прогону 46 и в разбор не включены.
- После первых трёх запусков владелец отключил мод и играл дальше; эти сессии исключены по
  прямому указанию владельца.

## Протокол для следующего прогона (48, по новому ТЗ)

1. Дописать и собрать пробу v0.32.0 (лёгкий leaf watch), проверить `session.py tests`.
2. `session.py prepare --closed --id 98 --hooks work/build/hooks/konchelga_runtime_hooks.asi
   --probe work/probe/konchelga_probe_v0.32.0.dll`, затем `session.py check` → READY.
3. Владельцу: Flash FM ~1 мин (stock-smoke), затем POSHLAYA MOLLY до 3–4 запусков, фиксировать
   секунды нашего трека/тишины и перебивки.
4. `session.py finish --closed --id 98`, логи в `evidence/run48/logs/`, разбор по решающей таблице
   [`../run46/PROTOCOL.md`](../run46/PROTOCOL.md) + проверка `state_set` caller для `state==3`.
