import { createContext, useContext, useMemo, type ReactNode } from "react";

export type Lang = "ru" | "en";

const ru = {
  // common
  "common.close": "Закрыть",
  "common.save": "Сохранить",
  "common.delete": "Удалить",
  "common.undo": "Вернуть",
  "common.unknownArtist": "Неизвестный исполнитель",
  "common.play": "Слушать",
  "common.pause": "Пауза",
  "common.yes": "да",
  "common.no": "нет",

  // header / tabs
  "tab.editor": "Редактор",
  "tab.stations": "Мои радиостанции",
  "tab.release": "Release",
  "head.help": "Справка",
  "head.settings": "Настройки",
  "head.newStation": "Новая станция",

  // app status / toasts
  "app.saved": "Сохранено",
  "app.saving": "Сохранение…",
  "app.notSaved": "Не сохранено",
  "app.noLocal": "Нет доступа к локальным данным",
  "app.writeError": "Ошибка записи. Проверьте место на диске.",
  "app.zipRestored": "Станция восстановлена как новая",
  "app.zipFailed": "Не удалось открыть ZIP. Выберите архив SIX Radio Editor.",
  "app.coverBusy": "Обработка обложки…",
  "app.coverBad": "Выберите корректную картинку PNG, JPG или WebP",
  "app.iconUrlDesktopOnly": "Загрузка иконки по ссылке доступна только в приложении",
  "app.iconUrlFailed": "Не удалось загрузить картинку",
  "app.iconUpdated": "Иконка обновлена (PNG 768×768)",
  "app.importing": "Импорт {i} / {n}",
  "app.added": "Добавлено: {n}",
  "app.addedSkipped":
    "Добавлено: {ok} · пропущено повторов или неподдерживаемых файлов: {bad}",
  "app.trackDeleted": "Трек удалён из плейлиста",
  "app.copySuffix": "копия",
  "app.lastStationHint":
    "Для удаления последней станции сначала создайте новую.",
  "app.zipBusy": "Открытие архива…",
  "app.bgBad": "Выберите корректную картинку PNG, JPG или WebP",
  "app.bgSaveError":
    "Не удалось сохранить фон: изображение слишком большое для локального хранилища",

  // editor hero
  "hero.eyebrow": "РАДИОСТАНЦИЯ",
  "hero.coverHint": "Выбрать или перетащить обложку",
  "hero.addIcon": "Добавить иконку",
  "hero.rename": "Переименовать станцию",
  "hero.more": "Действия со станцией",
  "hero.build": "Собрать мод",

  // onboarding (no stations yet)
  "onboard.title": "Пока нет радиостанций",
  "onboard.text":
    "Создайте станцию, добавьте иконку и музыку, расставьте треки в нужном порядке — затем нажмите «Собрать мод».",

  // playlist
  "playlist.title": "Плейлист",
  "playlist.savedHint": "Локальное автосохранение",
  "playlist.search": "Поиск треков",
  "playlist.sort": "Сортировка",
  "playlist.dropPre": "Перетащите музыку сюда или",
  "playlist.dropChoose": "выберите файлы",
  "playlist.emptyNoMatch": "Нет совпадений",
  "playlist.emptyNoTracks": "Пока нет треков",
  "playlist.trackMenu": "Действия с треком",
  "playlist.delHint": "удалить выделенный трек",
  "playlist.rowHint":
    "Клик — выделить · Del — удалить · двойной клик — воспроизвести",

  // modal titles
  "dlg.newStation": "Новая станция",
  "dlg.renameStation": "Название станции",
  "dlg.track": "Трек",
  "dlg.station": "Станция",
  "dlg.sort": "Сортировка",
  "dlg.settings": "Настройки",
  "dlg.help": "Справка",
  "dlg.deleteTrack": "Удалить трек?",
  "dlg.deleteStation": "Удалить станцию?",
  "dlg.locales": "Названия и громкость",
  "dlg.iconUrl": "Иконка по ссылке",
  "dlg.baseStation": "Стоковая станция игры",
  "dlg.import": "Импорт станций из сборки",

  // name / track form
  "form.name": "Название",
  "form.nameNew": "Например, Neon FM",
  "form.nameEdit": "Название",
  "form.artist": "Исполнитель",
  "form.createStation": "Создать станцию",

  // track menu
  "track.up": "Выше",
  "track.down": "Ниже",
  "track.remove": "Удалить из плейлиста",

  // locales & loudness
  "locales.intro":
    "Необязательные названия станции «{name}» для каждой локали игры. Пустые поля — берётся основное название. Локалей: 13.",
  "locales.keepOriginal": "Сохранять исходную громкость",
  "locales.keepWarn":
    "Нормализация к −10.3 LUFS отключена: треки этой станции могут быть тише или громче стоковых станций и превышать −1 dBTP.",
  "locales.saved": "Названия и громкость сохранены",
  "loc.american": "Английский (США)",
  "loc.brazilian": "Португальский (Бразилия)",
  "loc.chinesesimp": "Китайский (упр.)",
  "loc.chinesetrad": "Китайский (трад.)",
  "loc.french": "Французский",
  "loc.german": "Немецкий",
  "loc.italian": "Итальянский",
  "loc.japanese": "Японский",
  "loc.korean": "Корейский",
  "loc.mexican": "Испанский (Мексика)",
  "loc.polish": "Польский",
  "loc.russian": "Русский",
  "loc.spanish": "Испанский",

  // icon from URL
  "icon.urlLabel": "Ссылка на изображение (http/https)",
  "icon.urlHint":
    "Картинка загружается приложением (приватные адреса отклоняются) и обрезается до PNG 768×768.",
  "icon.load": "Загрузить иконку",
  "icon.loading": "Загрузка…",

  // station menu
  "station.rename": "Переименовать",
  "station.changeIcon": "Сменить иконку",
  "station.iconUrl": "Иконка по ссылке",
  "station.locales": "Названия и громкость",
  "station.duplicate": "Создать копию",
  "station.delete": "Удалить станцию",

  // delete confirmation
  "del.text":
    "Это действие нельзя отменить. Файлы на диске останутся без изменений.",
  "del.trackText":
    "Трек будет удалён из плейлиста. Файлы на диске останутся без изменений.",
  "del.stationText":
    "Станция будет удалена из редактора. Файлы на диске останутся без изменений.",

  // sort
  "sort.title": "По названию",
  "sort.artist": "По исполнителю",
  "sort.duration": "По длительности",

  // settings
  "set.motion": "Анимация интерфейса",
  "set.lang": "Язык интерфейса",
  "set.bg": "Фон редактора",
  "set.bgHint":
    "Своя картинка вместо стандартного градиента (PNG, JPG или WebP). Хранится только на этом устройстве.",
  "set.bgAdd": "Добавить фон",
  "set.bgChange": "Сменить фон",
  "set.bgRemove": "Убрать фон",
  "set.text":
    "Автосохранение включено. Станции и настройки хранятся локально на этом устройстве. Резервная копия станции — «Открыть ZIP» в разделе «Мои радиостанции».",
  "set.version": "SIX RADIO EDITOR · 0.2.0",

  // help
  "help.p1":
    "Создайте станцию и нажмите на квадрат слева, чтобы выбрать иконку (PNG, JPG или WebP) — она обрежется до PNG 768×768.",
  "help.p2":
    "Добавьте музыку перетаскиванием или через область загрузки. Порядок треков меняется перетаскиванием, названия и исполнители — через «···». Клик по строке выделяет трек, Del удаляет выделенный трек из плейлиста, Esc снимает выделение; воспроизведение — кнопкой ▶ или двойным кликом.",
  "help.p3":
    "Пробел — пауза или воспроизведение. «Собрать мод» открывает вкладку Release: отметьте станции для сборки, соберите слой, проверьте и установите в игру.",

  // library («Мои радиостанции»)
  "lib.openZip": "Открыть ZIP",
  "lib.import": "Импортировать станции…",
  "lib.importedBadge": "импорт",
  "lib.sectionMine": "Станции проекта",
  "lib.sectionBase": "Стоковые станции GTA VI · база v{version}",
  "lib.sectionBaseNoVersion": "Стоковые станции GTA VI",
  "lib.buildCount": "В сборке: {on} из {total}",
  "lib.moveUp": "Выше — раньше на колесе",
  "lib.moveDown": "Ниже — позже на колесе",
  "lib.empty":
    "Пока нет своих радиостанций. Создайте первую или импортируйте готовую сборку — станции появятся здесь.",
  "lib.baseNote":
    "24 стоковые станции игры (база v{version}). Они всегда в игре и в мод не входят: редактор собирает слой из отмеченных станций проекта поверх чистого стока.",
  "lib.baseBadge": "сток",
  "lib.inBuild": "В сборке",
  "lib.notInBuild": "Не в сборке",
  "lib.toggleOn": "Добавить станцию в сборку",
  "lib.toggleOff": "Убрать станцию из сборки",
  "lib.edit": "Редактировать",
  "lib.editHint": "Открыть станцию в редакторе",
  "lib.baseUnavailable": "Не удалось прочитать данные базового слоя: {error}",
  "lib.baseNoBridge":
    "Данные базового слоя доступны только в приложении SIX Radio Editor.",
  "lib.loading": "Загрузка данных базового слоя…",

  // base station details
  "base.hash": "Хэш станции",
  "base.label": "Метка",
  "base.wheel": "Позиция на колесе",
  "base.track": "Трек",
  "base.artist": "Исполнитель",
  "base.duration": "Длительность",
  "base.note":
    "«{name}» — стоковая станция GTA VI (база v{version}). Она всегда есть в игре и в мод не входит; её плейлист и позиция на колесе заданы игрой и не редактируются.",
  "base.noTracks":
    "Стоковая станция игры: треки, плейлист и позиция на колесе заданы игрой и не редактируются.",
  "base.ok": "Понятно",

  // import («Импортировать станции…»)
  "imp.hint":
    "Найти пользовательские станции в установленных сборках и папках на этом компьютере",
  "imp.intro":
    "Выберите локальную сборку или папку слоя. Редактор найдёт в ней пользовательские станции (не стоковые), добавит их в проект как обычные станции, а готовые AWC скопирует в своё локальное хранилище — без перекодирования и без загрузки из интернета.",
  "imp.scanning": "Поиск локальных сборок…",
  "imp.none":
    "Подходящих сборок не нашлось. Нажмите «Указать папку…» и выберите папку слоя или пакета (с music_common в audio.rpf).",
  "imp.kind.vodka_package": "пакет VODKA",
  "imp.kind.staging_build": "сборка редактора",
  "imp.kind.backup": "резервная копия",
  "imp.kind.manual": "выбранная папка",
  "imp.pickFolder": "Указать папку…",
  "imp.rescan": "Обновить список",
  "imp.import": "Импортировать в проект",
  "imp.importing": "Импорт станций…",
  "imp.done": "Импортировано станций: {stations}, треков: {tracks}",
  "imp.summary":
    "Найдено станций: {stations}, треков: {tracks}, пропущено станций: {skipped}",
  "imp.noneFound":
    "В этой папке не нашлось пользовательских станций с пригодными AWC.",
  "imp.noBridge": "Импорт доступен только в приложении SIX Radio Editor.",

  // player
  "player.noTrack": "Нет треков",
  "player.addMusic": "Добавьте музыку",
  "player.error": "Ошибка воспроизведения",
  "player.shuffle": "Случайный порядок",
  "player.prev": "Предыдущий",
  "player.play": "Воспроизвести",
  "player.pause": "Пауза",
  "player.next": "Следующий",
  "player.repeat": "Повтор трека",
  "player.unmute": "Включить звук",
  "player.mute": "Без звука",
  "player.position": "Позиция",
  "player.volume": "Громкость",

  // studio.projectBundle errors + progress
  "pb.empty": "Добавьте хотя бы одну станцию",
  "pb.nameEmpty": "Станция {i}: не указано название",
  "pb.noCover": "{name}: добавьте иконку станции",
  "pb.noTracks": "{name}: добавьте хотя бы один трек",
  "pb.tooMany": "{name}: больше 5000 треков не поддерживается",
  "pb.trackFormat": "{name}: неподдерживаемый формат трека {i}",
  "pb.trackTitle": "{name}: у трека {i} нет названия",
  "pb.trackArtist": "{name}: у трека {i} нет исполнителя",
  "pb.trackDuration": "{name}: у трека {i} нет длительности",
  "pb.packingStation": "Упаковка станции {i}/{n}: {name} ({tracks})",
  "pb.packingProject": "Упаковка проекта: {p}%",

  // Release tab
  "rel.refresh": "Обновить цель",
  "rel.noBridgeTitle": "Приложение не запущено как окно Windows",
  "rel.noBridgeText":
    "Откройте SIX Radio Editor через EXE, чтобы собирать и устанавливать слой. В браузере доступен только предпросмотр.",
  "rel.target": "Цель",
  "rel.targetVodka": "VODKA (mods/rpf)",
  "rel.targetCustom": "Своя папка",
  "rel.customDir": "Папка mods (другой лаунчер или изолированная тестовая папка)",
  "rel.installed": "Установлено",
  "rel.rollbackAvail": "Откат доступен",
  "rel.gameRunning": "Игра запущена",
  "rel.baseStaging": "Базовый слой",
  "rel.tools": "Инструменты",
  "rel.python": "Python",
  "rel.notFound": "не найдено",
  "rel.noPkg": "пакет konchelga не установлен",
  "rel.notAvail": "недоступно: {err}",
  "rel.project": "Проект",
  "rel.baseStations": "В игре всегда (сток GTA VI)",
  "rel.baseLine": "{n} стоковых станций (база v{version}) — в мод не входят",
  "rel.newStations": "Станции проекта",
  "rel.noPick":
    "Ни одна станция не отмечена — отметьте хотя бы одну: сборка без станций не делается.",
  "rel.missingCover": "нет иконки",
  "rel.missingTracks": "нет треков",
  "rel.badNameEmpty": "нет названия",
  "rel.badNameBase": "имя занято станцией базового слоя — выберите другое",
  "rel.keepOriginal":
    "Сохранять исходную громкость для всех станций (без нормализации −10.3 LUFS)",
  "rel.keepOriginalWarn":
    "Исходная громкость сохранена: треки могут быть тише или громче стоковых станций и превышать −1 dBTP.",
  "rel.pins": "Сохранять trackid из прошлой проверки или сборки (пины)",
  "rel.pinsNone": " — сначала выполните «Проверить» или «Собрать»",
  "rel.version": "Версия слоя (необязательно, например 0.48.1)",
  "rel.versionPh": "авто",
  "rel.orderHint":
    "Слой собирается заново на чистом стоке: база {base} + отмеченные станции в порядке списка «Мои радиостанции». Порядок задаёт позицию на радиоколесе; снятые с сборки и удалённые станции в слой не попадут.",
  "rel.totalWarn":
    "В игре будет {total} станций ({base} стоковых + {added} из проекта). Колесо проверено до {proven} станций — новые могут не появиться в радиоколесе.",
  "rel.actions": "Действия",
  "rel.closed": "Игра и лаунчер закрыты (нужно для установки и отката)",
  "rel.check": "Проверить (план)",
  "rel.build": "Собрать слой",
  "rel.verify": "Проверить установленное",
  "rel.install": "Установить в цель",
  "rel.rollback": "Откатить",
  "rel.cancel": "Отменить задачу",
  "rel.working": "выполняется…",
  "rel.result": "Результат: {op} — {status}",
  "rel.ok": "УСПЕХ",
  "rel.failed": "ОШИБКА",
  "rel.planHash": "хэш {hash} · колесо {wheel} · TL {tl} · {loud}",
  "rel.normalize": "нормализация −10.3 LUFS",
  "rel.originalShort": "исходная громкость",
  "rel.localesShort": "{n}/13 локалей",
  "rel.colNum": "№",
  "rel.colTitle": "Название",
  "rel.colArtist": "Исполнитель",
  "rel.rawJson": "Полный JSON-отчёт",
  "rel.moreTarget": "Расположение и инструменты",
  "rel.buildOptions": "Параметры сборки",
  "rel.readyInstall": "Слой готов — можно установить в цель",
  "rel.moreActions": "Проверка и откат",
  "rel.details": "Подробности отчёта",
  "rel.log": "Журнал",
  "rel.logEmpty": "Журнал пуст. Здесь появятся события сборки и установки.",
  "rel.jobFrom": "job {id} (сборка из этой сессии редактора)",
  "rel.op.plan": "проверка",
  "rel.op.build": "сборка",
  "rel.op.verify": "проверка установленного",
  "rel.op.install": "установка",
  "rel.op.rollback": "откат",
  "rel.stepPackStation": "Упаковка станции {i}/{n}: {name} ({tracks})",
  "rel.stepPackProject": "Упаковка проекта: {p}%",
  "rel.stepPlan": "Проверка исходников и планирование (только чтение)…",
  "rel.stepBuild":
    "Сборка слоя (кодирование, метаданные, иконка, проверки)…",
  "rel.stepVerify": "Сверка установленного архива со сборкой…",
  "rel.stepInstall":
    "Установка слоя в цель (vicerpf + контрольное чтение)…",
  "rel.stepRollback": "Восстановление прошлого пакета / удаление слоя…",
  "rel.errVersion": "версия должна быть вида X.Y.Z (например, 0.48.1)",
  "rel.needBuild": "Сначала соберите слой",
  "rel.needClosedInstall": "Отметьте «Игра и лаунчер закрыты» перед установкой",
  "rel.needClosedRollback": "Отметьте «Игра и лаунчер закрыты» перед откатом",
  "rel.planOk": "План готов: {stations}, {tracks}",
  "rel.buildOk": "Слой собран: {version} (готов к установке)",
  "rel.buildGates": "Сборка не прошла проверки",
  "rel.verifyOk": "Установленный архив совпадает со сборкой (ALL_PASS)",
  "rel.verifyFail": "Проверка не прошла",
  "rel.installOk": "Установлено {version} (контрольное чтение ALL_PASS)",
  "rel.installBad": "Установка не прошла контрольное чтение",
  "rel.rollbackOk": "Откат выполнен",
  "rel.rollbackBad": "Откат не выполнен",
  "rel.cancelReq": "отмена запрошена: процессов {n}",
  "rel.statusError": "ошибка состояния: {err}",
  "rel.eventStart": ">> {op}: запуск (job {id})",
  "rel.eventEnd": "{res} {op}: завершено (job {id}, код {code})",
  "rel.opFail": "{op}: не удалось — {err}",
  "rel.issue.wheel_capacity_unproven":
    "Пользовательских станций после сборки больше, чем проверено в игре: колесо проверено до 26 станций всего (24 стоковых + 2 базовых). Новые станции сверх этого могут не появиться в радиоколесе.",
  "rel.issue.original_loudness":
    "Исходная громкость: нормализация −10.3 LUFS отключена — треки могут быть тише или громче стока и превышать −1 dBTP.",
  "rel.issue.station_slug_dedup":
    "Две станции проекта с одинаковым именем — вторая получит внутренний суффикс _2.",
  "rel.issue.station_taken":
    "Конфликт с базовым слоем: станция с таким именем уже есть в игре. Переименуйте станцию.",
  "rel.issue.station_hash_taken":
    "Конфликт с базовым слоем: хэш станции уже занят. Переименуйте станцию.",
  "rel.issue.class14_limit": "Превышен предел числа станций class-14 (255).",
  "rel.issue.project_empty": "В проекте нет станций.",
  "rel.issue.project_dup_station_id":
    "В проекте дважды встречается один и тот же внутренний id станции.",
  "rel.issue.trackid_pin_taken":
    "Сохранённый trackid уже занят в базовом слое — снимите галочку «Сохранять trackid» или соберите без пинов.",

  // Release: empty project / settings entry / first-run setup (folders connection)
  "rel.noStations":
    "В проекте пока нет радиостанций. Создайте станцию в «Редакторе» или импортируйте готовую сборку в «Моих радиостанциях» — они появятся здесь.",
  "set.setup": "Папки и подключение",
  "set.setupHint": "VODKA, папка игры, Python, ffmpeg, список имён",
  "set.setupButton": "Изменить…",
  "setup.eyebrow": "ПЕРВЫЙ ЗАПУСК",
  "setup.eyebrowEdit": "ПОДКЛЮЧЕНИЕ",
  "setup.title": "CONNECT SIX RADIO EDITOR",
  "setup.titleEdit": "Папки и подключение",
  "setup.lead":
    "Все инструменты сборки (vicerpf, базовый слой, скрипты) уже внутри папки SIX RADIO EDITOR — подключать репозиторий не нужно. Ниже программа сама ищет VODKA, игру, Python, ffmpeg и список имён. Если чего-то нет — рядом кнопка установки в один клик.",
  "setup.vodka.title": "Папка VODKA",
  "setup.vodka.hint":
    "Папка лаунчера VODKA (можно указать и папку mods внутри неё — программа поймёт сама). Мод ставится в VODKA\\mods.",
  "setup.vodka.ph": "Папка VODKA (например C:\\unreal_project\\VODKA)",
  "setup.game.title": "Папка игры",
  "setup.game.hint":
    "Папка с game_scarlett_master.exe (или полный путь к этому exe). Редактор только читает её и никогда туда не пишет.",
  "setup.game.ph": "Папка с game_scarlett_master.exe",
  "setup.python.title": "Python 3.10+ и Pillow",
  "setup.python.hint":
    "Определяется автоматически (и проверяется библиотека Pillow). Пустое поле = автоопределение. Если Python нет — установится в папку данных программы, другие версии Python не затрагиваются.",
  "setup.python.ph": "Автоопределение (или путь к python.exe)",
  "setup.ffmpeg.title": "ffmpeg и ffprobe",
  "setup.ffmpeg.hint":
    "Определяются автоматически (PATH, C:\\ffmpeg\\bin, папка программы). Пустое поле = автоопределение. Если нет — скачаются и распакуются в папку данных программы в один клик.",
  "setup.ffmpeg.ph": "Автоопределение (например C:\\ffmpeg\\bin)",
  "setup.names.title": "Список имён vicerpf (names.txt)",
  "setup.names.hint":
    "Нужен для чтения метаданных радио. Обычно уже есть в %LOCALAPPDATA%\\vicerpf\\names.txt. Пустое поле = автоопределение; если нет — создаётся кнопкой по файлам игры один раз.",
  "setup.names.ph": "Автоопределение (names.txt)",
  "setup.browse": "Обзор…",
  "setup.installPython": "Установить Python",
  "setup.installPillow": "Установить Pillow",
  "setup.installFfmpeg": "Установить ffmpeg",
  "setup.createNames": "Создать список имён",
  "setup.installLoader": "Установить загрузчик",
  "setup.detect": "Найти автоматически",
  "setup.save": "Проверить и сохранить",
  "setup.saving": "Сохранение…",
  "setup.loading": "Ищем компоненты…",
  "setup.continue": "Продолжить",
  "setup.continueHint": "Позже подключение можно открыть в Настройках → Подключение.",
  "setup.back": "Назад",
  "setup.savedIncomplete":
    "Настройки сохранены, но часть пунктов ещё не подключена — смотрите строки выше. В редактор можно войти кнопкой «Продолжить».",
  "setup.savedOk": "Подключение готово — можно собирать мод",
  "setup.ready": "Всё подключено — можно собирать мод.",
  "setup.config": "Файл настроек: {file}",
  "setup.configError": "Файл настроек не прочитан: {err}",
  "setup.detected": "Найдено автоматически: {list}",
  "setup.nothingDetected": "Автоматически пока ничего не найдено — укажите вручную или установите кнопками.",
  "setup.bundledOk":
    "Встроено в программу: сборщик, чистый сток GTA VI (24 станции), vicerpf v0.13.0",
  "setup.bundledBad": "Повреждена папка программы — отсутствуют встроенные файлы: {item}. Распакуйте архив целиком.",
  "setup.ok.vodka": "Папка VODKA найдена: {path}",
  "setup.err.vodka": "Не папка VODKA: укажите папку с vodka-launcher.exe или папкой mods",
  "setup.ok.vodkaMods": "папка VODKA\\mods на месте",
  "setup.ok.vodkaModsAuto": "папка VODKA\\mods будет создана автоматически при установке",
  "setup.ok.rpf": "папка mods\\rpf уже создана",
  "setup.ok.rpfAuto": "папка mods\\rpf будет создана автоматически при установке",
  "setup.ok.loader": "загрузчик vicerpf_mods.dll на месте",
  "setup.warn.loader":
    "загрузчик vicerpf_mods.dll не найден в VODKA\\mods — без него игра не увидит мод (можно установить кнопкой рядом)",
  "setup.ok.game": "game_scarlett_master.exe найден",
  "setup.err.game": "game_scarlett_master.exe не найден в этой папке",
  "setup.ok.python": "Python {version} + Pillow найдены: {path}",
  "setup.warn.pillow":
    "Python {version} найден ({path}), но нет Pillow — нажмите «Установить Pillow» рядом",
  "setup.err.python": "Python 3.10+ не найден — нажмите «Установить Python» рядом",
  "setup.ok.ffmpeg": "ffmpeg и ffprobe найдены: {dir}",
  "setup.err.ffmpeg": "ffmpeg.exe и ffprobe.exe не найдены — нажмите «Установить ffmpeg» рядом",
  "setup.ok.names": "список имён найден: {path}",
  "setup.err.names":
    "names.txt не найден — нажмите «Создать список имён» (потребуется папка игры и интернет, несколько минут)",
  "setup.act.install_python": "установка Python + Pillow",
  "setup.act.install_pillow": "установка Pillow",
  "setup.act.install_ffmpeg": "установка ffmpeg и ffprobe",
  "setup.act.build_names": "создание списка имён vicerpf",
  "setup.act.install_loader": "установка загрузчика vicerpf_mods.dll",
  "setup.actionRunning": "Выполняется: {task}…",
  "setup.actionOk": "Готово: {task}",
  "setup.actionFail": "Ошибка ({task}): {err}",
  "setup.logTitle": "Ход выполнения",
  "setup.logEmpty": "Журнал установки появится здесь.",

  // Settings: storage & cleanup
  "storage.title": "Диск и временные файлы",
  "storage.hint":
    "Все данные программы лежат в одной папке (ниже — что в каждой папке). Кнопка очистки удаляет ТОЛЬКО временное: недоустановленные архивы, промежуточные папки сборок, аудио-кэш и кэш интерфейса. Станции и музыка, настройки, установленные инструменты и резервные копии для отката НЕ удаляются.",
  "storage.totalCleanable": "Можно освободить сейчас: {size}",
  "storage.totalSize": "Всего в данных: {size}",
  "storage.refresh": "Обновить размеры",
  "storage.runningHint": "Идёт сборка, установка или задача подключения — дождитесь завершения, чтобы очистить файлы.",
  "storage.configFile": "Файл настроек подключения: {file}",
  "storage.cleanButton": "Очистить временные файлы",
  "storage.cleaning": "Очистка…",
  "storage.cleanResult": "Освобождено {size} (удалено элементов: {n})",
  "storage.cleanFail": "Очистка не выполнена: {err}",
  "storage.openFolder": "Открыть папку",
  "storage.openData": "Открыть папку данных",
  "storage.tagClean": "чистится",
  "storage.tagKeep": "не удаляется",
  "storage.name.home": "Корень данных SIX Radio Editor",
  "storage.note.home": "Содержит настройки и все папки ниже",
  "storage.name.profile": "Профиль: станции, музыка, настройки интерфейса",
  "storage.note.profile": "Сами станции и музыка не удаляются (чистится только кэш Chromium внутри)",
  "storage.name.staging": "Промежуточные папки сборки (staging)",
  "storage.note.staging": "Временные слои модов до установки — пересобираются из проекта",
  "storage.name.cache": "Кэш перекодированного аудио (AWC)",
  "storage.note.cache": "Ускоряет повторную сборку; после очистки треки просто закодируются заново",
  "storage.name.downloads": "Временные скачанные установщики",
  "storage.note.downloads": "Python / ffmpeg архивы, которые качались кнопками установки",
  "storage.name.tools": "Установленные инструменты (Python, ffmpeg, names.txt)",
  "storage.note.tools": "Скачанные кнопками компоненты — нужны для работы, не удаляются",
  "storage.name.state": "Журнал установленного мода (state)",
  "storage.note.state": "Нужен программе, чтобы знать, что сейчас установлено в игру",
  "storage.name.backups": "Резервные копии для отката (Rollback)",
  "storage.note.backups": "Копии предыдущих файлов лаунчера — удаляются только вручную в папке",
};

