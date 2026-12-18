export const STATION_HASH = 0xec536d31;
export const MUSIC_CATEGORY_HASH = 0x2be42a81;
export const BANKSIZES_OBJECT_HASH = 0xdb84788c;
export const RADIO_STREAM_GROUP = 0x2df83b87;
export const MAGIC = 0x045a88ea;

export const EXPECTED_BANKS = [
  {
    file: "budu_tvoim_pesikom.awc",
    container: 0xcd340973,
    size: 4_325_504,
    stream: "konchelga_fm_budu_tvoim_pesikom",
    wave: 0x1da1805c,
  },
  {
    file: "rayskiye_tsvety.awc",
    container: 0x7ca79c8f,
    size: 2_879_616,
    stream: "konchelga_fm_rayskiye_tsvety",
    wave: 0x977c8c51,
  },
] as const;

export type MetaObject = {
  hash: number;
  off: number;
  size: number;
  cls: number;
  index: number;
};

export type MetaFile = {
  bytes: Uint8Array;
  view: DataView;
  schema: number;
  dataLen: number;
  dataStart: number;
  objects: MetaObject[];
  byHash: Map<number, MetaObject>;
  external: Array<{ hash: number; kind: number }>;
  externalRelocations: Set<number>;
};

export type StationRecord = {
  hash: number;
  flags: number;
  wheelPosition: number;
  visible: boolean;
  locked: boolean;
  hidden: boolean;
  tracklistCount: number;
  object: MetaObject;
};

export type TrackAudit = {
  hash: number;
  soundHash: number;
  title: string | null;
  durationMs: number | null;
  containerHash: number | null;
  waveHash: number | null;
  streamId: number | null;
};

export type GraphAudit = {
  station: StationRecord;
  tracklistHash: number;
  categoryHash: number;
  tracks: TrackAudit[];
  errors: string[];
};

export type WorkbenchAudit = {
  schema: number;
  originalObjects: number;
  builtObjects: number;
  originalStations: number;
  builtStations: number;
  stockMaximumWheelPosition: number;
  suggestedWheelPosition: number;
  stockObjectsPreserved: boolean;
  preservationErrors: string[];
  graph: GraphAudit;
  bankRecords: BankRecordAudit[];
  bankErrors: string[];
};

export type BankRecordAudit = {
  container: number;
  size: number;
  loaded: number;
  header: number;
  group: number;
  flag: number;
  expectedSize: number;
  valid: boolean;
  problems: string[];
};

const hex = (value: number, width = 8) => `0x${(value >>> 0).toString(16).padStart(width, "0").toUpperCase()}`;
export { hex };

function u32(view: DataView, offset: number): number {
  if (offset < 0 || offset + 4 > view.byteLength) throw new Error(`Truncated u32 at ${hex(offset)}`);
  return view.getUint32(offset, true);
}

function i32(view: DataView, offset: number): number {
  if (offset < 0 || offset + 4 > view.byteLength) throw new Error(`Truncated i32 at ${hex(offset)}`);
  return view.getInt32(offset, true);
}

function sameBytes(a: Uint8Array, b: Uint8Array): boolean {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i += 1) if (a[i] !== b[i]) return false;
  return true;
}

export function objectBytes(meta: MetaFile, object: MetaObject): Uint8Array {
  const start = meta.dataStart + object.off;
  return meta.bytes.subarray(start, start + object.size);
}

