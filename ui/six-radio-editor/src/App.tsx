import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type ReactNode,
} from "react";
import { get, set } from "idb-keyval";
import {
  AudioLines,
  SlidersHorizontal,
  Radio,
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
  ArrowDown,
  ArrowUp,
  Copy,
  ChevronRight,
  CircleHelp,
  Disc3,
  CloudCheck,
  LoaderCircle,
  PackageOpen,
  FolderOpen,
  RefreshCw,
} from "lucide-react";
import {
  migrateStations,
  time,
  size,
  uid,
  restore,
  readTrack,
  square,
  isIncluded,
  LOCALES,
  hasImportedTracks,
  stationFromImport,
  type Station,
  type Track,
} from "./studio";
import { Player, Art } from "./Player";
import { Release } from "./Release";
import { Setup } from "./Setup";
import { StoragePanel } from "./StoragePanel";
import {
  getBridge,
  toArrayBuffer,
  type BaseLayer,
  type BaseStation,
  type ImportCandidate,
  type ImportLayerResult,
} from "./bridge";
import {
  I18nProvider,
  useI18n,
  tracksWord,
  stationsWord,
  hasKey,
  type Key,
  type Lang,
} from "./i18n";

type ModalKind =
  | ""
  | "new"
  | "rename"
  | "track"
  | "station"
  | "sort"
  | "settings"
  | "help"
  | "deleteTrack"
  | "deleteStation"
  | "locales"
  | "iconUrl"
  | "base"
  | "import";

type Notice = { text: string; action?: { label: string; run: () => void } };

