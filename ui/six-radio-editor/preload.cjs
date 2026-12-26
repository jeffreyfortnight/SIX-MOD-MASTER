"use strict";
/**
 * Sandboxed preload for SIX Radio Editor.
 * Uses ONLY `electron` (sandboxed preloads cannot require local modules or node:fs).
 * Exposes a narrow, typed command surface on window.sixBridge; every payload is
 * validated again in bridge-core.cjs inside the main process.
 */
const { contextBridge, ipcRenderer } = require("electron");

function invoke(channel, payload) {
  if (payload === undefined) return ipcRenderer.invoke(channel);
  return ipcRenderer.invoke(channel, payload);
}

const sixBridge = {
  isDesktop: true,
  info: () => invoke("six:info"),
  targets: (payload) => invoke("six:targets", payload || {}),
  status: (payload) => invoke("six:status", payload || {}),
  plan: (payload) => invoke("six:plan", payload),
  build: (payload) => invoke("six:build", payload),
  verify: (payload) => invoke("six:verify", payload),
  install: (payload) => invoke("six:install", payload),
  rollback: (payload) => invoke("six:rollback", payload),
  cancel: (payload) => invoke("six:cancel", payload),
  iconFromUrl: (url) => invoke("six:icon-from-url", { url: String(url) }),
  library: () => invoke("six:library"),
  listImportCandidates: (payload) => invoke("six:import-candidates", payload || {}),
  importLayerStations: (payload) => invoke("six:import-layer", payload),
  awcPreview: (payload) => invoke("six:awc-preview", payload),
  setup: () => invoke("six:setup"),
  checkSetup: (payload) => invoke("six:setup-check", payload || {}),
  saveSetup: (payload) => invoke("six:setup-save", payload || {}),
  setupAction: (payload) => invoke("six:setup-action", payload || {}),
  storageInfo: () => invoke("six:storage-info"),
  cleanupTemp: () => invoke("six:cleanup-temp"),
  openPath: (p) => invoke("six:open-path", { path: String(p || "") }),
  pickFolder: (payload) => invoke("six:pick-folder", payload || {}),
  onEvent: (callback) => {
    if (typeof callback !== "function") throw new TypeError("onEvent callback must be a function");
    const listener = (_event, data) => {
      try {
        callback(data);
      } catch {
        // never let a renderer listener error disrupt IPC delivery
      }
    };
    ipcRenderer.on("six:event", listener);
    return () => {
      ipcRenderer.removeListener("six:event", listener);
    };
  },
};

contextBridge.exposeInMainWorld("sixBridge", sixBridge);
