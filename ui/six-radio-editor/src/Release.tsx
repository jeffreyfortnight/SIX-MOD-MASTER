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
import { isIncluded, projectBundle, type Station } from "./studio";
import {
  getBridge,
  issueLines,
  targetFields,
  type BaseLayer,
  type BridgeResult,
  type SixBridge,
  type TargetProfile,
} from "./bridge";
import {
  hasKey,
  stationsWord,
  tracksWord,
  useI18n,
  type Key,
} from "./i18n";

type ReleaseProps = {
  stations: Station[];
  baseLayer: BaseLayer | null;
  onToggleStation: (id: string, included: boolean) => void;
  onNotice: (message: string) => void;
};

type OpResult = { op: string; data: BridgeResult } | null;
type Pins = Record<string, Record<string, number>>;
type Issue = { level: string; code: string; where: string; message: string };

const SESSION_JOB_KEY = "sixReleaseJob";
const PINS_KEY = "sixPins";

const ISSUE_KEYS: Record<string, Key> = {
  wheel_capacity_unproven: "rel.issue.wheel_capacity_unproven",
  original_loudness: "rel.issue.original_loudness",
  station_slug_dedup: "rel.issue.station_slug_dedup",
  station_taken: "rel.issue.station_taken",
  station_hash_taken: "rel.issue.station_hash_taken",
  station_key_taken: "rel.issue.station_hash_taken",
  class14_limit: "rel.issue.class14_limit",
  project_empty: "rel.issue.project_empty",
  project_dup_station_id: "rel.issue.project_dup_station_id",
  trackid_pin_taken: "rel.issue.trackid_pin_taken",
};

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

/** Mirrors editor_adapter.slugify for ASCII names (base labels radio_<slug> are ASCII). */
function asciiSlug(name: string): string {
  return name
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 20);
}

function readStoredJob(): { jobId: string; stagingDir: string } | null {
  try {
    const raw = sessionStorage.getItem(SESSION_JOB_KEY);
    if (!raw) return null;
    const o = JSON.parse(raw) as { jobId?: unknown; stagingDir?: unknown };
    if (o && typeof o.jobId === "string" && o.jobId)
      return {
        jobId: o.jobId,
        stagingDir: typeof o.stagingDir === "string" ? o.stagingDir : "",
      };
  } catch {
    // corrupted session value: ignore
  }
  return null;
}

function readPins(): Pins | null {
  try {
    const o = JSON.parse(localStorage.getItem(PINS_KEY) || "null") as {
      pins?: unknown;
    } | null;
    if (o && o.pins && typeof o.pins === "object" && !Array.isArray(o.pins))
      return o.pins as Pins;
  } catch {
    // corrupted pins: ignore
  }
  return null;
}

