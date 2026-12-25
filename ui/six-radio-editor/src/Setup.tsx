import { useCallback, useEffect, useRef, useState } from "react";
import {
  Check,
  Download,
  FolderOpen,
  LoaderCircle,
  PlugZap,
  Sparkles,
  TriangleAlert,
  WandSparkles,
  X,
} from "lucide-react";
import type {
  SetupActionKind,
  SetupReport,
  SixBridge,
} from "./bridge";
import { useI18n, type Key } from "./i18n";

type DraftKey = "vodkaDir" | "gameDir" | "pythonPath" | "ffmpegDir" | "namesFile";
type Draft = Record<DraftKey, string>;
type LineState = "ok" | "warn" | "bad";

const EMPTY: Draft = {
  vodkaDir: "",
  gameDir: "",
  pythonPath: "",
  ffmpegDir: "",
  namesFile: "",
};

const ACT_KEY: Record<SetupActionKind, Key> = {
  install_python: "setup.act.install_python",
  install_pillow: "setup.act.install_pillow",
  install_ffmpeg: "setup.act.install_ffmpeg",
  build_names: "setup.act.build_names",
  install_loader: "setup.act.install_loader",
};

function draftFromReport(rep: SetupReport | null): Draft {
  const f = rep?.fields;
  if (!f) return { ...EMPTY };
  return {
    vodkaDir: f.vodkaDir.value || "",
    gameDir: f.gameDir.value || "",
    pythonPath: f.python.value || "",
    ffmpegDir: f.ffmpeg.value || "",
    namesFile: f.names.value || "",
  };
}

function Line({ state, text }: { state: LineState; text: string }) {
  return (
    <div className={"setup-line " + state}>
      {state === "ok" ? (
        <Check size={15} />
      ) : state === "warn" ? (
        <TriangleAlert size={15} />
      ) : (
        <X size={15} />
      )}
      <span>{text}</span>
    </div>
  );
}

function stepState(lines: { state: LineState }[]): LineState | "" {
  if (!lines.length) return "";
  if (lines.some((l) => l.state === "bad")) return "bad";
  if (lines.some((l) => l.state === "warn")) return "warn";
  return "ok";
}

