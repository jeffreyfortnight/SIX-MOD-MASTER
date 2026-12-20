# Прогон 25 — установка (сессия 67): данные v0.30.0 + хуки v0.5.5

- **v0.30.0** (`tools/build_v0300.py`, `evidence/build-v0300.json`): v0.28.0 + одна правка в
  `sounds_common` — `class-8 0x852BF263 +0x15..+0x18`: 198193 → **177968** (sref-строка стокового
  good_4_u). Фактически изменены 3 байта из 4 (`31 06 03 00` → `30 b7 02 00`, старший байт 0x00 общий).
  sounds `f550ba493440bedabf3cbbe45636bac7092f7cef24e1617f4917ee98c5d09434` (15 574 603 Б),
  music `64bafd6caa6b51b4b1be14790832ba988bb64a22655f385fc6cfab8d5b4f1b2e` (не менялась).
  Развёрнуто `mod install` (0.30.0, 20 файлов), развёрнутый sounds совпал со staging по SHA-256.
- **Хуки v0.5.5** (`162542004b64a3e712b15a7d28969b8f43520d4d86a5576a908a0b94952b2755`, 183 296 Б,
  MSVC `/W4 /WX` чисто): 16 хуков (те же RVA), в существующий detour12 (`kill 0x127320`) добавлены
  read-only строки `kill_fields` / `kill_hex` для reason 2/7 нашей станции и Flash FM (троттлинг:
  первые 24 записи, далее раз в 1 с) + проба реестра id (`0x764E3A0`/`0x4E66270`) для нашего id и
  стокового 97082. Новых хуков/проба не менялись. Бэкап v0.5.3 (`cc65a366…00f05`) —
  `work/session67/backup/konchelga_runtime_hooks-v0.5.3.asi`. Установлено в `VODKA\plugins`.
- **Гейт** (`prerun_verify.py --profile v30`): PASS — 16/16 prologue, `arity_errors=[]`, таблица
  `arity_callsites` (declared ≥ оценка по телу для всех 16; калибровка `0x245BA80 == 8`), цепочка
  `class8_sref_row=177968 → leaf 0x915cb173 → container 0x819ecf49 / wave 0x4fa36bb9`, TL rows
  `[98219→0x29c9079d, 9437→0x3fde28e0]`, RTT key `0x1b65`, FF×16 у обоих class-12.
- **Сток цел:** `tools/stock_integrity.py` PASS (sounds_changed `[]`, music_changed только class-14
  141→142 + 4 байта), `verify --deep` установленного `audio.rpf` — см. `verify-deep.txt`.
- Откат данных — `staging-v0.28.0` (v0.29.0 по-прежнему не ставим).
