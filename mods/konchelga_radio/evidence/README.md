# Evidence — отчёты, протоколы и артефакты прогонов

Здесь хранятся только итоговые артефакты: разборы (`ANALYSIS.md`), протоколы (`PROTOCOL.md`), сводки
(`summary.json`), отчёты сборок (`build-v*.json`), пост-установочные сверки, архивы логов
(`logs/*.log.gz` + `SHA256SUMS*.txt`) и тематические RE-разборы. Одноразовые скрипты и черновики в
`evidence/` не хранятся (правило проверяет `tools/repo_guard.py`). Сырые логи вне git — в `work/` до
гигиены. Снимок «сейчас» — [`../../../PROJECT_STATE.md`](../../../PROJECT_STATE.md), полная картина —
[`../../../docs/RADIO_FULL_PICTURE.md`](../../../docs/RADIO_FULL_PICTURE.md).

## Прогоны

Ранние прогоны (8–51) — история становления нативного пути: от первых запусков и class-15/alias
0.32.0 до таблицы контейнеров, `BankSizes` и первых данных о помпе и ветке `4→5`.

| Прогон | Итог | Артефакты |
|---|---|---|
| 8–18 | первые запуски, class-14/class-15, class-208, тишина/перебивки | `run8/setup`, `run9`–`run18` (`ANALYSIS.md`) |
| 19–27 | probe/хуки, регистрация, `2 PHONES`, alias 0.32.0 (run 27 — наш class-15 работает) | `run19`–`run27` (`ANALYSIS.md`, `PROTOCOL.md`) |
| 28–36 | runtime-карта `BankSizes`, таблица контейнеров, краш v0.36.0 (D45), `names: not_found` | `run28`–`run36`, `run35/CRASH.md`, `run36/CODEC.md`, `run36/TABLE1.md` |
| 37–43 | 4991-е имя контейнера, RTT-правка, `f88_fix`, тишина/фолбэк | `run37`–`run43` (`ANALYSIS.md`, `POSITION*.md`) |
| 44–46 | A1/A2, caller релиза (`0x18370`), `bundle_dtor` | `run44/ANALYSIS.md`, `run44/RE/`, `run46/ANALYSIS.md`, `run46/RE/` |
| 47–51 | бит 0x10, `s1`, помпа, A2 R1′ | `run47`–`run51` (`ANALYSIS.md`, `RE/`, `logs/`) |

