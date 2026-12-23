# Радио в GTA VI — исследование

Дата: 18.12.2026. Проверено на локальной копии игры (Xbox Series, build 1.0.2.1) инструментом
**vicerpf v0.4.0** (CLI, индекс имён построен: 1 255 039 записей, 95.3 % с именами).
Ниже явно разделено: **[проверено]** — то, что мы сами увидели в файлах/командой; **[гипотеза]** — предположение.

## 1. Что есть в файлах игры

### 1.1 Аудио-паки станций [проверено]

`audio.rpf/sfx/core.radiostation.<name>.rpf` — **78 паков**. Имена:

```
african, back_country_radio, busybody_neighbour, cellerica, circoloco, clb_evi_dungeon,
clb_party_ig26, club_joh_bodega, club_joh_tracks, club_vyb_stevie_j, cocoteo_fm,
cocoteo_fm_unlockables, csc_eco_finale_sprunk, dirty_south_classics, disc_seasonal_house,
dj_mixes_giorgios_apartment, dj_mixes_the_vault, elevators, emotion, emotion_unlockables,
flash_fm, flash_fm_unlockables, fortune_teller, gang_kolt, gloriana_blues_radio,
haitian_mixtape, haitian_mixtape_hidden, hidden_radio_arcade_themes, hidden_wax_fth_studio,
hiddenradiobearcollector, honey_fm, honey_fm_unlockables, hotel_lobby_generic, hotel_y_lobby,
kaleidoscope_fm, leonida_jazz_radio, minigolf_radio, minigolf_wildwest_radio, mny_escrt_ig35,
mudclub, muzak_backbeat, muzak_country, muzak_general, muzak_latin_classic, muzak_latin_modern,
muzak_soft_rock, news, oceanarium, podcast_drunk_kings, podcast_final_act, podcast_fmm,
podcast_safetrap, podcast_vice_city_true_stories, radio_csc_stunt_promoter_calm, radio_la_ola,
radio_meditation, radio_on_u, radio_on_u_hidden, rusty_anchor_jukebox, shared, stockyard_fm,
stockyard_fm_unlockables, symphony_fm, symphony_fm_unlockables, the_chamber,
the_chamber_unlockables, the_vault, the_wipe, v_rock, v_rock_unlockables, vcrr, vcrr_hidden,
vcrr_unlockables, vice_city_fm, vice_city_fm_unlockables, wktt, wwfm, wwfm_hidden
```

Внутри пака — отдельные `.awc`-файлы. Пример `core.radiostation.flash_fm.rpf` (169 записей):

- песни: `good_4_u.awc`, `oyster.awc`, `got_your_money.awc`, `prove_it_to_you.awc`, `break_free.awc`, `mr_cool.awc`, `electric_feel.awc`, `wanderlust.awc`, `disparate_youth.awc`, …
- джинглы/идентайсы: `flash_ident_1.awc`, `flash_ident_15.awc`, `flash_ident_19.awc`, `flash_ident_q_1.awc`, …
- болтовня диджея: `flashfm_djbanter_15.awc`, `flashfm_djbanter_16.awc`, …

Общий пак `core.radiostation.shared.rpf` — реклама (`rad_ad_peewees_02.awc`, `rad_ad_tacobomb_01.awc`,
`rad_ad_lowballerscustoms.awc`, …).

### 1.2 Метаданные станций [проверено]

`data.rpf/data/audio/radiostationmetadata.zmt` → `vicerpf convert` → PSIN XML, 5.8 КБ:

- массив из **24 записей** (`<_0x161DDBB0 n="24">`);
- в каждой: `0x20B11317` (u32), `0x93A9CD4C` (u32), `0xC458D70E` (u64, hex), `0x706A1287` (u32 = 0);
- у 23 записей первые два поля совпадают, у одной (`0x914C61B6` / `0x6C6E7C4A`) — различаются.

`vicerpf whatis` эти хеши не резолвит (имён в списке нет). **[гипотеза]** поля — это id станции, хеш
названия/лейбла и хеш иконки/ассета; 24 записи ≈ количество станций в радиоколесе. Не подтверждено.

Важно: vicerpf в комментарии к XML пишет, что значения можно менять, а элементы массивов — добавлять
(копируя `<Item>` и меняя `n`), ссылки менять нельзя. Т.е. технически запись в этот файл добавить можно.