export function Setup({
  bridge,
  editMode,
  onDone,
  onCancel,
}: {
  bridge: SixBridge;
  editMode?: boolean;
  onDone: (report: SetupReport) => void;
  onCancel?: () => void;
}) {
  const { t, lang, setLang } = useI18n();
  const [report, setReport] = useState<SetupReport | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [initialLoading, setInitialLoading] = useState(true);
  const [checking, setChecking] = useState(false);
  const [saving, setSaving] = useState(false);
  const [continuing, setContinuing] = useState(false);
  const [savedBanner, setSavedBanner] = useState<"ready" | "incomplete" | "">("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [runningAction, setRunningAction] = useState<SetupActionKind | "">("");
  const [logs, setLogs] = useState<string[]>([]);
  const logRef = useRef<HTMLPreElement>(null);
  const seqRef = useRef(0);
  const mountedRef = useRef(true);
  const draftRef = useRef<Draft>(EMPTY);

  const busyAny = Boolean(runningAction || saving || continuing || initialLoading);

  const applyDraft = useCallback((next: Draft) => {
    draftRef.current = next;
    setDraft(next);
  }, []);

  // Initial load: bridge.setup() merges saved config with auto-detected values.
  useEffect(() => {
    mountedRef.current = true;
    if (!bridge.setup) {
      setInitialLoading(false);
      setError("bridge_setup_unavailable");
      return () => {
        mountedRef.current = false;
      };
    }
    bridge
      .setup()
      .then((rep) => {
        if (!mountedRef.current) return;
        setReport(rep);
        const d = draftFromReport(rep);
        applyDraft(d);
        if (rep && rep.ok === false) {
          setError(String(rep.error || rep.code || "setup_failed"));
        }
      })
      .catch((err: unknown) => {
        if (mountedRef.current) setError(String(err));
      })
      .finally(() => {
        if (mountedRef.current) setInitialLoading(false);
      });

    const off = bridge.onEvent((ev) => {
      if (ev.type === "setup-progress" && ev.line) {
        setLogs((prev) => [...prev.slice(-249), ev.line]);
      }
    });
    return () => {
      mountedRef.current = false;
      off();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bridge]);

  // Live validation of EXACT current draft values (debounced, race-protected).
  useEffect(() => {
    if (initialLoading || !bridge.checkSetup) return;
    const seq = ++seqRef.current;
    setChecking(true);
    const timer = setTimeout(() => {
      bridge
        .checkSetup!({ ...draft })
        .then((rep) => {
          if (!mountedRef.current || seq !== seqRef.current) return;
          if (rep && rep.ok !== false) setReport(rep);
        })
        .catch(() => {})
        .finally(() => {
          if (mountedRef.current && seq === seqRef.current) setChecking(false);
        });
    }, 320);
    return () => clearTimeout(timer);
  }, [draft, initialLoading, bridge]);

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [logs]);

  async function refreshCheck(next: Draft) {
    if (!bridge.checkSetup) return;
    const seq = ++seqRef.current;
    const rep = await bridge.checkSetup({ ...next });
    if (mountedRef.current && seq === seqRef.current && rep && rep.ok !== false) {
      setReport(rep);
    }
  }

  function setField(key: DraftKey, value: string) {
    applyDraft({ ...draftRef.current, [key]: value });
    setSavedBanner("");
  }

  async function detect() {
    if (!bridge.setup || busyAny) return;
    setMessage("");
    setError("");
    try {
      const rep = await bridge.setup();
      if (rep && rep.ok !== false) {
        setReport(rep);
        // Reset optional auto-detectable inputs to empty so auto-detected values show up cleanly;
        // VODKA and game are filled with detected/resolved values directly.
        const d = draftFromReport(rep);
        applyDraft({ ...d, pythonPath: "", ffmpegDir: "", namesFile: "" });
        await refreshCheck({ ...d, pythonPath: "", ffmpegDir: "", namesFile: "" });
        const dd = rep.detected;
        const found = [dd?.vodkaDir, dd?.gameDir, dd?.pythonPath, dd?.ffmpegDir, dd?.namesFile].filter(
          (x): x is string => Boolean(x),
        );
        setMessage(
          found.length
            ? t("setup.detected", { list: found.join(" · ") })
            : t("setup.nothingDetected"),
        );
      } else {
        setError(String(rep?.error || rep?.code || "setup_failed"));
      }
    } catch (err) {
      setError(String(err));
    }
  }

  async function runAction(action: SetupActionKind) {
    if (!bridge.setupAction || busyAny) return;
    setRunningAction(action);
    setError("");
    setMessage("");
    setSavedBanner("");
    try {
      const res = await bridge.setupAction({ action, draft: { ...draftRef.current } });
      if (res.ok === false) {
        setError(t("setup.actionFail", { task: t(ACT_KEY[action]), err: String(res.error || res.code || "unknown") }));
      } else {
        setMessage(t("setup.actionOk", { task: t(ACT_KEY[action]) }));
        const cur = draftRef.current;
        const next: Draft = {
          ...cur,
          pythonPath: res.pythonPath ? String(res.pythonPath) : cur.pythonPath,
          ffmpegDir: res.ffmpegDir ? String(res.ffmpegDir) : cur.ffmpegDir,
          namesFile: res.namesFile ? String(res.namesFile) : cur.namesFile,
        };
        applyDraft(next);
        await refreshCheck(next);
      }
    } catch (err) {
      setError(t("setup.actionFail", { task: t(ACT_KEY[action]), err: String(err) }));
    } finally {
      if (mountedRef.current) setRunningAction("");
    }
  }

  async function saveAndExit(exitAlways: boolean) {
    if (!bridge.saveSetup || busyAny) return;
    if (exitAlways) setContinuing(true);
    else setSaving(true);
    setSavedBanner("");
    setError("");
    setMessage("");
    try {
      const res = await bridge.saveSetup({ ...draftRef.current, setupDone: true });
      if (res.ok === false) {
        setError(String(res.error || res.code || "setup_failed"));
        return;
      }
      setReport(res);
      if (res.ready || exitAlways) {
        onDone(res);
      } else {
        setSavedBanner("incomplete");
      }
    } catch (err) {
      setError(String(err));
    } finally {
      if (mountedRef.current) {
        setSaving(false);
        setContinuing(false);
      }
    }
  }

  async function pick(key: DraftKey, kind: "dir" | "exe" | "file", title: string) {
    if (!bridge.pickFolder || busyAny) return;
    try {
      const cur = draftRef.current[key].trim();
      const r = await bridge.pickFolder({
        kind,
        title,
        defaultPath: cur || undefined,
      });
      if (r && r.ok && r.path) {
        setField(key, r.path);
      }
    } catch (err) {
      setError(String(err));
    }
  }

  const f = report?.fields;
  const d = report?.detected;

  const vodkaLines: { state: LineState; text: string }[] = [];
  if (f) {
    vodkaLines.push({
      state: f.vodkaDir.ok ? "ok" : "bad",
      text: f.vodkaDir.ok
        ? t("setup.ok.vodka", { path: f.vodkaDir.resolvedDir || f.vodkaDir.value })
        : t("setup.err.vodka"),
    });
    if (f.vodkaDir.ok) {
      vodkaLines.push({
        state: "ok",
        text: t(f.vodkaDir.modsExists ? "setup.ok.vodkaMods" : "setup.ok.vodkaModsAuto"),
      });
      vodkaLines.push({
        state: "ok",
        text: t(f.vodkaDir.rpf ? "setup.ok.rpf" : "setup.ok.rpfAuto"),
      });
      vodkaLines.push({
        state: f.vodkaDir.loader ? "ok" : "warn",
        text: t(f.vodkaDir.loader ? "setup.ok.loader" : "setup.warn.loader"),
      });
    }
  }

  const gameLines: { state: LineState; text: string }[] =
    f && draft.gameDir.trim()
      ? [
          {
            state: f.gameDir.ok ? "ok" : "bad",
            text: t(f.gameDir.ok ? "setup.ok.game" : "setup.err.game"),
          },
        ]
      : f
        ? [
            {
              state: f.gameDir.ok ? "ok" : "bad",
              text: f.gameDir.ok
                ? t("setup.ok.game")
                : t("setup.game.ph"),
            },
          ]
        : [];

  const pythonLines: { state: LineState; text: string }[] = [];
  if (f) {
    if (f.python.ok && f.python.pillow) {
      pythonLines.push({
        state: "ok",
        text: t("setup.ok.python", { version: f.python.version || "3.10+", path: f.python.path || "" }),
      });
    } else if (f.python.ok && !f.python.pillow) {
      pythonLines.push({
        state: "warn",
        text: t("setup.warn.pillow", { version: f.python.version || "", path: f.python.path || "" }),
      });
    } else {
      pythonLines.push({ state: "bad", text: t("setup.err.python") });
    }
  }

  const ffmpegLines: { state: LineState; text: string }[] = f
    ? [
        {
          state: f.ffmpeg.ok ? "ok" : "bad",
          text: f.ffmpeg.ok
            ? t("setup.ok.ffmpeg", { dir: f.ffmpeg.dir || f.ffmpeg.value })
            : t("setup.err.ffmpeg"),
        },
      ]
    : [];

  const namesLines: { state: LineState; text: string }[] = f
    ? [
        {
          state: f.names.ok ? "ok" : "bad",
          text: f.names.ok ? t("setup.ok.names", { path: f.names.path || "" }) : t("setup.err.names"),
        },
      ]
    : [];

  const steps: {
    key: DraftKey;
    kind: "dir" | "exe" | "file";
    title: Key;
    hint: Key;
    ph: string;
    lines: { state: LineState; text: string }[];
    action?: { kind: SetupActionKind; label: Key; disabled?: boolean; title?: string };
  }[] = [
    {
      key: "vodkaDir",
      kind: "dir",
      title: "setup.vodka.title",
      hint: "setup.vodka.hint",
      ph: d?.vodkaDir || t("setup.vodka.ph"),
      lines: vodkaLines,
      action:
        f && f.vodkaDir.ok && !f.vodkaDir.loader
          ? {
              kind: "install_loader",
              label: "setup.installLoader",
              disabled: busyAny,
            }
          : undefined,
    },
    {
      key: "gameDir",
      kind: "dir",
      title: "setup.game.title",
      hint: "setup.game.hint",
      ph: d?.gameDir || t("setup.game.ph"),
      lines: gameLines,
    },
    {
      key: "pythonPath",
      kind: "exe",
      title: "setup.python.title",
      hint: "setup.python.hint",
      ph: d?.pythonPath || t("setup.python.ph"),
      lines: pythonLines,
      action:
        f && (!f.python.ok || !f.python.pillow)
          ? {
              kind: f.python.ok ? "install_pillow" : "install_python",
              label: f.python.ok ? "setup.installPillow" : "setup.installPython",
              disabled: busyAny,
            }
          : undefined,
    },
    {
      key: "ffmpegDir",
      kind: "dir",
      title: "setup.ffmpeg.title",
      hint: "setup.ffmpeg.hint",
      ph: d?.ffmpegDir || t("setup.ffmpeg.ph"),
      lines: ffmpegLines,
      action:
        f && !f.ffmpeg.ok
          ? { kind: "install_ffmpeg", label: "setup.installFfmpeg", disabled: busyAny }
          : undefined,
    },
    {
      key: "namesFile",
      kind: "file",
      title: "setup.names.title",
      hint: "setup.names.hint",
      ph: d?.namesFile || t("setup.names.ph"),
      lines: namesLines,
      action:
        f && !f.names.ok
          ? {
              kind: "build_names",
              label: "setup.createNames",
              disabled: busyAny || !f.gameDir.ok,
              title: !f.gameDir.ok ? t("setup.err.game") : undefined,
            }
          : undefined,
    },
  ];

  const bundledOk = Boolean(f && f.baseStaging.ok && f.vicerpf.ok && f.tools.ok);
  const bundledMissing = f
    ? [
        !f.tools.ok ? "editor_build.py" : "",
        !f.baseStaging.ok ? "base-layer" : "",
        !f.vicerpf.ok ? "vicerpf.exe" : "",
      ]
        .filter(Boolean)
        .join(", ")
    : "";

  return (
    <section className="library setup">
      <form
        className="setup-card"
        onSubmit={(e) => {
          e.preventDefault();
          saveAndExit(false);
        }}
      >
        <div className="setup-head">
          <div className="setup-head-row">
            <span className="setup-eyebrow">
              <PlugZap size={16} />
              {t(editMode ? "setup.eyebrowEdit" : "setup.eyebrow")}
            </span>
            <div className="rel-seg setup-lang" role="group" aria-label="Language">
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
          <h2>{t(editMode ? "setup.titleEdit" : "setup.title")}</h2>
          <p>{t("setup.lead")}</p>
        </div>

        {initialLoading ? (
          <p className="setup-loading">
            <LoaderCircle className="animate-spin" size={18} />
            {t("setup.loading")}
          </p>
        ) : (
          <>
            {f && (
              <div className={"setup-bundled " + (bundledOk ? "ok" : "bad")}>
                {bundledOk ? <Sparkles size={15} /> : <TriangleAlert size={15} />}
                <span>
                  {bundledOk ? t("setup.bundledOk") : t("setup.bundledBad", { item: bundledMissing })}
                </span>
              </div>
            )}
            <ol className="setup-steps">
              {steps.map((s, i) => {
                const isThisActionRunning =
                  Boolean(runningAction) && s.action && s.action.kind === runningAction;
                return (
                  <li
                    key={s.key}
                    className={"setup-step " + stepState(s.lines)}
                    data-step={s.key}
                  >
                    <span className="num">{i + 1}</span>
                    <div className="body">
                      <div className="step-head">
                        <b>{t(s.title)}</b>
                        <small>{t(s.hint)}</small>
                      </div>
                      <div className="setup-field">
                        <input
                          value={draft[s.key]}
                          disabled={busyAny}
                          spellCheck={false}
                          autoComplete="off"
                          placeholder={s.ph}
                          title={s.ph}
                          onChange={(e) => setField(s.key, e.target.value)}
                        />
                        <div className="setup-field-actions">
                          <button
                            type="button"
                            className="outline setup-btn"
                            disabled={busyAny || !bridge.pickFolder}
                            onClick={() => pick(s.key, s.kind, t(s.title))}
                          >
                            <FolderOpen size={15} />
                            <span>{t("setup.browse")}</span>
                          </button>
                          {s.action && (
                            <button
                              type="button"
                              className="outline setup-btn setup-btn-action"
                              disabled={s.action.disabled}
                              title={s.action.title}
                              onClick={() => runAction(s.action!.kind)}
                            >
                              {runningAction === s.action.kind ? (
                                <LoaderCircle className="animate-spin" size={15} />
                              ) : (
                                <Download size={15} />
                              )}
                              <span>{t(s.action.label)}</span>
                            </button>
                          )}
                        </div>
                      </div>
                      {s.lines.length > 0 && (
                        <div className="setup-lines">
                          {s.lines.map((l, n) => (
                            <Line key={n} state={l.state} text={l.text} />
                          ))}
                        </div>
                      )}
                      {isThisActionRunning && (
                        <div className="setup-running-hint">
                          <LoaderCircle className="animate-spin" size={14} />
                          {t("setup.actionRunning", { task: t(ACT_KEY[s.action!.kind]) })}
                        </div>
                      )}
                    </div>
                  </li>
                );
              })}
            </ol>
          </>
        )}

        {(logs.length > 0 || runningAction) && (
          <div className="setup-progress">
            <div className="setup-progress-head">{t("setup.logTitle")}</div>
            <pre ref={logRef} className="setup-log mono">
              {logs.length ? logs.join("\n") : t("setup.logEmpty")}
            </pre>
          </div>
        )}

        {report?.ready && (
          <p className="setup-status ok">
            <Check size={17} />
            {t("setup.ready")}
          </p>
        )}
        {savedBanner === "incomplete" && (
          <p className="setup-status bad">
            <TriangleAlert size={17} />
            {t("setup.savedIncomplete")}
          </p>
        )}
        {report?.configError && (
          <p className="setup-status bad">
            <TriangleAlert size={17} />
            {t("setup.configError", { err: report.configError })}
          </p>
        )}
        {message && <p className="setup-status ok">{message}</p>}
        {error && (
          <p className="setup-status bad">
            <TriangleAlert size={17} />
            <span>{error}</span>
          </p>
        )}

        <div className="setup-foot">
          <div className="setup-foot-left">
            <span className="setup-foot-hint">{t("setup.continueHint")}</span>
            {report?.configFile && (
              <span className="setup-config mono">{t("setup.config", { file: report.configFile })}</span>
            )}
          </div>
        </div>
        <div className="setup-actions">
          {onCancel && (
            <button
              type="button"
              className="outline"
              disabled={busyAny}
              onClick={onCancel}
            >
              {t("setup.back")}
            </button>
          )}
          <button
            type="button"
            className="outline"
            disabled={busyAny || !bridge.setup}
            onClick={detect}
          >
            <WandSparkles size={17} />
            {t("setup.detect")}
          </button>
          <button
            type="button"
            className="outline setup-continue"
            disabled={busyAny || !bridge.saveSetup}
            onClick={() => saveAndExit(true)}
          >
            {continuing ? <LoaderCircle className="animate-spin" size={17} /> : null}
            {t("setup.continue")}
          </button>
          <button
            type="submit"
            className="primary"
            disabled={busyAny || !bridge.saveSetup}
          >
            {saving ? (
              <LoaderCircle className="animate-spin" size={17} />
            ) : (
              <Check size={17} />
            )}
            {saving ? t("setup.saving") : t("setup.save")}
          </button>
        </div>
        {checking && (
          <p className="setup-checking mono" data-checking="1">
            <LoaderCircle className="animate-spin" size={12} /> live check…
          </p>
        )}
      </form>
    </section>
  );
}
