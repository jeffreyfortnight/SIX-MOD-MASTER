# Ghidra-скрипты RE сессии 111/112 (`sounds_common` load/reloc/store и class-8 цепочка)

Это собственные Java-скрипты `DecompileV043*.java`, которыми сессии 111 и 112 снимали декомпиляцию
и xref'ы из `game_scarlett_master.exe` (GTA VI Xbox 1.0.2.1, ImageBase `0x140000000`) при анализе
пропущенных релокаций `ext_rel` (**D72**, см. [`../../ANALYSIS.md`](../../ANALYSIS.md) §4) и путей
провайдера. Сохранены в git, потому что рабочие копии жили в `work/session111/re/` (удалено гигиеной
в сессии 112). Все пути вывода в скриптах уже переписаны на `work/re/scripts/out/`
(скрипты создают каталог сами через `mkdirs()` — см. ниже).

- `DecompileV043.java` — карта регистрации/таблиц и первичный поиск точек загрузки `sounds_common`.
- `DecompileV043b.java` — широкий срез ссылок на store/relocation-функции (даёт ~25 МБ текста, нужен
  только как сырой поисковый дамп).
- `DecompileV043c.java` — `0x133ab80`, `0x14d8a40`, `0x133af30`, `0x1dff140` (карта хэшей/индексы таблиц).
- `DecompileV043d.java` — vtable вокруг `0xAC6DBF8` и окрестные методы.
- `DecompileV043e.java` — `0x4dd3330`, `0x4dd3550`, `0x4dd3360`, `0x5103030`, `0x133add0`, `0x1cba40`
  (resolve ссылок `sref` и class-id диспетчер).
- `DecompileV043f.java` — `0x133b280`, `0x1cbb70`, `0x1cbc20`, `0x1cb910`, `0x4dd3390`, `0x4e66290`,
  `0x1cb420`, `0x1cb3e0` (обход class-31 `0x1CBC20`, store lookup).
- `DecompileV043g.java` — главный набор для **D72**: `0x43d3210` (load-time relocation pass),
  `0x4e66270`/`0x4e662d0` (bounds check store/row: `id >= count` → fail), `0x149e6e0`/`0x149e750`/
  `0x149e820` (store handle / row resolution), `0x245ba80` (provider create → code 2),
  `0x4ed6990`/`0x4ed7230` и др.
- `DecompileV043h.java` — `0x4dd3460` (диспетчер по class-id, в т.ч. class `0x16` = 22 для `type=3`
  перебивок D73), `0x5171*` таблицы маппинга классов.

## Запуск headless (актуально после очистки `work/jdk` в сессии 112)

В этой среде системная переменная `JAVA_HOME` указывает на несуществующий каталог
(`C:\Program Files\Java\jdk-25.0.2`), а копия JDK в `work/jdk` удалена гигиеной. Внешний JDK 25
стоит в `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2`, Ghidra 12.2 — в
`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`. Перед запуском создать каталог вывода и явно задать
`JAVA_HOME` для процесса:

```powershell
New-Item -ItemType Directory -Force "C:\unreal_project\SIX MOD MASTER\work\re\scripts\out" | Out-Null
$env:JAVA_HOME = "C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2"
& "C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC\support\analyzeHeadless.bat" `
  "C:\unreal_project\SIX MOD MASTER\work\re\ghidra_projects" game87 `
  -process game_scarlett_master.exe -readOnly `
  -scriptPath "C:\unreal_project\SIX MOD MASTER\mods\konchelga_radio\evidence\run57\RE\ghidra_scripts" `
  -postScript DecompileV043g.java -noanalysis
```

Копия скриптов с теми же путями также лежит в `work/re/scripts/session111_v043/` (внутри сохранённого
`work/re`).

**Важно про `game87.rep`:** в `idata/00/~00000000.db/` лежат два буферных поколения `db.110.gbf` и
`db.111.gbf` (по ~1.72 ГиБ). Это поколения одного buffer-файла базы Ghidra — **`db.110.gbf` вручную
не удалять** (риск повредить проект); headless-запуски `-readOnly` проходят штатно.