**[проверено 18.12.2026] Расшифровка полей:** `_0x20B11317` = `joaat("radio_<имя>")` — например
Flash FM `0x89290E4E`, Worldwide FM `0xACBC6409`; `_0x93A9CD4C` у 23 из 24 записей совпадает с ним
(исключение — The Vault: `0x914C61B6` / `0x6C6E7C4A`); `_0x706A1287` = 0; 8-байтовый `_0xC458D70E`
не разрешается name list (`vicerpf whatis`) и пока не идентифицирован (вероятно идентификатор иконки/ассета).

Метки станций найдены в `data.rpf/data/lang/american_final.rpf/global.zldbmt.json`: `"0x89290E4E": "Flash FM"`
— ключ тот же хеш станции, то есть для новой станции можно добавить свою метку в text table.

В `radioschedule.zmt` 79–80 верхних элементов с полем `_0x6098A50E`; эти ID **не совпадают** с хешами
станций (кроме WWFM) и не разрешаются name list. Связь расписания со станцией/треками (`_0x3B53A876`,
`_0xA734530E`, `_0x53A1DF3D`) пока не разобрана — это главный блокер для добавления новой станции.

### 1.3 Расписание эфира [проверено частично]

`levels.rpf/levels/americas/audio/radioschedule.rpf/radioschedule.zmt` → XML **14.5 МБ**:

- заголовок: два таймстампа (`1741913093864`, `1741942846028`);
- массив из **80 элементов**; внутри — длинные списки треков: время (напр. `222360`, `432529`, `653266`, …)
  и 32-битные хеши (`0x2BE42A81` → `0xE63AE416`, `0x27C274DC`, `0xED324B9A`, `0x940B816F`, `0xA5DF1CAE` —
  циклическая последовательность). Назначение полей не подтверждено.

### 1.4 Чего не нашли [проверено]

- Текстур логотипов станций по именам `*radio*`, `*station*`, `*fm*`, `*vcrr*` в `textures.rpf` нет
  (в `ui_hud.rpf` — только блипы). Вероятно, лежат в texture stores `data/ttdb/**` или под хешами.
- Текстовые метки названий станций в `data.rpf/data/lang/*` не искали.

## 2. Как добавить НОВУЮ станцию (не заменяя существующие)

| Путь | Суть | Плюсы | Минусы | Статус у нас |
|---|---|---|---|---|
| **A. Нативный звук через аудиодвижок** | Наша станция — объекты audio-config (class-16 → class-21 → class-2/17 и т.д.), свой AWC-пак, метки, иконка; звук идёт через `audRadioStation`/class-208 stream/voice объекты игры | Радио становится частью игры (мировой звук, без внешнего плеера) | Нужно повторить всю цепочку объектов и открыть поток; сложно, формат не документирован | **Единственный путь.** Пройдено: регистрация, имя, иконка, категория, треклист, class-208, чтение AWC, провайдер нашего трека создаётся (v0.37.0+, v0.40.0). Полного звучания нет: A1 (сталл `s1`, H-DECODE) и A2 (ветка `4→5`) — см. `PROJECT_STATE.md` |
| **B. Данные (RPF9-мод)** | Дописать запись в `radiostationmetadata.zmt`, добавить AWC-пак, метки, иконку; пересобрать `data.rpf`/`audio.rpf`/`textures.rpf` через `vicerpf mod` | «Нативно» для игры | Формат метаданных и расписания не документирован; музыкальные паки — AWC со своими id и метаданными; расписание 14.5 МБ | **Основной путь.** Тест замены треков Flash FM 18.12.2026 проведён и полностью откатан: цель — только новые станции, чужие треки не трогаем |

### B1. Замена трека внутри существующей станции [проверено инструментом 18.12.2026]

1. `vicerpf --exe <game.exe> convert <game>/audio.rpf/sfx/core.radiostation.flash_fm.rpf -o work/flash_fm`
   — AWC → `<имя>.awc.opus` (48 кГц, stereo; один файл на звук/поток).
