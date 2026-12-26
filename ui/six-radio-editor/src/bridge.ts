/**
 * Typed client for the sandboxed `window.sixBridge` preload (see preload.cjs / bridge-core.cjs).
 * In a plain browser (vite dev / preview without Electron) getBridge() returns null and the
 * Release panel stays disabled — the draft editor still works locally.
 */
export type TargetProfile = "vodka" | "custom";

export type TargetPayload = {
  profile: TargetProfile;
  customModsDir?: string;
  layer?: string;
};

export type SixEvent =
  | {
      type: "job-start";
      jobId: string;
      requestId?: string | null;
      op: string;
    }
  | {
      type: "job-end";
      jobId: string;
      requestId?: string | null;
      op: string;
      ok: boolean;
      exitCode: number;
    }
  | {
      type: "log";
      op: string;
      jobId?: string | null;
      requestId?: string | null;
      stream: string;
      line: string;
    }
  | {
      type: "setup-progress";
      task: string;
      line: string;
      stream?: string;
    }
  | {
      type: "setup-action-start";
      task: string;
    }
  | {
      type: "setup-action-end";
      task: string;
      ok: boolean;
      error?: string;
    };

export type BridgeResult = {
  ok?: boolean;
  error?: string;
  code?: string;
  exitCode?: number;
  [key: string]: unknown;
};

export type IconFromUrlResult = BridgeResult & {
  bytes?: Uint8Array | ArrayBuffer | number[];
  contentType?: string;
  finalUrl?: string;
};

export type BaseTrack = {
  title: string;
  artist: string;
  duration_ms: number;
  trackid: number;
  stream: string;
};

/** A station that already lives in the staged base layer (read-only in the editor for now). */
export type BaseStation = {
  id: string;
  name: string;
  hash: string;
  label: string;
  wheel_pos: number | null;
  icon?: string | null;
  tracks: BaseTrack[];
};

export type BaseLayer = {
  name: string;
  version: string;
  staging?: string | null;
  wheel_total?: number | null;
  wheel_proven_total?: number | null;
  stations: BaseStation[];
};

export type LibraryResult = BridgeResult & {
  manifest?: string;
  base_layer?: BaseLayer | null;
};

/** A local layer/package folder on this PC the user may import custom stations from. */
export type ImportCandidate = {
  layer_dir: string;
  name: string;
  version: string | null;
  kind: "vodka_package" | "staging_build" | "backup" | string;
  modified: number;
};

export type ImportCandidatesResult = BridgeResult & {
  candidates?: ImportCandidate[];
  stock_staging_ok?: boolean;
};

export type ImportedTrack = {
  title: string;
  artist: string;
  durationMs: number;
  awcRef: string;
  size: number;
  originalTrackid: number | null;
  originalStream: string;
  loudnessMode: string;
};

export type ImportedStation = {
  sourceHash: string;
  sourceWheelPos: number;
  name: string;
  nameLocales: Record<string, string>;
  iconPngBase64: string | null;
  iconLabel: string | null;
  keepOriginalLoudness: boolean;
  tracks: ImportedTrack[];
  totalAwcBytes: number;
};

export type ImportLayerResult = BridgeResult & {
  layer_dir?: string;
  stations_found?: number;
  stations_skipped?: number;
  custom_candidates?: number;
  tracks_found?: number;
  awc_files_scanned?: number;
  stations?: ImportedStation[];
  issues?: { level: string; code: string; message: string; where?: string | null }[];
};

export type AwcPreviewResult = BridgeResult & {
  awcRef?: string;
  dataBase64?: string;
  mime?: string;
  bytes?: number;
  duration_ms?: number;
  cache_hit?: boolean;
};

export type SetupFields = {
  vodkaDir: {
    value: string;
    resolvedDir: string;
    modsDir: string;
    ok: boolean;
    modsExists: boolean;
    rpf: boolean;
    loader: boolean;
    launcher: boolean;
  };
  gameDir: { value: string; resolvedDir: string; ok: boolean; exe: string };
  python: {
    value: string;
    ok: boolean;
    pillow: boolean;
    pillowVersion: string;
    version: string | null;
    path: string | null;
  };
  ffmpeg: {
    value: string;
    ok: boolean;
    dir: string | null;
    ffmpeg: string | null;
    ffprobe: string | null;
  };
  names: { value: string; ok: boolean; path: string | null; target: string };
  baseStaging: { value: string; ok: boolean };
  vicerpf: { value: string; ok: boolean };
  tools: { value: string | null; ok: boolean };
};

export type SetupDetected = {
  vodkaDir: string | null;
  gameDir: string | null;
  ffmpegDir: string | null;
  pythonPath: string | null;
  pythonVersion: string | null;
  pythonPillow: boolean;
  namesFile: string | null;
  baseStaging: string | null;
  vicerpfPath: string | null;
};

export type SetupReport = BridgeResult & {
  setupDone?: boolean;
  configured?: boolean;
  ready?: boolean;
  missing?: string[];
  warnings?: string[];
  configFile?: string;
  configError?: string | null;
  fields?: SetupFields;
  detected?: SetupDetected;
  saved?: boolean;
};

