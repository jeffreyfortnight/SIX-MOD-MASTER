import { useEffect, useRef, useState, type ReactNode } from "react";
import { get, set } from "idb-keyval";
import {
  AudioLines,
  SlidersHorizontal,
  Radio,
  Boxes,
  Settings,
  Plus,
  Package,
  Pencil,
  Camera,
  Music2,
  Clock3,
  HardDrive,
  Ellipsis,
  Search,
  GripVertical,
  Pause,
  Play,
  ArrowDownWideNarrow,
  CloudUpload,
  X,
  Trash2,
  Check,
  ImagePlus,
  Download,
  ArrowDown,
  ArrowUp,
  Copy,
  ChevronRight,
  CircleHelp,
  Disc3,
  CloudCheck,
  LoaderCircle,
} from "lucide-react";
import {
  demo,
  time,
  count,
  size,
  uid,
  pack,
  restore,
  download,
  readTrack,
  square,
  LOCALES,
  type Station,
  type Track,
  type Build,
} from "./studio";
import { Player, Art } from "./Player";
import { Release } from "./Release";
import { getBridge, toArrayBuffer } from "./bridge";

const tabs = ["Редактор", "Мои станции", "Сборки", "Release"];
function Modal({
  name,
  children,
  close,
}: {
  name: string;
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <section>
        <div className="modalhead">
          <h2>{name}</h2>
          <button title="Закрыть" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </section>
    </dialog>
  );
}
function Signal() {
  return (
    <span className="signal">
      {Array.from({ length: 66 }, (_, i) => (
        <i
          key={i}
          style={{
            height:
              4 + Math.abs(Math.sin(24 * i) * Math.cos(i * 0.17)) * 36 + "px",
          }}
        />
      ))}
    </span>
  );
}
function Logo() {
  return (
    <div className="logo" aria-label="SIX Radio Editor">
      <svg width="89" height="52" viewBox="0 0 100 60" fill="currentColor">
        <path
          d="M1 54L23 49 14 49 78 40 56 46 96 41 71 48 82 48 9 59 27 54Z"
          fill="var(--pink)"
        />
        <path d="M43 8L37 18 38 15Q26 16 17 23Q41 20 33 33Q26 44 1 49L6 44 1 46 7 36 8 39Q18 37 23 32Q-2 36 8 23L4 25Q15 11 43 8ZM48 10L59 6 41 43 32 45 35 39 31 43ZM58 9L70 5 72 16 94 1 85 10 100 3 76 25 87 43 73 38 68 30 43 49 49 41 44 43 64 22Z" />
      </svg>
      <b>
        RADIO
        <br />
        EDITOR
      </b>
    </div>
  );
}