export function parseMeta(input: ArrayBuffer | Uint8Array, expectedSchema?: number): MetaFile {
  const bytes = input instanceof Uint8Array ? new Uint8Array(input) : new Uint8Array(input.slice(0));
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.length < 20) throw new Error("Not an audMetadata resource: file is too short");
  const schema = u32(view, 0);
  if (expectedSchema !== undefined && schema !== expectedSchema) {
    throw new Error(`Schema ${schema} found; expected ${expectedSchema}`);
  }
  const dataLen = u32(view, 4);
  const dataStart = 8;
  if (dataLen < 4 || dataStart + dataLen > bytes.length) throw new Error(`Invalid data length ${dataLen}`);
  if (u32(view, dataStart) !== MAGIC) throw new Error("audMetadata magic 0x045A88EA is missing");
  let p = dataStart + dataLen;
  for (let table = 0; table < 2; table += 1) {
    const length = u32(view, p);
    p += 4 + length;
    if (p > bytes.length) throw new Error(`Invalid pre-index table ${table}`);
  }
  const count = u32(view, p);
  p += 4;
  if (count > 1_500_000 || p + count * 8 > bytes.length) throw new Error(`Invalid object count ${count}`);
  const index: Array<{ hash: number; off: number }> = [];
  for (let i = 0; i < count; i += 1) {
    const hash = u32(view, p + i * 8);
    const off = u32(view, p + i * 8 + 4);
    if (off >= dataLen) throw new Error(`Object ${hex(hash)} lies outside the data block`);
    index.push({ hash, off });
  }
  p += count * 8;
  const ordered = index
    .map((entry, insertion) => ({ ...entry, insertion }))
    .sort((a, b) => a.off - b.off || a.insertion - b.insertion);
  const objects: MetaObject[] = ordered.map((entry, i) => ({
    hash: entry.hash,
    off: entry.off,
    size: (i + 1 < ordered.length ? ordered[i + 1].off : dataLen) - entry.off,
    cls: bytes[dataStart + entry.off],
    index: i,
  }));
  const byHash = new Map<number, MetaObject>();
  for (const object of objects) {
    if (byHash.has(object.hash) && object.hash !== 0) throw new Error(`Duplicate object hash ${hex(object.hash)}`);
    byHash.set(object.hash, object);
  }

  const external: Array<{ hash: number; kind: number }> = [];
  const externalRelocations = new Set<number>();
  if (schema === 86) {
    for (let section = 0; section < 3; section += 1) {
      const n = u32(view, p);
      p += 4 + n * 4;
      if (p > bytes.length) throw new Error(`Invalid schema-86 section ${section}`);
    }
    const n = u32(view, p);
    p += 4;
    if (p + n * 8 > bytes.length) throw new Error("Invalid schema-86 external table");
    for (let i = 0; i < n; i += 1) {
      external.push({ hash: u32(view, p + i * 8), kind: u32(view, p + i * 8 + 4) });
    }
    p += n * 8;
    const relocationCount = u32(view, p);
    p += 4;
    if (p + relocationCount * 4 > bytes.length) throw new Error("Invalid external relocation table");
    for (let i = 0; i < relocationCount; i += 1) {
      const fileOffset = u32(view, p + i * 4);
      if (fileOffset < 8) throw new Error(`Invalid external relocation ${hex(fileOffset)}`);
      externalRelocations.add(fileOffset);
    }
  }
  return { bytes, view, schema, dataLen, dataStart, objects, byHash, external, externalRelocations };
}

export function readStation(meta: MetaFile, object: MetaObject): StationRecord {
  if (object.cls !== 16 || object.size < 0x44) throw new Error(`Object ${hex(object.hash)} is not a complete class-16 station`);
  const at = meta.dataStart + object.off;
  const flags = u32(meta.view, at + 1);
  const locked = (flags & 0x0c) === 0x04;
  const hidden = (flags & 0x30) === 0x10;
  return {
    hash: object.hash,
    flags,
    wheelPosition: i32(meta.view, at + 0x0c),
    visible: !locked && !hidden,
    locked,
    hidden,
    tracklistCount: u32(meta.view, at + 0x3c),
    object,
  };
}

export function stations(meta: MetaFile): StationRecord[] {
  return meta.objects.filter((object) => object.cls === 16 && object.size >= 0x44).map((object) => readStation(meta, object));
}

export function stockWheelMaximum(meta: MetaFile): number {
  return stations(meta)
    .filter((station) => station.visible && station.wheelPosition > 0 && station.wheelPosition < 100_000)
    .reduce((maximum, station) => Math.max(maximum, station.wheelPosition), 0);
}

