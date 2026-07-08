const { app, BrowserWindow, Tray, Menu, nativeImage, ipcMain, shell, screen, dialog } = require("electron");
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const { spawn, spawnSync, execSync } = require("child_process");

const BACKEND_PORT = 8765;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;
// En app empaquetée (installateur / AppImage), le backend est copié dans
// resources/backend via extraResources (voir package.json)
const BACKEND_DIR = app.isPackaged
  ? path.join(process.resourcesPath, "backend")
  : path.join(__dirname, "..", "backend");
const PYTHON_CMD = process.platform === "win32" ? "python" : "python3";
const REQUIREMENTS_FILE = path.join(BACKEND_DIR, "requirements.txt");

let mainWindow = null;
let overlayWindow = null;
let tray = null;
let backendProcess = null;
let setupWindow = null;
let setupState = null;
let appLaunched = false;

// ── Backend ───────────────────────────────────────────────────────────────────

function freePort(port) {
  try {
    if (process.platform === "win32") {
      execSync(
        `powershell -Command "Get-NetTCPConnection -LocalPort ${port} -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"`,
        { shell: true, stdio: "ignore" }
      );
    }
  } catch (_) {}
}

function startBackend() {
  freePort(BACKEND_PORT);

  backendProcess = spawn(PYTHON_CMD, ["main.py"], {
    cwd: BACKEND_DIR,
    env: { ...process.env, PYTHONUNBUFFERED: "1" },
  });

  backendProcess.stdout.on("data", (data) =>
    console.log("[backend]", data.toString().trim())
  );
  backendProcess.stderr.on("data", (data) =>
    console.error("[backend]", data.toString().trim())
  );
  backendProcess.on("exit", (code) =>
    console.log(`[backend] exited with code ${code}`)
  );
}

function stopBackend() {
  if (backendProcess) {
    if (process.platform === "win32") {
      try {
        execSync(`taskkill /F /T /PID ${backendProcess.pid}`, { shell: true, stdio: "ignore" });
      } catch (_) {}
    } else {
      backendProcess.kill();
    }
    backendProcess = null;
  }
}

async function waitForBackend(retries = 20, delayMs = 500) {
  for (let i = 0; i < retries; i++) {
    try {
      const res = await fetch(`${BACKEND_URL}/health`);
      if (res.ok) return true;
    } catch (_) {}
    await new Promise((r) => setTimeout(r, delayMs));
  }
  return false;
}

// ── Vérification des prérequis Python ────────────────────────────────────────
// Le résultat validé est mémorisé dans userData (équivalent du localStorage
// pour le process principal) : la vérification n'est refaite que si
// requirements.txt change, ou si le backend échoue à démarrer.

const requirementsMarkerFile = () =>
  path.join(app.getPath("userData"), "requirements-check.json");

function requirementsHash() {
  try {
    return crypto.createHash("sha256").update(fs.readFileSync(REQUIREMENTS_FILE)).digest("hex");
  } catch (_) {
    return null;
  }
}

function isRequirementsCheckCached() {
  try {
    const saved = JSON.parse(fs.readFileSync(requirementsMarkerFile(), "utf-8"));
    const hash = requirementsHash();
    return Boolean(hash) && saved.hash === hash;
  } catch (_) {
    return false;
  }
}

function saveRequirementsCheck() {
  try {
    fs.writeFileSync(
      requirementsMarkerFile(),
      JSON.stringify({ hash: requirementsHash(), checkedAt: new Date().toISOString() })
    );
  } catch (_) {}
}

function clearRequirementsCheck() {
  try {
    fs.unlinkSync(requirementsMarkerFile());
  } catch (_) {}
}

function checkRequirements() {
  const res = spawnSync(PYTHON_CMD, ["check_requirements.py"], {
    cwd: BACKEND_DIR,
    encoding: "utf-8",
    timeout: 30000,
  });
  if (res.error || res.status !== 0 || !res.stdout) {
    return { pythonMissing: true, missing: [] };
  }
  try {
    const lines = res.stdout.trim().split("\n");
    const data = JSON.parse(lines[lines.length - 1]);
    return { pythonMissing: false, python: data.python, missing: data.missing || [] };
  } catch (_) {
    return { pythonMissing: true, missing: [] };
  }
}

