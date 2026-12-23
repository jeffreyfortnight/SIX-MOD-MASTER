# Логи прогона 51 (3 запуска, 23.12.2026)

Собраны `session.py finish --closed --id 102`; контрольные суммы — `SHA256SUMS.txt`.

| Файл | Размер | Происхождение | Что показывает |
|---|---:|---|---|
| `probe.log` | 30.9 МиБ | `VODKA\logs\konchelga-probe.log`, проба **v0.35.0** `dedd6fe7…2594` | 3 attach-маркера, негейтованные `pf8`/`p7f` + `prov_ptr` + `st20`/`st28` + `d60..d62` в каждой строке leafwatch, `bitflip` (33 строки, 4 `bit10 0→1` — все control), каденс max 266/250/250 мс, 0 разрывов >400 мс |
| `hooks.log.gz` | 7.4 МиБ (126 МиБ исходник) | `VODKA\konchelga_runtime_hooks.log`, хуки **v0.10.0** `1ad9caca…793576` | gzip ради лимита GitHub 100 МиБ/файл; SHA исходника `b72eaf42…210f89c`, SHA `.gz` в `SHA256SUMS.txt`. 60/60 `# hook … status=ok(0)` (20/20 за запуск), включая `# hook 19 state_set`; evt `state_set`/`state_wr`/`bundle_dtor`/`kill` |
| `c208.log` | 92 КиБ | `VODKA\konchelga_c208_hook.log` | 3 запуска, class-208 без изменений |
| `vise.log` | 6.7 КиБ | `VODKA\vise.log` | `plugin directory load complete: loaded=2, failed=0` |
| `vicerpf_mods.log` | 87 КиБ | `VODKA\mods\vicerpf_mods.log` | загрузчик активен, слой 0.40.0 |
| `launcher.log` | 934 КиБ | `VODKA\logs\launcher.log` | 3 запуска, 3 штатных закрытия, аварий нет |

**Отличие от run50:** владелец сознательно не переключался на Flash FM; контроль валиден
по 2 PHONES. Проба v0.35.0 добавила негейтованные `pf8`/`p7f` (подтвердили errata run50:
бит `0x10` на нашем провайдере не поднимался, а на control сработал по коду `FUN_144de2a30`)
и поля A2 R1′ (`st20`/`st28`, `d60..d62`). `ring` (3b) не добавлен (`VOICE_CHAIN.md`).
Разбор — `radio81.json` + `ANALYSIS.md`.