export type Key = keyof typeof ru;

const en: Record<Key, string> = {
  "common.close": "Close",
  "common.save": "Save",
  "common.delete": "Delete",
  "common.undo": "Undo",
  "common.unknownArtist": "Unknown artist",
  "common.play": "Play",
  "common.pause": "Pause",
  "common.yes": "yes",
  "common.no": "no",

  "tab.editor": "Editor",
  "tab.stations": "My stations",
  "tab.release": "Release",
  "head.help": "Help",
  "head.settings": "Settings",
  "head.newStation": "New station",

  "app.saved": "Saved",
  "app.saving": "Saving…",
  "app.notSaved": "Not saved",
  "app.noLocal": "Local storage is not available",
  "app.writeError": "Write failed. Check free disk space.",
  "app.zipRestored": "Station restored as a new one",
  "app.zipFailed": "Could not open the ZIP. Choose a SIX Radio Editor archive.",
  "app.coverBusy": "Processing cover…",
  "app.coverBad": "Choose a valid PNG, JPG or WebP image",
  "app.iconUrlDesktopOnly":
    "Loading an icon from a URL is available in the desktop app only",
  "app.iconUrlFailed": "Could not load the image",
  "app.iconUpdated": "Icon updated (768×768 PNG)",
  "app.importing": "Importing {i} / {n}",
  "app.added": "Added: {n}",
  "app.addedSkipped":
    "Added: {ok} · skipped duplicates or unsupported files: {bad}",
  "app.trackDeleted": "Track removed from the playlist",
  "app.copySuffix": "copy",
  "app.lastStationHint":
    "To delete the last station, create a new one first.",
  "app.zipBusy": "Opening archive…",
  "app.bgBad": "Choose a valid PNG, JPG or WebP image",
  "app.bgSaveError":
    "Could not save the background: the image is too large for local storage",

  "hero.eyebrow": "RADIO STATION",
  "hero.coverHint": "Choose or drop a cover",
  "hero.addIcon": "Add icon",
  "hero.rename": "Rename station",
  "hero.more": "Station actions",
  "hero.build": "Build mod",

  "onboard.title": "No radio stations yet",
  "onboard.text":
    "Create a station, add an icon and music, set the track order — then press “Build mod”.",

  "playlist.title": "Playlist",
  "playlist.savedHint": "Saved locally",
  "playlist.search": "Search tracks",
  "playlist.sort": "Sort",
  "playlist.dropPre": "Drop music here or",
  "playlist.dropChoose": "choose files",
  "playlist.emptyNoMatch": "No matches",
  "playlist.emptyNoTracks": "No tracks yet",
  "playlist.trackMenu": "Track actions",
  "playlist.delHint": "delete selected track",
  "playlist.rowHint": "Click to select · Del to delete · double-click to play",

  "dlg.newStation": "New station",
  "dlg.renameStation": "Station name",
  "dlg.track": "Track",
  "dlg.station": "Station",
  "dlg.sort": "Sort",
  "dlg.settings": "Settings",
  "dlg.help": "Help",
  "dlg.deleteTrack": "Delete track?",
  "dlg.deleteStation": "Delete station?",
  "dlg.locales": "Translations & loudness",
  "dlg.iconUrl": "Icon from URL",
  "dlg.baseStation": "Stock game station",
  "dlg.import": "Import stations from a build",

  "form.name": "Name",
  "form.nameNew": "e.g. Neon FM",
  "form.nameEdit": "Name",
  "form.artist": "Artist",
  "form.createStation": "Create station",

  "track.up": "Move up",
  "track.down": "Move down",
  "track.remove": "Remove from playlist",

  "locales.intro":
    "Optional in-game names of “{name}” per locale. Empty fields fall back to the base name. 13 locales.",
  "locales.keepOriginal": "Keep original loudness",
  "locales.keepWarn":
    "Normalization to −10.3 LUFS is off: this station’s tracks may be quieter or louder than stock stations and may peak above −1 dBTP.",
  "locales.saved": "Names & loudness saved",
  "loc.american": "English (US)",
  "loc.brazilian": "Portuguese (Brazil)",
  "loc.chinesesimp": "Chinese (Simplified)",
  "loc.chinesetrad": "Chinese (Traditional)",
  "loc.french": "French",
  "loc.german": "German",
  "loc.italian": "Italian",
  "loc.japanese": "Japanese",
  "loc.korean": "Korean",
  "loc.mexican": "Spanish (Mexico)",
  "loc.polish": "Polish",
  "loc.russian": "Russian",
  "loc.spanish": "Spanish",

  "icon.urlLabel": "Image URL (http/https)",
  "icon.urlHint":
    "The image is downloaded by the app (private addresses are rejected) and cropped to a 768×768 PNG.",
  "icon.load": "Load icon",
  "icon.loading": "Loading…",

  "station.rename": "Rename",
  "station.changeIcon": "Change icon",
  "station.iconUrl": "Icon from URL",
  "station.locales": "Names & loudness",
  "station.duplicate": "Duplicate",
  "station.delete": "Delete station",

  "del.text": "This cannot be undone. Files on disk stay untouched.",
  "del.trackText":
    "The track will be removed from the playlist. Files on disk stay untouched.",
  "del.stationText":
    "The station will be removed from the editor. Files on disk stay untouched.",

  "sort.title": "By title",
  "sort.artist": "By artist",
  "sort.duration": "By duration",

  "set.motion": "Interface animation",
  "set.lang": "Interface language",
  "set.bg": "Editor background",
  "set.bgHint":
    "Custom image instead of the default gradient (PNG, JPG or WebP). Stored on this device only.",
  "set.bgAdd": "Add background",
  "set.bgChange": "Change background",
  "set.bgRemove": "Remove background",
  "set.text":
    "Autosave is on. Stations and settings are stored locally on this device. To back up a station use “Open ZIP” in “My stations”.",
  "set.version": "SIX RADIO EDITOR · 0.2.0",

  "help.p1":
    "Create a station and click the square on the left to choose an icon (PNG, JPG or WebP) — it is cropped to a 768×768 PNG.",
  "help.p2":
    "Drop music onto the upload area or click it. Reorder tracks by dragging; edit titles and artists via “···”. Click a row to select a track, press Del to remove it from the playlist, Esc clears the selection; play with the ▶ button or a double-click.",
  "help.p3":
    "Space toggles playback. “Build mod” opens the Release tab: tick the stations to include, build the layer, verify and install it into the game.",

  "lib.openZip": "Open ZIP",
  "lib.import": "Import stations…",
  "lib.importedBadge": "imported",
  "lib.sectionMine": "Project stations",
  "lib.sectionBase": "GTA VI stock stations · base v{version}",
  "lib.sectionBaseNoVersion": "GTA VI stock stations",
  "lib.buildCount": "In build: {on} of {total}",
  "lib.moveUp": "Move up — earlier on the wheel",
  "lib.moveDown": "Move down — later on the wheel",
  "lib.empty": "No stations of your own yet. Create the first one or import an existing build — they will appear here.",
  "lib.baseNote":
    "The 24 stock game stations (base v{version}). They are always in game and are not part of the mod: the editor builds the layer from the ticked project stations on top of clean stock.",
  "lib.baseBadge": "stock",
  "lib.inBuild": "In build",
  "lib.notInBuild": "Not in build",
  "lib.toggleOn": "Include the station in the build",
  "lib.toggleOff": "Exclude the station from the build",
  "lib.edit": "Edit",
  "lib.editHint": "Open the station in the editor",
  "lib.baseUnavailable": "Could not read base layer data: {error}",
  "lib.baseNoBridge":
    "Base layer data is available in the SIX Radio Editor app only.",
  "lib.loading": "Loading base layer data…",

  "base.hash": "Station hash",
  "base.label": "Label",
  "base.wheel": "Wheel position",
  "base.track": "Track",
  "base.artist": "Artist",
  "base.duration": "Duration",
  "base.note":
    "“{name}” is a stock GTA VI station (base v{version}). It is always in game and never part of the mod; its playlist and wheel position are defined by the game and are not editable.",
  "base.noTracks":
    "Stock game station: its tracks, playlist and wheel position are defined by the game and are not editable.",
  "base.ok": "Got it",

  // import («Import stations…»)
  "imp.hint": "Find custom stations in installed builds and folders on this PC",
  "imp.intro":
    "Pick a local build or layer folder. The editor finds its custom (non-stock) stations, adds them to the project as normal editable stations, and copies their ready AWCs into its local store — no re-encoding, no network downloads.",
  "imp.scanning": "Looking for local builds…",
  "imp.none":
    "No suitable builds found. Click “Choose folder…” and pick a layer or package folder (with music_common under audio.rpf).",
  "imp.kind.vodka_package": "VODKA package",
  "imp.kind.staging_build": "editor build",
  "imp.kind.backup": "backup",
  "imp.kind.manual": "chosen folder",
  "imp.pickFolder": "Choose folder…",
  "imp.rescan": "Refresh list",
  "imp.import": "Import into project",
  "imp.importing": "Importing stations…",
  "imp.done": "Imported stations: {stations}, tracks: {tracks}",
  "imp.summary": "Stations found: {stations}, tracks: {tracks}, stations skipped: {skipped}",
  "imp.noneFound": "No custom stations with usable AWCs were found in this folder.",
  "imp.noBridge": "Import is available in the SIX Radio Editor app only.",

  "player.noTrack": "No tracks",
  "player.addMusic": "Add music",
  "player.error": "Playback error",
  "player.shuffle": "Shuffle",
  "player.prev": "Previous",
  "player.play": "Play",
  "player.pause": "Pause",
  "player.next": "Next",
  "player.repeat": "Repeat track",
  "player.unmute": "Unmute",
  "player.mute": "Mute",
  "player.position": "Seek",
  "player.volume": "Volume",

  "pb.empty": "Add at least one station first",
  "pb.nameEmpty": "Station {i}: name is empty",
  "pb.noCover": "{name}: add a station icon first",
  "pb.noTracks": "{name}: add at least one track",
  "pb.tooMany": "{name}: more than 5000 tracks are not supported",
  "pb.trackFormat": "{name}: unsupported format of track {i}",
  "pb.trackTitle": "{name}: track {i} has no title",
  "pb.trackArtist": "{name}: track {i} has no artist",
  "pb.trackDuration": "{name}: track {i} has no duration",
  "pb.packingStation": "Packing station {i}/{n}: {name} ({tracks})",
  "pb.packingProject": "Packing project: {p}%",

  "rel.refresh": "Refresh target",
  "rel.noBridgeTitle": "Desktop app bridge is not available",
  "rel.noBridgeText":
    "Open SIX Radio Editor through the EXE to build and install the layer. In a plain browser only the preview works.",
  "rel.target": "Target",
  "rel.targetVodka": "VODKA (mods/rpf)",
  "rel.targetCustom": "Custom folder",
  "rel.customDir": "Mods folder (another launcher or an isolated test folder)",
  "rel.installed": "Installed",
  "rel.rollbackAvail": "Rollback available",
  "rel.gameRunning": "Game running",
  "rel.baseStaging": "Base layer",
  "rel.tools": "Tools",
  "rel.python": "Python",
  "rel.notFound": "not found",
  "rel.noPkg": "no konchelga package installed",
  "rel.notAvail": "not available: {err}",
  "rel.project": "Project",
  "rel.baseStations": "Always in game (GTA VI stock)",
  "rel.baseLine": "{n} stock stations (base v{version}) — not part of the mod",
  "rel.newStations": "Project stations",
  "rel.noPick": "No station is ticked — tick at least one: a build without stations is not possible.",
  "rel.missingCover": "no icon",
  "rel.missingTracks": "no tracks",
  "rel.badNameEmpty": "no name",
  "rel.badNameBase": "name is taken by a base-layer station — choose another",
  "rel.keepOriginal":
    "Keep original loudness for all stations (skip −10.3 LUFS normalization)",
  "rel.keepOriginalWarn":
    "Original loudness is kept: tracks may be quieter or louder than stock radio and may peak above −1 dBTP.",
  "rel.pins": "Reuse trackids from the last plan/build (pins)",
  "rel.pinsNone": " — run Check or Build once",
  "rel.version": "Layer version (optional, e.g. 0.48.1)",
  "rel.versionPh": "auto",
  "rel.orderHint":
    "The layer is rebuilt from scratch on clean stock: base {base} + ticked stations in the order of the “Project stations” list. The order defines the position on the radio wheel; unticked and deleted stations leave no trace.",
  "rel.totalWarn":
    "The game will have {total} stations ({base} stock + {added} from the project). The wheel is proven up to {proven} stations — new ones may not appear on the radio wheel.",
  "rel.actions": "Actions",
  "rel.closed": "The game and launcher are closed (required for Install / Rollback)",
  "rel.check": "Check (plan)",
  "rel.build": "Build layer",
  "rel.verify": "Verify installed",
  "rel.install": "Install to target",
  "rel.rollback": "Rollback",
  "rel.cancel": "Cancel job",
  "rel.working": "working…",
  "rel.result": "Result: {op} — {status}",
  "rel.ok": "OK",
  "rel.failed": "FAILED",
  "rel.planHash": "hash {hash} · wheel {wheel} · TL {tl} · {loud}",
  "rel.normalize": "normalize −10.3 LUFS",
  "rel.originalShort": "original loudness",
  "rel.localesShort": "{n}/13 locales",
  "rel.colNum": "#",
  "rel.colTitle": "Title",
  "rel.colArtist": "Artist",
  "rel.rawJson": "Raw JSON report",
  "rel.moreTarget": "Locations & tools",
  "rel.buildOptions": "Build options",
  "rel.readyInstall": "Layer is ready — you can install it to the target",
  "rel.moreActions": "Check & rollback",
  "rel.details": "Report details",
  "rel.log": "Log",
  "rel.logEmpty": "Log is empty. Build / install events will appear here.",
  "rel.jobFrom": "job {id} (built in this editor session)",
  "rel.op.plan": "check",
  "rel.op.build": "build",
  "rel.op.verify": "verify",
  "rel.op.install": "install",
  "rel.op.rollback": "rollback",
  "rel.stepPackStation": "Packing station {i}/{n}: {name} ({tracks})",
  "rel.stepPackProject": "Packing project: {p}%",
  "rel.stepPlan": "Validating sources and planning (read-only)…",
  "rel.stepBuild": "Building layer (encode, metadata, icon, gates)…",
  "rel.stepVerify": "Reading the installed archive back against the staging…",
  "rel.stepInstall": "Installing layer into target (vicerpf + read-back)…",
  "rel.stepRollback": "Restoring previous package / uninstalling layer…",
  "rel.errVersion": "version must look like X.Y.Z (e.g. 0.48.1)",
  "rel.needBuild": "Build the layer first",
  "rel.needClosedInstall": "Tick “The game and launcher are closed” before installing",
  "rel.needClosedRollback": "Tick “The game and launcher are closed” before rolling back",
  "rel.planOk": "Plan OK: {stations}, {tracks}",
  "rel.buildOk": "Layer built: {version} (ready to install)",
  "rel.buildGates": "Build did not pass gates",
  "rel.verifyOk": "Installed archive matches the staging (ALL_PASS)",
  "rel.verifyFail": "Verify did not pass",
  "rel.installOk": "Installed {version} (post-install read-back ALL_PASS)",
  "rel.installBad": "Install did not pass post-install verification",
  "rel.rollbackOk": "Rollback finished",
  "rel.rollbackBad": "Rollback did not finish",
  "rel.cancelReq": "cancel requested: {n} process(es)",
  "rel.statusError": "status error: {err}",
  "rel.eventStart": ">> {op} started (job {id})",
  "rel.eventEnd": "{res} {op} finished (job {id}, exit {code})",
  "rel.opFail": "{op} failed: {err}",
  "rel.issue.wheel_capacity_unproven":
    "More custom stations than proven in game: the wheel is proven up to 26 stations total (24 stock + 2 base). Stations beyond that may not appear on the radio wheel.",
  "rel.issue.original_loudness":
    "Original loudness: −10.3 LUFS normalization is off — tracks may be quieter or louder than stock and may peak above −1 dBTP.",
  "rel.issue.station_slug_dedup":
    "Two project stations share the same name — the second one gets an internal _2 suffix.",
  "rel.issue.station_taken":
    "Conflict with the base layer: a station with this name already exists in game. Rename the station.",
  "rel.issue.station_hash_taken":
    "Conflict with the base layer: the station hash is already taken. Rename the station.",
  "rel.issue.class14_limit": "The class-14 station limit (255) is exceeded.",
  "rel.issue.project_empty": "The project has no stations.",
  "rel.issue.project_dup_station_id":
    "The same internal station id appears twice in the project.",
  "rel.issue.trackid_pin_taken":
    "A saved trackid is already taken in the base layer — untick “Reuse trackids” or build without pins.",

  "rel.noStations":
    "The project has no radio stations yet. Create one in the Editor tab or import an existing build in Project stations — they will appear here.",
  "set.setup": "Folders & connection",
  "set.setupHint": "VODKA, game folder, Python, ffmpeg, names list",
  "set.setupButton": "Change…",
  "setup.eyebrow": "FIRST RUN",
  "setup.eyebrowEdit": "CONNECTION",
  "setup.title": "CONNECT SIX RADIO EDITOR",
  "setup.titleEdit": "Folders & connection",
  "setup.lead":
    "All build tools (vicerpf, base layer, build scripts) are already inside the SIX RADIO EDITOR folder — no repository needed. The app searches for VODKA, the game, Python, ffmpeg and the names list by itself. If something is missing, use the one-click button next to it.",
  "setup.vodka.title": "VODKA folder",
  "setup.vodka.hint":
    "The VODKA launcher folder (or its mods subfolder — the app understands both). The mod installs into VODKA\\mods.",
  "setup.vodka.ph": "VODKA folder (e.g. C:\\unreal_project\\VODKA)",
  "setup.game.title": "Game folder",
  "setup.game.hint":
    "The folder with game_scarlett_master.exe (or the full path to that exe). Read-only: the editor never writes there.",
  "setup.game.ph": "Folder with game_scarlett_master.exe",
  "setup.python.title": "Python 3.10+ and Pillow",
  "setup.python.hint":
    "Auto-detected (including the Pillow library check). Empty field = auto-detect. If Python is missing, it installs into the app data folder without touching other Python versions.",
  "setup.python.ph": "Auto-detect (or path to python.exe)",
  "setup.ffmpeg.title": "ffmpeg and ffprobe",
  "setup.ffmpeg.hint":
    "Auto-detected (PATH, C:\\ffmpeg\\bin, app folder). Empty field = auto-detect. If missing, downloads and extracts in one click into the app data folder.",
  "setup.ffmpeg.ph": "Auto-detect (e.g. C:\\ffmpeg\\bin)",
  "setup.names.title": "vicerpf names list (names.txt)",
  "setup.names.hint":
    "Needed to read radio metadata. Usually already in %LOCALAPPDATA%\\vicerpf\\names.txt. Empty field = auto-detect; otherwise create it once from your game files.",
  "setup.names.ph": "Auto-detect (names.txt)",
  "setup.browse": "Browse…",
  "setup.installPython": "Install Python",
  "setup.installPillow": "Install Pillow",
  "setup.installFfmpeg": "Install ffmpeg",
  "setup.createNames": "Create names list",
  "setup.installLoader": "Install loader",
  "setup.detect": "Detect automatically",
  "setup.save": "Check & save",
  "setup.saving": "Saving…",
  "setup.loading": "Detecting components…",
  "setup.continue": "Continue",
  "setup.continueHint": "You can reopen connection later via Settings → Connection.",
  "setup.back": "Back",
  "setup.savedIncomplete":
    "Settings saved, but some items are still not connected — see the lines above. You can enter the editor with Continue.",
  "setup.savedOk": "Connected — ready to build the mod",
  "setup.ready": "Everything is connected — ready to build the mod.",
  "setup.config": "Settings file: {file}",
  "setup.configError": "Could not read the settings file: {err}",
  "setup.detected": "Detected automatically: {list}",
  "setup.nothingDetected": "Nothing detected yet — pick manually or install with the buttons.",
  "setup.bundledOk": "Bundled inside the app: build tools, clean GTA VI stock (24 stations), vicerpf v0.13.0",
  "setup.bundledBad": "The program folder is incomplete — bundled files missing: {item}. Re-extract the full archive.",
  "setup.ok.vodka": "VODKA folder found: {path}",
  "setup.err.vodka": "Not a VODKA folder: pick the folder containing vodka-launcher.exe or mods",
  "setup.ok.vodkaMods": "VODKA\\mods folder is in place",
  "setup.ok.vodkaModsAuto": "VODKA\\mods will be created automatically on install",
  "setup.ok.rpf": "mods\\rpf folder is in place",
  "setup.ok.rpfAuto": "mods\\rpf will be created automatically on install",
  "setup.ok.loader": "vicerpf_mods.dll loader is in place",
  "setup.warn.loader":
    "vicerpf_mods.dll not found in VODKA\\mods — the game needs it to load the mod (one-click install available)",
  "setup.ok.game": "game_scarlett_master.exe found",
  "setup.err.game": "game_scarlett_master.exe not found in this folder",
  "setup.ok.python": "Python {version} + Pillow found: {path}",
  "setup.warn.pillow": "Python {version} found ({path}), but Pillow is missing — click Install Pillow",
  "setup.err.python": "Python 3.10+ not found — click Install Python next to this field",
  "setup.ok.ffmpeg": "ffmpeg and ffprobe found: {dir}",
  "setup.err.ffmpeg": "ffmpeg.exe and ffprobe.exe not found — click Install ffmpeg",
  "setup.ok.names": "names list found: {path}",
  "setup.err.names":
    "names.txt not found — click Create names list (needs the game folder and internet, takes a few minutes)",
  "setup.act.install_python": "Python + Pillow installation",
  "setup.act.install_pillow": "Pillow installation",
  "setup.act.install_ffmpeg": "ffmpeg and ffprobe installation",
  "setup.act.build_names": "vicerpf names list creation",
  "setup.act.install_loader": "vicerpf_mods.dll loader installation",
  "setup.actionRunning": "Running: {task}…",
  "setup.actionOk": "Done: {task}",
  "setup.actionFail": "Failed ({task}): {err}",
  "setup.logTitle": "Progress log",
  "setup.logEmpty": "Installation log will appear here.",

  // Settings: storage & cleanup
  "storage.title": "Disk & temporary files",
  "storage.hint":
    "All app data lives in one folder (breakdown below). Cleanup removes ONLY temporary data: leftover installer archives, intermediate build folders, audio cache and UI cache. Your stations and music, settings, installed tools and rollback backups are NEVER deleted.",
  "storage.totalCleanable": "Can free right now: {size}",
  "storage.totalSize": "Total in app data: {size}",
  "storage.refresh": "Refresh sizes",
  "storage.runningHint": "A build, install or setup task is running — wait for it to finish before cleaning.",
  "storage.configFile": "Connection settings file: {file}",
  "storage.cleanButton": "Clean temporary files",
  "storage.cleaning": "Cleaning…",
  "storage.cleanResult": "Freed {size} ({n} items removed)",
  "storage.cleanFail": "Cleanup failed: {err}",
  "storage.openFolder": "Open folder",
  "storage.openData": "Open data folder",
  "storage.tagClean": "cleaned",
  "storage.tagKeep": "kept",
  "storage.name.home": "SIX Radio Editor data root",
  "storage.note.home": "Contains the settings file and every folder listed below",
  "storage.name.profile": "Profile: stations, music, UI settings",
  "storage.note.profile": "Stations and music are never deleted (only Chromium cache inside is cleaned)",
  "storage.name.staging": "Intermediate build folders (staging)",
  "storage.note.staging": "Temporary mod layers before install — rebuilt from your project",
  "storage.name.cache": "Encoded audio cache (AWC)",
  "storage.note.cache": "Speeds up rebuilds; after cleanup tracks are simply re-encoded",
  "storage.name.downloads": "Temporary downloaded installers",
  "storage.note.downloads": "Python / ffmpeg archives downloaded by the one-click buttons",
  "storage.name.tools": "Installed tools (Python, ffmpeg, names.txt)",
  "storage.note.tools": "Components installed via one-click buttons — kept",
  "storage.name.state": "Installed mod state (state)",
  "storage.note.state": "Tracks what is currently installed into the game",
  "storage.name.backups": "Rollback backups",
  "storage.note.backups": "Copies of previous launcher files — remove manually in this folder only",
};