function openSetupWindow(state) {
  setupState = state;
  setupWindow = new BrowserWindow({
    width: 620,
    height: 560,
    minWidth: 520,
    minHeight: 440,
    title: "MeetMark — Installation",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  setupWindow.setMenuBarVisibility(false);
  applyWindowIcon(setupWindow);
  setupWindow.loadFile(path.join(__dirname, "src", "setup.html"));
  setupWindow.on("closed", () => {
    setupWindow = null;
    if (!appLaunched) app.quit();
  });
}

async function finishSetup() {
  appLaunched = true; // évite que la fermeture de la fenêtre setup ne quitte l'app
  saveRequirementsCheck();
  if (setupWindow && !setupWindow.isDestroyed()) {
    setupWindow.destroy();
    setupWindow = null;
  }
  await launchApp();
}

ipcMain.handle("setup-state", () => setupState);

ipcMain.on("setup-quit", () => app.quit());

ipcMain.on("setup-retry", () => {
  const state = checkRequirements();
  setupState = state;
  if (!state.pythonMissing && state.missing.length === 0) {
    finishSetup();
  } else if (setupWindow && !setupWindow.isDestroyed()) {
    setupWindow.webContents.send("setup-state", state);
  }
});

ipcMain.on("setup-continue", () => finishSetup());

ipcMain.on("setup-install", () => {
  const sendLog = (data) => {
    if (setupWindow && !setupWindow.isDestroyed()) {
      setupWindow.webContents.send("setup-log", data.toString());
    }
  };

  const proc = spawn(PYTHON_CMD, ["-m", "pip", "install", "-r", "requirements.txt"], {
    cwd: BACKEND_DIR,
    env: { ...process.env, PYTHONUNBUFFERED: "1" },
  });

  proc.stdout.on("data", sendLog);
  proc.stderr.on("data", sendLog);

  proc.on("error", (e) => {
    sendLog(`\n${e.message}\n`);
    if (setupWindow && !setupWindow.isDestroyed()) {
      setupWindow.webContents.send("setup-done", { ok: false, error: e.message });
    }
  });

  proc.on("exit", (code) => {
    if (!setupWindow || setupWindow.isDestroyed()) return;
    const state = checkRequirements();
    setupState = state;
    const ok = code === 0 && !state.pythonMissing && state.missing.length === 0;
    setupWindow.webContents.send("setup-done", {
      ok,
      error: ok
        ? null
        : state.missing.length > 0
          ? `Paquets toujours manquants : ${state.missing.join(", ")}`
          : `pip a terminé avec le code ${code}`,
    });
  });
});

// ── Tray ──────────────────────────────────────────────────────────────────────

// Le tray exige un bitmap (nativeImage ne lit pas le SVG) : on rend le SVG
// dans une fenêtre offscreen et on capture le résultat — le SVG reste ainsi
// la seule source de vérité de l'icône.
async function renderIconFromSvg(size) {
  const svgPath = path.join(__dirname, "src", "assets", "meetmark-icon.svg");
  const svg = fs
    .readFileSync(svgPath, "utf-8")
    .replace('width="512" height="512"', `width="${size}" height="${size}"`);
  const win = new BrowserWindow({
    width: size,
    height: size,
    show: false,
    frame: false,
    transparent: true,
    webPreferences: { offscreen: true },
  });
  try {
    const html = `<body style="margin:0;background:transparent">${svg}</body>`;
    await win.loadURL("data:text/html;charset=utf-8," + encodeURIComponent(html));
    return await win.webContents.capturePage();
  } finally {
    win.destroy();
  }
}

// Icône rendue une seule fois (256 px) puis réutilisée : tray, fenêtres
// (barre de titre / barre des tâches — en app packagée, l'exe fournit la sienne).
let appIconPromise = null;
function getAppIcon() {
  if (!appIconPromise) {
    appIconPromise = renderIconFromSvg(256).catch((e) => {
      console.error("[icon] rendu SVG :", e.message);
      return nativeImage.createEmpty();
    });
  }
  return appIconPromise;
}

function applyWindowIcon(win) {
  getAppIcon().then((icon) => {
    if (win && !win.isDestroyed() && !icon.isEmpty()) win.setIcon(icon);
  });
}

function createTray() {
  tray = new Tray(nativeImage.createEmpty());
  getAppIcon().then((icon) => {
    if (tray && !tray.isDestroyed() && !icon.isEmpty()) {
      tray.setImage(icon.resize({ width: 32, height: 32 }));
    }
  });
  tray.setToolTip("MeetMark");

  const menu = Menu.buildFromTemplate([
    {
      label: "Afficher / Masquer",
      click: () => toggleWindow(),
    },
    { type: "separator" },
    { label: "Quitter", click: () => app.quit() },
  ]);

  tray.setContextMenu(menu);
  tray.on("click", () => toggleWindow());
}

function toggleWindow() {
  if (!mainWindow) return;
  if (mainWindow.isVisible()) {
    mainWindow.hide();
  } else {
    mainWindow.show();
    mainWindow.focus();
  }
}

// ── Window ────────────────────────────────────────────────────────────────────

const windowStateFile = path.join(app.getPath("userData"), "window-state.json");

function loadWindowState() {
  try {
    const state = JSON.parse(fs.readFileSync(windowStateFile, "utf-8"));
    if (Number.isFinite(state.width) && Number.isFinite(state.height)) return state;
  } catch (_) {}
  return null;
}

let saveStateTimer = null;
function scheduleWindowStateSave() {
  clearTimeout(saveStateTimer);
  saveStateTimer = setTimeout(() => {
    if (!mainWindow || mainWindow.isDestroyed() || mainWindow.isMinimized()) return;
    const [width, height] = mainWindow.getSize();
    try {
      fs.writeFileSync(windowStateFile, JSON.stringify({ width, height }));
    } catch (_) {}
  }, 500);
}

function createWindow() {
  const savedState = loadWindowState();

  mainWindow = new BrowserWindow({
    width: savedState?.width || 700,
    height: savedState?.height || 520,
    minWidth: 480,
    minHeight: 400,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
    title: "MeetMark",
    show: false,
  });

  applyWindowIcon(mainWindow);
  mainWindow.loadFile(path.join(__dirname, "src", "index.html"));

  // Sans barre de menu, ces raccourcis disparaissent — on les garde en dev
  mainWindow.webContents.on("before-input-event", (_e, input) => {
    if (app.isPackaged || input.type !== "keyDown") return;
    if (input.key === "F12") mainWindow.webContents.toggleDevTools();
    if (input.control && input.key.toLowerCase() === "r") mainWindow.webContents.reload();
  });

  mainWindow.once("ready-to-show", () => mainWindow.show());

  mainWindow.on("resize", scheduleWindowStateSave);

  mainWindow.on("close", (e) => {
    e.preventDefault();
    mainWindow.hide();
  });
}

// ── VU-meter overlay ──────────────────────────────────────────────────────────

const OVERLAY_WIDTH = 260;
const OVERLAY_HEIGHT = 56;

function createOverlayWindow() {
  const { workArea } = screen.getPrimaryDisplay();

  overlayWindow = new BrowserWindow({
    width: OVERLAY_WIDTH,
    height: OVERLAY_HEIGHT,
    x: Math.round(workArea.x + (workArea.width - OVERLAY_WIDTH) / 2),
    y: workArea.y + workArea.height - OVERLAY_HEIGHT - 24,
    frame: false,
    transparent: true,
    resizable: false,
    movable: false,
    minimizable: false,
    maximizable: false,
    closable: false,
    focusable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    hasShadow: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  // "screen-saver" : reste au-dessus même des fenêtres plein écran / toujours visibles
  overlayWindow.setAlwaysOnTop(true, "screen-saver");
  overlayWindow.setIgnoreMouseEvents(true);
  overlayWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  overlayWindow.loadFile(path.join(__dirname, "src", "overlay.html"));
}

ipcMain.on("overlay-show", () => {
  if (overlayWindow && !overlayWindow.isDestroyed() && !overlayWindow.isVisible()) {
    overlayWindow.showInactive();
  }
});

ipcMain.on("overlay-hide", () => {
  if (overlayWindow && !overlayWindow.isDestroyed() && overlayWindow.isVisible()) {
    overlayWindow.hide();
  }
});

// ── IPC ───────────────────────────────────────────────────────────────────────

ipcMain.on("toggle-recording", () => {
  // Forwarded to backend via renderer WebSocket — no-op here
});

ipcMain.on("app-quit", () => app.quit());

ipcMain.on("open-path", (_event, filePath) => {
  shell.openPath(filePath);
});

ipcMain.on("open-external", (_event, url) => {
  shell.openExternal(url);
});

// window.confirm() casse la gestion du focus clavier dans Electron (bug connu :
// les champs ne sont plus focusables après le dialogue). On passe par un
// dialogue natif à la place.
ipcMain.handle("confirm-dialog", async (_event, { message, okLabel, cancelLabel }) => {
  const { response } = await dialog.showMessageBox(mainWindow, {
    type: "question",
    buttons: [okLabel || "OK", cancelLabel || "Annuler"],
    defaultId: 0,
    cancelId: 1,
    message,
  });
  return response === 0;
});

const EXPORT_FILTERS = {
  srt: { name: "Sous-titres SRT", extensions: ["srt"] },
  vtt: { name: "Sous-titres WebVTT", extensions: ["vtt"] },
  txt: { name: "Texte", extensions: ["txt"] },
  json: { name: "JSON", extensions: ["json"] },
  md: { name: "Markdown", extensions: ["md"] },
};

ipcMain.handle("save-file", async (_event, { defaultName, content }) => {
  const safeName = (defaultName || "export").replace(/[\\/:*?"<>|]/g, "_");
  const ext = path.extname(safeName).slice(1).toLowerCase();
  const filters = [EXPORT_FILTERS[ext] || { name: ext.toUpperCase() || "Fichier", extensions: ext ? [ext] : ["*"] }];
  filters.push({ name: "Tous les fichiers", extensions: ["*"] });
  const { canceled, filePath } = await dialog.showSaveDialog(mainWindow, {
    defaultPath: path.join(app.getPath("documents"), safeName),
    filters,
  });
  if (canceled || !filePath) return null;
  fs.writeFileSync(filePath, content, "utf-8");
  return filePath;
});

ipcMain.handle("save-report", async (_event, { defaultName, content }) => {
  const safeName = (defaultName || "compte-rendu").replace(/[\\/:*?"<>|]/g, "_");
  const { canceled, filePath } = await dialog.showSaveDialog(mainWindow, {
    title: "Enregistrer le compte rendu",
    defaultPath: path.join(app.getPath("documents"), `${safeName}.md`),
    filters: [
      { name: "Markdown", extensions: ["md"] },
      { name: "Tous les fichiers", extensions: ["*"] },
    ],
  });
  if (canceled || !filePath) return null;
  fs.writeFileSync(filePath, content, "utf-8");
  return filePath;
});

// ── Auto-update ───────────────────────────────────────────────────────────────
// En app empaquetée : vérifie les GitHub Releases et notifie quand une mise à
// jour est téléchargée (installée au prochain redémarrage).

function setupAutoUpdate() {
  if (!app.isPackaged) return;
  try {
    const { autoUpdater } = require("electron-updater");
    autoUpdater.on("error", (e) => console.error("[updater]", e?.message || e));
    autoUpdater.checkForUpdatesAndNotify();
  } catch (e) {
    console.error("[updater] indisponible :", e.message);
  }
}

// ── App lifecycle ─────────────────────────────────────────────────────────────

async function launchApp() {
  appLaunched = true;
  startBackend();

  const ready = await waitForBackend();
  if (!ready) {
    console.error("Backend did not start in time");
    // Les prérequis seront re-vérifiés au prochain lancement
    clearRequirementsCheck();
    dialog.showErrorBox(
      "MeetMark — Erreur de démarrage",
      "Le backend Python n'a pas démarré.\n\n" +
        "Les prérequis seront automatiquement re-vérifiés au prochain lancement de l'application."
    );
    app.quit();
    return;
  }

  createTray();
  createWindow();
  createOverlayWindow();
  setupAutoUpdate();
}

app.whenReady().then(async () => {
  // Pas de barre de menu (File/Edit/View…) — inutile pour l'application
  Menu.setApplicationMenu(null);

  // Vérification déjà validée pour ce requirements.txt : démarrage direct
  if (isRequirementsCheckCached()) {
    await launchApp();
    return;
  }

  const state = checkRequirements();
  if (!state.pythonMissing && state.missing.length === 0) {
    saveRequirementsCheck();
    await launchApp();
    return;
  }

  openSetupWindow(state);
});

app.on("window-all-closed", (e) => e.preventDefault());

app.on("before-quit", () => {
  if (mainWindow) {
    mainWindow.removeAllListeners("close");
  }
  if (overlayWindow && !overlayWindow.isDestroyed()) {
    overlayWindow.destroy();
  }
  stopBackend();
});
