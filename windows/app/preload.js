// Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
// Lets the game know if a screen reader (NVDA, JAWS or Narrator) is running.
const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("DesktopNative", { isScreenReaderOn: () => ipcRenderer.sendSync("reader") });
