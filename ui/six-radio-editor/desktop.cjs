const { app, BrowserWindow, protocol, net, ipcMain, dialog, session, shell, nativeImage } = require("electron");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { createBridge } = require("./bridge-core.cjs");

app.setName("SIX Radio Editor");

// All runtime state (settings, Chromium profile/IndexedDB, staging builds, caches, backups,
// managed tools) lives under ONE data root. SIX_EDITOR_HOME overrides it for portable runs/tests,
// which also isolates IndexedDB so a new user never sees another profile's music or stations.
const bridgeHome = process.env.SIX_EDITOR_HOME
  ? path.resolve(process.env.SIX_EDITOR_HOME)
  : process.env.LOCALAPPDATA
    ? path.join(process.env.LOCALAPPDATA, "SIX Radio Editor")
    : path.join(os.homedir(), ".six-radio-editor");
app.setPath("userData", path.join(bridgeHome, "profile"));

function isInside(child, parent) {
  const rel = path.relative(path.resolve(parent).toLowerCase(), path.resolve(child).toLowerCase());
  return Boolean(rel) && !rel.startsWith("..") && !path.isAbsolute(rel);
}

protocol.registerSchemesAsPrivileged([
  {
    scheme: "six",
    privileges: {
      standard: true,
      secure: true,
      supportFetchAPI: true,
      stream: true,
    },
  },
]);

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  let bridge = null;
  let mainWindow = null;

  function registerIpc() {
    const handle = (channel, fn) => {
      ipcMain.handle(channel, async (_event, payload) => {
        try {
          return await fn(payload);
        } catch (err) {
          return {
            ok: false,
            code: "bridge_exception",
            exitCode: 1,
            error: err && err.message ? err.message : String(err),
          };
        }
      });
    };
    handle("six:info", () => bridge.info());
    handle("six:targets", (p) => bridge.targets(p || {}));
    handle("six:status", (p) => bridge.status(p || {}));
    handle("six:plan", (p) => bridge.plan(p));
    handle("six:build", (p) => bridge.build(p));
    handle("six:verify", (p) => bridge.verify(p));
    handle("six:install", (p) => bridge.install(p));
    handle("six:rollback", (p) => bridge.rollback(p));
    handle("six:cancel", (p) => bridge.cancel(p || {}));
    handle("six:icon-from-url", (p) => bridge.iconFromUrl(p));
    handle("six:library", () => bridge.library());
    handle("six:import-candidates", (p) => bridge.listImportCandidates(p || {}));
    handle("six:import-layer", (p) => bridge.importLayerStations(p));
    handle("six:awc-preview", (p) => bridge.awcPreview(p));
    handle("six:setup", () => bridge.setup());
    handle("six:setup-check", (p) => bridge.checkSetup(p || {}));
    handle("six:setup-save", (p) => bridge.saveSetup(p));
    handle("six:setup-action", (p) => bridge.setupAction(p));
    handle("six:storage-info", () => bridge.storageInfo());
    handle("six:cleanup-temp", () => bridge.cleanupTemp());
    handle("six:open-path", (p) => {
      const target = p && typeof p.path === "string" ? path.resolve(p.path) : "";
      if (!target || (path.resolve(target).toLowerCase() !== bridgeHome.toLowerCase() && !isInside(target, bridgeHome))) {
        return { ok: false, error: "path outside SIX Radio Editor data folder refused" };
      }
      if (/\.(exe|bat|cmd|ps1|lnk|com|scr|msi)$/i.test(target)) {
        return { ok: false, error: "executable files cannot be opened via open-path" };
      }
      if (!fs.existsSync(target)) {
        try {
          fs.mkdirSync(target, { recursive: true });
        } catch (e) {
          return { ok: false, error: String(e && e.message ? e.message : e) };
        }
      }
      return shell.openPath(target).then((errMsg) =>
        errMsg ? { ok: false, error: errMsg } : { ok: true }
      );
    });
    ipcMain.handle("six:pick-folder", async (_event, payload) => {
      const p = payload && typeof payload === "object" ? payload : {};
      const kind = p.kind === "exe" || p.kind === "file" ? p.kind : "dir";
      const title = typeof p.title === "string" ? p.title.slice(0, 200) : undefined;
      const defaultPath =
        typeof p.defaultPath === "string" && p.defaultPath.trim() && fs.existsSync(p.defaultPath.trim())
          ? p.defaultPath.trim()
          : undefined;
      const opts = {
        title,
        defaultPath,
        properties: kind === "dir" ? ["openDirectory"] : ["openFile"],
        filters:
          kind === "exe"
            ? [
                { name: "Executable", extensions: ["exe"] },
                { name: "All files", extensions: ["*"] },
              ]
            : kind === "file"
              ? [{ name: "Text list", extensions: ["txt"] }, { name: "All files", extensions: ["*"] }]
              : undefined,
      };
      const res =
        mainWindow && !mainWindow.isDestroyed()
          ? await dialog.showOpenDialog(mainWindow, opts)
          : await dialog.showOpenDialog(opts);
      if (res.canceled || !res.filePaths || !res.filePaths.length) return { ok: false, canceled: true };
      return { ok: true, path: res.filePaths[0] };
    });
  }

  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(() => {
    const dir = path.join(__dirname, "dist");
    protocol.handle("six", (req) => {
      const u = new URL(req.url);
      const file = u.pathname.slice(1);
      if (u.hostname !== "studio" || !/^[-_.a-z0-9]+\.(html|png|jpg|jpeg|webp|mp3)$/i.test(file)) {
        return new Response(null, { status: 404 });
      }
      return net.fetch(pathToFileURL(path.join(dir, file)).href, {
        headers: req.headers,
      });
    });

    bridge = createBridge({
      homeDir: bridgeHome,
      profileDir: app.getPath("userData"),
      runtimeDir:
        process.resourcesPath && fs.existsSync(path.join(process.resourcesPath, "runtime", "tools", "editor_build.py"))
          ? path.join(process.resourcesPath, "runtime")
          : undefined,
      clearWebCache: () => session.defaultSession.clearCache(),
      searchRoots: [
        app.getAppPath(),
        process.resourcesPath || "",
        process.env.PORTABLE_EXECUTABLE_DIR || "",
        path.dirname(process.execPath),
      ].filter(Boolean),
    });
    bridge.setEventSink((event) => {
      for (const win of BrowserWindow.getAllWindows()) {
        if (!win.isDestroyed()) {
          try {
            win.webContents.send("six:event", event);
          } catch {
            // window closing
          }
        }
      }
    });
    registerIpc();

    mainWindow = new BrowserWindow({
      width: 1500,
      height: 960,
      minWidth: 980,
      minHeight: 680,
      backgroundColor: "#090b13",
      title: "SIX RADIO EDITOR",
      autoHideMenuBar: true,
      icon: (() => {
        try {
          return nativeImage.createFromBuffer(fs.readFileSync(path.join(dir, "icon.png")));
        } catch {
          return path.join(dir, "icon.png");
        }
      })(),
      webPreferences: {
        preload: path.join(__dirname, "preload.cjs"),
        contextIsolation: true,
        sandbox: true,
        nodeIntegration: false,
      },
    });
    mainWindow.removeMenu();
    mainWindow.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    mainWindow.webContents.on("will-navigate", (e) => e.preventDefault());
    mainWindow.on("closed", () => {
      if (mainWindow && mainWindow.webContents) mainWindow = null;
    });
    mainWindow.loadURL("six://studio/index.html");
  });

  app.on("before-quit", () => {
    if (bridge) bridge.cancelAll();
  });

  app.on("window-all-closed", () => {
    if (bridge) bridge.cancelAll();
    app.quit();
  });
}