export type SetupPayload = {
  vodkaDir?: string;
  gameDir?: string;
  pythonPath?: string;
  ffmpegDir?: string;
  namesFile?: string;
  baseStaging?: string;
  vicerpfPath?: string;
  setupDone?: boolean;
};

export type SetupActionKind =
  | "install_python"
  | "install_pillow"
  | "install_ffmpeg"
  | "build_names"
  | "install_loader";

export type SetupActionResult = BridgeResult & {
  action?: string;
  pythonPath?: string;
  ffmpegDir?: string;
  namesFile?: string;
  loaderPath?: string;
  report?: SetupReport;
};

export type StorageItem = {
  id: string;
  path: string;
  kind: string;
  cleanable: boolean;
  note: string;
  bytes: number;
  files: number;
  exists: boolean;
  cleanableBytes: number;
};

export type StorageReport = BridgeResult & {
  homeDir?: string;
  configFile?: string;
  profileDir?: string;
  running?: boolean;
  items?: StorageItem[];
  totalBytes?: number;
  cleanableBytes?: number;
};

export type CleanupTempResult = BridgeResult & {
  freedBytes?: number;
  removedCount?: number;
  errors?: number;
  storage?: StorageReport;
};

export type PickFolderResult = {
  ok?: boolean;
  path?: string;
  canceled?: boolean;
  error?: string;
};

export type SixBridge = {
  isDesktop: boolean;
  info(): Promise<BridgeResult>;
  targets(payload?: TargetPayload): Promise<BridgeResult>;
  status(payload?: { customModsDir?: string }): Promise<BridgeResult>;
  plan(payload: Record<string, unknown>): Promise<BridgeResult>;
  build(payload: Record<string, unknown>): Promise<BridgeResult>;
  verify(payload: Record<string, unknown>): Promise<BridgeResult>;
  install(payload: Record<string, unknown>): Promise<BridgeResult>;
  rollback(payload: Record<string, unknown>): Promise<BridgeResult>;
  cancel(payload: { requestId?: string; jobId?: string }): Promise<BridgeResult>;
  iconFromUrl(url: string): Promise<IconFromUrlResult>;
  library?: () => Promise<LibraryResult>;
  listImportCandidates?: (payload?: { limit?: number; requestId?: string }) => Promise<ImportCandidatesResult>;
  importLayerStations?: (payload: { layerDir: string; requestId?: string }) => Promise<ImportLayerResult>;
  awcPreview?: (payload: { awcRef: string; requestId?: string }) => Promise<AwcPreviewResult>;
  setup?: () => Promise<SetupReport>;
  checkSetup?: (payload: SetupPayload) => Promise<SetupReport>;
  saveSetup?: (payload: SetupPayload) => Promise<SetupReport>;
  setupAction?: (payload: { action: SetupActionKind; draft?: SetupPayload }) => Promise<SetupActionResult>;
  storageInfo?: () => Promise<StorageReport>;
  cleanupTemp?: () => Promise<CleanupTempResult>;
  openPath?: (p: string) => Promise<BridgeResult>;
  pickFolder?: (payload: { kind?: "dir" | "exe" | "file"; title?: string; defaultPath?: string }) => Promise<PickFolderResult>;
  onEvent(callback: (event: SixEvent) => void): () => void;
};

export function getBridge(): SixBridge | null {
  const holder = window as unknown as { sixBridge?: SixBridge };
  const b = holder.sixBridge;
  if (
    b &&
    typeof b.isDesktop === "boolean" &&
    typeof b.plan === "function" &&
    typeof b.build === "function" &&
    typeof b.install === "function" &&
    typeof b.rollback === "function" &&
    typeof b.onEvent === "function"
  )
    return b;
  return null;
}

/** Target fields for bridge payloads: customModsDir is only valid for profile "custom". */
export function targetFields(
  profile: TargetProfile,
  customModsDir: string,
): TargetPayload {
  return profile === "custom"
    ? { profile, customModsDir: customModsDir.trim() }
    : { profile };
}

export function issueLines(raw: unknown): { level: string; code: string; where: string; message: string }[] {
  if (!Array.isArray(raw)) return [];
  const out: { level: string; code: string; where: string; message: string }[] = [];
  for (const i of raw) {
    if (!i || typeof i !== "object") continue;
    const o = i as Record<string, unknown>;
    out.push({
      level: String(o.level ?? "info"),
      code: String(o.code ?? ""),
      where: String(o.where ?? ""),
      message: String(o.message ?? ""),
    });
  }
  return out;
}

/** Copy arbitrary bytes into a fresh ArrayBuffer (BlobPart-safe, no SharedArrayBuffer typing). */
export function toArrayBuffer(bytes: Uint8Array | ArrayBuffer | number[]): ArrayBuffer {
  const u8 =
    bytes instanceof Uint8Array
      ? bytes
      : bytes instanceof ArrayBuffer
        ? new Uint8Array(bytes)
        : new Uint8Array(bytes);
  const buf = new ArrayBuffer(u8.byteLength);
  new Uint8Array(buf).set(u8);
  return buf;
}