2. Своё аудио → Ogg Opus: `ffmpeg -i in.ogg -ar 48000 -ac 2 -c:a libopus -b:a 128k -frame_duration 20 -application audio <имя>.awc.opus`.
   Нельзя использовать 2.5 мс кадры/low-delay: pre-skip должен быть 312, иначе vicerpf откажет.
3. Папка мода повторяет путь архива (`audio.rpf/sfx/core.radiostation.flash_fm.rpf/<имя>.awc.opus`),
   `vicerpf --layer vodka mod init <папка> --name ... --game <game>`, затем `mod check`, `mod install`.
   20 замен прошли: `0 errors, 0 warnings`; пересобранный `audio.rpf` (27 ГБ) был прочитан обратно —
   `good_4_u.awc` декодировался как наш трек длительностью 20.068 с. Хеш `.opus` после сборки отличался
   от входного: vicerpf перекладывает пакеты в страницы с новым seek-table (ожидаемо).
4. Тест **полностью откатан** командой
   `vicerpf --layer vodka mod uninstall <game> <name> --mods C:\unreal_project\VODKA\mods`;
   после отката `good_4_u.awc` снова имеет исходную длительность 169.597 с.
5. Ограничение: это **замена треков существующей станции**, не новая станция. Владелец прямо
   указал, что такой подход не является целью мода; ниже — разбор для добавления новых станций.

## 3. Что делает Konchelga Radio

Только нативный путь (внешние плееры и WASAPI удалены из проекта 18.12.2026):

1. **Авторство** (`mods/konchelga_radio/tools/native_author.py`): объекты audio-config (station, tracklist, tracks,
   sounds, leaves) в `music_common`/`sounds_common` + наш AWC-пак.
2. **Сборка мода** (`vicerpf mod pack/install`): rebuilt `audio.rpf`, `data.rpf` (метки, иконка,
   `radiostationmetadata.zmt`) через `vicerpf_mods.dll`.
3. **Регистрация**: запись станции в радиоколесе (142 станции, `UI[24] match=true`, имя, иконка).
4. **Открытый вопрос**: class-208 stream/voice объекты и чтение AWC; см. `../PROJECT_STATE.md`.

## 4. Что проверить дальше

- [ ] Сравнить цепочку дескриптора стоковой Flash FM (class-21 → class-98/89/79/68/28/23,
      class-56/3/31, sound-set tracklist class-2) с нашей видимой формой и найти недостающую
      зависимость между class-13 и созданием class-208.
- [ ] Найти иконки и метки станций (texture stores, языковые таблицы), сопоставить 24 записи
      `radiostationmetadata.zmt` с паками.
- [ ] Оценить путь B: можно ли добавить запись в `radiostationmetadata.zmt` и новый AWC-пак так, чтобы
      игра увидела станцию без DLL.
- [ ] Изучить `audRadioStation` (размер `0x660`, метаданные `+0x360`), список полей и хуков; собрать
      минимальный прототип на VISE/ViceHook SDK.

## 5. Как повторить разбор

```powershell
# конвертировать метаданные станций и расписание в XML
vicerpf.exe convert "C:\unreal_project\jeff_alpha_project\data.rpf\data\audio\radiostationmetadata.zmt" -o work\radio
vicerpf.exe convert "C:\unreal_project\jeff_alpha_project\levels.rpf\levels\americas\audio\radioschedule.rpf\radioschedule.zmt" -o work\radio

# посмотреть пак станции
vicerpf.exe ls "C:\unreal_project\jeff_alpha_project\audio.rpf\sfx\core.radiostation.flash_fm.rpf" -l
```


## 6. Стоковая sref-конвенция и кандидат C (сессии 29–36, измерено)

Стоковые радио-цепочки (2289/2289) используют общие class-17 definition-объекты `0xB301223E`
(container) и `0x20E07DFF` (wave); name-хеши банков/волн живут только в class-12 `+0x02/+0x06`
(`+0x02 = joaat('<pack>/<bank>')`, `+0x06 = joaat('<stream name>')`, младшие 29 бит = ID потока AWC).
Кандидат C (v0.13.0) привёл наши звуки к этой конвенции — **проверено запуском: звука всё равно нет**
(сессия 36). Гейт не в форме графа. Текущее состояние и открытые вопросы — `PROJECT_STATE.md`,
реестр опровергнутого — `docs/KONCHELGA_ROADMAP.md`.
