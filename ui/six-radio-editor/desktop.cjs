const { app, BrowserWindow, protocol, net, ipcMain } = require("electron");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { createBridge } = require("./bridge-core.cjs");

app.setName("SIX Radio Editor");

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
      searchRoots: [
        app.getAppPath(),
        process.resourcesPath || "",
        process.cwd(),
        path.resolve(__dirname, "..", ".."),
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
      icon: path.join(dir, "icon.png"),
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