function Modal({
  title,
  wide,
  children,
  close,
}: {
  title: string;
  wide?: boolean;
  children: ReactNode;
  close: () => void;
}) {
  const { t } = useI18n();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      className={wide ? "wide" : undefined}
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
          <h2>{title}</h2>
          <button title={t("common.close")} onClick={close}>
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

function initialLang(): Lang {
  try {
    return localStorage.sixLang === "en" ? "en" : "ru";
  } catch {
    return "ru";
  }
}

function readBackground(): string {
  try {
    const value = localStorage.sixBackground || "";
    return /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(value)
      ? value
      : "";
  } catch {
    return "";
  }
}

async function backgroundData(blob: Blob): Promise<string> {
  if (!["image/png", "image/jpeg", "image/webp"].includes(blob.type))
    throw Error("bg_invalid");
  const bitmap = await createImageBitmap(blob);
  const scale = Math.min(1, 1920 / Math.max(bitmap.width, bitmap.height));
  const width = Math.max(1, Math.round(bitmap.width * scale));
  const height = Math.max(1, Math.round(bitmap.height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "#0a0c14";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  return canvas.toDataURL("image/jpeg", 0.85);
}

export default function App() {
  const [lang, setLangState] = useState<Lang>(initialLang);
  const setLang = (l: Lang) => {
    try {
      localStorage.sixLang = l;
    } catch {
      // settings persistence is best-effort
    }
    setLangState(l);
  };
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  return (
    <I18nProvider lang={lang} setLang={setLang}>
      <Studio />
    </I18nProvider>
  );
}

function Studio() {
  const { t, lang, setLang } = useI18n();
  const [stations, store] = useState<Station[]>([]),
    [active, activate] = useState(""),
    [ready, init] = useState(false),
    [saved, save] = useState<Key>("app.saved");
  const [tab, go] = useState(0),
    [modal, show] = useState<ModalKind>(""),
    [notice, say] = useState<Notice | null>(null),
    [busy, work] = useState(""),
    [drag, hover] = useState(""),
    [query, search] = useState(""),
    [searching, find] = useState(false);
  const [playing, play] = useState(false),
    [current, select] = useState(""),
    [marked, mark] = useState(""),
    [editing, edit] = useState(""),
    [draft, write] = useState(""),
    [artist, credit] = useState(""),
    [iconUrl, setIconUrl] = useState(""),
    [urlBusy, setUrlBusy] = useState(false),
    [baseLayer, setBaseLayer] = useState<BaseLayer | null>(null),
    [baseError, setBaseError] = useState(""),
    [baseView, setBaseView] = useState<BaseStation | null>(null),
    [setupChecked, setSetupChecked] = useState(false),
    [setupBlocking, setSetupBlocking] = useState(() =>
      Boolean(getBridge()?.setup),
    ),
    [setupEdit, setSetupEdit] = useState(false),
    [motion, animate] = useState(localStorage.sixMotion !== "no"),
    [bg, setBg] = useState(readBackground),
    [deleteId, setDeleteId] = useState(""),
    [impCands, setImpCands] = useState<ImportCandidate[] | null>(null),
    [impSelected, setImpSelected] = useState(""),
    [impScanning, setImpScanning] = useState(false),
    [impBusy, setImpBusy] = useState(false),
    [impError, setImpError] = useState(""),
    [impResult, setImpResult] = useState<ImportLayerResult | null>(null);
  const backup = useRef<HTMLInputElement>(null),
    photo = useRef<HTMLInputElement>(null),
    music = useRef<HTMLInputElement>(null),
    backdrop = useRef<HTMLInputElement>(null),
    dragId = useRef(""),
    previewCache = useRef(new Map<string, Blob>());
  const station = stations.find((s) => s.id === active) || stations[0],
    tracks = station?.tracks ?? [],
    cover = station?.cover ?? "",
    name = station?.name ?? "",
    track = tracks.find((x) => x.id === current) || tracks[0],
    selected = tracks.find((x) => x.id === editing);
  const filtered = tracks.filter((x) =>
    `${x.title} ${x.artist}`.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const markedVisible = Boolean(
    marked && filtered.some((x) => x.id === marked),
  );
  const bytes = tracks.reduce((a, x) => a + x.size, 0),
    duration = tracks.reduce((a, x) => a + x.seconds, 0);

  useEffect(() => {
    let alive = true;
    get("six-v1")
      .then((v) => {
        if (!alive) return;
        if (v && Array.isArray(v.stations)) {
          const loaded: Station[] = migrateStations(v.stations);
          store(loaded);
          activate(
            typeof v.active === "string" ? v.active : (loaded[0]?.id ?? ""),
          );
        }
        init(true);
      })
      .catch(() => {
        if (!alive) return;
        say({ text: t("app.noLocal") });
        init(true);
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (!ready) return;
    let live = true;
    save("app.saving");
    set("six-v1", { stations, active })
      .then(() => {
        if (live) save("app.saved");
      })
      .catch(() => {
        if (live) {
          save("app.notSaved");
          say({ text: t("app.writeError") });
        }
      });
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, stations, active]);
  useEffect(() => {
    const bridge = getBridge();
    if (!bridge?.setup) {
      setSetupChecked(true);
      return;
    }
    let alive = true;
    bridge
      .setup()
      .then((rep) => {
        if (!alive) return;
        if (rep && rep.fields) {
          setSetupBlocking(rep.setupDone !== true);
        }
      })
      .catch(() => {
        // setup probe failed: keep working, Release reports the exact environment error
      })
      .finally(() => {
        if (alive) setSetupChecked(true);
      });
    return () => {
      alive = false;
    };
  }, []);
  useEffect(() => {
    if (!setupChecked || setupBlocking) return;
    const bridge = getBridge();
    if (!bridge?.library) {
      setBaseError("bridge");
      return;
    }
    let alive = true;
    setBaseError("");
    bridge
      .library()
      .then((res) => {
        if (!alive) return;
        if (res && res.ok && res.base_layer) {
          setBaseLayer(res.base_layer);
          setBaseError("");
        } else setBaseError(String(res?.error || res?.code || "unavailable"));
      })
      .catch((err: unknown) => {
        if (alive) setBaseError(String(err));
      });
    return () => {
      alive = false;
    };
  }, [setupChecked, setupBlocking]);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => say(null), notice.action ? 8000 : 3800);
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
    if (!station) return;
    const id = station.id;
    store((prev) => prev.map((s) => (s.id === id ? { ...s, ...data } : s)));
  }
  function setIncluded(id: string, included: boolean) {
    store((prev) => prev.map((s) => (s.id === id ? { ...s, included } : s)));
  }
  function moveStation(id: string, dir: -1 | 1) {
    store((prev) => {
      const i = prev.findIndex((s) => s.id === id);
      const j = i + dir;
      if (i < 0 || j < 0 || j >= prev.length) return prev;
      const next = [...prev];
      const [item] = next.splice(i, 1);
      next.splice(j, 0, item);
      return next;
    });
  }
  async function scanImportCandidates() {
    const bridge = getBridge();
    setImpResult(null);
    setImpError("");
    if (!bridge?.listImportCandidates) {
      setImpCands([]);
      setImpError(t("imp.noBridge"));
      return;
    }
    setImpScanning(true);
    try {
      const res = await bridge.listImportCandidates({ limit: 30 });
      if (res.ok && Array.isArray(res.candidates)) {
        const list = res.candidates;
        setImpCands(list);
        setImpSelected((prev) =>
          prev && prev.trim() ? prev : (list[0]?.layer_dir ?? ""),
        );
      } else {
        setImpCands([]);
        setImpError(String(res.error || res.code || "error"));
      }
    } catch (err) {
      setImpCands([]);
      setImpError(String(err));
    } finally {
      setImpScanning(false);
    }
  }
  function openImport() {
    setImpCands(null);
    setImpSelected("");
    setImpResult(null);
    setImpError("");
    show("import");
    scanImportCandidates();
  }
  async function pickImportFolder() {
    const bridge = getBridge();
    if (!bridge?.pickFolder) return;
    const res = await bridge.pickFolder({
      kind: "dir",
      title: t("imp.pickFolder"),
    });
    if (res.ok && res.path) {
      const dir = res.path;
      const manual: ImportCandidate = {
        layer_dir: dir,
        name: dir.split(/[\\/]/).filter(Boolean).pop() || dir,
        version: null,
        kind: "manual",
        modified: Date.now(),
      };
      setImpCands((prev) => [
        manual,
        ...(prev || []).filter((c) => c.layer_dir !== dir),
      ]);
      setImpSelected(dir);
      setImpResult(null);
      setImpError("");
    }
  }
  async function runImport() {
    const bridge = getBridge();
    if (!bridge?.importLayerStations || !impSelected || impBusy) return;
    setImpBusy(true);
    setImpError("");
    setImpResult(null);
    try {
      const res = await bridge.importLayerStations({ layerDir: impSelected });
      setImpResult(res);
      if (res.ok) {
        const found = Array.isArray(res.stations) ? res.stations : [];
        if (found.length) {
          const added = found.map((st) => stationFromImport(st));
          // Append at the end: the station list order is the wheel order.
          store((prev) => [...prev, ...added]);
          previewCache.current.clear();
          say({
            text: t("imp.done", {
              stations: added.length,
              tracks: added.reduce((a, x) => a + x.tracks.length, 0),
            }),
          });
        } else {
          setImpError(t("imp.noneFound"));
        }
      } else {
        setImpError(String(res.error || res.code || "error"));
      }
    } catch (err) {
      setImpError(String(err));
    } finally {
      setImpBusy(false);
    }
  }
  async function resolvePreview(tr: Track): Promise<Blob | null> {
    if (!tr.awcRef) return null;
    const hit = previewCache.current.get(tr.awcRef);
    if (hit) return hit;
    const bridge = getBridge();
    if (!bridge?.awcPreview) return null;
    const res = await bridge.awcPreview({ awcRef: tr.awcRef });
    if (!res.ok || !res.dataBase64)
      throw new Error(String(res.error || res.code || "preview"));
    const bin = atob(res.dataBase64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const blob = new Blob([bytes], { type: res.mime || "audio/ogg" });
    previewCache.current.set(tr.awcRef, blob);
    return blob;
  }
  function removeStation(target: Station) {
    const rest = stations.filter((s) => s.id !== target.id);
    store(rest);
    if (target.id === active || target.id === station?.id) {
      activate(rest[0]?.id ?? "");
      select("");
      mark("");
      play(false);
    }
    show("");
  }
  async function chooseBackground(file?: File) {
    if (!file) return;
    let url: string;
    try {
      url = await backgroundData(file);
    } catch {
      say({ text: t("app.bgBad") });
      return;
    }
    try {
      localStorage.sixBackground = url;
      setBg(url);
    } catch {
      say({ text: t("app.bgSaveError") });
    }
  }
  function removeBackground() {
    try {
      localStorage.removeItem("sixBackground");
    } catch {
      // best-effort
    }
    setBg("");
  }
  function open(s: Station) {
    activate(s.id);
    select("");
    mark("");
    play(false);
    show("");
    go(0);
    search("");
    find(false);
  }
  function create(s: Station) {
    store((prev) => [s, ...prev]);
    open(s);
  }
  async function importBackup(file?: File) {
    if (!file) return;
    work(t("app.zipBusy"));
    try {
      create(await restore(file, t("common.unknownArtist")));
      say({ text: t("app.zipRestored") });
    } catch {
      say({ text: t("app.zipFailed") });
    } finally {
      work("");
    }
  }
  function promptName(fresh: boolean) {
    write(fresh ? "" : name);
    show(fresh ? "new" : "rename");
  }
  function move(id: string, target: number) {
    if (!station) return;
    const list = [...tracks],
      i = list.findIndex((x) => x.id === id);
    if (i < 0) return;
    list.splice(target, 0, ...list.splice(i, 1));
    update({ tracks: list });
  }
  async function picture(file?: File) {
    hover("");
    if (!file || busy) return;
    work(t("app.coverBusy"));
    try {
      update({ cover: await square(file) });
    } catch {
      say({ text: t("app.coverBad") });
    } finally {
      work("");
    }
  }
  async function loadIconFromUrl() {
    const url = iconUrl.trim();
    if (!url || urlBusy) return;
    const bridge = getBridge();
    if (!bridge) {
      say({ text: t("app.iconUrlDesktopOnly") });
      return;
    }
    setUrlBusy(true);
    try {
      const res = await bridge.iconFromUrl(url);
      if (!res.ok || !res.bytes) {
        say({ text: res.error || t("app.iconUrlFailed") });
        return;
      }
      const blob = new Blob([toArrayBuffer(res.bytes)], {
        type: res.contentType || "image/png",
      });
      update({ cover: await square(blob) });
      show("");
      setIconUrl("");
      say({ text: t("app.iconUpdated") });
    } catch {
      say({ text: t("app.iconUrlFailed") });
    } finally {
      setUrlBusy(false);
    }
  }
  async function add(files: FileList | null) {
    hover("");
    if (!files?.length || busy || !station) return;
    const all = [...tracks];
    const unknown = t("common.unknownArtist");
    let skipped = 0;
    let i = 0;
    for (const f of Array.from(files)) {
      work(t("app.importing", { i: ++i, n: files.length }));
      try {
        if (all.some((x) => x.source === f.name && x.size === f.size)) {
          skipped++;
          continue;
        }
        all.push(await readTrack(f, unknown));
      } catch {
        skipped++;
      }
    }
    update({ tracks: all });
    search("");
    find(false);
    work("");
    const ok = all.length - tracks.length;
    say({
      text: skipped
        ? t("app.addedSkipped", { ok, bad: skipped })
        : t("app.added", { n: ok }),
    });
  }
  function removeTrack(id: string, undoable: boolean) {
    const st = station;
    if (!st) return;
    const index = st.tracks.findIndex((x) => x.id === id);
    if (index < 0) return;
    const item = st.tracks[index];
    if (track?.id === id) {
      play(false);
      select("");
    }
    update({ tracks: st.tracks.filter((x) => x.id !== id) });
    if (marked === id) mark("");
    if (undoable) {
      const stationId = st.id;
      say({
        text: t("app.trackDeleted"),
        action: {
          label: t("common.undo"),
          run: () =>
            store((prev) =>
              prev.map((s) => {
                if (s.id !== stationId || s.tracks.some((x) => x.id === item.id))
                  return s;
                const list = [...s.tracks];
                list.splice(Math.min(index, list.length), 0, item);
                return { ...s, tracks: list };
              }),
            ),
        },
      });
    }
  }
  function start(x: Track) {
    select(x.id);
    play(track?.id === x.id ? !playing : true);
  }
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
      if (document.querySelector("dialog")) return;
      const el = document.activeElement as HTMLElement | null;
      const tag = el?.tagName;
      if (
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        el?.isContentEditable
      )
        return;
      if (e.key === "Delete") {
        if (!markedVisible || e.repeat) return;
        e.preventDefault();
        removeTrack(marked, true);
      } else if (e.key === "Escape" && marked) {
        mark("");
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  useEffect(() => {
    const activeBridge = Boolean(getBridge());
    const inSetup = activeBridge && (setupBlocking || setupEdit);
    if (inSetup || !track) {
      play(false);
      if (current) select("");
    }
  }, [setupBlocking, setupEdit, track, current]);
  const icon = <img src={cover || "./icon.png"} alt="" />;
  const bridge = getBridge();
  const showSetup = Boolean(bridge) && (setupBlocking || setupEdit);
  const showPlayer = !showSetup && Boolean(track);
  const close = () => show("");
  const titles: Record<Exclude<ModalKind, "">, string> = {
    new: t("dlg.newStation"),
    rename: t("dlg.renameStation"),
    track: t("dlg.track"),
    station: t("dlg.station"),
    sort: t("dlg.sort"),
    settings: t("dlg.settings"),
    help: t("dlg.help"),
    deleteTrack: t("dlg.deleteTrack"),
    deleteStation: t("dlg.deleteStation"),
    locales: t("dlg.locales"),
    iconUrl: t("dlg.iconUrl"),
    base: t("dlg.baseStation"),
    import: t("dlg.import"),
  };
  const tabList = [
    { Icon: SlidersHorizontal, label: t("tab.editor") },
    { Icon: Radio, label: t("tab.stations") },
    { Icon: CloudUpload, label: t("tab.release") },
  ];
  return (
    <div
      className={
        "studio " + (motion ? "" : "still") + (showPlayer ? "" : " no-player")
      }
      data-setup={showSetup ? "open" : "closed"}
      style={
        bg ? ({ "--bg-image": `url("${bg}")` } as CSSProperties) : undefined
      }
    >
      <header>
        <Logo />
        <nav>
          {tabList.map(({ Icon, label }, i) => (
            <button
              key={i}
              className={tab === i ? "active" : ""}
              disabled={setupBlocking}
              onClick={() => {
                if (!setupBlocking) go(i);
              }}
            >
              <Icon size={19} />
              {label}
            </button>
          ))}
        </nav>
        <div className="tools">
          <button title={t("head.help")} onClick={() => show("help")}>
            <CircleHelp size={20} />
          </button>
          <button title={t("head.settings")} onClick={() => show("settings")}>
            <Settings size={21} />
          </button>
          {!setupBlocking && (
            <button className="outline" onClick={() => promptName(true)}>
              <Plus size={18} />
              {t("head.newStation")}
            </button>
          )}
        </div>
      </header>
      <main key={tab}>
        {showSetup ? (
          <Setup
            bridge={bridge!}
            editMode={!setupBlocking}
            onDone={() => {
              setSetupBlocking(false);
              setSetupEdit(false);
              say({ text: t("setup.savedOk") });
            }}
            onCancel={setupBlocking ? undefined : () => setSetupEdit(false)}
          />
        ) : tab === 0 ? (
          station ? (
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
                  title={t("hero.coverHint")}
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
                      <b>{t("hero.addIcon")}</b>
                      <small>PNG, JPG, WebP</small>
                    </div>
                  )}
                </button>
                <div className="details">
                  <div className="eyebrow">
                    <Radio size={19} />
                    {t("hero.eyebrow")}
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
                      title={t("hero.rename")}
                      onClick={() => promptName(false)}
                    >
                      <Pencil size={19} />
                    </button>
                  </div>
                  <div className="stats">
                    <span>
                      <Music2 />
                      {tracksWord(lang, tracks.length)}
                    </span>
                    <i />
                    <span>
                      <Clock3 />
                      {time(duration)}
                    </span>
                    <i />
                    <span>
                      <HardDrive />
                      {size(bytes, lang)}
                    </span>
                  </div>
                  <div className="actions">
                    <button className="primary" onClick={() => go(2)}>
                      <Package size={21} />
                      {t("hero.build")}
                    </button>
                    <button
                      className="more"
                      title={t("hero.more")}
                      onClick={() => show("station")}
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
                    {t("playlist.title")}
                  </h2>
                  {markedVisible && (
                    <span className="selhint">
                      <kbd>Del</kbd>
                      {t("playlist.delHint")}
                    </span>
                  )}
                  <div className="saved" title={t("playlist.savedHint")}>
                    <CloudCheck size={17} />
                    {t(saved)}
                  </div>
                  <div className="options">
                    {searching ? (
                      <div className="search">
                        <Search size={16} />
                        <input
                          value={query}
                          autoFocus
                          onChange={(e) => search(e.target.value)}
                          placeholder={t("playlist.search")}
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
                      <button
                        title={t("playlist.search")}
                        onClick={() => find(true)}
                      >
                        <Search size={20} />
                      </button>
                    )}
                    <button
                      title={t("playlist.sort")}
                      disabled={!tracks.length}
                      onClick={() => show("sort")}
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
                    {t("playlist.dropPre")} <b>{t("playlist.dropChoose")}</b>
                    <small>MP3, WAV, FLAC, OGG, M4A, OPUS, AAC</small>
                  </div>
                  <Signal />
                </button>
                {filtered.map((x) => {
                  const chosen = track?.id === x.id;
                  const picked = marked === x.id;
                  return (
                    <div
                      key={x.id}
                      draggable={!query}
                      onDragStart={(e) => {
                        dragId.current = x.id;
                        e.dataTransfer.setData("text/plain", x.id);
                      }}
                      onDragEnd={() => {
                        hover("");
                        dragId.current = "";
                      }}
                      onDragOver={(e) => {
                        e.preventDefault();
                        if (dragId.current) hover(x.id);
                      }}
                      onDrop={(e) => {
                        e.preventDefault();
                        if (dragId.current)
                          move(dragId.current, tracks.indexOf(x));
                        else add(e.dataTransfer.files);
                        hover("");
                      }}
                      className={
                        "row " +
                        (chosen ? "chosen " : "") +
                        (picked ? "picked " : "") +
                        (drag === x.id ? "moving" : "")
                      }
                      title={t("playlist.rowHint")}
                      onClick={() => mark(x.id)}
                      onDoubleClick={() => start(x)}
                    >
                      <GripVertical className="grip" size={17} />
                      <button
                        className="number"
                        onDoubleClick={(e) => e.stopPropagation()}
                        title={
                          chosen && playing ? t("common.pause") : t("common.play")
                        }
                        onClick={() => start(x)}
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
                            {String(tracks.indexOf(x) + 1).padStart(2, "0")}
                          </span>
                        )}
                        {chosen && playing ? <Pause /> : <Play />}
                      </button>
                      <button
                        className="song"
                        title={t("playlist.rowHint")}
                        onClick={(e) => {
                          e.stopPropagation();
                          mark(x.id);
                        }}
                      >
                        <Art track={x} />
                        <strong>{x.title}</strong>
                      </button>
                      <span className="artist">{x.artist}</span>
                      <span className="format">{x.format}</span>
                      <span className="time">{time(x.seconds)}</span>
                      <button
                        title={t("playlist.trackMenu")}
                        onClick={(e) => {
                          e.stopPropagation();
                          edit(x.id);
                          write(x.title);
                          credit(x.artist);
                          show("track");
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
                    {tracks.length
                      ? t("playlist.emptyNoMatch")
                      : t("playlist.emptyNoTracks")}
                  </div>
                )}
              </section>
            </>
          ) : (
            <section className="library">
              <div className="empty onboard" data-testid="editor-empty">
                <strong>{t("onboard.title")}</strong>
                <p>{t("onboard.text")}</p>
                <div className="pair">
                  <button className="primary" onClick={() => promptName(true)}>
                    <Plus size={18} />
                    {t("head.newStation")}
                  </button>
                  <button
                    className="outline"
                    onClick={() => backup.current?.click()}
                  >
                    <CloudUpload size={18} />
                    {t("lib.openZip")}
                  </button>
                  {bridge?.importLayerStations && (
                    <button className="outline" onClick={openImport}>
                      <PackageOpen size={18} />
                      {t("lib.import")}
                    </button>
                  )}
                </div>
              </div>
            </section>
          )
        ) : tab === 2 ? (
          <Release
            stations={stations}
            baseLayer={baseLayer}
            onToggleStation={setIncluded}
            onNotice={(text) => say({ text })}
          />
        ) : (
          <section className="library">
            <div className="library-title">
              <h2>{t("tab.stations")}</h2>
              <div className="library-actions">
                {bridge?.importLayerStations && (
                  <button
                    className="outline"
                    title={t("imp.hint")}
                    onClick={openImport}
                  >
                    <PackageOpen size={18} />
                    {t("lib.import")}
                  </button>
                )}
                {stations.length > 0 && (
                  <button
                    className="outline"
                    onClick={() => backup.current?.click()}
                  >
                    <CloudUpload size={18} />
                    {t("lib.openZip")}
                  </button>
                )}
              </div>
            </div>
            <div className="lib-section">
              <h3>{t("lib.sectionMine")}</h3>
              <span>
                {stations.length
                  ? `${t("lib.buildCount", {
                      on: stations.filter(isIncluded).length,
                      total: stations.length,
                    })} · ${stationsWord(lang, stations.length)}`
                  : stationsWord(lang, stations.length)}
              </span>
            </div>
            {stations.length ? (
              stations.map((s) => {
                const on = isIncluded(s);
                return (
                  <div
                    className={
                      "entry station-row" +
                      (s.id === active ? " active" : "") +
                      (on ? "" : " off")
                    }
                    key={s.id}
                  >
                    <button
                      type="button"
                      className="entry-main"
                      onClick={() => open(s)}
                    >
                      {s.cover ? <img src={s.cover} alt="" /> : <Radio />}
                      <div>
                        <strong>
                          {s.name}
                          {hasImportedTracks(s) && (
                            <span className="badge cyan">
                              {t("lib.importedBadge")}
                            </span>
                          )}
                        </strong>
                        <small>
                          {tracksWord(lang, s.tracks.length)} ·{" "}
                          {time(s.tracks.reduce((a, x) => a + x.seconds, 0))}
                        </small>
                      </div>
                      {s.id === active && <Check className="cyan" />}
                      <ChevronRight />
                    </button>
                    <div className="entry-actions">
                      <button
                        type="button"
                        className="entry-move"
                        title={t("lib.moveUp")}
                        disabled={stations.findIndex((x) => x.id === s.id) === 0}
                        onClick={() => moveStation(s.id, -1)}
                      >
                        <ArrowUp size={15} />
                      </button>
                      <button
                        type="button"
                        className="entry-move"
                        title={t("lib.moveDown")}
                        disabled={
                          stations.findIndex((x) => x.id === s.id) ===
                          stations.length - 1
                        }
                        onClick={() => moveStation(s.id, 1)}
                      >
                        <ArrowDown size={15} />
                      </button>
                      <button
                        type="button"
                        className={"entry-pill" + (on ? " on" : "")}
                        aria-pressed={on}
                        title={on ? t("lib.toggleOff") : t("lib.toggleOn")}
                        onClick={() => setIncluded(s.id, !on)}
                      >
                        {on ? <Check size={15} /> : <X size={15} />}
                        {on ? t("lib.inBuild") : t("lib.notInBuild")}
                      </button>
                      <button
                        type="button"
                        title={t("lib.editHint")}
                        onClick={() => open(s)}
                      >
                        <Pencil size={15} />
                        {t("lib.edit")}
                      </button>
                      <button
                        type="button"
                        className="danger"
                        title={t("station.delete")}
                        onClick={() => {
                          setDeleteId(s.id);
                          show("deleteStation");
                        }}
                      >
                        <Trash2 size={15} />
                        {t("common.delete")}
                      </button>
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="empty lib-empty">
                <Radio />
                {t("lib.empty")}
                <div className="pair">
                  <button className="outline" onClick={() => promptName(true)}>
                    <Plus size={18} />
                    {t("head.newStation")}
                  </button>
                  <button
                    className="outline"
                    onClick={() => backup.current?.click()}
                  >
                    <CloudUpload size={18} />
                    {t("lib.openZip")}
                  </button>
                </div>
              </div>
            )}
            <div className="lib-section base">
              <h3>
                {baseLayer
                  ? t("lib.sectionBase", { version: baseLayer.version })
                  : t("lib.sectionBaseNoVersion")}
              </h3>
              {baseLayer && (
                <span>{stationsWord(lang, baseLayer.stations.length)}</span>
              )}
            </div>
            {baseLayer ? (
              <>
                <p className="lib-note">
                  {t("lib.baseNote", { version: baseLayer.version })}
                </p>
                {baseLayer.stations.map((st) => (
                  <button
                    className="entry base"
                    key={st.id}
                    onClick={() => {
                      setBaseView(st);
                      show("base");
                    }}
                  >
                    {st.icon ? <img src={st.icon} alt="" /> : <Radio />}
                    <div>
                      <strong>
                        {st.name}
                        <span className="badge cyan">
                          {t("lib.baseBadge")}
                        </span>
                      </strong>
                      <small>
                        {st.wheel_pos !== null && st.wheel_pos !== undefined
                          ? `${t("base.wheel")} ${st.wheel_pos}`
                          : ""}
                        {st.tracks.length
                          ? ` · ${st.tracks.map((x) => x.title).join(" · ")}`
                          : ""}
                      </small>
                    </div>
                    <ChevronRight />
                  </button>
                ))}
              </>
            ) : (
              <p className="lib-note">
                {baseError === "bridge"
                  ? t("lib.baseNoBridge")
                  : baseError
                    ? t("lib.baseUnavailable", { error: baseError })
                    : t("lib.loading")}
              </p>
            )}
          </section>
        )}
      </main>
      {showPlayer && (
        <Player
          tracks={tracks}
          track={track}
          playing={playing}
          setPlaying={play}
          select={select}
          resolvePreview={resolvePreview}
        />
      )}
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
        ref={backdrop}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => {
          chooseBackground(e.target.files?.[0]);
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
        <Modal
          title={modal === "base" && baseView ? baseView.name : titles[modal]}
          wide={modal === "base" || modal === "settings"}
          close={close}
        >
          {(modal === "new" || modal === "rename" || modal === "track") && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!draft.trim()) return;
                if (modal === "new")
                  create({
                    id: uid(),
                    name: draft.trim(),
                    tracks: [],
                    cover: "",
                  });
                else if (modal === "track")
                  update({
                    tracks: tracks.map((x) =>
                      x.id === editing
                        ? {
                            ...x,
                            title: draft.trim(),
                            artist: artist.trim() || t("common.unknownArtist"),
                          }
                        : x,
                    ),
                  });
                else update({ name: draft.trim() });
                close();
              }}
            >
              <label>
                {t("form.name")}
                <input
                  autoFocus
                  required
                  value={draft}
                  maxLength={modal === "track" ? 120 : 36}
                  onChange={(e) => write(e.target.value)}
                  placeholder={
                    modal === "new" ? t("form.nameNew") : t("form.nameEdit")
                  }
                />
              </label>
              {modal === "track" && (
                <label>
                  {t("form.artist")}
                  <input
                    value={artist}
                    maxLength={100}
                    onChange={(e) => credit(e.target.value)}
                  />
                </label>
              )}
              <button className="primary" disabled={!draft.trim()}>
                {modal === "new" ? t("form.createStation") : t("common.save")}
              </button>
            </form>
          )}
          {modal === "track" && selected && (
            <>
              <div className="pair">
                <button
                  disabled={tracks.indexOf(selected) === 0}
                  onClick={() => move(editing, tracks.indexOf(selected) - 1)}
                >
                  <ArrowUp />
                  {t("track.up")}
                </button>
                <button
                  disabled={tracks.indexOf(selected) === tracks.length - 1}
                  onClick={() => move(editing, tracks.indexOf(selected) + 1)}
                >
                  <ArrowDown />
                  {t("track.down")}
                </button>
              </div>
              <button className="danger" onClick={() => show("deleteTrack")}>
                <Trash2 />
                {t("track.remove")}
              </button>
            </>
          )}
          {modal === "deleteTrack" && (
            <>
              <p>{t("del.trackText")}</p>
              <button
                className="primary"
                onClick={() => {
                  removeTrack(editing, false);
                  close();
                }}
              >
                {t("common.delete")}
              </button>
            </>
          )}
          {modal === "deleteStation" &&
            (stations.find((s) => s.id === deleteId) || station) && (
              <>
                <p>{t("del.stationText")}</p>
                <button
                  className="primary"
                  onClick={() => {
                    const target =
                      stations.find((s) => s.id === deleteId) || station;
                    if (target) removeStation(target);
                  }}
                >
                  {t("common.delete")}
                </button>
              </>
            )}
          {modal === "locales" && station && (
            <>
              <p>{t("locales.intro", { name: name || "—" })}</p>
              <div className="locales">
                {LOCALES.map((locale) => (
                  <label key={locale}>
                    {t(`loc.${locale}`)}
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
                {t("locales.keepOriginal")}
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
                <p className="rel-warn">{t("locales.keepWarn")}</p>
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
                  say({ text: t("locales.saved") });
                }}
              >
                {t("common.save")}
              </button>
            </>
          )}
          {modal === "iconUrl" && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadIconFromUrl();
              }}
            >
              <label>
                {t("icon.urlLabel")}
                <input
                  autoFocus
                  value={iconUrl}
                  onChange={(e) => setIconUrl(e.target.value)}
                  placeholder="https://example.com/cover.png"
                  spellCheck={false}
                />
              </label>
              <p className="rel-hint">{t("icon.urlHint")}</p>
              <button
                className="primary"
                disabled={!iconUrl.trim() || urlBusy}
              >
                {urlBusy ? t("icon.loading") : t("icon.load")}
              </button>
            </form>
          )}
          {modal === "station" && station && (
            <>
              <button onClick={() => promptName(false)}>
                <Pencil />
                {t("station.rename")}
              </button>
              <button
                onClick={() => {
                  close();
                  photo.current?.click();
                }}
              >
                <Camera />
                {t("station.changeIcon")}
              </button>
              <button
                onClick={() => {
                  setIconUrl("");
                  show("iconUrl");
                }}
              >
                <CloudUpload />
                {t("station.iconUrl")}
              </button>
              <button onClick={() => show("locales")}>
                <Settings />
                {t("station.locales")}
              </button>
              <button
                onClick={() => {
                  const suffix = t("app.copySuffix");
                  const copyName = `${name
                    .slice(0, Math.max(1, 36 - suffix.length - 3))
                    .trim()} — ${suffix}`;
                  create({
                    ...station,
                    id: uid(),
                    name: copyName,
                    included: undefined,
                  });
                }}
              >
                <Copy />
                {t("station.duplicate")}
              </button>
              <button
                className="danger"
                onClick={() => {
                  setDeleteId(station.id);
                  show("deleteStation");
                }}
              >
                <Trash2 />
                {t("station.delete")}
              </button>
            </>
          )}
          {modal === "sort" &&
            (["title", "artist", "seconds"] as const).map((key) => (
              <button
                key={key}
                onClick={() => {
                  update({
                    tracks: [...tracks].sort((a, b) =>
                      key === "seconds"
                        ? a.seconds - b.seconds
                        : String(a[key]).localeCompare(
                            String(b[key]),
                            lang === "ru" ? "ru" : "en",
                          ),
                    ),
                  });
                  close();
                }}
              >
                <ArrowDownWideNarrow />
                {t(
                  key === "title"
                    ? "sort.title"
                    : key === "artist"
                      ? "sort.artist"
                      : "sort.duration",
                )}
              </button>
            ))}
          {modal === "settings" && (
            <>
              <label className="toggle">
                {t("set.motion")}
                <input
                  type="checkbox"
                  checked={motion}
                  onChange={() => {
                    localStorage.sixMotion = motion ? "no" : "yes";
                    animate(!motion);
                  }}
                />
              </label>
              <div className="set-lang">
                <span>{t("set.lang")}</span>
                <div className="rel-seg">
                  {(["ru", "en"] as const).map((l) => (
                    <button
                      key={l}
                      type="button"
                      className={lang === l ? "on" : ""}
                      onClick={() => setLang(l)}
                    >
                      {l === "ru" ? "Русский" : "English"}
                    </button>
                  ))}
                </div>
              </div>
              <div className="set-bg">
                <div className="set-bg-info">
                  {bg && <img src={bg} alt="" />}
                  <div>
                    <span>{t("set.bg")}</span>
                    <small>{t("set.bgHint")}</small>
                  </div>
                </div>
                <div className="set-bg-actions">
                  <button
                    type="button"
                    className="outline"
                    onClick={() => backdrop.current?.click()}
                  >
                    <ImagePlus size={15} />
                    {bg ? t("set.bgChange") : t("set.bgAdd")}
                  </button>
                  {bg && (
                    <button
                      type="button"
                      className="outline danger"
                      onClick={removeBackground}
                    >
                      {t("set.bgRemove")}
                    </button>
                  )}
                </div>
              </div>
              <div className="set-setup">
                <div>
                  <span>{t("set.setup")}</span>
                  <small>{t("set.setupHint")}</small>
                </div>
                <button
                  type="button"
                  className="outline"
                  disabled={!bridge?.setup}
                  onClick={() => {
                    close();
                    setSetupEdit(true);
                  }}
                >
                  {t("set.setupButton")}
                </button>
              </div>
              <StoragePanel bridge={bridge} />
              <p>{t("set.text")}</p>
              <small>{t("set.version")}</small>
            </>
          )}
          {modal === "help" && (
            <>
              <p>{t("help.p1")}</p>
              <p>{t("help.p2")}</p>
              <p>{t("help.p3")}</p>
            </>
          )}
          {modal === "base" && baseView && (
            <>
              <div className="base-head">
                {baseView.icon ? <img src={baseView.icon} alt="" /> : <Radio />}
                <div>
                  <strong>{baseView.name}</strong>
                  <small>
                    {baseLayer
                      ? t("lib.sectionBase", { version: baseLayer.version })
                      : t("lib.sectionBaseNoVersion")}
                  </small>
                </div>
              </div>
              <dl className="rel-facts">
                <dt>{t("base.hash")}</dt>
                <dd className="mono">{baseView.hash || "—"}</dd>
                <dt>{t("base.label")}</dt>
                <dd className="mono">{baseView.label || "—"}</dd>
                <dt>{t("base.wheel")}</dt>
                <dd className="mono">{baseView.wheel_pos ?? "—"}</dd>
              </dl>
              {baseView.tracks.length > 0 ? (
                <table className="base-tracks">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>{t("base.track")}</th>
                      <th>{t("base.artist")}</th>
                      <th>{t("base.duration")}</th>
                      <th>trackid</th>
                    </tr>
                  </thead>
                  <tbody>
                    {baseView.tracks.map((x, i) => (
                      <tr key={`${x.trackid}-${i}`}>
                        <td>{i + 1}</td>
                        <td>{x.title}</td>
                        <td>{x.artist}</td>
                        <td>{time(x.duration_ms / 1000)}</td>
                        <td className="mono">{x.trackid}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="rel-hint">{t("base.noTracks")}</p>
              )}
              <p className="rel-hint">
                {t("base.note", {
                  name: baseView.name,
                  version: baseLayer?.version ?? "",
                })}
              </p>
              <button className="primary" onClick={close}>
                {t("base.ok")}
              </button>
            </>
          )}
          {modal === "import" && (
            <>
              <p>{t("imp.intro")}</p>
              {impScanning && (
                <p className="rel-step">
                  <LoaderCircle className="animate-spin" size={16} />
                  {t("imp.scanning")}
                </p>
              )}
              {impCands && impCands.length > 0 && (
                <div className="imp-list">
                  {impCands.map((c) => (
                    <label
                      key={c.layer_dir}
                      className={
                        "imp-cand" + (impSelected === c.layer_dir ? " on" : "")
                      }
                    >
                      <input
                        type="radio"
                        name="imp-cand"
                        checked={impSelected === c.layer_dir}
                        disabled={impBusy}
                        onChange={() => {
                          setImpSelected(c.layer_dir);
                          setImpResult(null);
                          setImpError("");
                        }}
                      />
                      <div>
                        <b>
                          {c.name}
                          {c.version ? ` · v${c.version}` : ""}
                          <span className="badge cyan">
                            {hasKey(`imp.kind.${c.kind}`)
                              ? t(`imp.kind.${c.kind}` as Key)
                              : c.kind}
                          </span>
                        </b>
                        <small className="mono">{c.layer_dir}</small>
                      </div>
                    </label>
                  ))}
                </div>
              )}
              {impCands && impCands.length === 0 && !impScanning && (
                <p className="rel-hint">{t("imp.none")}</p>
              )}
              {impError && <p className="rel-warn">{impError}</p>}
              {impResult && impResult.ok && (
                <div className="imp-summary">
                  <p>
                    {t("imp.summary", {
                      stations: Number(impResult.stations_found ?? 0),
                      tracks: Number(impResult.tracks_found ?? 0),
                      skipped: Number(impResult.stations_skipped ?? 0),
                    })}
                  </p>
                  {Array.isArray(impResult.issues) &&
                    impResult.issues.length > 0 && (
                      <ul className="imp-issues">
                        {impResult.issues.slice(0, 8).map((x, i) => (
                          <li key={i}>{x.message}</li>
                        ))}
                      </ul>
                    )}
                </div>
              )}
              <div className="pair">
                <button
                  type="button"
                  disabled={impBusy || impScanning}
                  onClick={pickImportFolder}
                >
                  <FolderOpen size={18} />
                  {t("imp.pickFolder")}
                </button>
                <button
                  type="button"
                  disabled={impBusy || impScanning}
                  onClick={scanImportCandidates}
                >
                  <RefreshCw size={18} />
                  {t("imp.rescan")}
                </button>
              </div>
              <button
                className="primary"
                disabled={!impSelected || impBusy || impScanning || impResult?.ok === true}
                onClick={runImport}
              >
                {impBusy ? t("imp.importing") : t("imp.import")}
              </button>
              {impResult?.ok === true && (
                <button type="button" onClick={close}>
                  {t("common.close")}
                </button>
              )}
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
      {notice && (
        <div className="toast">
          <span>{notice.text}</span>
          {notice.action && (
            <button
              className="toast-act"
              onClick={() => {
                const run = notice.action?.run;
                say(null);
                run?.();
              }}
            >
              {notice.action.label}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