function resolveExternal(meta: MetaFile, object: MetaObject, field: number, expectedKind = 4): MetaObject {
  const fileOffset = meta.dataStart + object.off + field;
  if (!meta.externalRelocations.has(fileOffset)) {
    throw new Error(`${hex(object.hash)}+${hex(field, 2)} is not an external relocation`);
  }
  const row = u32(meta.view, fileOffset);
  const reference = meta.external[row];
  if (!reference) throw new Error(`External row ${row} is out of range`);
  if (reference.kind !== expectedKind) throw new Error(`External row ${row} has kind ${reference.kind}; expected ${expectedKind}`);
  const target = meta.byHash.get(reference.hash);
  if (!target && expectedKind === 4) throw new Error(`Music target ${hex(reference.hash)} is absent`);
  return target ?? ({ hash: reference.hash, off: -1, size: 0, cls: -1, index: -1 } satisfies MetaObject);
}

function ascii(view: DataView, offset: number, length: number): string | null {
  if (offset < 0 || offset + length > view.byteLength) return null;
  const bytes = new Uint8Array(view.buffer, view.byteOffset + offset, length);
  const end = bytes.indexOf(0);
  const slice = bytes.subarray(0, end < 0 ? bytes.length : end);
  if (!slice.length || [...slice].some((value) => value < 0x20 || value > 0x7e)) return null;
  return new TextDecoder("ascii").decode(slice);
}

export function auditGraph(music: MetaFile, sounds?: MetaFile): GraphAudit {
  const errors: string[] = [];
  const stationObject = music.byHash.get(STATION_HASH);
  if (!stationObject) throw new Error(`Station ${hex(STATION_HASH)} is absent`);
  const station = readStation(music, stationObject);
  const ownHash = u32(music.view, music.dataStart + stationObject.off + 8);
  if (ownHash !== STATION_HASH) errors.push(`Station own hash is ${hex(ownHash)}`);
  if (station.tracklistCount !== 1) errors.push(`Expected one tracklist, found ${station.tracklistCount}`);
  const tracklist = resolveExternal(music, stationObject, 0x40);
  if (tracklist.cls !== 17) errors.push(`Tracklist is class ${tracklist.cls}, expected 17`);
  const category = resolveExternal(music, tracklist, 8);
  if (category.hash !== MUSIC_CATEGORY_HASH || category.cls !== 28) {
    errors.push(`Wrong music category ${hex(category.hash)} / class ${category.cls}`);
  }
  const count = u32(music.view, music.dataStart + tracklist.off + 0x48);
  if (count !== 2) errors.push(`Expected two owner tracks, found ${count}`);
  const tracks: TrackAudit[] = [];
  for (let i = 0; i < count; i += 1) {
    try {
      const track = resolveExternal(music, tracklist, 0x4c + i * 4);
      if (track.cls !== 15 || track.size !== 20) throw new Error(`Track ${i} has class/size ${track.cls}/${track.size}`);
      const sound = resolveExternal(music, track, 0x0c, 2);
      let title: string | null = null;
      const song = resolveExternal(music, track, 0x10);
      if (song.cls === 12) title = ascii(music.view, music.dataStart + song.off + 0x0c, 64);
      let durationMs: number | null = null;
      let containerHash: number | null = null;
      let waveHash: number | null = null;
      let streamId: number | null = null;
      if (sounds) {
        const stream = sounds.byHash.get(sound.hash);
        if (!stream || stream.cls !== 8 || stream.size < 12) throw new Error(`Sound ${hex(sound.hash)} is not a class-8 stream`);
        const at = sounds.dataStart + stream.off;
        durationMs = u32(sounds.view, at + 2);
        const childIndex = u32(sounds.view, at + 8);
        const leaf = sounds.objects[childIndex];
        if (!leaf || leaf.cls !== 12 || leaf.size < 13) throw new Error(`Sound child ${childIndex} is not a SimpleSound`);
        containerHash = u32(sounds.view, sounds.dataStart + leaf.off + 2);
        waveHash = u32(sounds.view, sounds.dataStart + leaf.off + 6);
        streamId = waveHash & 0x1fffffff;
      }
      tracks.push({ hash: track.hash, soundHash: sound.hash, title, durationMs, containerHash, waveHash, streamId });
    } catch (error) {
      errors.push(error instanceof Error ? error.message : String(error));
    }
  }
  return { station, tracklistHash: tracklist.hash, categoryHash: category.hash, tracks, errors };
}