const DICT: Record<Lang, Record<Key, string>> = { ru, en };

export type T = (key: Key, vars?: Record<string, string | number>) => string;

export function translate(
  lang: Lang,
  key: Key,
  vars?: Record<string, string | number>,
): string {
  let text = DICT[lang]?.[key] ?? DICT.ru[key] ?? String(key);
  if (vars) {
    for (const [k, v] of Object.entries(vars)) {
      text = text.split(`{${k}}`).join(String(v));
    }
  }
  return text;
}

export function makeT(lang: Lang): T {
  return (key, vars) => translate(lang, key, vars);
}

export function hasKey(key: string): key is Key {
  return Object.prototype.hasOwnProperty.call(ru, key);
}

/** "1 трек / 2 трека / 5 треков" | "1 track / 2 tracks". */
export function tracksWord(lang: Lang, n: number): string {
  if (lang === "en") return n === 1 ? "1 track" : `${n} tracks`;
  const m10 = n % 10;
  const m100 = n % 100;
  const word =
    m100 >= 11 && m100 <= 14
      ? "треков"
      : m10 === 1
        ? "трек"
        : m10 >= 2 && m10 <= 4
          ? "трека"
          : "треков";
  return `${n} ${word}`;
}

/** "1 станция / 2 станции / 5 станций" | "1 station / 2 stations". */
export function stationsWord(lang: Lang, n: number): string {
  if (lang === "en") return n === 1 ? "1 station" : `${n} stations`;
  const m10 = n % 10;
  const m100 = n % 100;
  const word =
    m100 >= 11 && m100 <= 14
      ? "станций"
      : m10 === 1
        ? "станция"
        : m10 >= 2 && m10 <= 4
          ? "станции"
          : "станций";
  return `${n} ${word}`;
}

type I18nValue = { lang: Lang; t: T; setLang: (lang: Lang) => void };

const I18nContext = createContext<I18nValue>({
  lang: "ru",
  t: makeT("ru"),
  setLang: () => {},
});

export function I18nProvider({
  lang,
  setLang,
  children,
}: {
  lang: Lang;
  setLang: (lang: Lang) => void;
  children: ReactNode;
}) {
  const value = useMemo<I18nValue>(
    () => ({ lang, t: makeT(lang), setLang }),
    [lang, setLang],
  );
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  return useContext(I18nContext);
}
