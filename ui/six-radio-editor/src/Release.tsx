import { useEffect, useMemo, useRef, useState } from "react";
import {
  Check,
  CloudCheck,
  CloudUpload,
  Download,
  LoaderCircle,
  Package,
  X,
} from "lucide-react";
import {
  download,
  projectBundle,
  type Station,
} from "./studio";
import {
  getBridge,
  issueLines,
  targetFields,
  type BridgeResult,
  type SixBridge,
  type TargetProfile,
} from "./bridge";

type ReleaseProps = {
  stations: Station[];
  onNotice: (message: string) => void;
};

type OpResult = { op: string; data: BridgeResult } | null;
type Pins = Record<string, Record<string, number>>;

const STATION_LOCALES = 13;

function asRecord(v: unknown): Record<string, unknown> {
  return v && typeof v === "object" && !Array.isArray(v)
    ? (v as Record<string, unknown>)
    : {};
}

function asArray(v: unknown): unknown[] {
  return Array.isArray(v) ? v : [];
}

type PlanStation = {
  name: string;
  stationId: string;
  keepOriginalLoudness: boolean;
  station: Record<string, unknown>;
  tracks: Record<string, unknown>[];
};

function planStations(data: BridgeResult): PlanStation[] {
  const project = asRecord(data.project);
  return asArray(project.stations).map((entry) => {
    const s = asRecord(entry);
    const identity = asRecord(s.identity);
    return {
      name: String(s.name ?? "?"),
      stationId: String(s.stationId ?? ""),
      keepOriginalLoudness: Boolean(s.keepOriginalLoudness),
      station: asRecord(identity.station),
      tracks: asArray(identity.tracks).map(asRecord),
    };
  });
}

function boolText(v: unknown): string {
  return v === true ? "yes" : v === false ? "no" : "—";
}

function installedSummary(target: BridgeResult | null): string {
  if (!target) return "—";
  const t = asRecord(target);
  if (t.ok === false) return `not available: ${String(t.error ?? t.code ?? "error")}`;
  const mods = asArray(asRecord(t.installed_mods_json).mods);
  if (!mods.length) return "no konchelga package installed";
  return mods
    .map((m) => {
      const r = asRecord(m);
      return `${String(r.name ?? "?")} ${String(r.version ?? "")}`.trim();
    })
    .join("; ");
}

