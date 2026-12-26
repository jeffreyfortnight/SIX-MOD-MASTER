import JSZip from "jszip";
import { parseBlob } from "music-metadata";
import { tracksWord, type Lang, type T } from "./i18n";

export type Track = {
  id: string;
  title: string;
  artist: string;
  art?: string;
  /** Audio bytes or URL; empty string for imported ready-AWC tracks (`awcRef`). */
  file: string | Blob;
  size: number;
  format: string;
  seconds: number;
  source?: string;
  /** Imported ready AWC (64 lowercase hex SHA-256 of the stored .awc): builder reuses it without re-encoding. */
  awcRef?: string;
};
export const LOCALES = [
  "american",
  "brazilian",
  "chinesesimp",
  "chinesetrad",
  "french",
  "german",
  "italian",
  "japanese",
  "korean",
  "mexican",
  "polish",
  "russian",
  "spanish",
] as const;
export type Locale = (typeof LOCALES)[number];
export type Station = {
  id: string;
  name: string;
  cover: string;
  tracks: Track[];
  /** Optional in-game station name per locale (schema six.radio.source/1 -> nameLocales). */
  nameLocales?: Partial<Record<Locale, string>>;
  /** Keep original track loudness (skip -10.3 LUFS normalization). */
  keepOriginalLoudness?: boolean;
  /** Explicit build inclusion in the Release tab. When undefined the station is included. */
  included?: boolean;
};
export const isIncluded = (s: Station) => s.included ?? true;
export const uid = () => crypto.randomUUID();

/**
 * Load stored stations (idb `six-v1`) into the current clean-slate model.
 * Older builds shipped a built-in "Chaos FM" demo station (id "chaos", `demo: true`, tracks whose
 * file is `./demoN.mp3` and art `./artN.jpg`). The demo is gone for good: its synthesized tracks
 * and cover are dropped, while anything the user added to that station is kept as a normal station
 * (with an empty cover, since the demo cover no longer exists). A demo-only station is removed.
 */
export function migrateStations(raw: unknown): Station[] {
  if (!Array.isArray(raw)) return [];
  const out: Station[] = [];
  for (const item of raw) {
    if (!item || typeof item !== "object") continue;
    const s = item as Station & { demo?: boolean };
    if (typeof s.id !== "string" || !s.id || !Array.isArray(s.tracks)) continue;
    const legacyDemo = s.demo === true || s.id === "chaos";
    const cover = typeof s.cover === "string" && s.cover !== "./chaos.jpg" ? s.cover : "";
    let tracks = s.tracks.filter((x): x is Track => Boolean(x) && typeof x === "object");
    if (legacyDemo) {
      tracks = tracks
        .filter((x) => !(typeof x.file === "string" && /^\.\/demo\d+\.mp3$/.test(x.file)))
        .map((x) =>
          typeof x.art === "string" && /^\.\/art\d+\.jpg$/.test(x.art)
            ? { ...x, art: undefined }
            : x,
        );
      if (!tracks.length) continue;
    }
    const rest: Station & { demo?: boolean } = { ...s, cover, tracks };
    delete rest.demo;
    if (legacyDemo) delete rest.included;
    out.push(rest);
  }
  return out;
}
export const time = (s: number) =>
  [Math.floor(s / 60), Math.floor(s % 60)]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
export const size = (n: number, lang: Lang = "ru") => {
  const gb = lang === "en" ? "GB" : "ГБ";
  const mb = lang === "en" ? "MB" : "МБ";
  return n > 1e9 ? `${(n / 1e9).toFixed(2)} ${gb}` : `${(n / 1e6).toFixed(1)} ${mb}`;
};
export async function square(blob: Blob, width = 768) {
  if (!["image/png", "image/jpeg", "image/webp"].includes(blob.type))
    throw Error("square_invalid_image");
  const bitmap = await createImageBitmap(blob),
    s = Math.min(bitmap.width, bitmap.height);
  const c = document.createElement("canvas");
  c.width = c.height = width;
  c.getContext("2d")!.drawImage(
    bitmap,
    (bitmap.width - s) / 2,
    (bitmap.height - s) / 2,
    s,
    s,
    0,
    0,
    width,
    width,
  );
  bitmap.close();
  return c.toDataURL("image/png");
}
export async function readTrack(
  file: File,
  unknownArtist = "Неизвестный исполнитель",
): Promise<Track> {
  const format = file.name.split(".").pop()!.toUpperCase();
  if (!["MP3", "WAV", "FLAC", "OGG", "M4A", "OPUS", "AAC"].includes(format))
    throw Error();
  const url = URL.createObjectURL(file);
  const seconds = await new Promise<number>((resolve, reject) => {
    const sound = new Audio();
    sound.preload = "metadata";
    sound.onloadedmetadata = () => resolve(sound.duration);
    sound.onerror = () => reject();
    sound.src = url;
  }).finally(() => URL.revokeObjectURL(url));
  if (!isFinite(seconds) || !seconds) throw Error();
  const meta = await parseBlob(file, { duration: false }).catch(() => null),
    tag = meta?.common,
    pic = tag?.picture?.[0];
  const art =
    pic &&
    (await square(
      new Blob([new Uint8Array(pic.data)], { type: pic.format }),
      160,
    ).catch(() => undefined));
  const parts = file.name.replace(/\.[^.]+$/, "").split(" - "),
    artist = parts.length > 1 ? parts.shift() : unknownArtist;
  return {
    id: uid(),
    title: tag?.title || parts.join(" - "),
    artist: tag?.artist || artist!,
    format,
    art,
    file,
    size: file.size,
    seconds,
    source: file.name,
  };
}
export function cleanLocales(
  src?: Partial<Record<Locale, string>>,
): Record<string, string> {
  const out: Record<string, string> = {};
  for (const l of LOCALES) {
    const v = (src?.[l] || "").trim();
    if (v) out[l] = v;
  }
  return out;
}

