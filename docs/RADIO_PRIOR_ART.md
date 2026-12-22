# Кто ещё делал радио-моды для GTA VI — обзор (20.12.2026)

Поиск по GitHub и вебу (запросы `gta6 radio`, `gta vi radio station`, `gta6 audio awc` и др.).
Звёзды/даты — на момент обзора; ссылки проверять перед использованием. Полный каталог инструментов —
[`TOOLS.md`](TOOLS.md), список сообщества — [awesome-gta6-reverse-engineering](https://github.com/Ahmet-Dedeler/awesome-gta6-reverse-engineering).

## Короткий вывод

1. **Почти все «свои радио» в GTA VI сделаны рантайм-хуками, а не данными игры.** Моды клонируют
   стоковую станцию в памяти (или патчат список станций) и подменяют звук: перехват wave-player/микшера,
   IAT `xapu.dll`, захват процесса (WASAPI/loopback) с подачей PCM в игровой микшер. Файлы игры (RPF,
   audio-config) при этом не трогаются.
2. **Единственный публичный data-level подход — замена песен внутри существующих стоковых станций**
   (`radio-swap-vi`): перезапись AWC-слотов в `audio.rpf` в том же формате Opus; название/трек/лого
   меняются через рантайм-подмену потоков `data.rpf` (патч larp-amd).
3. **Проекта, который добавлял бы новую станцию целиком через данные audio-config**
   (`sounds_common`/`music_common`/`BankSizes`, свои class-8/leaf/банк, без хуков и без замены стока),
   в публичном поиске не найдено. Похоже, в этой нише мы первые (оговорка: поиск не исчерпывающий,
   GitHub code search не выполнялся; часть проектов без README/лицензий).
4. Наш подход остаётся «самым нативным»: звук идёт через собственный аудио-граф игры, а не через
   подмену декодированного потока. Цена — отсутствие готовых рецептов: все неизвестные (например,
   разрешение `leaf.bank`) приходится закрывать RE самостоятельно.

## Обзор проектов

| Проект | Подход | Что полезно нам |
|---|---|---|
| [kunaiss/GTA-6-Custom-Radio-Station](https://github.com/kunaiss/GTA-6-Custom-Radio-Station) (v2.0.1, GPL-3.0, справочник — код не переносим) | **Рантайм-декодер**, не data-level: клон станции + собственные записи через хуки лукапов, голос получает **свой pump** (vtable декодера `0x65F4730[5]=0x4E641F0`), который пишет PCM в ring `decoder+0x100` через `0x4E64F00`; голос заканчивается, когда `voice+0xAC` доходит до длины песни — они откатывают позицию на полпесни. Wave-таблица слотов `0xA9246E8` (шаг `0x868`) — та же, что у нас | **Полезен как справочник по контракту декодера/голоса**: RVA pump/ring/voice-start `0x7FC70`, `voice+0xAC` (позиция в сэмплах), `slot+0xC0/0xD0` (заголовок: samples/rate), поведение при потоке на vodka (PR #12 JaredWogan: движок декодирует в своих потоках). Факты — в `mods/konchelga_radio/evidence/run50/RE/DECODER_CONTRACT.md` |
| [c4k3ss/GTA-VI-Spotify-Radio](https://github.com/c4k3ss/GTA-VI-Spotify-Radio) (41★) | Рантайм: копия стоковой станции в колесе на старте; хук wave-player (каждые 256 сэмплов микшера) перезаписывает декодированный «носитель» аудио Spotify; хуки текста/иконки/танца; работает на larp/VODKA/YOTIKZ, VISE/ViceASI | Подтверждает: колесо и тексты можно клонировать в памяти; но звук — подмена PCM, не наш путь. Полезны их RVA/сигнатуры станций и `GetCurrentTrackTitleHash`-хуков для сверки |
| [dazacode/gta6-spotify-radio](https://github.com/dazacode/gta6-spotify-radio) (11★) | ScriptHook VI + Keystone; движок станции — C++-порт `c4k3ss`; звук — process loopback Spotify → игровой микшер; fallback на слот «Off» | Показывает, что и в 2026 сообщество идёт через захват звука; наш путь без внешнего плеера — отличие |
| [kirKotov/gta-vi-yandex-radio](https://github.com/kirKotov/gta-vi-yandex-radio) (7★) | Rust-DLL под VODKA 0.7.3; своя запись станции в списке + иконка; WASAPI-захват Яндекс.Музыки → игровой микшер; пространственный звук даёт движок | Подтверждает структуру «станция в списке + иконка + метаданные» и что пространственный звук получается только при подаче в игровой микшер |
| [pwndr/VODKA-Radio-Mod](https://github.com/pwndr/VODKA-Radio-Mod) (3★) | C++ DLL: клон `RadioStationSettings`, добавление `audRadioStation` в `RegisterRadioList`, расширение UI-таблицы `g_RadioAudioEntity+0x08`, `CTextDatabase::FindEntry`; IAT-хук `xapu.dll` для инъекции PCM в активный поток; хуки `GetCurrentTrackTitleHash/ArtistHash` | Наиболее близок к нашей регистрации станции (наши хуки v0.3.x делали то же через VISE); полезен как сверка полей `audRadioStation` и UI-таблицы |
| [mastersword64/GTA6-FM](https://github.com/mastersword64/GTA6-FM) (37★) | PS5 jailbreak payload: инъекция станции «Custom» в колесо через code caves (на базе [VI-Patch](https://github.com/ZiZc3/VI-Patch)), звук — отдельный сервис в SceShellUI, HDR-оверлей через MVFG | Другой билд (PS5), но идеи инъекции станции в колесо и работы с текстами колеса могут пригодиться |
| [ThiagoTodeschini/radio-swap-vi](https://github.com/ThiagoTodeschini/radio-swap-vi) (3★) | Данные: план раскладки своих песен в слоты стоковой станции и перезапись AWC в `audio.rpf` (бэкап/restore); extras (имя/треки/лого) — через подмену потоков `data.rpf` на larp-amd | **Полезно:** точный рецепт кодирования AWC — Opus CELT fullband, 20 мс, стерео, жёсткий CBR 320 Б/пакет (128 кбит/с), 6 пакетов на 2-КиБ страницу; ffmpeg `-b:a 128k -vbr off -application lowdelay -frame_duration 20` (сверено с нашим `make_awc.py` — те же страницы/пакеты). Подтверждает: замена банка байт-в-байт работает, значит формат AWC у нас верный |
| [qub3d2/gta6-radio-wheel](https://github.com/qub3d2/gta6-radio-wheel) (3★) | ViceHook-плагин: нативное колесо радио, чтение списка станций/метаданных из памяти, переключение нативными функциями, без изменения файлов | Справочник по полям станции/метаданных и сигнатурам переключения станций (билд 1.0.2.1) |
| [THEO1761/gta6-custom-radio](https://github.com/THEO1761/gta6-custom-radio), [ysmmfe/tropicalia-fm](https://github.com/ysmmfe/tropicalia-fm), [jaylikesbunda/SixFM](https://github.com/jaylikesbunda/SixFM), [Minami0721/GTA-VI-Music-Radio](https://github.com/Minami0721/GTA-VI-Music-Radio) | Разные обёртки/плееры/конструкторы станций (Rust/веб/локальные источники) | Идеи UI и метаданных; детали не проверялись |
| [Csence/leonida-radio](https://github.com/Csence/leonida-radio) | Read-only: индекс станций и AWC-контейнеров `audio.rpf` (длины, моно/стерео, маркеры песен), расписание, `docs/TECHNICAL.md` | **Полезно:** каталог контейнеров и станций для сверки наших смещений/длин; формат AWC и расписания |
| [Albotterin/AWC_from_RPF9_Extractor](https://github.com/Albotterin/AWC_from_RPF9_Extractor), [CherryXIV/GTA-VI-RadioSimulator](https://github.com/CherryXIV/GTA-VI-RadioSimulator), [dhannyell/chomp](https://github.com/dhannyell/chomp) | Извлечение/симуляция радио, ADAT/Opus, плейлисты, DJ-таблицы | Проверка наших AWC и расписаний, независимые парсеры |
| [HolyRoses/gta6-explorer](https://github.com/HolyRoses/gta6-explorer) | Python, read-only: RPF9, AWC, радио-библиотеки и audio-config | Независимый разбор нашего графа (class-16/17, плейлисты) |
| [0x000NULL/vicerpf](https://github.com/0x000NULL/vicerpf) + [vicerpf-modloader](https://github.com/0x000NULL/vicerpf-modloader) | RPF9 запись, `.patch.json`, `mod install/check/reads`, загрузчик `vicerpf_mods.dll` | **Уже используем** (патченная сборка); `mod reads` — штатная телеметрия чтений |
| [VISE](https://github.com/letilav0/VISE), [ViceHook](https://github.com/0x000NULL/vicehook), [ScriptHook VI](https://github.com/modpapi/scripthook-vi), [Keystone](https://github.com/dazacode/keystone) | Загрузчики плагинов/скриптов | VISE v0.8.0 уже используем для read-only хуков; остальные — запасные варианты |

## Что это значит для нас

- **Подход лучший по «нативности»**, но не по скорости: у сообщества популярны хуки/подмена звука, у нас —
  честный граф audio-config. Продолжаем свой путь; рантайм-подмену звука не добавляем (запрет владельца).
- **Сверить с `radio-swap-vi`/`leonida-radio`:** параметры наших AWC (уже совпадают: 20 мс, 320 Б,
  6 пакетов/2 КиБ) и каталог контейнеров (длины/маркеры) — быстрый внешний контроль.
- **Идеи для `leaf.bank`:** в чужих проектах станция/банк добавляются в память (клон станции, инъекция
  `audRadioStation`), а не через новые контейнеры в `sounds_common`. Это ещё один довод, что неизвестное
  разрешение контейнера — недокументированная часть формата, и наш путь через пробу v0.22 (карта
  `BankSizes` + стоковые окна) — правильный способ её вскрыть.
