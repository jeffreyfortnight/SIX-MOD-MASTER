# Прогон 55 · ПРОТОКОЛ (сессия 108, READY · data-рычаг v0.41.0)

> **Статус (23.12.2026):** подготовлен сессией 108; игра **не запускалась**, `prepare --id 109`
> выполнен (READY). **Единственная переменная к run 54 — данные AWC (v0.41.0, D65):** оба
> трека перекодированы в Opus CBR 128k/20 мс (все пакеты 320 Б ≤ 640, гейт `FUN_144e64710`),
> AWC пересобраны, `BankSizes 0x4309e344` size/loaded `4325856 → 3379664`; `AWC_DEFECT.md`.
> Инструментация та же, что в run 54: проба **v0.40.0**, хуки **v0.12.0**, стейджинг
> **dbg-TL1-v0.41.0** (тот же dbg-TL1: наш TL `0x0F1BFFD1` count 2→1, ресурс music
> `395982c0…3e72` идентичен run 54). PLAN B отложен до прогона 100.

## 1. Что установлено

| Компонент | Значение |
|---|---|
| Мод | `Konchelga FM native demo` `0.41.0`, 21 файл; стейджинг **dbg-TL1-v0.41.0** (`work/session108/staging-dbg-TL1-v0.41.0`, собранный `audio.rpf a37cadbf66831ec29143f7d1e6f266801fc0c014cebf18e067b2a5800cb052de`) |
| Данные AWC (v0.41.0) | `budu_tvoim_pesikom.awc` 3 379 664 Б `965e0d93…2161a`, `rayskiye_tsvety.awc` 2 384 336 Б `a4c9e447…2751e`; в обоих 9818 / 6926 пакетов × 320 Б, **0 пакетов > 640**; `cid/ns/маркеры(21)/длительность (196341/138513 мс)` = v0.40.0; `evidence/AWC_DEFECT.md`, `evidence/run55/build-v0.41.0.json` |
| Хуки | **v0.12.0** `44783a5d…df3a` (22 read-only, без изменений с run 54), arity **22/22 PASS** |
| Проба | **v0.40.0** `c7b3ec42…44ef` (33/33 Rust, без изменений с run 54); `radio81.py` schema `run54-radio81/6` |
| Гейты | Python **156 OK / 4 skip**; `probe_offset_audit.py` → **PASS** (89/0); `prerun_verify.py --profile dbg-tl1` → **PASS** (22/22, `arity_errors=[]`); `vicerpf mod check` → 21 файл, 0 ошибок / 3 предупреждения; развёрнутые в `VODKA\mods\rpf\audio.rpf` байты обоих AWC сверены `vicerpf cat` → sha совпадают с ассетами (оба `true`); `session.py check` → **STATUS: OK** |

## 2. Что ожидать в логах (отличие от run 54)

- **`decseek`**: у наших декодеров `len_ok=1` (`seek0 ∈ 1..640`), `stop_branch=pass` (или
  `consume`/`space` — рабочие ветки), **строк `stop_branch=vta8_len` и `seek0>640` — 0**.
  `ring_fill` растёт и держится, `blk_cnt` доходит до `blk_lim` (≈254/блок) → `eof`/переключение
  блока. У стока — как раньше (`seek0 ∈ {0,320}`).
- **`cache`**: запись `song=4990` (`state=4`, `loaded=1`), `loadq` растёт по мере чтения блоков.
- **`handle` / `v_writer`** (A2 D66, без изменений): штатный путь — `v_writer r1_before=1→0`,
  `state 4→5`, провайдерские циклы; при рецидиве залипания — `r1_before=2`, `w=0x7fff` сентинель,
  `v=0`, `g1=0`, `state=4` навсегда (это A2, не A1).
- **Слух (главный критерий):** трек звучит до конца (196 с / 138 с) или, как минимум, дольше
  всех прошлых прогонов и без обрыва «навсегда» при живом `ring_fill`/`len_ok=1`.

## 3. Сценарий для владельца

1. Запустить игру через VODKA launcher как обычно, выбрать **POSHLAYA MOLLY**, слушать.
   **1–3 запуска**; в каждом: дождаться конца трека / тишины / перебивки, отметить по секундам
   что слышно (наш трек сколько секунд, была ли тишина и на какой секунде, перебивка, реклама),
   закрыть игру. Flash FM не обязателен (контроль — стоковые голоса в том же логе).
   dbg-TL1 намеренно убирает 2 PHONES из нашего TL — на станции звучат только наши треки.
2. После последнего закрытия: `session.py finish --closed --id 109`, затем разбор логов
   (`work/session109/logs/`) по таблице §5 и `radio81.py`.