export type ProjectBundle = {
  blob: Blob;
  filename: string;
  stations: number;
  tracks: number;
};

/**
 * Build the project bundle consumed by `editor_build.py plan/build --project`:
 *   project.json                     {"schema":"six.radio.project/1","stations":[{"dir":"stations/1"}...]}
 *   stations/<k>/station.json        six.radio.source/1 (+ nameLocales, keepOriginalLoudness)
 *   stations/<k>/icon.png            768x768 RGBA PNG (square())
 *   stations/<k>/audio/NNN.<ext>     original audio bytes (no transcode here; builder encodes AWC)
 * All stations in the project are included in editor order (order defines WheelPosition).
 */
export async function projectBundle(
  stations: Station[],
  progress: (message: string) => void,
  t: T,
  lang: Lang,
): Promise<ProjectBundle> {
  if (!stations.length) throw Error(t("pb.empty"));
  const zip = new JSZip();
  const dirs: { dir: string }[] = [];
  let totalTracks = 0;
  for (const [si, s] of stations.entries()) {
    const label = s.name.trim() || `Station ${si + 1}`;
    if (!s.name.trim()) throw Error(t("pb.nameEmpty", { i: si + 1 }));
    if (!s.cover) throw Error(t("pb.noCover", { name: label }));
    if (!s.tracks.length) throw Error(t("pb.noTracks", { name: label }));
    if (s.tracks.length > 5000) throw Error(t("pb.tooMany", { name: label }));
    const dir = `stations/${si + 1}`;
    progress(
      t("pb.packingStation", {
        i: si + 1,
        n: stations.length,
        name: label,
        tracks: tracksWord(lang, s.tracks.length),
      }),
    );
    const cover = await square(await load(s.cover));
    zip.file(`${dir}/icon.png`, cover.split(",")[1], { base64: true });
    const tracks = [];
    for (const [i, tr] of s.tracks.entries()) {
      if (!tr.title.trim())
        throw Error(t("pb.trackTitle", { name: label, i: i + 1 }));
      if (!tr.artist.trim())
        throw Error(t("pb.trackArtist", { name: label, i: i + 1 }));
      if (!(tr.seconds > 0))
        throw Error(t("pb.trackDuration", { name: label, i: i + 1 }));
      const src = tr.source && !/[\\/]/.test(tr.source) ? tr.source : undefined;
      if (tr.awcRef) {
        // Imported ready AWC: the builder retargets the stored .awc; no audio bytes in the bundle.
        if (!/^[0-9a-f]{64}$/.test(tr.awcRef))
          throw Error(t("pb.trackFormat", { name: label, i: i + 1 }));
        const path = `audio/${String(i + 1).padStart(3, "0")}.awc`;
        tracks.push({
          id: tr.id,
          path,
          artist: tr.artist.trim().slice(0, 100),
          title: tr.title.trim().slice(0, 120),
          durationMs: Math.round(tr.seconds * 1000),
          awcRef: tr.awcRef,
          ...(src ? { source: src } : {}),
        });
        totalTracks++;
        continue;
      }
      const ext = tr.format.toLowerCase();
      const path = `audio/${String(i + 1).padStart(3, "0")}.${ext}`;
      if (!/^(mp3|wav|flac|ogg|m4a|opus|aac)$/.test(ext))
        throw Error(t("pb.trackFormat", { name: label, i: i + 1 }));
      const data = typeof tr.file === "string" ? await load(tr.file) : tr.file;
      zip.file(`${dir}/${path}`, data);
      tracks.push({
        id: tr.id,
        path,
        artist: tr.artist.trim().slice(0, 100),
        title: tr.title.trim().slice(0, 120),
        durationMs: Math.round(tr.seconds * 1000),
        ...(src ? { source: src } : {}),
      });
      totalTracks++;
    }
    const nameLocales = cleanLocales(s.nameLocales);
    zip.file(
      `${dir}/station.json`,
      JSON.stringify(
        {
          schema: "six.radio.source/1",
          stationId: s.id,
          name: s.name.trim(),
          ...(Object.keys(nameLocales).length ? { nameLocales } : {}),
          keepOriginalLoudness: Boolean(s.keepOriginalLoudness),
          mode: "add",
          icon: "icon.png",
          tracks,
        },
        null,
        2,
      ),
    );
    dirs.push({ dir });
  }
  zip.file(
    "project.json",
    JSON.stringify(
      {
        schema: "six.radio.project/1",
        stations: dirs,
        keepOriginalLoudness: false,
      },
      null,
      2,
    ),
  );
  const blob = await zip.generateAsync(
    { type: "blob", streamFiles: true },
    (p) => progress(t("pb.packingProject", { p: Math.floor(p.percent) })),
  );
  return {
    blob,
    filename: "six-radio-project.zip",
    stations: stations.length,
    tracks: totalTracks,
  };
}

