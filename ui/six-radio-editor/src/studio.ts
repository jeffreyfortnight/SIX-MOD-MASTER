import JSZip from "jszip";
import { parseBlob } from "music-metadata";

export type Track = {
  id: string;
  title: string;
  artist: string;
  art?: string;
  file: string | Blob;
  size: number;
  format: string;
  seconds: number;
  source?: string;
};
export type Station = {
  id: string;
  name: string;
  cover: string;
  tracks: Track[];
};
export type Build = {
  id: string;
  name: string;
  date: number;
  count: number;
  file: string;
  zip: Blob;
};
export const uid = () => crypto.randomUUID();
export const demo: Station = {
  id: "chaos",
  name: "Chaos FM",
  cover: "./chaos.jpg",
  tracks: [
    "Powder Keg",
    "Under the City",
    "Burn It Down",
    "Violet Storm",
    "Toxic Playground",
    "Last Ride",
  ].map((title, i) => ({
    id: `d${i}`,
    title,
    artist: [
      "Neon Riot",
      "Ekko Drift",
      "Ash & Ember",
      "VØID",
      "Acid Monkey",
      "Night Circuit",
    ][i],
    art: `./art${i}.jpg`,
    file: `./demo${i}.mp3`,
    format: "MP3",
    seconds: [47.28, 53.88, 56.94, 50.58, 47.71, 49.71][i],
    size: [284, 323, 342, 304, 287, 299][i] * 1000,
  })),
};
export const time = (s: number) =>
  [Math.floor(s / 60), Math.floor(s % 60)]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
export const count = (n: number) =>
  n +
  " " +
  (n % 100 >= 11 && n % 100 <= 14
    ? "треков"
    : n % 10 === 1
      ? "трек"
      : [2, 3, 4].includes(n % 10)
        ? "трека"
        : "треков");
export const size = (n: number) =>
  n > 1e9 ? `${(n / 1e9).toFixed(2)} ГБ` : `${(n / 1e6).toFixed(1)} МБ`;
export async function square(blob: Blob, width = 768) {
  if (!["image/png", "image/jpeg", "image/webp"].includes(blob.type))
    throw Error("Нужна картинка PNG, JPG или WebP");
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
export async function readTrack(file: File): Promise<Track> {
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
    artist = parts.length > 1 ? parts.shift() : "Неизвестный исполнитель";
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
export function download(file: Blob, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(file);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}

// Accept the uncompressed ZIP produced by pack; never use archive names as disk paths.
export async function restore(file: File): Promise<Station> {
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
    );
    tracks.push({
      ...track,
      title: t.title.slice(0, 120),
      artist: t.artist.slice(0, 100),
      source: typeof t.source === "string" ? t.source : undefined,
    });
  }
  return { id: uid(), name: data.name.trim().slice(0, 36), cover, tracks };
}
async function load(src: string) {
  const res = await fetch(src);
  if (!res.ok) throw Error();
  return res.blob();
}
export async function pack(
  s: Station,
  progress: (n: number) => void,
): Promise<Build> {
  const zip = new JSZip(),
    date = Date.now(),
    id = uid(),
    name = s.name;
  const cover = await square(await load(s.cover));
  zip.file("icon.png", cover.split(",")[1], { base64: true });
  const tracks = [];
  for (const [i, t] of s.tracks.entries()) {
    const path = `audio/${String(i + 1).padStart(3, "0")}.${t.format.toLowerCase()}`;
    zip.file(path, typeof t.file === "string" ? await load(t.file) : t.file);
    tracks.push({
      id: t.id,
      path,
      artist: t.artist,
      title: t.title,
      durationMs: Math.round(t.seconds * 1000),
      source: t.source,
    });
  }
  zip.file(
    "station.json",
    JSON.stringify(
      {
        schema: "six.radio.source/1",
        stationId: s.id,
        name,
        mode: "add",
        icon: "icon.png",
        tracks,
      },
      null,
      2,
    ),
  );
  const blob = await zip.generateAsync(
    { type: "blob", streamFiles: true },
    (p) => progress(Math.floor(p.percent)),
  );
  return {
    id,
    date,
    name,
    count: tracks.length,
    file: `SIX-${name.replace(/[^\p{L}\d_-]+/gu, "_")}-${id.slice(0, 6)}.zip`,
    zip: blob,
  };
}