| Прогон | Слой / инструментация | Итог | Артефакты |
|---|---|---|---|
| 52 | dbg-TL1, хуки v0.11.0, проба v0.36.0 | INVALID (D59/D60): `ring`=0, `gate_mgr=0` | [`run52/ANALYSIS.md`](run52/ANALYSIS.md), [`DBG_TL1.md`](run52/DBG_TL1.md), [`VOICE_BRIDGE_DESIGN.md`](run52/VOICE_BRIDGE_DESIGN.md), [`RE/`](run52/RE/) |
| 52 повтор | проба v0.37.0 | VALID: H-DECODE подтверждён | [`run52/ANALYSIS.md`](run52/ANALYSIS.md), [`run52/logs/`](run52/logs/) |
| 53 | проба v0.38.0 | INVALID (D61/D62) | [`run53/ANALYSIS.md`](run53/ANALYSIS.md), [`RE/`](run53/RE/) |
| 53 повтор | проба v0.39.0 | VALID: ветки A1 (a)/(b)/(c) опровергнуты | [`run53/ANALYSIS.md`](run53/ANALYSIS.md), [`run53/logs_repeat/`](run53/logs_repeat/) |
| 54 | проба v0.40.0, хуки v0.12.0 | CLOSED VALID: A1 = D65 (гейт 640 Б), A2 = D66 | [`run54/ANALYSIS.md`](run54/ANALYSIS.md), [`PROTOCOL.md`](run54/PROTOCOL.md), [`RE/`](run54/RE/), [`logs/`](run54/logs/) |
| 55 | dbg-TL1-v0.41.0 (D67) | CLOSED VALID: трек доигран до конца 196.341 с | [`run55/ANALYSIS.md`](run55/ANALYSIS.md), [`RUN55_OBSERVATION.md`](run55/RUN55_OBSERVATION.md), [`build-v0.41.0.json`](run55/build-v0.41.0.json), [`logs/`](run55/logs/) |
| 56 | v0.42.0 | CLOSED: budu полностью на 256k; news в эфире; rayskiye вне банка | [`run56/ANALYSIS.md`](run56/ANALYSIS.md), [`build-v0.42.0.json`](run56/build-v0.42.0.json), [`logs/`](run56/logs/) |
| 57 | v0.43.0 | CLOSED VALID: громкость = сток, программа 100 % music (D70), 4 полных круга budu; D72/D73 найдены | [`run57/ANALYSIS.md`](run57/ANALYSIS.md), [`RE/BREAKS_TYPE3.md`](run57/RE/BREAKS_TYPE3.md), [`summary.json`](run57/summary.json), [`logs/`](run57/logs/) |
| 58 | v0.44.0 | CLOSED VALID: корни D72/D73/D26 доказаны | [`run58/ANALYSIS.md`](run58/ANALYSIS.md), [`RUN58_OBSERVATION.md`](run58/RUN58_OBSERVATION.md), [`summary.json`](run58/summary.json), [`logs/`](run58/logs/) |
| 59 | v0.45.0 | CLOSED VALID: D72/D73/D26 подтверждены вживую; открыты O1–O3 | [`run59/ANALYSIS.md`](run59/ANALYSIS.md), [`PROTOCOL.md`](run59/PROTOCOL.md), [`summary.json`](run59/summary.json), [`build-v0.45.0.json`](run59/build-v0.45.0.json), [`post-install-verify.json`](run59/post-install-verify.json) |
| 60 | v0.46.0 (3 трека, `flags_byte=3`) | CLOSED VALID: все 3 трека, цикл без `track_select`, O1 закрыт; стартовый дубль разобран | [`run60/ANALYSIS.md`](run60/ANALYSIS.md), [`PROTOCOL.md`](run60/PROTOCOL.md), [`summary.json`](run60/summary.json), [`build-v0.46.0.json`](run60/build-v0.46.0.json), [`logs/`](run60/logs/) |
| 61 | v0.47.0 (+ MOBLAND) | CLOSED VALID с оговорками: колесо 26/26, PM до EOF; гонка предвыбора жива, цикл MOBLAND вне фильтров | [`run61/ANALYSIS.md`](run61/ANALYSIS.md), [`PROTOCOL.md`](run61/PROTOCOL.md), [`summary.json`](run61/summary.json), [`build-v0.47.0.json`](run61/build-v0.47.0.json), [`audio_prep.json`](run61/audio_prep.json), [`logs/`](run61/logs/) |
| 62 | хуки v0.13.0, проба v0.42.0 | CLOSED VALID: причина дублей доказана (10 из 16), лечение v0.14.0 подготовлено | [`run62/ANALYSIS.md`](run62/ANALYSIS.md), [`PROTOCOL.md`](run62/PROTOCOL.md), [`summary.json`](run62/summary.json) |
| 63 | хуки v0.14.0, слой v0.47.0 | **CLOSED VALID: дубли побеждены** (11/11 `fix_commit`, дублей 0, D81 закрыт) | [`run63/ANALYSIS.md`](run63/ANALYSIS.md), [`PROTOCOL.md`](run63/PROTOCOL.md), [`summary.json`](run63/summary.json) |

## Тематические разборы

- [`AWC_DEFECT.md`](AWC_DEFECT.md) — дефект фрейминга AWC (D65/D67): код гейта `FUN_144e64710`, байтовая
  таблица пакетов, исправление Opus CBR; [`AWC_AUDIT.md`](AWC_AUDIT.md) — аудит AWC.