export function proveStockPreserved(base: MetaFile, built: MetaFile): string[] {
  const errors: string[] = [];
  for (const original of base.objects) {
    if (original.cls === 16 && original.hash === STATION_HASH) {
      errors.push("The base already contains KONCHELGA FM; use the clean original base");
      continue;
    }
    const candidate = built.byHash.get(original.hash);
    if (!candidate) {
      if (original.hash !== 0) errors.push(`Original object ${hex(original.hash)} is missing`);
      continue;
    }
    if (candidate.off !== original.off) {
      errors.push(`Original object ${hex(original.hash)} moved from ${hex(original.off)} to ${hex(candidate.off)}`);
      continue;
    }
    if (!sameBytes(objectBytes(base, original), objectBytes(built, candidate))) {
      errors.push(`Original object ${hex(original.hash)} changed`);
    }
  }
  return errors;
}

export function patchStationPosition(built: MetaFile, base: MetaFile, step = 1000): {
  bytes: Uint8Array;
  previousPosition: number;
  wheelPosition: number;
  previousFlags: number;
  flags: number;
  changedOffsets: number[];
} {
  if (!Number.isInteger(step) || step < 1 || step > 100_000) throw new Error("Wheel spacing must be between 1 and 100000");
  const object = built.byHash.get(STATION_HASH);
  if (!object) throw new Error("KONCHELGA FM is absent from the built music resource");
  if (base.byHash.has(STATION_HASH)) throw new Error("Refusing to patch a station present in the stock base");
  const current = readStation(built, object);
  const maximum = stockWheelMaximum(base);
  if (maximum <= 0) throw new Error("No positive visible stock wheel position was found; refusing to invent one");
  const wheelPosition = maximum + step;
  if (wheelPosition >= 100_000) throw new Error("Computed wheel position exceeds the observed native range");
  const occupied = new Set(stations(built).filter((station) => station.hash !== STATION_HASH).map((station) => station.wheelPosition));
  if (occupied.has(wheelPosition)) throw new Error(`Wheel position ${wheelPosition} is already occupied`);
  const bytes = new Uint8Array(built.bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const at = built.dataStart + object.off;
  const previousFlags = current.flags;
  // Only our new object: normalize the lock/visibility bits used by InitStations.
  const flags = (previousFlags & ~0x3c) >>> 0;
  view.setUint32(at + 1, flags >>> 0, true);
  view.setInt32(at + 0x0c, wheelPosition, true);
  const changedOffsets: number[] = [];
  for (let i = 0; i < bytes.length; i += 1) if (bytes[i] !== built.bytes[i]) changedOffsets.push(i);
  const allowed = new Set<number>();
  for (let i = 1; i < 5; i += 1) allowed.add(at + i);
  for (let i = 0x0c; i < 0x10; i += 1) allowed.add(at + i);
  if (changedOffsets.some((offset) => !allowed.has(offset))) throw new Error("Internal guard: patch escaped the new station fields");
  const readback = parseMeta(bytes, 86);
  const after = readStation(readback, readback.byHash.get(STATION_HASH)!);
  if (!after.visible || after.wheelPosition !== wheelPosition) throw new Error("Station patch read-back failed");
  return { bytes, previousPosition: current.wheelPosition, wheelPosition, previousFlags, flags, changedOffsets };
}

export function parseBankRecords(meta: MetaFile): Array<{ container: number; words: number[]; offset: number }> {
  const object = meta.byHash.get(BANKSIZES_OBJECT_HASH);
  if (!object) throw new Error(`BankSizes array object ${hex(BANKSIZES_OBJECT_HASH)} is absent`);
  const at = meta.dataStart + object.off;
  const count = u32(meta.view, at + 8);
  if (12 + count * 24 > object.size) throw new Error(`BankSizes count ${count} exceeds its object`);
  const rows: Array<{ container: number; words: number[]; offset: number }> = [];
  for (let i = 0; i < count; i += 1) {
    const offset = at + 12 + i * 24;
    const words = Array.from({ length: 6 }, (_, word) => u32(meta.view, offset + word * 4));
    rows.push({ container: words[0], words, offset });
  }
  return rows;
}

export function auditBankSizes(base: MetaFile, patched: MetaFile, awcSizes?: Map<string, number>): {
  records: BankRecordAudit[];
  errors: string[];
} {
  const errors: string[] = [];
  const before = parseBankRecords(base);
  const after = parseBankRecords(patched);
  if (after.length !== before.length + 2) errors.push(`Expected two new records, found ${after.length - before.length}`);
  for (let i = 0; i < Math.min(before.length, after.length); i += 1) {
    if (!before[i].words.every((word, j) => word === after[i].words[j])) {
      errors.push(`Stock BankSizes record ${i} changed`);
      break;
    }
  }
  const records = EXPECTED_BANKS.map((expected) => {
    const matches = after.filter((row) => row.container === expected.container);
    const problems: string[] = [];
    if (matches.length !== 1) problems.push(`Expected one record, found ${matches.length}`);
    const words = matches[0]?.words ?? [expected.container, 0, 0, 0, 0, 0];
    const actualSize = awcSizes?.get(expected.file) ?? expected.size;
    if (words[1] !== actualSize) problems.push(`size ${words[1]} != ${actualSize}`);
    if (words[2] !== actualSize) problems.push(`loaded ${words[2]} != ${actualSize}`);
    if (words[3] !== 0x800) problems.push(`header ${hex(words[3])} != 0x00000800`);
    if (words[4] !== RADIO_STREAM_GROUP) problems.push(`group ${hex(words[4])} is not radio.stream`);
    if (words[5] !== 2) problems.push(`flag ${words[5]} != 2`);
    return {
      container: expected.container,
      size: words[1],
      loaded: words[2],
      header: words[3],
      group: words[4],
      flag: words[5],
      expectedSize: actualSize,
      valid: problems.length === 0,
      problems,
    };
  });
  return { records, errors };
}

export function inspectAwc(bytes: Uint8Array): { size: number; loaded: number; header: number; flags: number } {
  if (bytes.length < 20) throw new Error("AWC is too short");
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (ascii(view, 0, 4) !== "ADAT") throw new Error("AWC ADAT magic is missing");
  const flags = u32(view, 4);
  if ((flags & 0xffff) !== 1) throw new Error(`Unsupported AWC flags ${hex(flags)}`);
  const headerEnd = u32(view, 12);
  if (headerEnd < 20 || headerEnd > bytes.length) throw new Error("AWC header lies outside the file");
  const loaded = flags & 0x00400000 ? u32(view, 16) : bytes.length;
  if (loaded > bytes.length) throw new Error("AWC loaded size exceeds the file");
  return { size: bytes.length, loaded, header: (headerEnd + 0x7ff) & ~0x7ff, flags };
}

export function buildAudit(base: MetaFile, built: MetaFile, sounds?: MetaFile, wheelStep = 1000): WorkbenchAudit {
  const graph = auditGraph(built, sounds);
  const maximum = stockWheelMaximum(base);
  return {
    schema: built.schema,
    originalObjects: base.objects.length,
    builtObjects: built.objects.length,
    originalStations: stations(base).length,
    builtStations: stations(built).length,
    stockMaximumWheelPosition: maximum,
    suggestedWheelPosition: maximum > 0 ? maximum + wheelStep : 0,
    stockObjectsPreserved: proveStockPreserved(base, built).length === 0,
    preservationErrors: proveStockPreserved(base, built),
    graph,
    bankRecords: [],
    bankErrors: [],
  };
}

export function joaat(text: string): number {
  let hash = 0;
  for (const byte of new TextEncoder().encode(text)) {
    const lower = byte >= 65 && byte <= 90 ? byte + 32 : byte;
    hash = (hash + lower) >>> 0;
    hash = (hash + ((hash << 10) >>> 0)) >>> 0;
    hash = (hash ^ (hash >>> 6)) >>> 0;
  }
  hash = (hash + ((hash << 3) >>> 0)) >>> 0;
  hash = (hash ^ (hash >>> 11)) >>> 0;
  hash = (hash + ((hash << 15) >>> 0)) >>> 0;
  return hash >>> 0;
}

export function downloadBytes(bytes: Uint8Array, filename: string, type = "application/octet-stream") {
  const copy = new Uint8Array(bytes);
  const url = URL.createObjectURL(new Blob([copy.buffer], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadJson(value: unknown, filename: string) {
  downloadBytes(new TextEncoder().encode(`${JSON.stringify(value, null, 2)}\n`), filename, "application/json");
}
