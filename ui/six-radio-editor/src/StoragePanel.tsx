import { useCallback, useEffect, useState } from "react";
import {
  Eraser,
  FolderOpen,
  HardDrive,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";
import type { SixBridge, StorageReport } from "./bridge";
import { useI18n, type Key } from "./i18n";

function fmtBytes(n: number, lang: "ru" | "en"): string {
  const v = Math.max(0, Number(n) || 0);
  if (lang === "en") {
    if (v < 1024) return `${Math.round(v)} B`;
    if (v < 1024 ** 2) return `${(v / 1024).toFixed(v < 10240 ? 1 : 0)} KB`;
    if (v < 1024 ** 3) return `${(v / 1024 ** 2).toFixed(1)} MB`;
    return `${(v / 1024 ** 3).toFixed(2)} GB`;
  }
  if (v < 1024) return `${Math.round(v)} Б`;
  if (v < 1024 ** 2) return `${(v / 1024).toFixed(v < 10240 ? 1 : 0)} КБ`;
  if (v < 1024 ** 3) return `${(v / 1024 ** 2).toFixed(1)} МБ`;
  return `${(v / 1024 ** 3).toFixed(2)} ГБ`;
}

export function StoragePanel({ bridge }: { bridge: SixBridge | null }) {
  const { t, lang } = useI18n();
  const [storage, setStorage] = useState<StorageReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [cleaning, setCleaning] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");

  const load = useCallback(async () => {
    if (!bridge?.storageInfo) {
      setLoading(false);
      setError("bridge");
      return;
    }
    setLoading(true);
    try {
      const res = await bridge.storageInfo();
      if (res && res.ok !== false && Array.isArray(res.items)) {
        setStorage(res);
        setError("");
      } else {
        setError(String(res?.error || res?.code || "unavailable"));
      }
    } catch (err) {
      setError(String(err));
    } finally {
      setLoading(false);
    }
  }, [bridge]);

  useEffect(() => {
    load().catch(() => {});
  }, [load]);

  async function clean() {
    if (!bridge?.cleanupTemp || cleaning) return;
    setCleaning(true);
    setError("");
    setResult("");
    try {
      const res = await bridge.cleanupTemp();
      if (res && res.ok) {
        setResult(
          t("storage.cleanResult", {
            size: fmtBytes(res.freedBytes || 0, lang),
            n: res.removedCount || 0,
          }),
        );
        if (res.storage && Array.isArray(res.storage.items)) setStorage(res.storage);
        else await load();
      } else {
        setError(
          t("storage.cleanFail", {
            err:
              res?.code === "task_running"
                ? t("storage.runningHint")
                : String(res?.error || res?.code || "unknown"),
          }),
        );
        if (res?.storage) setStorage(res.storage);
      }
    } catch (err) {
      setError(t("storage.cleanFail", { err: String(err) }));
    } finally {
      setCleaning(false);
    }
  }

  async function open(p: string) {
    if (!bridge?.openPath || !p) return;
    try {
      await bridge.openPath(p);
    } catch {
      // opening Explorer is best-effort
    }
  }

  const canClean =
    Boolean(bridge?.cleanupTemp) &&
    !cleaning &&
    !loading &&
    !storage?.running;

  return (
    <div className="storage-panel" data-testid="storage-panel">
      <div className="storage-title-row">
        <h3>
          <HardDrive size={16} />
          {t("storage.title")}
        </h3>
        <div className="storage-title-actions">
          <button
            type="button"
            className="storage-icon-btn"
            title={t("storage.refresh")}
            aria-label={t("storage.refresh")}
            disabled={loading || cleaning}
            onClick={() => {
              setResult("");
              load().catch(() => {});
            }}
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          </button>
          {bridge?.openPath && storage?.homeDir && (
            <button
              type="button"
              className="outline storage-small-btn"
              onClick={() => open(storage.homeDir!)}
            >
              <FolderOpen size={14} />
              <span>{t("storage.openData")}</span>
            </button>
          )}
        </div>
      </div>
      <p className="storage-hint">{t("storage.hint")}</p>

      {loading && !storage ? (
        <p className="storage-loading">
          <LoaderCircle className="animate-spin" size={15} />
        </p>
      ) : storage?.items ? (
        <>
          <ul className="storage-list">
            {storage.items.map((item) => {
              const cleanTag = item.cleanable || (item.cleanableBytes || 0) > 0;
              return (
                <li key={item.id} className="storage-row" data-storage-id={item.id}>
                  <div className="storage-row-top">
                    <span className="storage-row-name">
                      {t(`storage.name.${item.id}` as Key)}
                    </span>
                    <span className={"storage-tag " + (cleanTag ? "clean" : "keep")}>
                      {cleanTag ? t("storage.tagClean") : t("storage.tagKeep")}
                    </span>
                    <span className="storage-row-size mono">
                      {fmtBytes(item.bytes, lang)}
                    </span>
                    {bridge?.openPath && (
                      <button
                        type="button"
                        className="storage-icon-btn"
                        title={t("storage.openFolder")}
                        aria-label={`${t("storage.openFolder")} — ${item.id}`}
                        onClick={() => open(item.path)}
                      >
                        <FolderOpen size={14} />
                      </button>
                    )}
                  </div>
                  <div className="storage-row-note">
                    {t(`storage.note.${item.id}` as Key)}
                  </div>
                  <div className="storage-row-path mono" title={item.path}>
                    {item.path}
                  </div>
                </li>
              );
            })}
          </ul>

          {storage.configFile && (
            <p className="storage-config mono" title={storage.configFile}>
              {t("storage.configFile", { file: storage.configFile })}
            </p>
          )}

          <div className="storage-clean-bar">
            <div className="storage-totals">
              <strong data-testid="storage-cleanable">
                {t("storage.totalCleanable", {
                  size: fmtBytes(storage.cleanableBytes || 0, lang),
                })}
              </strong>
              <span className="storage-total-sub">
                {t("storage.totalSize", {
                  size: fmtBytes(storage.totalBytes || 0, lang),
                })}
              </span>
            </div>
            <button
              type="button"
              className="outline storage-clean-btn"
              data-testid="storage-clean-btn"
              disabled={!canClean}
              onClick={clean}
            >
              {cleaning ? (
                <LoaderCircle className="animate-spin" size={15} />
              ) : (
                <Eraser size={15} />
              )}
              <span>{cleaning ? t("storage.cleaning") : t("storage.cleanButton")}</span>
            </button>
          </div>
          {storage.running && !cleaning && (
            <p className="storage-warn">{t("storage.runningHint")}</p>
          )}
        </>
      ) : null}

      {result && (
        <p className="storage-ok" role="status" data-testid="storage-result">
          {result}
        </p>
      )}
      {error && (
        <p className="storage-bad" role="alert" data-testid="storage-error">
          {error}
        </p>
      )}
    </div>
  );
}