## 4. Fail-fast после запуска 1 (агент, без новых запусков)

```powershell
Get-Item C:\unreal_project\VODKA\vise.log, C:\unreal_project\VODKA\konchelga_runtime_hooks.log,
  C:\unreal_project\VODKA\konchelga_c208_hook.log, C:\unreal_project\VODKA\logs\konchelga-probe.log |
  Select Name,LastWriteTime,Length
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern "version=0.40.0" | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tdecseek\t' | Select-Object -First 3
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\thandle\t' | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\logs\konchelga-probe.log -Pattern $'\tv_writer\t' | Select-Object -First 2
Select-String -Path C:\unreal_project\VODKA\konchelga_runtime_hooks.log -Pattern "hook 21 v_writer|v_writer=" | Select-Object -First 3
```

**Критерии PASS (все обязательны):** все 4 лога свежие; `vise.log` `loaded=2`; в `hooks.log`
22/22 `status=ok(0)` и `# konchelga runtime hooks v0.12.0`; `version=0.40.0`; есть `ring`
(`dec_ok=1`), `cache` (`song=4990`), `decseek` с `stop_branch=`/`ring_free=`, `handle` с `dev=`,
`v_writer`-строки есть; в `decseek` у наших декодеров есть строки с `len_ok=1` (иначе — стоп:
развёрнут не тот слой, сверить `audio.rpf sha=a37cadbf…` и `mod list` → `0.41.0`); крашей нет.

## 5. Решающая таблица run55

| Наблюдение (слух + логи) | Вывод |
|---|---|
| Трек(и) звучат до конца (≈196 с / ≈138 с) или переключаются на следующий блок/трек без «тишины навсегда»; `decseek`: `len_ok=1`, `stop_branch ∈ {pass, consume, space, eof}`, `vta8_len`=0; `ring_fill` растёт | **A1 исправлен data-рычагом v0.41.0 (D65 подтверждён)**: гейт размера пакета снят. Если при этом были полные треки — мод работает; если изредка тишина/залипание с `r1_before=2`/`w=0x7fff` — остаётся только A2 (D66) |
| Звук снова обрывается «навсегда», `decseek`: `stop_branch=vta8_len` (`seek0>640`, `len_ok=0`) | Противоречит байтам (в AWC 0 пакетов >640) → **инструментальный отказ / развёрнут старый слой**: сверить `audio.rpf sha` и извлечённые AWC; выводов о D65 нет |
| Тишина с 0-й секунды / короткий звук, но `decseek`: `len_ok=1`, `stop_branch=pass`, `ring_fill` растёт; `handle`: `r1_before=2`, `w=0x7fff`, `v=0`, `g1=0`, `state=4` | A1 снят (данные проходят), блокирует **A2 D66** (залипание хендла на только что освобождённом слоте) → отдельный RE `FUN_14007b2c0`/`FUN_14007b300` |
| `decseek`: `stop_branch=space` держится (`ring_fill` не падает, `ring_free<=3840`) | Новая стена после снятия A1: consume не забирает (`FUN_144e64b10`/`FUN_144e64570`) → RE consume-ветки |
| `decseek`: `stop_branch=gate_c0` (`blk_st=1`, `gate≠5`) | Результат XApu не приходит (`FUN_144eaa840`) → RE доставки результата |
| `decseek`: `stop_branch=gate_b8` / `blk_st ∉{0,1}` / `blk_st=1 & consume` | Соответственно: слот/гейт `FUN_144e64420` / активный блок не сбрасывается / consume без продвижения — RE ветки |
| `handle`/`v_writer`: `v_writer` строк для нашего `h` есть, `r1_before=1→0`, `state 4→5`, но звука нет | A2-гейт пройден, тишина при валидном помпе → RE удержания голоса/выхода (A2_VINIT) |
| Строк `decseek`/`handle` нет или `version≠0.40.0` | Инструментальный отказ → `INVALID`, переустановить слой/пробу |

Калибровка прежняя: `state 5 ≠ звук`; эталон — слышимый сток в том же прогоне; молчащий
контроль/сломанные хуки → `INVALID`.

## 6. Обратимость

- `session.py finish --closed --id 109`.
- Откат на v0.40.0 (VBR, без data-фикса): `session.py prepare --closed --id <NN> --staging
  work\session92\staging-v0.40.0 --probe work\probe\konchelga_probe_v0.40.0.dll`.
- Бэкапы бинарников: `work/session109/backup/` (проба `.disabled`, хуки, loader, vise);
  старые ассеты v0.40.0: `work/session108/backup_audio/`; чистый (не-dbg) стейджинг v0.41.0:
  `work/session108/staging-v0.41.0` (TL count 2, 2 PHONES как row 1).
