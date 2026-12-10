// Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
// Open World for Windows: shows the game from www/ (the same game as the phone app) in a
// window that NVDA, JAWS and Narrator can read. It never uses the internet.
"use strict";
const { app, BrowserWindow, Menu, ipcMain, session } = require("electron");
const path = require("path");
app.commandLine.appendSwitch("autoplay-policy", "no-user-gesture-required");
if (!app.requestSingleInstanceLock()) app.quit();
let win = null;
app.on("second-instance", () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
ipcMain.on("reader", e => { e.returnValue = app.accessibilitySupportEnabled; });
app.whenReady().then(() => {
  session.defaultSession.webRequest.onBeforeRequest((d, done) => done({ cancel: !/^(file|blob|data|devtools):/.test(d.url) }));
  session.defaultSession.setPermissionRequestHandler((_w, _p, done) => done(false));
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { label: "&File", submenu: [{ role: "quit", label: "E&xit" }] },
    { role: "editMenu" },
    { label: "&View", submenu: [{ role: "zoomIn" }, { role: "zoomOut" }, { role: "resetZoom" }, { role: "togglefullscreen" }] }
  ]));
  win = new BrowserWindow({ width: 1000, height: 800, title: "Open World", icon: path.join(__dirname, "icon.ico"),
    webPreferences: { preload: path.join(__dirname, "preload.js"), sandbox: true, contextIsolation: true, nodeIntegration: false } });
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", e => e.preventDefault());
  win.loadFile(path.join(__dirname, "www", "index.html"));
});
app.on("window-all-closed", () => app.quit());
