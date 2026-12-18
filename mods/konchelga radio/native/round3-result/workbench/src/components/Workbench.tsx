import { useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Binary,
  Check,
  CheckCircle2,
  ChevronRight,
  Download,
  FileAudio,
  FileCog,
  FileJson,
  LoaderCircle,
  LockKeyhole,
  Play,
  ScanSearch,
  ShieldCheck,
  TriangleAlert,
  Upload,
  X,
} from "lucide-react";
import {
  auditBankSizes,
  buildAudit,
  downloadBytes,
  downloadJson,
  EXPECTED_BANKS,
  hex,
  inspectAwc,
  joaat,
  parseMeta,
  patchStationPosition,
  type BankRecordAudit,
  type MetaFile,
  type WorkbenchAudit,
} from "../lib/radio";

export type WorkbenchSettings = {
  wheelStep: number;
  stationName: string;
  artistName: string;
  buduTitle: string;
  tsvetyTitle: string;
};

type Props = {
  settings: WorkbenchSettings;
  onSettingsChange: (settings: WorkbenchSettings) => void;
};

type Slot = "baseMusic" | "builtMusic" | "sounds" | "baseBanks" | "patchedBanks" | "awcs";
type LoadedFile = { name: string; bytes: Uint8Array };
type FilesState = Partial<Record<Slot, LoadedFile | LoadedFile[]>>;
type PatchResult = {
  bytes: Uint8Array;
  previousPosition: number;
  wheelPosition: number;
  previousFlags: number;
  flags: number;
  changedOffsets: number[];
};

const slotInfo: Array<{
  id: Slot;
  title: string;
  path: string;
  required?: boolean;
  multiple?: boolean;
  icon: typeof Binary;
}> = [
  { id: "baseMusic", title: "Original music_common", path: "game-assets/…/721304c4e3b39fd6.bin", required: true, icon: Binary },
  { id: "builtMusic", title: "Run-D music_common", path: "mod/audio.rpf/…/721304c4e3b39fd6", required: true, icon: FileCog },
  { id: "sounds", title: "Run-D sounds_common", path: "mod/audio.rpf/…/eea904bacae41bbe", icon: FileAudio },
  { id: "baseBanks", title: "Original BankSizes", path: "game-assets/…/85428c98e5b4a8a6.bin", icon: Binary },
  { id: "patchedBanks", title: "Run-D BankSizes", path: "mod/audio.rpf/…/85428c98e5b4a8a6", icon: FileCog },
  { id: "awcs", title: "Two owner AWCs", path: "audio/*.awc · sizes checked locally", multiple: true, icon: FileAudio },
];

const one = (files: FilesState, slot: Slot): LoadedFile | undefined => {
  const value = files[slot];
  return value && !Array.isArray(value) ? value : undefined;
};

const formatBytes = (bytes: number) => bytes >= 1_000_000 ? `${(bytes / 1_000_000).toFixed(2)} MB` : `${bytes.toLocaleString()} B`;

function StatusPill({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <span className={`status-pill ${ok ? "is-ok" : "is-bad"}`}>
      {ok ? <CheckCircle2 size={13} /> : <TriangleAlert size={13} />}
      {children}
    </span>
  );
}