// Accept the ZIP produced by the old source export / project bundle; never use archive names as disk paths.
export async function restore(
  file: File,
  unknownArtist?: string,
): Promise<Station> {
  const zip = await JSZip.loadAsync(file);
  const extract = async (path: string, limit: number) => {
    const entry = zip.file(path);
    if (
      !entry ||
      (entry as unknown as { _data: { uncompressedSize: number } })._data
        .uncompressedSize > limit
    )
      throw Error();
    return entry.async("blob");
  };
  const data = JSON.parse(
    await (await extract("station.json", 2_000_000)).text(),
  );
  if (
    data.schema !== "six.radio.source/1" ||
    typeof data.name !== "string" ||
    !data.name.trim() ||
    !Array.isArray(data.tracks) ||
    data.tracks.length > 5000
  )
    throw Error();
  const cover = await square(
    new Blob([await extract("icon.png", 8_000_000)], { type: "image/png" }),
  );
  const tracks: Track[] = [];
  for (const [i, t] of data.tracks.entries()) {
    if (
      typeof t.path !== "string" ||
      !/^audio\/\d+\.(mp3|wav|flac|ogg|m4a|opus|aac)$/.test(t.path) ||
      typeof t.title !== "string" ||
      typeof t.artist !== "string"
    )
      throw Error();
    const ext = t.path.split(".")[1],
      blob = await extract(t.path, 500_000_000);
    const track = await readTrack(
      new File([blob], `${i + 1}.${ext}`, {
        type: `audio/${ext === "mp3" ? "mpeg" : ext}`,
      }),
      unknownArtist,
    );
    tracks.push({
      ...track,
      title: t.title.slice(0, 120),
      artist: t.artist.slice(0, 100),
      source: typeof t.source === "string" ? t.source : undefined,
    });
  }
  const nameLocales = cleanLocales(
    data.nameLocales && typeof data.nameLocales === "object"
      ? data.nameLocales
      : undefined,
  );
  return {
    id: uid(),
    name: data.name.trim().slice(0, 36),
    cover,
    tracks,
    ...(Object.keys(nameLocales).length
      ? { nameLocales: nameLocales as Partial<Record<Locale, string>> }
      : {}),
    ...(data.keepOriginalLoudness === true ? { keepOriginalLoudness: true } : {}),
  };
}
async function load(src: string) {
  const res = await fetch(src);
  if (!res.ok) throw Error();
  return res.blob();
}

/** True when the station has at least one imported ready-AWC track (no audio bytes on this PC). */
export const hasImportedTracks = (s: Station) => s.tracks.some((x) => Boolean(x.awcRef));

/**
 * Turn a station returned by the bridge `importLayerStations` (read-only layer folder on this PC)
 * into a normal editable project station: name + all 13 locale names, icon PNG, ordered tracks.
 * Imported tracks keep `awcRef` (the builder retargets the stored AWC; zero re-encoding).
 */
export function stationFromImport(imp: {
  name: string;
  nameLocales?: Record<string, string>;
  iconPngBase64?: string | null;
  tracks: {
    title: string;
    artist: string;
    durationMs: number;
    awcRef: string;
    size?: number;
    originalStream?: string;
  }[];
}): Station {
  const tracks: Track[] = imp.tracks.map((t) => ({
    id: uid(),
    title: t.title.slice(0, 120),
    artist: t.artist.slice(0, 100),
    file: "",
    size: Number.isFinite(t.size) ? Number(t.size) : 0,
    format: "AWC",
    seconds: Math.max(0.001, t.durationMs / 1000),
    awcRef: t.awcRef,
    source: t.originalStream || undefined,
  }));
  const nameLocales = cleanLocales(
    imp.nameLocales as Partial<Record<Locale, string>> | undefined,
  );
  return {
    id: uid(),
    name: imp.name.trim().slice(0, 36) || "Imported FM",
    cover: imp.iconPngBase64 ? `data:image/png;base64,${imp.iconPngBase64}` : "",
    tracks,
    ...(Object.keys(nameLocales).length
      ? { nameLocales: nameLocales as Partial<Record<Locale, string>> }
      : {}),
  };
}