export default function App() {
  const [stations, store] = useState<Station[]>([demo]),
    [active, activate] = useState("chaos"),
    [builds, archive] = useState<Build[]>([]),
    [ready, init] = useState(false),
    [saved, save] = useState("Сохранено");
  const [tab, go] = useState(0),
    [modal, show] = useState(""),
    [notice, say] = useState(""),
    [busy, work] = useState(""),
    [drag, hover] = useState(""),
    [query, search] = useState(""),
    [searching, find] = useState(false);
  const [playing, play] = useState(false),
    [current, select] = useState(""),
    [editing, edit] = useState(""),
    [draft, write] = useState(""),
    [artist, credit] = useState(""),
    [iconUrl, setIconUrl] = useState(""),
    [urlBusy, setUrlBusy] = useState(false),
    [motion, animate] = useState(localStorage.sixMotion !== "no");
  const backup = useRef<HTMLInputElement>(null),
    photo = useRef<HTMLInputElement>(null),
    music = useRef<HTMLInputElement>(null),
    dragId = useRef("");
  const station = stations.find((s) => s.id === active) || stations[0],
    { tracks, cover, name } = station,
    track = tracks.find((t) => t.id === current) || tracks[0],
    selected = tracks.find((t) => t.id === editing);
  const filtered = tracks.filter((t) =>
    `${t.title} ${t.artist}`.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const bytes = tracks.reduce((a, t) => a + t.size, 0),
    duration = tracks.reduce((a, t) => a + t.seconds, 0);
  useEffect(() => {
    let alive = true;
    get("six-v1")
      .then((v) => {
        if (!alive) return;
        if (v) {
          store(v.stations);
          activate(v.active);
          archive(v.builds);
        }
        init(true);
      })
      .catch(() => say("Нет доступа к локальным данным"));
    return () => {
      alive = false;
    };
  }, []);
  useEffect(() => {
    if (!ready) return;
    let live = true;
    save("Сохранение…");
    set("six-v1", { stations, active, builds })
      .then(() => {
        if (live) save("Сохранено");
      })
      .catch(() => {
        if (live) {
          save("Не сохранено");
          say("Ошибка записи. Проверьте место на диске.");
        }
      });
    return () => {
      live = false;
    };
  }, [ready, stations, active, builds]);
  useEffect(() => {
    const id = setTimeout(() => say(""), 3800);
    return () => clearTimeout(id);
  }, [notice]);
  useEffect(() => {
    const cancel = (e: DragEvent) => e.preventDefault();
    window.addEventListener("dragover", cancel);
    window.addEventListener("drop", cancel);
    return () => {
      window.removeEventListener("dragover", cancel);
      window.removeEventListener("drop", cancel);
    };
  }, []);
  function update(data: Partial<Station>) {
    store((prev) =>
      prev.map((s) => (s.id === station.id ? { ...s, ...data } : s)),
    );
  }
  async function importBackup(file?: File) {
    if (!file) return;
    work("Открытие архива…");
    try {
      create(await restore(file));
      say("Станция восстановлена как новый проект");
    } catch {
      say("Не удалось открыть ZIP. Выберите архив SIX Radio Editor.");
    } finally {
      work("");
    }
  }
  function open(s: Station) {
    activate(s.id);
    select("");
    play(false);
    show("");
    go(0);
    search("");
    find(false);
  }
  function create(s: Station) {
    store([s, ...stations]);
    open(s);
  }
  function promptName(fresh: boolean) {
    write(fresh ? "" : name);
    show(fresh ? "Новая станция" : "Название станции");
  }
  function move(id: string, target: number) {
    if (track) select(track.id);
    const list = [...tracks],
      i = list.findIndex((t) => t.id === id);
    if (i < 0) return;
    list.splice(target, 0, ...list.splice(i, 1));
    update({ tracks: list });
    show("");
  }
  async function picture(file?: File) {
    hover("");
    if (!file || busy) return;
    work("Обработка обложки…");
    try {
      update({ cover: await square(file) });
    } catch {
      say("Выберите корректную картинку PNG, JPG или WebP");
    } finally {
      work("");
    }
  }
  async function loadIconFromUrl() {
    const url = iconUrl.trim();
    if (!url || urlBusy) return;
    const bridge = getBridge();
    if (!bridge) {
      say("Icon from URL is available in the desktop app only");
      return;
    }
    setUrlBusy(true);
    try {
      const res = await bridge.iconFromUrl(url);
      if (!res.ok || !res.bytes) {
        say(res.error || "Could not load the image");
        return;
      }
      const blob = new Blob([toArrayBuffer(res.bytes)], {
        type: res.contentType || "image/png",
      });
      update({ cover: await square(blob) });
      close();
      setIconUrl("");
      say("Icon updated (768×768 PNG)");
    } catch (err) {
      say(err instanceof Error ? err.message : "Could not load the image");
    } finally {
      setUrlBusy(false);
    }
  }
  async function add(files: FileList | null) {
    hover("");
    if (!files?.length || busy) return;
    const all = [...tracks];
    let skipped = 0;
    let i = 0;
    for (const f of Array.from(files)) {
      work(`Импорт ${++i} / ${files.length}`);
      try {
        if (all.some((t) => t.source === f.name && t.size === f.size)) {
          skipped++;
          continue;
        }
        all.push(await readTrack(f));
      } catch {
        skipped++;
      }
    }
    update({ tracks: all });
    search("");
    find(false);
    work("");
    say(
      `Добавлено: ${all.length - tracks.length}` +
        (skipped ? ` · Повторы или неподдерживаемые файлы: ${skipped}` : ""),
    );
  }
  async function build() {
    show("");
    work("Сборка…");
    try {
      const item = await pack(station, (p) => work(`Сборка · ${p}%`));
      archive([item, ...builds]);
      download(item.zip, item.file);
      go(2);
      say("Пакет исходников создан");
    } catch {
      say("Не удалось собрать архив. Проверьте исходные файлы.");
    } finally {
      work("");
    }
  }
  function start(t: Track) {
    select(t.id);
    play(track?.id === t.id ? !playing : true);
  }
  const icon = <img src={cover || "./icon.png"} alt="" />;
  const path = modal === "Новая станция";
  const close = () => show("");
  return (
    <div className={"studio " + (motion ? "" : "still")}>
      <header>
        <Logo />
        <nav>
          {[SlidersHorizontal, Radio, Boxes, CloudUpload].map((Icon, i) => (
            <button
              key={i}
              className={tab === i ? "active" : ""}
              onClick={() => go(i)}
            >
              <Icon size={19} />
              {tabs[i]}
            </button>
          ))}
        </nav>
        <div className="tools">
          <button title="Справка" onClick={() => show("Справка")}>
            <CircleHelp size={20} />
          </button>
          <button title="Настройки" onClick={() => show("Настройки")}>
            <Settings size={21} />
          </button>
          <button className="outline" onClick={() => promptName(true)}>
            <Plus size={18} />
            Новая станция
          </button>
        </div>
      </header>
      <main key={tab}>
        {tab === 0 ? (
          <>
            <section className="hero">
              <div className="sparks">
                {Array.from({ length: 24 }, (_, i) => (
                  <i
                    key={i}
                    style={{
                      left: ((i * 17) % 100) + "%",
                      animationDelay: `-${i * 1.71}s`,
                    }}
                  />
                ))}
              </div>
              <button
                className={"cover " + (drag === "icon" ? "over" : "")}
                title="Выбрать или перетащить обложку"
                onClick={() => photo.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  hover("icon");
                }}
                onDragLeave={() => hover("")}
                onDrop={(e) => {
                  e.preventDefault();
                  picture(e.dataTransfer.files[0]);
                }}
              >
                {cover ? (
                  <>
                    {icon}
                    <span>
                      <Camera size={18} />
                    </span>
                  </>
                ) : (
                  <div>
                    <ImagePlus />
                    <b>Добавить иконку</b>
                    <small>PNG, JPG, WebP</small>
                  </div>
                )}
              </button>
              <div className="details">
                <div className="eyebrow">
                  <Radio size={19} />
                  РАДИОСТАНЦИЯ
                </div>
                <div className="title">
                  <h1
                    style={{
                      fontSize:
                        name.length > 10
                          ? `clamp(24px,${Math.max(2, 60 / name.length)}vw,68px)`
                          : undefined,
                    }}
                    title={name}
                  >
                    {name}
                  </h1>
                  <button
                    title="Переименовать станцию"
                    onClick={() => promptName(false)}
                  >
                    <Pencil size={19} />
                  </button>
                </div>
                <div className="stats">
                  <span>
                    <Music2 />
                    {count(tracks.length)}
                  </span>
                  <i />
                  <span>
                    <Clock3 />
                    {time(duration)}
                  </span>
                  <i />
                  <span>
                    <HardDrive />
                    {size(bytes)}
                  </span>
                </div>
                <div className="actions">
                  <button
                    className="primary"
                    onClick={() => show("Собрать мод")}
                  >
                    <Package size={21} />
                    Собрать мод
                  </button>
                  <button
                    className="more"
                    title="Действия со станцией"
                    onClick={() => show("Станция")}
                  >
                    <Ellipsis />
                  </button>
                </div>
              </div>
            </section>
            <section className="playlist">
              <div className="bar">
                <h2>
                  <AudioLines />
                  Плейлист
                </h2>
                <div className="saved" title="Локальное автосохранение">
                  <CloudCheck size={17} />
                  {saved}
                </div>
                <div className="options">
                  {searching ? (
                    <div className="search">
                      <Search size={16} />
                      <input
                        value={query}
                        autoFocus
                        onChange={(e) => search(e.target.value)}
                        placeholder="Поиск треков"
                      />
                      <button
                        onClick={() => {
                          search("");
                          find(false);
                        }}
                      >
                        <X size={17} />
                      </button>
                    </div>
                  ) : (
                    <button title="Поиск треков" onClick={() => find(true)}>
                      <Search size={20} />
                    </button>
                  )}
                  <button
                    title="Сортировка"
                    disabled={!tracks.length}
                    onClick={() => show("Сортировка")}
                  >
                    <ArrowDownWideNarrow size={21} />
                  </button>
                </div>
              </div>
              <button
                className={"drop " + (drag === "audio" ? "over" : "")}
                onClick={() => music.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  if (!dragId.current) hover("audio");
                }}
                onDragLeave={() => hover("")}
                onDrop={(e) => {
                  e.preventDefault();
                  add(e.dataTransfer.files);
                }}
              >
                <Signal />
                <CloudUpload size={32} />
                <div>
                  Перетащите музыку сюда или <b>выберите файлы</b>
                  <small>MP3, WAV, FLAC, OGG, M4A, OPUS, AAC</small>
                </div>
                <Signal />
              </button>
              {filtered.map((t) => {
                const chosen = track?.id === t.id;
                return (
                  <div
                    key={t.id}
                    draggable={!query}
                    onDragStart={(e) => {
                      dragId.current = t.id;
                      e.dataTransfer.setData("text/plain", t.id);
                    }}
                    onDragEnd={() => {
                      hover("");
                      dragId.current = "";
                    }}
                    onDragOver={(e) => {
                      e.preventDefault();
                      if (dragId.current) hover(t.id);
                    }}
                    onDrop={(e) => {
                      e.preventDefault();
                      if (dragId.current)
                        move(dragId.current, tracks.indexOf(t));
                      else add(e.dataTransfer.files);
                      hover("");
                    }}
                    className={
                      "row " +
                      (chosen ? "chosen " : "") +
                      (drag === t.id ? "moving" : "")
                    }
                    onDoubleClick={() => start(t)}
                  >
                    <GripVertical className="grip" size={17} />
                    <button
                      className="number"
                      onDoubleClick={(e) => e.stopPropagation()}
                      title={chosen && playing ? "Пауза" : "Слушать"}
                      onClick={() => start(t)}
                    >
                      {chosen ? (
                        <span className={"eq " + (playing ? "live" : "")}>
                          <i />
                          <i />
                          <i />
                          <i />
                        </span>
                      ) : (
                        <span>
                          {String(tracks.indexOf(t) + 1).padStart(2, "0")}
                        </span>
                      )}
                      {chosen && playing ? <Pause /> : <Play />}
                    </button>
                    <button
                      className="song"
                      onDoubleClick={(e) => e.stopPropagation()}
                      onClick={() => start(t)}
                    >
                      <Art track={t} />
                      <strong>{t.title}</strong>
                    </button>
                    <span className="artist">{t.artist}</span>
                    <span className="format">{t.format}</span>
                    <span className="time">{time(t.seconds)}</span>
                    <button
                      title="Действия с треком"
                      onClick={() => {
                        edit(t.id);
                        write(t.title);
                        credit(t.artist);
                        show("Трек");
                      }}
                    >
                      <Ellipsis size={21} />
                    </button>
                  </div>
                );
              })}
              {!filtered.length && (
                <div className="empty">
                  <Disc3 />
                  {tracks.length ? "Нет совпадений" : "Пока нет треков"}
                </div>
              )}
            </section>
          </>
        ) : tab === 3 ? (
          <Release stations={stations} onNotice={say} />
        ) : (
          <section className="library">
            <div className="library-title">
              <h2>{tabs[tab]}</h2>
              {tab === 1 && (
                <button
                  className="outline"
                  onClick={() => backup.current?.click()}
                >
                  <CloudUpload size={18} />
                  Открыть ZIP
                </button>
              )}
            </div>
            {tab === 1 ? (
              stations.map((s) => (
                <button className="entry" key={s.id} onClick={() => open(s)}>
                  {s.cover ? <img src={s.cover} /> : <Radio />}
                  <div>
                    <strong>{s.name}</strong>
                    <small>{count(s.tracks.length)}</small>
                  </div>
                  {s.id === active && <Check className="cyan" />}
                  <ChevronRight />
                </button>
              ))
            ) : builds.length ? (
              builds.map((b) => (
                <div className="entry" key={b.id}>
                  <Package />
                  <div>
                    <strong>{b.name}</strong>
                    <small>
                      {new Date(b.date).toLocaleString("ru")} · Исходники ·{" "}
                      {count(b.count)} · {size(b.zip.size)}
                    </small>
                  </div>
                  <button
                    title="Скачать ZIP"
                    onClick={() => download(b.zip, b.file)}
                  >
                    <Download />
                  </button>
                  <button
                    title="Удалить архив"
                    onClick={() => {
                      edit(b.id);
                      show("Удалить архив?");
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
              ))
            ) : (
              <div className="empty">
                <Package />
                Здесь появятся собранные архивы
                <button className="outline" onClick={() => go(0)}>
                  В редактор
                </button>
              </div>
            )}
          </section>
        )}
      </main>
      <Player
        tracks={tracks}
        track={track}
        playing={playing}
        setPlaying={play}
        select={select}
      />
      <input
        hidden
        ref={backup}
        type="file"
        accept=".zip"
        onChange={(e) => {
          importBackup(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      <input
        hidden
        ref={photo}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => {
          picture(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      <input
        hidden
        multiple
        ref={music}
        type="file"
        accept=".mp3,.wav,.ogg,.flac,.m4a,.opus,.aac"
        onChange={(e) => {
          add(e.target.files);
          e.target.value = "";
        }}
      />
      {modal && (
        <Modal name={modal} close={close}>
          {(path || modal === "Название станции" || modal === "Трек") && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!draft.trim()) return;
                if (path)
                  create({
                    id: uid(),
                    name: draft.trim(),
                    tracks: [],
                    cover: "",
                  });
                else if (modal === "Трек")
                  update({
                    tracks: tracks.map((t) =>
                      t.id === editing
                        ? {
                            ...t,
                            title: draft.trim(),
                            artist: artist.trim() || "Неизвестный исполнитель",
                          }
                        : t,
                    ),
                  });
                else update({ name: draft.trim() });
                close();
              }}
            >
              <label>
                Название
                <input
                  autoFocus
                  required
                  value={draft}
                  maxLength={modal === "Трек" ? 120 : 36}
                  onChange={(e) => write(e.target.value)}
                  placeholder={path ? "Например, Neon FM" : "Название"}
                />
              </label>
              {modal === "Трек" && (
                <label>
                  Исполнитель
                  <input
                    value={artist}
                    maxLength={100}
                    onChange={(e) => credit(e.target.value)}
                  />
                </label>
              )}
              <button className="primary" disabled={!draft.trim()}>
                {path ? "Создать станцию" : "Сохранить"}
              </button>
            </form>
          )}
          {modal === "Трек" && selected && (
            <>
              <div className="pair">
                <button
                  disabled={selected === tracks[0]}
                  onClick={() => move(editing, tracks.indexOf(selected) - 1)}
                >
                  <ArrowUp />
                  Выше
                </button>
                <button
                  disabled={selected === tracks.at(-1)}
                  onClick={() => move(editing, tracks.indexOf(selected) + 1)}
                >
                  <ArrowDown />
                  Ниже
                </button>
              </div>
              <button className="danger" onClick={() => show("Удалить трек?")}>
                <Trash2 />
                Удалить из плейлиста
              </button>
            </>
          )}
          {modal === "Station locales & loudness" && (
            <>
              <p>
                Optional in-game station name per locale for{" "}
                <b>{name || "this station"}</b>. Empty fields fall back to the
                base name. 13 game locales.
              </p>
              <div className="locales">
                {LOCALES.map((locale) => (
                  <label key={locale}>
                    {locale}
                    <input
                      value={station.nameLocales?.[locale] || ""}
                      maxLength={36}
                      placeholder={name}
                      onChange={(e) =>
                        update({
                          nameLocales: {
                            ...(station.nameLocales || {}),
                            [locale]: e.target.value,
                          },
                        })
                      }
                    />
                  </label>
                ))}
              </div>
              <label className="toggle">
                Keep original loudness
                <input
                  type="checkbox"
                  checked={Boolean(station.keepOriginalLoudness)}
                  onChange={() =>
                    update({
                      keepOriginalLoudness: !station.keepOriginalLoudness,
                    })
                  }
                />
              </label>
              {station.keepOriginalLoudness && (
                <p className="rel-warn">
                  Normalization to −10.3 LUFS is skipped: this station&apos;s
                  tracks may be quieter or louder than stock radio and may peak
                  above −1 dBTP.
                </p>
              )}
              <button
                className="primary"
                onClick={() => {
                  const cleaned = Object.fromEntries(
                    Object.entries(station.nameLocales || {}).filter(([, v]) =>
                      v.trim(),
                    ),
                  );
                  update({ nameLocales: cleaned });
                  close();
                  say("Station locales & loudness saved");
                }}
              >
                Save
              </button>
            </>
          )}
          {modal === "Icon from URL" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadIconFromUrl();
              }}
            >
              <label>
                Image URL (http/https)
                <input
                  autoFocus
                  value={iconUrl}
                  onChange={(e) => setIconUrl(e.target.value)}
                  placeholder="https://example.com/cover.png"
                  spellCheck={false}
                />
              </label>
              <p className="rel-hint">
                The image is downloaded by the desktop app (private addresses
                are rejected) and cropped to a 768×768 PNG icon.
              </p>
              <button
                className="primary"
                disabled={!iconUrl.trim() || urlBusy}
              >
                {urlBusy ? "Loading…" : "Load icon"}
              </button>
            </form>
          )}
          {modal === "Станция" && (
            <>
              <button onClick={() => promptName(false)}>
                <Pencil />
                Переименовать
              </button>
              <button
                onClick={() => {
                  close();
                  photo.current?.click();
                }}
              >
                <Camera />
                Сменить иконку
              </button>
              <button
                onClick={() => {
                  setIconUrl("");
                  show("Icon from URL");
                }}
              >
                <CloudUpload />
                Icon from URL
              </button>
              <button onClick={() => show("Station locales & loudness")}>
                <Settings />
                Translations &amp; loudness
              </button>
              <button
                onClick={() =>
                  create({
                    ...station,
                    id: uid(),
                    name: name.slice(0, 27) + " — копия",
                  })
                }
              >
                <Copy />
                Создать копию
              </button>
              <button
                className="danger"
                disabled={stations.length === 1}
                onClick={() => show("Удалить станцию?")}
              >
                <Trash2 />
                Удалить станцию
              </button>
              {stations.length === 1 && (
                <small>
                  Для удаления последней станции сначала создайте новую.
                </small>
              )}
            </>
          )}
          {modal.startsWith("Удалить") && (
            <>
              <p>
                Это действие нельзя отменить. Файлы на диске останутся без
                изменений.
              </p>
              <button
                className="primary"
                onClick={() => {
                  if (modal.includes("архив"))
                    archive(builds.filter((b) => b.id !== editing));
                  else if (modal.includes("трек")) {
                    if (track === selected) {
                      play(false);
                      select("");
                    }
                    update({ tracks: tracks.filter((t) => t.id !== editing) });
                  } else {
                    const rest = stations.filter((s) => s !== station);
                    store(rest);
                    open(rest[0]);
                  }
                  close();
                }}
              >
                Удалить
              </button>
            </>
          )}
          {modal === "Сортировка" &&
            (["title", "artist", "seconds"] as const).map((key, i) => (
              <button
                key={key}
                onClick={() => {
                  if (track) select(track.id);
                  update({
                    tracks: [...tracks].sort((a, b) =>
                      key === "seconds"
                        ? a.seconds - b.seconds
                        : String(a[key]).localeCompare(String(b[key]), "ru"),
                    ),
                  });
                  close();
                }}
              >
                <ArrowDownWideNarrow />
                {["По названию", "По исполнителю", "По длительности"][i]}
              </button>
            ))}
          {modal === "Собрать мод" && (
            <>
              <div className="entry">
                {cover ? icon : <Radio />}
                <div>
                  <strong>{name}</strong>
                  <small>
                    {count(tracks.length)} · {size(bytes)}
                  </small>
                </div>
              </div>
              <p>
                Собрать ZIP исходников одной станции (иконка, аудио,
                station.json) для обмена и резервной копии. Настоящая сборка
                слоя и установка в игру — на вкладке <b>Release</b> (сборка
                всех станций проекта, проверка, установка и откат).
              </p>
              <button
                onClick={() => {
                  close();
                  go(3);
                }}
              >
                <CloudUpload />
                Открыть вкладку Release
              </button>
              {!cover && (
                <button
                  onClick={() => {
                    close();
                    photo.current?.click();
                  }}
                >
                  <ImagePlus />
                  Добавить иконку
                </button>
              )}
              {!tracks.length && (
                <button
                  onClick={() => {
                    close();
                    music.current?.click();
                  }}
                >
                  <Plus />
                  Добавить музыку
                </button>
              )}
              <button
                className="primary"
                disabled={!tracks.length || !cover}
                onClick={build}
              >
                <Download />
                Собрать ZIP
              </button>
            </>
          )}
          {modal === "Настройки" && (
            <>
              <label className="toggle">
                Анимация интерфейса
                <input
                  type="checkbox"
                  checked={motion}
                  onChange={() => {
                    localStorage.sixMotion = motion ? "no" : "yes";
                    animate(!motion);
                  }}
                />
              </label>
              <p>
                Автосохранение включено. Станции и архивы хранятся локально на
                этом устройстве. Для резервной копии скачайте ZIP.
                Восстановление: «Мои станции» → «Открыть ZIP».
              </p>
              <small>SIX RADIO EDITOR · 0.1.0</small>
            </>
          )}
          {modal === "Справка" && (
            <>
              <p>
                Создайте станцию и перетащите картинку на квадрат слева. Иконка
                обрезается по центру.
              </p>
              <p>
                Добавьте музыку через область загрузки. Меняйте порядок треков
                перетаскиванием, а названия и исполнителей — через меню «···».
              </p>
              <p>
                Пробел — пауза или воспроизведение. «Собрать мод» экспортирует
                исходники для дальнейшей обработки в SIX MOD MASTER.
              </p>
            </>
          )}
        </Modal>
      )}
      {busy && (
        <div className="busy">
          <LoaderCircle className="animate-spin" />
          {busy}
        </div>
      )}
      {notice && <div className="toast">{notice}</div>}
    </div>
  );
}