export function Release({ stations, onNotice }: ReleaseProps) {
  const bridge = useMemo<SixBridge | null>(() => getBridge(), []);
  const [info, setInfo] = useState<BridgeResult | null>(null);
  const [profile, setProfile] = useState<TargetProfile>("vodka");
  const [customDir, setCustomDir] = useState(
    () => localStorage.sixCustomModsDir || "",
  );
  const [target, setTarget] = useState<BridgeResult | null>(null);
  const [targetBusy, setTargetBusy] = useState(false);
  const [keepOriginal, setKeepOriginal] = useState(false);
  const [keepPins, setKeepPins] = useState(true);
  const [closed, setClosed] = useState(false);
  const [version, setVersion] = useState("");
  const [op, setOp] = useState("");
  const [step, setStep] = useState("");
  const [lines, setLines] = useState<string[]>([]);
  const [result, setResult] = useState<OpResult>(null);
  const [lastJobId, setLastJobId] = useState<string | null>(null);
  const [lastStaging, setLastStaging] = useState<string>("");
  const [lastPins, setLastPins] = useState<Pins | null>(null);
  const logRef = useRef<HTMLPreElement>(null);

  function push(line: string) {
    setLines((prev) => {
      const next = [...prev, line];
      return next.length > 400 ? next.slice(next.length - 400) : next;
    });
  }

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [lines]);

  useEffect(() => {
    if (!bridge) return;
    const off = bridge.onEvent((event) => {
      if (event.type === "log") {
        push(
          `${event.stream === "stderr" ? "·" : ">"} [${event.op}] ${event.line}`,
        );
      } else if (event.type === "job-start") {
        push(`>> ${event.op} started (job ${event.jobId})`);
      } else {
        push(
          `${event.ok ? "OK" : "FAIL"} ${event.op} finished (job ${event.jobId}, exit ${event.exitCode})`,
        );
      }
    });
    return off;
  }, [bridge]);

  useEffect(() => {
    if (!bridge) return;
    let alive = true;
    setTargetBusy(true);
    Promise.all([
      bridge.info(),
      bridge.targets(targetFields(profile, customDir)),
    ])
      .then(([inf, tg]) => {
        if (!alive) return;
        setInfo(inf);
        setTarget(tg);
      })
      .catch((err: unknown) => {
        if (alive) push(`status error: ${String(err)}`);
      })
      .finally(() => {
        if (alive) setTargetBusy(false);
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bridge, profile]);

  async function refreshTarget() {
    if (!bridge) return;
    localStorage.sixCustomModsDir = customDir;
    setTargetBusy(true);
    try {
      const [inf, tg] = await Promise.all([
        bridge.info(),
        bridge.targets(targetFields(profile, customDir)),
      ]);
      setInfo(inf);
      setTarget(tg);
    } catch (err) {
      push(`status error: ${String(err)}`);
    } finally {
      setTargetBusy(false);
    }
  }

  async function makeBundle(): Promise<Uint8Array> {
    const packed = await projectBundle(stations, (m) => setStep(m));
    return new Uint8Array(await packed.blob.arrayBuffer());
  }

  function pinsPayload(): Pins | undefined {
    return keepPins && lastPins ? lastPins : undefined;
  }

  async function runOp(name: string, fn: () => Promise<void>) {
    if (op) return;
    setOp(name);
    setResult(null);
    try {
      await fn();
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      push(`${name} error: ${message}`);
      onNotice(`${name} failed: ${message}`);
      setResult({ op: name, data: { ok: false, error: message } });
    } finally {
      setOp("");
      setStep("");
    }
  }

  function finish(name: string, data: BridgeResult, okText: string) {
    setResult({ op: name, data });
    if (data.ok) onNotice(okText);
    else onNotice(`${name} failed: ${String(data.error ?? data.code ?? "see log")}`);
  }

  async function runPlan() {
    if (!bridge) return;
    await runOp("plan", async () => {
      setStep("Packing project bundle...");
      const bundle = await makeBundle();
      setStep("Validating sources and planning (read-only)...");
      const pins = pinsPayload();
      const data = await bridge.plan({
        bundle,
        ...(pins ? { pins } : {}),
        ...(keepOriginal ? { keepOriginalLoudness: true } : {}),
      });
      if (data.ok && data.pins && typeof data.pins === "object") {
        setLastPins(data.pins as Pins);
      }
      finish(
        "plan",
        data,
        `Plan OK: ${String(data.station_count ?? "?")} station(s), ${String(data.track_count ?? "?")} track(s)`,
      );
    });
  }

  async function runBuild() {
    if (!bridge) return;
    await runOp("build", async () => {
      setStep("Packing project bundle...");
      const bundle = await makeBundle();
      setStep("Building layer (encode, metadata, icon, gates)...");
      const pins = pinsPayload();
      const ver = version.trim();
      if (ver && !/^\d+\.\d+\.\d+$/.test(ver)) {
        throw Error("version must look like X.Y.Z (e.g. 0.48.1)");
      }
      const data = await bridge.build({
        bundle,
        ...(pins ? { pins } : {}),
        ...(keepOriginal ? { keepOriginalLoudness: true } : {}),
        ...(ver ? { version: ver } : {}),
      });
      if (data.ok && data.verifiedOk && data.jobId) {
        setLastJobId(String(data.jobId));
        setLastStaging(String(data.stagingDir ?? ""));
      }
      if (data.pins && typeof data.pins === "object") {
        setLastPins(data.pins as Pins);
      }
      finish(
        "build",
        data,
        data.ok && data.canInstall
          ? `Layer built: ${String(data.version ?? "?")} (ready to install)`
          : "Build did not pass gates",
      );
    });
  }

  async function runVerify() {
    if (!bridge) return;
    await runOp("verify", async () => {
      if (!lastJobId) throw Error("Build the layer first");
      setStep("Reading installed archive back against the built staging...");
      const data = await bridge.verify({
        jobId: lastJobId,
        ...targetFields(profile, customDir),
      });
      finish(
        "verify",
        data,
        data.allPass ? "Installed archive matches the staging (ALL_PASS)"
          : "Verify did not pass",
      );
    });
  }

  async function runInstall() {
    if (!bridge) return;
    if (!closed) {
      onNotice("Tick 'The game is closed' before installing");
      return;
    }
    await runOp("install", async () => {
      if (!lastJobId) throw Error("Build the layer first");
      setStep("Installing layer into target (vicerpf + read-back)...");
      const data = await bridge.install({
        jobId: lastJobId,
        closedConfirmed: true,
        ...targetFields(profile, customDir),
      });
      finish(
        "install",
        data,
        data.installedVerified
          ? `Installed ${String(data.version ?? "")} (post-install read-back ALL_PASS)`
          : "Install did not pass post-install verification",
      );
    });
  }

  async function runRollback() {
    if (!bridge) return;
    if (!closed) {
      onNotice("Tick 'The game is closed' before rolling back");
      return;
    }
    await runOp("rollback", async () => {
      setStep("Restoring previous package / uninstalling layer...");
      const data = await bridge.rollback({
        closedConfirmed: true,
        ...targetFields(profile, customDir),
      });
      finish(
        "rollback",
        data,
        data.rolledBack ? "Rollback finished" : "Rollback did not finish",
      );
    });
  }

  async function runCancel() {
    if (!bridge || !lastJobId) return;
    try {
      const r = await bridge.cancel({ jobId: lastJobId });
      push(`cancel requested: ${String(r.cancelledProcesses ?? 0)} process(es)`);
    } catch (err) {
      push(`cancel error: ${String(err)}`);
    }
  }

  async function exportBundle() {
    if (op) return;
    setOp("bundle");
    try {
      setStep("Packing project bundle...");
      const packed = await projectBundle(stations, (m) => setStep(m));
      download(packed.blob, packed.filename);
      push(
        `project bundle: ${packed.stations} station(s), ${packed.tracks} track(s), ${(packed.blob.size / 1e6).toFixed(1)} MB`,
      );
      onNotice("Project bundle downloaded");
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      push(`bundle error: ${message}`);
      onNotice(`Bundle failed: ${message}`);
    } finally {
      setOp("");
      setStep("");
    }
  }

  const inf = asRecord(info);
  const tg = asRecord(target);
  const defaults = asRecord(tg.defaults);
  const plan = result?.op === "plan" && result.data.ok ? planStations(result.data) : [];
  const issues = result ? issueLines(result.data.issues ?? result.data.warnings) : [];
  const busy = Boolean(op);

  return (
    <section className="library release">
      <div className="library-title">
        <h2>Release</h2>
        <div className="pair">
          <button
            className="outline"
            disabled={!bridge || targetBusy || busy}
            onClick={refreshTarget}
          >
            <CloudCheck size={18} />
            Refresh target
          </button>
          <button className="outline" disabled={busy} onClick={exportBundle}>
            <Download size={18} />
            Project bundle
          </button>
        </div>
      </div>

      {!bridge && (
        <div className="entry rel-note">
          <X />
          <div>
            <strong>Desktop bridge is not available</strong>
            <small>
              Open the editor through Electron (npx electron desktop.cjs or
              the packaged EXE) to build and install the layer. In a plain
              browser only the local project bundle export works.
            </small>
          </div>
        </div>
      )}

      <div className="rel-grid">
        <div className="rel-card">
          <h3>
            <Package size={18} />
            Target
          </h3>
          <div className="rel-seg">
            {(["vodka", "custom"] as TargetProfile[]).map((p) => (
              <button
                key={p}
                className={profile === p ? "on" : ""}
                disabled={busy}
                onClick={() => setProfile(p)}
              >
                {p === "vodka" ? "VODKA (mods/rpf)" : "Custom folder"}
              </button>
            ))}
          </div>
          {profile === "custom" && (
            <label className="rel-field">
              Mods folder (another launcher / isolated test folder)
              <input
                value={customDir}
                onChange={(e) => setCustomDir(e.target.value)}
                placeholder="D:\\Launchers\\...\\mods"
                spellCheck={false}
              />
            </label>
          )}
          <dl className="rel-facts">
            <dt>Installed</dt>
            <dd>{installedSummary(target)}</dd>
            <dt>Rollback available</dt>
            <dd>{boolText(tg.rollback_available)}</dd>
            <dt>Game running</dt>
            <dd>{boolText(tg.game_running)}</dd>
            <dt>Base staging</dt>
            <dd className="mono">{String(defaults.base_staging ?? "—")}</dd>
            <dt>Tools</dt>
            <dd className="mono">
              {inf.toolsReady === true
                ? String(inf.toolsDir ?? "ready")
                : String(inf.error ?? "not found")}
            </dd>
            <dt>Python</dt>
            <dd className="mono">
              {inf.pythonReady === true
                ? String(inf.python ?? "ready")
                : String(inf.error ?? "not found")}
            </dd>
          </dl>
        </div>

        <div className="rel-card">
          <h3>
            <CloudUpload size={18} />
            Project
          </h3>
          <div className="rel-list">
            {stations.map((s, i) => {
              const locales = Object.values(s.nameLocales || {}).filter(
                (v) => v && v.trim(),
              ).length;
              return (
                <div key={s.id} className="rel-station">
                  <b>
                    {i + 1}. {s.name || "(no name)"}
                  </b>
                  <small>
                    {s.tracks.length} track(s)
                    {s.keepOriginalLoudness ? " · original loudness" : ""}
                    {locales ? ` · ${locales}/${STATION_LOCALES} locales` : ""}
                  </small>
                </div>
              );
            })}
          </div>
          <label className="rel-check">
            <input
              type="checkbox"
              checked={keepOriginal}
              onChange={() => setKeepOriginal(!keepOriginal)}
            />
            Keep original loudness for all stations (skip −10.3 LUFS
            normalization)
          </label>
          {keepOriginal && (
            <p className="rel-warn">
              Original loudness is kept: tracks may be quieter or louder than
              stock radio and may peak above −1 dBTP.
            </p>
          )}
          <label className="rel-check">
            <input
              type="checkbox"
              checked={keepPins && Boolean(lastPins)}
              disabled={!lastPins}
              onChange={() => setKeepPins(!keepPins)}
            />
            Reuse trackids from the last plan/build (pins)
            {!lastPins && " — run Check or Build once"}
          </label>
          <label className="rel-field">
            Layer version (optional, e.g. 0.48.1)
            <input
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              placeholder="auto"
              spellCheck={false}
            />
          </label>
          <p className="rel-hint">
            Stations are built in this order. Per-station name translations
            (13 locales) and the loudness checkbox are in the station menu
            (··· → Translations &amp; loudness).
          </p>
        </div>

        <div className="rel-card">
          <h3>
            <CloudCheck size={18} />
            Actions
          </h3>
          <label className="rel-check">
            <input
              type="checkbox"
              checked={closed}
              onChange={() => setClosed(!closed)}
            />
            The game is closed (required for Install / Rollback)
          </label>
          <div className="rel-actions">
            <button
              className="outline"
              disabled={!bridge || busy}
              onClick={runPlan}
            >
              Check (plan)
            </button>
            <button
              className="primary"
              disabled={!bridge || busy}
              onClick={runBuild}
            >
              <Package size={18} />
              Build layer
            </button>
            <button
              className="outline"
              disabled={!bridge || busy || !lastJobId}
              onClick={runVerify}
            >
              Verify installed
            </button>
            <button
              className="primary"
              disabled={!bridge || busy || !lastJobId || !closed}
              onClick={runInstall}
            >
              <Download size={18} />
              Install to target
            </button>
            <button
              className="outline danger"
              disabled={!bridge || busy || !closed}
              onClick={runRollback}
            >
              Rollback
            </button>
            <button
              className="outline"
              disabled={!bridge || !op || !lastJobId}
              onClick={runCancel}
            >
              Cancel job
            </button>
          </div>
          {lastJobId && (
            <p className="rel-hint mono">
              jobId: {lastJobId}
              <br />
              staging: {lastStaging || "—"}
            </p>
          )}
          {(busy || step) && (
            <p className="rel-step">
              <LoaderCircle className="animate-spin" size={16} />
              {op ? `${op}: ` : ""}
              {step || "working..."}
            </p>
          )}
        </div>
      </div>

      {result && (
        <div className="rel-card rel-result">
          <h3>
            {result.data.ok ? <Check size={18} /> : <X size={18} />}
            Result: {result.op} — {result.data.ok ? "OK" : "FAILED"}
          </h3>
          {result.data.error ? (
            <p className="rel-bad">
              {String(result.data.error)}
              {result.data.code ? ` (${String(result.data.code)})` : ""}
            </p>
          ) : null}
          {result.op === "plan" && plan.length > 0 && (
            <div className="rel-plan">
              {plan.map((s) => (
                <div key={s.stationId || s.name} className="rel-plan-station">
                  <strong>
                    {s.name}
                    <small>
                      {" "}
                      hash {String(s.station.hash ?? "?")} · wheel{" "}
                      {String(s.station.wheel_pos ?? "?")} · TL{" "}
                      {String(asRecord(s.station.tracklist).hash ?? "?")} ·{" "}
                      {s.keepOriginalLoudness
                        ? "original loudness"
                        : "normalize −10.3 LUFS"}
                    </small>
                  </strong>
                  <table>
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Title</th>
                        <th>Artist</th>
                        <th>trackid</th>
                        <th>slug</th>
                      </tr>
                    </thead>
                    <tbody>
                      {s.tracks.map((t) => (
                        <tr key={String(t.track_id ?? t.index)}>
                          <td>{String(t.index ?? "")}</td>
                          <td>{String(t.title ?? "")}</td>
                          <td>{String(t.artist ?? "")}</td>
                          <td className="mono">{String(t.trackid ?? "")}</td>
                          <td className="mono">
                            {String(t.track_slug ?? "")}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}
            </div>
          )}
          {issues.length > 0 && (
            <ul className="rel-issues">
              {issues.map((i, n) => (
                <li key={n} className={i.level === "error" ? "rel-bad" : "rel-warn"}>
                  <b>{i.level}</b> {i.code}
                  {i.where ? ` [${i.where}]` : ""}: {i.message}
                </li>
              ))}
            </ul>
          )}
          <dl className="rel-facts">
            {result.data.jobId ? (
              <>
                <dt>jobId</dt>
                <dd className="mono">{String(result.data.jobId)}</dd>
              </>
            ) : null}
            {result.data.stagingDir ? (
              <>
                <dt>staging</dt>
                <dd className="mono">{String(result.data.stagingDir)}</dd>
              </>
            ) : null}
            {result.data.version ? (
              <>
                <dt>version</dt>
                <dd>{String(result.data.version)}</dd>
              </>
            ) : null}
            {result.data.allPass !== undefined ? (
              <>
                <dt>ALL_PASS</dt>
                <dd>{boolText(result.data.allPass)}</dd>
              </>
            ) : null}
            {result.data.installedVerified !== undefined ? (
              <>
                <dt>installedVerified</dt>
                <dd>{boolText(result.data.installedVerified)}</dd>
              </>
            ) : null}
            {result.data.rolledBack !== undefined ? (
              <>
                <dt>rolledBack</dt>
                <dd>{boolText(result.data.rolledBack)}</dd>
              </>
            ) : null}
          </dl>
          <details>
            <summary>Raw JSON report</summary>
            <pre className="rel-json">
              {JSON.stringify(result.data, null, 1)}
            </pre>
          </details>
        </div>
      )}

      <pre className="rel-log" ref={logRef}>
        {lines.join("\n") || "Log is empty. Build / install events and progress will appear here."}
      </pre>
    </section>
  );
}
