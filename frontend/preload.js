const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("meetmark", {
  send: (channel, data) => ipcRenderer.send(channel, data),
  on: (channel, callback) =>
    ipcRenderer.on(channel, (_event, ...args) => callback(...args)),
  removeAllListeners: (channel) => ipcRenderer.removeAllListeners(channel),
  openPath: (filePath) => ipcRenderer.send("open-path", filePath),
  saveReport: (opts) => ipcRenderer.invoke("save-report", opts),
  saveFile: (opts) => ipcRenderer.invoke("save-file", opts),
  confirmDialog: (opts) => ipcRenderer.invoke("confirm-dialog", opts),
  openExternal: (url) => ipcRenderer.send("open-external", url),
  setupState: () => ipcRenderer.invoke("setup-state"),
});