export default function Workbench({ settings, onSettingsChange }: Props) {
  const [files, setFiles] = useState<FilesState>({});
  const [audit, setAudit] = useState<WorkbenchAudit | null>(null);
  const [bankRecords, setBankRecords] = useState<BankRecordAudit[]>([]);
  const [bankErrors, setBankErrors] = useState<string[]>([]);
  const [patch, setPatch] = useState<PatchResult | null>(null);
  const [busy, setBusy] = useState<"audit" | "patch" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const metas = useRef<{ base: MetaFile; built: MetaFile; sounds?: MetaFile } | null>(null);

  const update = <K extends keyof WorkbenchSettings>(key: K, value: WorkbenchSettings[K]) => {
    onSettingsChange({ ...settings, [key]: value });
    if (key === "wheelStep") {
      setPatch(null);
      setNotice(null);
      if (metas.current) setAudit(buildAudit(metas.current.base, metas.current.built, metas.current.sounds, Number(value)));
    }
  };

  const loadFile = async (slot: Slot, list: FileList | null) => {
    if (!list?.length) return;
    setError(null);
    setNotice(null);
    try {
      const selected = Array.from(list);
      const loaded = await Promise.all(selected.map(async (file) => ({ name: file.name, bytes: new Uint8Array(await file.arrayBuffer()) })));
      setFiles((current) => ({ ...current, [slot]: slot === "awcs" ? loaded : loaded[0] }));
      setAudit(null);
      setPatch(null);
      setBankRecords([]);
      metas.current = null;
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  const removeFile = (slot: Slot) => {
    setFiles((current) => {
      const next = { ...current };
      delete next[slot];
      return next;
    });
    setAudit(null);
    setPatch(null);
    metas.current = null;
  };

  const analyze = async () => {
    setError(null);
    setNotice(null);
    setPatch(null);
    const baseFile = one(files, "baseMusic");
    const builtFile = one(files, "builtMusic");
    if (!baseFile || !builtFile) {
      setError("Load both the clean original and run-D music_common resources first.");
      return;
    }
    setBusy("audit");
    await new Promise((resolve) => setTimeout(resolve, 40));
    try {
      const base = parseMeta(baseFile.bytes, 86);
      const built = parseMeta(builtFile.bytes, 86);
      const soundFile = one(files, "sounds");
      const sounds = soundFile ? parseMeta(soundFile.bytes, 166) : undefined;
      const nextAudit = buildAudit(base, built, sounds, settings.wheelStep);
      metas.current = { base, built, sounds };
      setAudit(nextAudit);

      const originalBankFile = one(files, "baseBanks");
      const patchedBankFile = one(files, "patchedBanks");
      const awcValue = files.awcs;
      const awcFiles = Array.isArray(awcValue) ? awcValue : [];
      const awcSizes = new Map<string, number>();
      for (const file of awcFiles) {
        const info = inspectAwc(file.bytes);
        awcSizes.set(file.name, info.size);
        if (info.loaded !== info.size) throw new Error(`${file.name}: this builder expects loaded=size, got ${info.loaded}/${info.size}`);
        if (info.header !== 0x800) throw new Error(`${file.name}: aligned header ${hex(info.header)} is not 0x800`);
      }
      if (originalBankFile && patchedBankFile) {
        const bankAudit = auditBankSizes(parseMeta(originalBankFile.bytes, 26), parseMeta(patchedBankFile.bytes, 26), awcSizes);
        setBankRecords(bankAudit.records);
        setBankErrors(bankAudit.errors);
      } else {
        setBankRecords([]);
        setBankErrors([]);
      }
      setNotice("Offline analysis complete. Review every gate before exporting the station patch.");
    } catch (reason) {
      metas.current = null;
      setAudit(null);
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(null);
    }
  };

  const applyPatch = async () => {
    if (!metas.current || !audit) {
      setError("Run offline analysis before applying the patch.");
      return;
    }
    setBusy("patch");
    setError(null);
    setNotice(null);
    await new Promise((resolve) => setTimeout(resolve, 40));
    try {
      const result = patchStationPosition(metas.current.built, metas.current.base, settings.wheelStep);
      const readback = buildAudit(metas.current.base, parseMeta(result.bytes, 86), metas.current.sounds, settings.wheelStep);
      if (!readback.stockObjectsPreserved || readback.graph.errors.length) throw new Error("Patched resource failed independent read-back");
      setPatch(result);
      setAudit(readback);
      setNotice(`Patch read-back PASS. WheelPosition ${result.previousPosition} → ${result.wheelPosition}; ${result.changedOffsets.length} byte(s) changed inside our station only.`);
    } catch (reason) {
      setPatch(null);
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(null);
    }
  };

  const exportAudit = () => {
    if (!audit) return;
    downloadJson({
      schema: "konchelga-browser-audit/1",
      inGameResult: "NOT TESTED",
      audit: { ...audit, bankRecords, bankErrors },
      patch: patch ? { ...patch, bytes: undefined, changedFileOffsets: patch.changedOffsets } : null,
      labels: labelDocument(),
      constraints: { stockStationChanges: 0, stockTrackChanges: 0, externalAudio: false, ownerTracks: 2 },
    }, "konchelga-round3-browser-audit.json");
  };

  const labelDocument = () => ({
    [hex(joaat("radio_konchelga_fm"))]: settings.stationName,
    [hex(joaat("BUDU TVOIM PESIKOM"))]: settings.buduTitle,
    [hex(joaat("RAYSKIYE TSVETY"))]: settings.tsvetyTitle,
    [hex(joaat("POSHLAYA MOLLY"))]: settings.artistName,
  });

  const exportPsin = () => downloadJson({
    patches: [{
      xpath: "/_0x3370F46B/_0x161DDBB0",
      add: `<Item type="_0x12ABB913">\n  <_0x20B11317>0xEC536D31</_0x20B11317>\n  <_0x93A9CD4C>0xEC536D31</_0x93A9CD4C>\n  <_0xC458D70E>28a4f366bed61b0f</_0xC458D70E>\n  <_0x706A1287>0x00000000</_0x706A1287>\n</Item>`,
    }],
  }, "radiostationmetadata.zmt.patch.json");

  const graphPass = audit?.stockObjectsPreserved && audit.graph.errors.length === 0;
  const banksPass = bankRecords.length === 2 && bankRecords.every((record) => record.valid) && bankErrors.length === 0;

  return (
    <div className="workbench-shell">
      <div className="workbench-topline">
        <div>
          <span className="eyebrow"><ScanSearch size={14} /> Local binary laboratory</span>
          <h3>Prove the bytes. Then patch one station.</h3>
        </div>
        <div className="local-badge"><LockKeyhole size={14} /> Files never leave this browser</div>
      </div>

      <div className="workbench-grid">
        <div className="intake-panel">
          <div className="panel-index">01 / INPUT</div>
          <div className="file-slots">
            {slotInfo.map((slot) => {
              const value = files[slot.id];
              const loaded = Array.isArray(value) ? value : value ? [value] : [];
              const Icon = slot.icon;
              return (
                <div className={`file-slot ${loaded.length ? "has-file" : ""}`} key={slot.id}>
                  <div className="file-slot-icon"><Icon size={18} /></div>
                  <div className="file-slot-copy">
                    <strong>{slot.title}{slot.required && <span>required</span>}</strong>
                    {loaded.length ? (
                      <small>{loaded.map((file) => `${file.name} · ${formatBytes(file.bytes.length)}`).join(" + ")}</small>
                    ) : <small>{slot.path}</small>}
                  </div>
                  {loaded.length ? (
                    <button className="icon-button" onClick={() => removeFile(slot.id)} aria-label={`Remove ${slot.title}`}><X size={16} /></button>
                  ) : (
                    <label className="upload-button">
                      <Upload size={15} />
                      <span>Load</span>
                      <input type="file" multiple={slot.multiple} accept={slot.id === "awcs" ? ".awc" : undefined} onChange={(event) => loadFile(slot.id, event.target.files)} />
                    </label>
                  )}
                </div>
              );
            })}
          </div>
          <button className="primary-button full-width" onClick={analyze} disabled={busy !== null}>
            {busy === "audit" ? <LoaderCircle className="spin" size={17} /> : <Play size={17} />}
            {busy === "audit" ? "Parsing resources" : "Run offline analysis"}
          </button>
          <p className="panel-footnote">Original + run-D music are required. Sounds and BankSizes enable their independent checks.</p>
        </div>

        <div className="analysis-panel">
          <div className="panel-index">02 / READ-BACK</div>
          <AnimatePresence mode="wait">
            {!audit ? (
              <motion.div className="analysis-empty" key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <div className="empty-reticle"><ScanSearch size={32} /></div>
                <h4>No binary loaded into the audit</h4>
                <p>The cards here are driven by your files, not a simulated pass. Load run D to measure its actual station position and object graph.</p>
                <div className="expected-ledger">
                  <span>Expected station</span><strong>0xEC536D31</strong>
                  <span>Expected owner tracks</span><strong>2</strong>
                  <span>Run-D position</span><strong>0 / known from source</strong>
                </div>
              </motion.div>
            ) : (
              <motion.div className="analysis-results" key="results" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }}>
                <div className="result-hero">
                  <div>
                    <span>Current position · stock max {audit.stockMaximumWheelPosition || "—"}</span>
                    <strong>{patch?.previousPosition ?? audit.graph.station.wheelPosition}</strong>
                  </div>
                  <ChevronRight size={22} />
                  <div className="accent-result">
                    <span>{patch ? "Patched position" : "Suggested position"}</span>
                    <strong>{patch?.wheelPosition ?? audit.suggestedWheelPosition}</strong>
                  </div>
                </div>
                <div className="status-row">
                  <StatusPill ok={audit.stockObjectsPreserved}>Stock objects {audit.stockObjectsPreserved ? "preserved" : "changed"}</StatusPill>
                  <StatusPill ok={audit.graph.errors.length === 0}>Graph {audit.graph.errors.length === 0 ? "PASS" : "FAIL"}</StatusPill>
                  <StatusPill ok={audit.graph.station.visible}>Station {audit.graph.station.visible ? "visible" : "hidden/locked"}</StatusPill>
                </div>
                <div className="audit-metrics">
                  <div><span>Objects</span><strong>{audit.originalObjects.toLocaleString()} → {audit.builtObjects.toLocaleString()}</strong></div>
                  <div><span>Class-16 stations</span><strong>{audit.originalStations} → {audit.builtStations}</strong></div>
                  <div><span>Tracklist</span><strong>{hex(audit.graph.tracklistHash)}</strong></div>
                  <div><span>Category</span><strong>{hex(audit.graph.categoryHash)}</strong></div>
                </div>
                <div className="track-table">
                  <div className="track-table-head"><span>Class-15 track</span><span>Sound / duration</span><span>Wave / stream</span></div>
                  {audit.graph.tracks.map((track) => (
                    <div className="track-row" key={track.hash}>
                      <div><strong>{track.title ?? hex(track.hash)}</strong><small>{hex(track.hash)}</small></div>
                      <div><strong>{hex(track.soundHash)}</strong><small>{track.durationMs === null ? "Load sounds_common" : `${track.durationMs.toLocaleString()} ms`}</small></div>
                      <div><strong>{track.waveHash === null ? "—" : hex(track.waveHash)}</strong><small>{track.streamId === null ? "Unresolved offline" : `low29 ${hex(track.streamId)}`}</small></div>
                    </div>
                  ))}
                </div>
                {[...audit.preservationErrors, ...audit.graph.errors].length > 0 && (
                  <div className="error-list">{[...audit.preservationErrors, ...audit.graph.errors].map((item) => <p key={item}>{item}</p>)}</div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {(bankRecords.length > 0 || bankErrors.length > 0) && (
        <div className="bank-audit">
          <div className="panel-index">BANK SIZES / SCHEMA 26</div>
          <div className="bank-grid">
            {bankRecords.map((record) => {
              const bank = EXPECTED_BANKS.find((item) => item.container === record.container);
              return (
                <div className="bank-record" key={record.container}>
                  <div><StatusPill ok={record.valid}>{record.valid ? "Record match" : "Record mismatch"}</StatusPill><strong>{bank?.file}</strong></div>
                  <code>{[record.container, record.size, record.loaded, record.header, record.group, record.flag].map((word) => hex(word)).join(" · ")}</code>
                  {record.problems.map((problem) => <small className="bad-text" key={problem}>{problem}</small>)}
                </div>
              );
            })}
          </div>
          {bankErrors.map((item) => <p className="bad-text" key={item}>{item}</p>)}
        </div>
      )}

      <div className="patch-panel">
        <div className="patch-controls">
          <div className="panel-index">03 / STATION-ONLY PATCH</div>
          <label className="number-field">
            <span>Wheel spacing</span>
            <input type="number" min={1} max={100000} step={100} value={settings.wheelStep} onChange={(event) => update("wheelStep", Number(event.target.value))} />
            <small>Added to the maximum positive visible stock position.</small>
          </label>
          <button className="primary-button" onClick={applyPatch} disabled={!audit || !graphPass || busy !== null}>
            {busy === "patch" ? <LoaderCircle className="spin" size={17} /> : <FileCog size={17} />}
            {busy === "patch" ? "Patching + read-back" : "Patch KONCHELGA FM"}
          </button>
        </div>
        <AnimatePresence>
          {patch && (
            <motion.div className="patch-success" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
              <div className="patch-success-copy"><ShieldCheck size={24} /><div><strong>Read-back PASS · runtime NOT TESTED</strong><span>Position {patch.previousPosition} → {patch.wheelPosition}. No stock object changed.</span></div></div>
              <button className="secondary-button" onClick={() => downloadBytes(patch.bytes, "721304c4e3b39fd6")}><Download size={16} /> Corrected music_common</button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <div className="label-studio">
        <div className="panel-index">04 / CTEXT + EXPORT</div>
        <div className="label-fields">
          <label><span>Station label</span><input value={settings.stationName} onChange={(event) => update("stationName", event.target.value)} /></label>
          <label><span>Track 01 display title</span><input value={settings.buduTitle} onChange={(event) => update("buduTitle", event.target.value)} /></label>
          <label><span>Track 02 display title</span><input value={settings.tsvetyTitle} onChange={(event) => update("tsvetyTitle", event.target.value)} /></label>
          <label><span>Artist display name</span><input value={settings.artistName} onChange={(event) => update("artistName", event.target.value)} /></label>
        </div>
        <div className="export-row">
          <button className="secondary-button" onClick={() => downloadJson(labelDocument(), "global.zldbmt.json")}><FileJson size={16} /> Four CText labels</button>
          <button className="secondary-button" onClick={exportPsin}><FileJson size={16} /> 25th PSIN item</button>
          <button className="secondary-button" disabled={!audit} onClick={exportAudit}><Download size={16} /> Evidence JSON</button>
          {banksPass && <span className="quiet-pass"><Check size={14} /> BankSizes offline match</span>}
        </div>
      </div>

      <AnimatePresence>
        {(error || notice) && (
          <motion.div className={`workbench-toast ${error ? "is-error" : "is-notice"}`} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 12 }} role="status">
            {error ? <TriangleAlert size={18} /> : <CheckCircle2 size={18} />}
            <span>{error ?? notice}</span>
            <button className="icon-button" onClick={() => { setError(null); setNotice(null); }} aria-label="Dismiss message"><X size={15} /></button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
