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
  "app.demoLoaded": "Демо-станция Chaos FM загружена",
  "app.trackDeleted": "Трек удалён из плейлиста",
  "app.copySuffix": "копия",
  "app.lastStationHint":
    "Для удаления последней станции сначала создайте новую.",
  "app.zipBusy": "Открытие архива…",

  // editor hero
  "hero.eyebrow": "РАДИОСТАНЦИЯ",
  "hero.coverHint": "Выбрать или перетащить обложку",
  "hero.addIcon": "Добавить иконку",
  "hero.rename": "Переименовать станцию",
  "hero.more": "Действия со станцией",
  "hero.build": "Собрать мод",
  "hero.demoBadge": "демо",

  // onboarding (no stations yet)
  "onboard.title": "Пока нет радиостанций",
  "onboard.text":
    "Создайте станцию, добавьте иконку и музыку, расставьте треки в нужном порядке — затем нажмите «Собрать мод».",
  "onboard.demo": "Загрузить демо-станцию Chaos FM",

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
  "dlg.baseStation": "Станция в игре",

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
  "set.text":
    "Автосохранение включено. Станции и настройки хранятся локально на этом устройстве. Резервная копия станции — «Открыть ZIP» в разделе «Мои радиостанции».",
  "set.version": "SIX RADIO EDITOR · 0.1.0",

  // help
  "help.p1":
    "Создайте станцию и нажмите на квадрат слева, чтобы выбрать иконку (PNG, JPG или WebP) — она обрежется до PNG 768×768.",
  "help.p2":
    "Добавьте музыку перетаскиванием или через область загрузки. Порядок треков меняется перетаскиванием, названия и исполнители — через «···». Клик по строке выделяет трек, Del удаляет выделенный трек из плейлиста, Esc снимает выделение; воспроизведение — кнопкой ▶ или двойным кликом.",
  "help.p3":
    "Пробел — пауза или воспроизведение. «Собрать мод» открывает вкладку Release: отметьте станции для сборки, соберите слой, проверьте и установите в игру.",

  // library («Мои радиостанции»)
  "lib.openZip": "Открыть ZIP",
  "lib.sectionMine": "Станции проекта",
  "lib.sectionBase": "В игре · базовый слой v{version}",
  "lib.sectionBaseNoVersion": "В игре · базовый слой",
  "lib.empty":
    "Пока нет своих радиостанций. Создайте первую — она появится здесь.",
  "lib.baseNote":
    "Эти станции уже входят в базовый слой и попадают в игру при каждой сборке. Редактор добавляет новые станции поверх базового слоя.",
  "lib.baseBadge": "в игре",
  "lib.demoBadge": "демо",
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
    "«{name}» уже в базовом слое v{version}. Изменить её в редакторе пока нельзя, но она всегда будет в собранном моде. Похожую станцию можно создать заново: новая станция → добавить музыку.",
  "base.ok": "Понятно",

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
  "rel.baseStations": "Уже в игре (базовый слой)",
  "rel.newStations": "Добавятся из проекта",
  "rel.noPick":
    "Ни одна станция не отмечена — слой будет собран из одного базового слоя.",
  "rel.demoHint": "демо, по умолчанию не входит в сборку",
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
    "Слой всегда собирается заново: базовый слой {base} + отмеченные станции в этом порядке. Порядок задаёт позицию станции на радиоколесе; снятые с сборки станции в слой не попадут.",
  "rel.totalWarn":
    "В игре будет {total} станций ({base} в базовом слое + {added} новых). Колесо проверено до {proven} станций — новые могут не появиться в радиоколесе.",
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
  "app.demoLoaded": "Chaos FM demo station loaded",
  "app.trackDeleted": "Track removed from the playlist",
  "app.copySuffix": "copy",
  "app.lastStationHint":
    "To delete the last station, create a new one first.",
  "app.zipBusy": "Opening archive…",

  "hero.eyebrow": "RADIO STATION",
  "hero.coverHint": "Choose or drop a cover",
  "hero.addIcon": "Add icon",
  "hero.rename": "Rename station",
  "hero.more": "Station actions",
  "hero.build": "Build mod",
  "hero.demoBadge": "demo",

  "onboard.title": "No radio stations yet",
  "onboard.text":
    "Create a station, add an icon and music, set the track order — then press “Build mod”.",
  "onboard.demo": "Load the Chaos FM demo station",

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
  "dlg.baseStation": "Station in game",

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
  "set.text":
    "Autosave is on. Stations and settings are stored locally on this device. To back up a station use “Open ZIP” in “My stations”.",
  "set.version": "SIX RADIO EDITOR · 0.1.0",

  "help.p1":
    "Create a station and click the square on the left to choose an icon (PNG, JPG or WebP) — it is cropped to a 768×768 PNG.",
  "help.p2":
    "Drop music onto the upload area or click it. Reorder tracks by dragging; edit titles and artists via “···”. Click a row to select a track, press Del to remove it from the playlist, Esc clears the selection; play with the ▶ button or a double-click.",
  "help.p3":
    "Space toggles playback. “Build mod” opens the Release tab: tick the stations to include, build the layer, verify and install it into the game.",

  "lib.openZip": "Open ZIP",
  "lib.sectionMine": "Project stations",
  "lib.sectionBase": "In game · base layer v{version}",
  "lib.sectionBaseNoVersion": "In game · base layer",
  "lib.empty": "No stations of your own yet. Create the first one and it will appear here.",
  "lib.baseNote":
    "These stations are already part of the base layer and ship with every build. The editor adds new stations on top of the base layer.",
  "lib.baseBadge": "in game",
  "lib.demoBadge": "demo",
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
    "“{name}” is already in the base layer v{version}. It cannot be edited here yet, but it is always present in every built mod. To get a similar station, create a new one and add its music.",
  "base.ok": "Got it",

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
  "rel.baseStations": "Already in game (base layer)",
  "rel.newStations": "Added by this build",
  "rel.noPick": "No station is ticked — the layer will contain the base layer only.",
  "rel.demoHint": "demo, excluded from the build by default",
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
    "The layer is always rebuilt from scratch: base layer {base} + ticked stations in this order. The order defines the station position on the radio wheel; stations left unticked are not included.",
  "rel.totalWarn":
    "The game will have {total} stations ({base} in the base layer + {added} new). The wheel is proven up to {proven} stations — new ones may not appear on the radio wheel.",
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