export function Release({
  stations,
  baseLayer,
  onToggleStation,
  onNotice,
}: ReleaseProps) {
  const { t, lang } = useI18n();
  const bridge = useMemo<SixBridge | null>(() => getBridge(), []);
  const [info, setInfo] = useState<BridgeResult | null>(null);
  const [profile, setProfileState] = useState<TargetProfile>(() =>
    localStorage.sixProfile === "custom" ? "custom" : "vodka",
  );
  const [customDir, setCustomDir] = useState(
    () => localStorage.sixCustomModsDir || "",
  );
  const [target, setTarget] = useState<BridgeResult | null>(null);
  const [targetBusy, setTargetBusy] = useState(false);
  const [keepOriginal, setKeepOriginal] = useState(false);
  const [keepPins, setKeepPins] = useState(true);
  const [closed, setClosed] = useState(false);
  const [version, setVersion] = useState(() => localStorage.sixVersion || "");
  const [op, setOp] = useState("");
  const [step, setStep] = useState("");
  const [lines, setLines] = useState<string[]>([]);
  const [result, setResult] = useState<OpResult>(null);
  const [lastJobId, setLastJobId] = useState<string | null>(
    () => readStoredJob()?.jobId ?? null,
  );
  const [lastStaging, setLastStaging] = useState<string>(
    () => readStoredJob()?.stagingDir ?? "",
  );
  const [lastPins, setLastPins] = useState<Pins | null>(() => readPins());
  const [jobRestored, setJobRestored] = useState(
    () => readStoredJob() !== null,
  );
  const logRef = useRef<HTMLPreElement>(null);

  const opLabel = (name: string): string => {
    const k = `rel.op.${name}`;
    return hasKey(k) ? t(k) : name;
  };

  const includedStations = stations.filter(isIncluded);
  const baseSlugs = new Set(
    (baseLayer?.stations ?? []).map((s) => s.label.replace(/^radio_/, "")),
  );
  const wheelTotal = baseLayer?.wheel_total ?? null;
  const wheelProven = baseLayer?.wheel_proven_total ?? null;
  const totalAfter =
    wheelTotal !== null ? wheelTotal + includedStations.length : null;

  function push(line: string) {
    setLines((prev) => {
      const next = [...prev, line];
      return next.length > 400 ? next.slice(next.length - 400) : next;
    });
  }

  function setProfile(p: TargetProfile) {
    localStorage.sixProfile = p;
    setProfileState(p);
  }

  function rememberJob(jobId: string, stagingDir: string) {
    setLastJobId(jobId);
    setLastStaging(stagingDir);
    setJobRestored(false);
    try {
      sessionStorage.setItem(
        SESSION_JOB_KEY,
        JSON.stringify({ jobId, stagingDir }),
      );
    } catch {
      // sessionStorage is best-effort
    }
  }

  function forgetJob() {
    setLastJobId(null);
    setLastStaging("");
    setJobRestored(false);
    try {
      sessionStorage.removeItem(SESSION_JOB_KEY);
    } catch {
      // ignore
    }
  }

  function rememberPins(pins: Pins) {
    setLastPins(pins);
    try {
      localStorage.setItem(PINS_KEY, JSON.stringify({ pins, at: Date.now() }));
    } catch {
      // ignore
    }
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
        push(t("rel.eventStart", { op: opLabel(event.op), id: event.jobId }));
      } else {
        push(
          t("rel.eventEnd", {
            res: event.ok ? "OK" : "FAIL",
            op: opLabel(event.op),
            id: event.jobId,
            code: event.exitCode,
          }),
        );
      }
    });
    return off;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bridge, t]);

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
        if (alive) push(t("rel.statusError", { err: String(err) }));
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
      push(t("rel.statusError", { err: String(err) }));
    } finally {
      setTargetBusy(false);
    }
  }

  async function makeBundle(): Promise<Uint8Array> {
    const packed = await projectBundle(
      includedStations,
      (m) => setStep(m),
      t,
      lang,
    );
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
      onNotice(t("rel.opFail", { op: opLabel(name), err: message }));
      setResult({ op: name, data: { ok: false, error: message } });
    } finally {
      setOp("");
      setStep("");
    }
  }

  function finish(name: string, data: BridgeResult, okText: string) {
    setResult({ op: name, data });
    if (data.ok) onNotice(okText);
    else
      onNotice(
        t("rel.opFail", {
          op: opLabel(name),
          err: String(data.error ?? data.code ?? "?"),
        }),
      );
  }

  async function runPlan() {
    if (!bridge) return;
    await runOp("plan", async () => {
      setStep(t("rel.stepPlan"));
      const bundle = await makeBundle();
      const pins = pinsPayload();
      const data = await bridge.plan({
        bundle,
        ...(pins ? { pins } : {}),
        ...(keepOriginal ? { keepOriginalLoudness: true } : {}),
      });
      if (data.ok && data.pins && typeof data.pins === "object") {
        rememberPins(data.pins as Pins);
      }
      finish(
        "plan",
        data,
        t("rel.planOk", {
          stations: stationsWord(lang, Number(data.station_count ?? 0)),
          tracks: tracksWord(lang, Number(data.track_count ?? 0)),
        }),
      );
    });
  }

  async function runBuild() {
    if (!bridge) return;
    await runOp("build", async () => {
      const ver = version.trim();
      if (ver && !/^\d+\.\d+\.\d+$/.test(ver)) {
        throw Error(t("rel.errVersion"));
      }
      // A new build invalidates the previous job: never offer installing stale staging.
      forgetJob();
      setStep(t("rel.stepPlan"));
      const bundle = await makeBundle();
      setStep(t("rel.stepBuild"));
      const pins = pinsPayload();
      const data = await bridge.build({
        bundle,
        ...(pins ? { pins } : {}),
        ...(keepOriginal ? { keepOriginalLoudness: true } : {}),
        ...(ver ? { version: ver } : {}),
      });
      if (data.ok && data.verifiedOk && data.jobId) {
        rememberJob(String(data.jobId), String(data.stagingDir ?? ""));
      }
      if (data.pins && typeof data.pins === "object") {
        rememberPins(data.pins as Pins);
      }
      finish(
        "build",
        data,
        data.ok && data.canInstall
          ? t("rel.buildOk", { version: String(data.version ?? "?") })
          : t("rel.buildGates"),
      );
    });
  }

  async function runVerify() {
    if (!bridge) return;
    await runOp("verify", async () => {
      if (!lastJobId) throw Error(t("rel.needBuild"));
      setStep(t("rel.stepVerify"));
      const data = await bridge.verify({
        jobId: lastJobId,
        ...targetFields(profile, customDir),
      });
      finish(
        "verify",
        data,
        data.allPass ? t("rel.verifyOk") : t("rel.verifyFail"),
      );
    });
  }

  async function runInstall() {
    if (!bridge) return;
    if (!closed) {
      onNotice(t("rel.needClosedInstall"));
      return;
    }
    await runOp("install", async () => {
      if (!lastJobId) throw Error(t("rel.needBuild"));
      setStep(t("rel.stepInstall"));
      const data = await bridge.install({
        jobId: lastJobId,
        closedConfirmed: true,
        ...targetFields(profile, customDir),
      });
      finish(
        "install",
        data,
        data.installedVerified
          ? t("rel.installOk", { version: String(data.version ?? "") })
          : t("rel.installBad"),
      );
      if (data.ok) refreshTarget();
    });
  }

  async function runRollback() {
    if (!bridge) return;
    if (!closed) {
      onNotice(t("rel.needClosedRollback"));
      return;
    }
    await runOp("rollback", async () => {
      setStep(t("rel.stepRollback"));
      const data = await bridge.rollback({
        closedConfirmed: true,
        ...targetFields(profile, customDir),
      });
      finish(
        "rollback",
        data,
        data.rolledBack ? t("rel.rollbackOk") : t("rel.rollbackBad"),
      );
      if (data.ok) refreshTarget();
    });
  }

  async function runCancel() {
    if (!bridge || !lastJobId) return;
    try {
      const r = await bridge.cancel({ jobId: lastJobId });
      push(t("rel.cancelReq", { n: String(r.cancelledProcesses ?? 0) }));
    } catch (err) {
      push(`cancel error: ${String(err)}`);
    }
  }

  const inf = asRecord(info);
  const tg = asRecord(target);
  const defaults = asRecord(tg.defaults);
  const plan =
    result?.op === "plan" && result.data.ok ? planStations(result.data) : [];
  const issues: Issue[] = result ? mergeIssues(result.data) : [];
  const busy = Boolean(op);

  function mergeIssues(data: BridgeResult): Issue[] {
    const all = [...issueLines(data.issues), ...issueLines(data.warnings)];
    const seen = new Set<string>();
    return all.filter((i) => {
      const k = `${i.level}|${i.code}|${i.where}|${i.message}`;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
  }

  function installedSummary(): string {
    if (!target) return "—";
    if (tg.ok === false)
      return t("rel.notAvail", { err: String(tg.error ?? tg.code ?? "error") });
    const mods = asArray(asRecord(tg.installed_mods_json).mods);
    if (!mods.length) return t("rel.noPkg");
    return mods
      .map((m) => {
        const r = asRecord(m);
        return `${String(r.name ?? "?")} ${String(r.version ?? "")}`.trim();
      })
      .join("; ");
  }

  function issuesText(i: Issue): string {
    const key = ISSUE_KEYS[i.code];
    return key ? t(key) : i.message;
  }

  function boolText(v: unknown): string {
    return v === true ? t("common.yes") : v === false ? t("common.no") : "—";
  }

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
            {t("rel.refresh")}
          </button>
        </div>
      </div>

      {!bridge && (
        <div className="entry rel-note">
          <X />
          <div>
            <strong>{t("rel.noBridgeTitle")}</strong>
            <small>{t("rel.noBridgeText")}</small>
          </div>
        </div>
      )}

      <div className="rel-grid">
        <div className="rel-card">
          <h3>
            <Package size={18} />
            {t("rel.target")}
          </h3>
          <div className="rel-seg">
            {(["vodka", "custom"] as TargetProfile[]).map((p) => (
              <button
                key={p}
                className={profile === p ? "on" : ""}
                disabled={busy}
                onClick={() => setProfile(p)}
              >
                {p === "vodka" ? t("rel.targetVodka") : t("rel.targetCustom")}
              </button>
            ))}
          </div>
          {profile === "custom" && (
            <label className="rel-field">
              {t("rel.customDir")}
              <input
                value={customDir}
                onChange={(e) => setCustomDir(e.target.value)}
                placeholder="D:\\Launchers\\...\\mods"
                spellCheck={false}
              />
            </label>
          )}
          <dl className="rel-facts">
            <dt>{t("rel.installed")}</dt>
            <dd>{installedSummary()}</dd>
            <dt>{t("rel.rollbackAvail")}</dt>
            <dd>{boolText(tg.rollback_available)}</dd>
            <dt>{t("rel.gameRunning")}</dt>
            <dd>{boolText(tg.game_running)}</dd>
            <dt>{t("rel.baseStaging")}</dt>
            <dd className="mono">{String(defaults.base_staging ?? "—")}</dd>
            <dt>{t("rel.tools")}</dt>
            <dd className="mono">
              {inf.toolsReady === true
                ? String(inf.toolsDir ?? "ready")
                : String(inf.error ?? t("rel.notFound"))}
            </dd>
            <dt>{t("rel.python")}</dt>
            <dd className="mono">
              {inf.pythonReady === true
                ? String(inf.python ?? "ready")
                : String(inf.error ?? t("rel.notFound"))}
            </dd>
          </dl>
        </div>

        <div className="rel-card">
          <h3>
            <CloudUpload size={18} />
            {t("rel.project")}
          </h3>
          {baseLayer && baseLayer.stations.length > 0 && (
            <>
              <div className="rel-sub">{t("rel.baseStations")}</div>
              <div className="rel-list">
                {baseLayer.stations.map((s) => (
                  <div key={s.id} className="rel-station base">
                    <b>{s.name}</b>
                    <small>
                      {tracksWord(lang, s.tracks.length)} ·{" "}
                      {t("lib.baseBadge")}
                    </small>
                  </div>
                ))}
              </div>
            </>
          )}
          <div className="rel-sub">{t("rel.newStations")}</div>
          <div className="rel-list">
            {stations.length === 0 && (
              <div className="rel-station">
                <b>—</b>
              </div>
            )}
            {stations.map((s) => {
              const on = isIncluded(s);
              const problems: string[] = [];
              if (!s.name.trim()) problems.push(t("rel.badNameEmpty"));
              if (!s.cover) problems.push(t("rel.missingCover"));
              if (!s.tracks.length) problems.push(t("rel.missingTracks"));
              // Client-side hint only; the Python plan re-checks every collision authoritatively.
              if (s.name.trim() && baseSlugs.has(asciiSlug(s.name)))
                problems.push(t("rel.badNameBase"));
              const locales = Object.values(s.nameLocales || {}).filter(
                (v) => v && v.trim(),
              ).length;
              return (
                <label
                  key={s.id}
                  className={"rel-station pick" + (on ? "" : " off")}
                >
                  <input
                    type="checkbox"
                    checked={on}
                    onChange={() => onToggleStation(s.id, !on)}
                  />
                  <div>
                    <b>
                      {s.name || "—"}
                      {s.demo && (
                        <span className="badge">{t("lib.demoBadge")}</span>
                      )}
                    </b>
                    <small>
                      {tracksWord(lang, s.tracks.length)}
                      {s.keepOriginalLoudness
                        ? ` · ${t("rel.originalShort")}`
                        : ""}
                      {locales ? ` · ${t("rel.localesShort", { n: locales })}` : ""}
                      {s.demo ? ` · ${t("rel.demoHint")}` : ""}
                    </small>
                    {on && problems.length > 0 && (
                      <small className="rel-bad">{problems.join(" · ")}</small>
                    )}
                  </div>
                </label>
              );
            })}
          </div>
          {includedStations.length === 0 && (
            <p className="rel-warn">{t("rel.noPick")}</p>
          )}
          {totalAfter !== null &&
            wheelProven !== null &&
            totalAfter > wheelProven && (
              <p className="rel-warn">
                {t("rel.totalWarn", {
                  total: totalAfter,
                  base: wheelTotal ?? 0,
                  added: includedStations.length,
                  proven: wheelProven,
                })}
              </p>
            )}
          <label className="rel-check">
            <input
              type="checkbox"
              checked={keepOriginal}
              onChange={() => setKeepOriginal(!keepOriginal)}
            />
            {t("rel.keepOriginal")}
          </label>
          {keepOriginal && (
            <p className="rel-warn">{t("rel.keepOriginalWarn")}</p>
          )}
          <label className="rel-check">
            <input
              type="checkbox"
              checked={keepPins && Boolean(lastPins)}
              disabled={!lastPins}
              onChange={() => setKeepPins(!keepPins)}
            />
            {t("rel.pins")}
            {!lastPins && t("rel.pinsNone")}
          </label>
          <label className="rel-field">
            {t("rel.version")}
            <input
              value={version}
              onChange={(e) => {
                setVersion(e.target.value);
                localStorage.sixVersion = e.target.value;
              }}
              placeholder={t("rel.versionPh")}
              spellCheck={false}
            />
          </label>
          <p className="rel-hint">
            {t("rel.orderHint", {
              base: baseLayer ? `v${baseLayer.version}` : "—",
            })}
          </p>
        </div>

        <div className="rel-card">
          <h3>
            <CloudCheck size={18} />
            {t("rel.actions")}
          </h3>
          <label className="rel-check">
            <input
              type="checkbox"
              checked={closed}
              onChange={() => setClosed(!closed)}
            />
            {t("rel.closed")}
          </label>
          <div className="rel-actions">
            <button
              className="outline"
              disabled={!bridge || busy}
              onClick={runPlan}
            >
              {t("rel.check")}
            </button>
            <button
              className="primary"
              disabled={!bridge || busy}
              onClick={runBuild}
            >
              <Package size={18} />
              {t("rel.build")}
            </button>
            <button
              className="outline"
              disabled={!bridge || busy || !lastJobId}
              onClick={runVerify}
            >
              {t("rel.verify")}
            </button>
            <button
              className="primary"
              disabled={!bridge || busy || !lastJobId || !closed}
              onClick={runInstall}
            >
              <Download size={18} />
              {t("rel.install")}
            </button>
            <button
              className="outline danger"
              disabled={!bridge || busy || !closed}
              onClick={runRollback}
            >
              {t("rel.rollback")}
            </button>
            <button
              className="outline"
              disabled={!bridge || !op || !lastJobId}
              onClick={runCancel}
            >
              {t("rel.cancel")}
            </button>
          </div>
          {lastJobId && (
            <p className="rel-hint mono">
              {jobRestored
                ? t("rel.jobFrom", { id: lastJobId })
                : `jobId: ${lastJobId}`}
              <br />
              staging: {lastStaging || "—"}
            </p>
          )}
          {(busy || step) && (
            <p className="rel-step">
              <LoaderCircle className="animate-spin" size={16} />
              {op ? `${opLabel(op)}: ` : ""}
              {step || t("rel.working")}
            </p>
          )}
        </div>
      </div>

      {result && (
        <div className="rel-card rel-result">
          <h3>
            {result.data.ok ? <Check size={18} /> : <X size={18} />}
            {t("rel.result", {
              op: opLabel(result.op),
              status: result.data.ok ? t("rel.ok") : t("rel.failed"),
            })}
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
                      {t("rel.planHash", {
                        hash: String(s.station.hash ?? "?"),
                        wheel: String(s.station.wheel_pos ?? "?"),
                        tl: String(asRecord(s.station.tracklist).hash ?? "?"),
                        loud: s.keepOriginalLoudness
                          ? t("rel.originalShort")
                          : t("rel.normalize"),
                      })}
                    </small>
                  </strong>
                  <table>
                    <thead>
                      <tr>
                        <th>{t("rel.colNum")}</th>
                        <th>{t("rel.colTitle")}</th>
                        <th>{t("rel.colArtist")}</th>
                        <th>trackid</th>
                        <th>slug</th>
                      </tr>
                    </thead>
                    <tbody>
                      {s.tracks.map((tr) => (
                        <tr key={String(tr.track_id ?? tr.index)}>
                          <td>{String(tr.index ?? "")}</td>
                          <td>{String(tr.title ?? "")}</td>
                          <td>{String(tr.artist ?? "")}</td>
                          <td className="mono">{String(tr.trackid ?? "")}</td>
                          <td className="mono">
                            {String(tr.track_slug ?? "")}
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
                <li
                  key={n}
                  className={i.level === "error" ? "rel-bad" : "rel-warn"}
                  title={i.message}
                >
                  <b>{i.level}</b> {i.code}
                  {i.where ? ` [${i.where}]` : ""}: {issuesText(i)}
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
            <summary>{t("rel.rawJson")}</summary>
            <pre className="rel-json">
              {JSON.stringify(result.data, null, 1)}
            </pre>
          </details>
        </div>
      )}

      <pre className="rel-log" ref={logRef}>
        {lines.join("\n") || t("rel.logEmpty")}
      </pre>
    </section>
  );
}