- [`STATE_MACHINE_RE.md`](STATE_MACHINE_RE.md) — state-машина деки/провайдера.
- Сессии 42–68 (ранний RE): [`SESSION42_RESEARCH.md`](SESSION42_RESEARCH.md),
  [`SESSION50_STATIC_RE.md`](SESSION50_STATIC_RE.md), [`SESSION54_STATIC_NOTES.md`](SESSION54_STATIC_NOTES.md),
  [`SESSION59_BANK_CHAIN.md`](SESSION59_BANK_CHAIN.md), [`SESSION60_PROVIDER_RE.md`](SESSION60_PROVIDER_RE.md),
  [`SESSION60_TYPE2_RE.md`](SESSION60_TYPE2_RE.md), [`SESSION62_CHAIN_DIFF.md`](SESSION62_CHAIN_DIFF.md),
  [`SESSION64_CHAIN_FULL.md`](SESSION64_CHAIN_FULL.md),
  [`SESSION66_CHAIN_DIFF_GOOD4U.md`](SESSION66_CHAIN_DIFF_GOOD4U.md),
  [`SESSION66_CHAIN_FULL.md`](SESSION66_CHAIN_FULL.md),
  [`SESSION66_MUSIC_HEALTH.md`](SESSION66_MUSIC_HEALTH.md), [`SESSION66_STREAM_RE.md`](SESSION66_STREAM_RE.md),
  [`SESSION67_ID_VALIDATION.md`](SESSION67_ID_VALIDATION.md), [`SESSION67_ROWID_RE.md`](SESSION67_ROWID_RE.md),
  [`SESSION68_CLASS8_IDENTITY.md`](SESSION68_CLASS8_IDENTITY.md),
  [`SESSION68_COMPANIONS.md`](SESSION68_COMPANIONS.md), [`SESSION68_PROVIDER_RE.md`](SESSION68_PROVIDER_RE.md).
- RE-скрипты Ghidra: [`run57/RE/ghidra_scripts/`](run57/RE/ghidra_scripts/),
  [`re_session116/`](re_session116/) (RE O1, сессия 116); разборы в `run44/RE/`, `run46/RE/`, `run49/RE/`,
  `run50/RE/`, `run51/RE/`, `run52/RE/`, `run53/RE/`, `run54/RE/`.

## JSON-артефакты

- Отчёты сборок: `build-v0250.json` … `build-v0380.json`, [`run55/build-v0.41.0.json`](run55/build-v0.41.0.json),
  [`run56/build-v0.42.0.json`](run56/build-v0.42.0.json), [`run57/build-v0.43.0.json`](run57/build-v0.43.0.json),
  [`run58/build-v0.44.0.json`](run58/build-v0.44.0.json), [`run59/build-v0.45.0.json`](run59/build-v0.45.0.json),
  [`run60/build-v0.46.0.json`](run60/build-v0.46.0.json), [`run61/build-v0.47.0.json`](run61/build-v0.47.0.json).
- Сводки/сверки: `run59`–`run63` `summary.json`, `post-install-verify.json` (run 59–61),
  [`run61/audio_prep.json`](run61/audio_prep.json) (provenance аудио MOBLAND).
- Аудиты и инвентарь: `awc-audit.json`, `bank-chain-audit.json`, `bank-group-test.json`,
  `census-v0330.json`, `chain-audit-v0280.json`, `class17-wave-def-reverse.json`, `companions.json`,
  `hook-arity-callsites.json`, `music-health-summary.json`, `ours-chain.json`, `playlist-population-re.json`,
  `registry-decode.json`, `schedule-linkage.json`, `sref-name-hash-convention.json`, `sref-range-check.json`,
  `state5-observations.json`, `station-graph-compare.json`, `stock-chain-9437.json`,
  `stock-chain-good4u.json`, `stock-integrity*.json`, `substitution-result.json`,
  `substitution-tracks.json`, `track-meta-report.json`.
- Ранние результаты прогонов: `run4-analysis.json`, `run5-result.json` … `run26-result.json`,
  `run8-analysis.json`, `run9-result.json`.
