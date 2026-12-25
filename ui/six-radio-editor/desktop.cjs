const { app, BrowserWindow, protocol, net } = require("electron");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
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
app.whenReady().then(() => {
  const dir = path.join(__dirname, "dist");
  protocol.handle("six", (req) => {
    const u = new URL(req.url),
      file = u.pathname.slice(1);
    if (
      u.hostname !== "studio" ||
      !/^[-_.a-z0-9]+\.(html|png|jpg|mp3)$/i.test(file)
    )
      return new Response(null, { status: 404 });
    return net.fetch(pathToFileURL(path.join(dir, file)).href, {
      headers: req.headers,
    });
  });
  const win = new BrowserWindow({
    width: 1500,
    height: 960,
    minWidth: 980,
    minHeight: 680,
    backgroundColor: "#090b13",
    title: "SIX RADIO EDITOR",
    autoHideMenuBar: true,
    icon: path.join(dir, "icon.png"),
    webPreferences: {
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
    },
  });
  win.removeMenu();
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (e) => e.preventDefault());
  win.loadURL("six://studio/index.html");
});
app.on("window-all-closed", () => app.quit());
