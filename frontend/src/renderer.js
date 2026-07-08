const WS_URL = "ws://127.0.0.1:8765/ws";
const API_URL = "http://127.0.0.1:8765";

// ── DOM refs — shared ─────────────────────────────────────────────────────
const statusDot        = document.getElementById("status-dot");
const statusText       = document.getElementById("status-text");
const hotkeyDisplay    = document.getElementById("hotkey-display");
const micHotkey        = document.getElementById("mic-hotkey");
const downloadBar      = document.getElementById("download-bar");
const downloadBarFill  = document.getElementById("download-bar-fill");
const downloadStats    = document.getElementById("download-stats");

// ── DOM refs — tabs ────────────────────────────────────────────────────────
const tabBtnLive       = document.getElementById("tab-btn-live");
const tabBtnFile       = document.getElementById("tab-btn-file");
const tabBtnSummary    = document.getElementById("tab-btn-summary");
const tabBtnSettings   = document.getElementById("tab-btn-settings");
const tabLive          = document.getElementById("tab-live");
const tabFile          = document.getElementById("tab-file");
const tabSummary       = document.getElementById("tab-summary");
const tabSettings      = document.getElementById("tab-settings");

// ── DOM refs — tab 1 ──────────────────────────────────────────────────────
const transcript       = document.getElementById("transcript");
const btnRecord        = document.getElementById("btn-record");
const btnCopy          = document.getElementById("btn-copy");
const btnClear         = document.getElementById("btn-clear");
const liveHistory      = document.getElementById("live-history");
const liveHistoryEmpty = document.getElementById("live-history-empty");
const btnClearLiveHistory = document.getElementById("btn-clear-live-history");

// ── DOM refs — tab 2 ──────────────────────────────────────────────────────
const uploadZone          = document.getElementById("upload-zone");
const audioFileInput      = document.getElementById("audio-file-input");
const uploadFilename      = document.getElementById("upload-filename");
const fileLanguage        = document.getElementById("file-language");
const diarizeToggle       = document.getElementById("diarize-toggle");
const diarizeWarning      = document.getElementById("diarize-warning");
const numSpeakersInput    = document.getElementById("num-speakers");
const btnTranscribeFile   = document.getElementById("btn-transcribe-file");
const btnCancelTranscribe = document.getElementById("btn-cancel-transcribe");
const fileResultArea      = document.getElementById("file-result-area");
const fileResultTitle     = document.getElementById("file-result-title");
const fileResultContent   = document.getElementById("file-result-content");
const btnCopyFileResult   = document.getElementById("btn-copy-file-result");
const speakerEditor       = document.getElementById("speaker-editor");
const speakerInputs       = document.getElementById("speaker-inputs");
const btnOpenMd           = document.getElementById("btn-open-md");
const exportFormat        = document.getElementById("export-format");
const btnExportFile       = document.getElementById("btn-export-file");
const transcriptionHistory = document.getElementById("transcription-history");
const historyEmpty        = document.getElementById("history-empty");
const btnRefreshHistory   = document.getElementById("btn-refresh-history");
const historySearch       = document.getElementById("history-search");

// ── DOM refs — tab 3 ──────────────────────────────────────────────────────
const summarySource      = document.getElementById("summary-source");
const btnRefreshSources  = document.getElementById("btn-refresh-sources");
const summaryInput       = document.getElementById("summary-input");
const summaryTemplate    = document.getElementById("summary-template");
const summaryModelInfo   = document.getElementById("summary-model-info");
const btnGenerateSummary = document.getElementById("btn-generate-summary");
const ollamaWarning      = document.getElementById("ollama-warning");
const summaryResultArea  = document.getElementById("summary-result-area");
const summaryProgress      = document.getElementById("summary-progress");
const summaryProgressStats = document.getElementById("summary-progress-stats");
const summaryOutput      = document.getElementById("summary-output");
const btnCopySummary     = document.getElementById("btn-copy-summary");
const btnSaveSummary     = document.getElementById("btn-save-summary");
const btnOpenSummary     = document.getElementById("btn-open-summary");

// ── DOM refs — settings ───────────────────────────────────────────────────
const settingUiLanguage  = document.getElementById("setting-ui-language");
const settingModel       = document.getElementById("setting-model");
const settingDevice      = document.getElementById("setting-device");
const settingInputDevice = document.getElementById("setting-input-device");
const settingCaptureSource = document.getElementById("setting-capture-source");
const captureSourceHint  = document.getElementById("capture-source-hint");
const settingLanguage    = document.getElementById("setting-language");
const settingTask        = document.getElementById("setting-task");
const taskTurboWarning   = document.getElementById("task-turbo-warning");
const settingOutputMode  = document.getElementById("setting-output-mode");
const settingHotkey      = document.getElementById("setting-hotkey");
const settingHotkeyMode  = document.getElementById("setting-hotkey-mode");
const settingExtraPrompt = document.getElementById("setting-extra-prompt");
const settingHfToken     = document.getElementById("setting-hf-token");
const settingPostProcess = document.getElementById("setting-post-process");
const postProcessBlock   = document.getElementById("post-process-block");
const settingPostProcessModel  = document.getElementById("setting-post-process-model");
const settingPostProcessPrompt = document.getElementById("setting-post-process-prompt");
const settingSummaryEngine  = document.getElementById("setting-summary-engine");
const summaryOllamaBlock    = document.getElementById("summary-ollama-block");
const summaryCliBlock       = document.getElementById("summary-cli-block");
const settingSummaryCli     = document.getElementById("setting-summary-cli");
const settingSummaryModel   = document.getElementById("setting-summary-model");
const settingOllamaUrl      = document.getElementById("setting-ollama-url");
const summaryModelHint      = document.getElementById("summary-model-hint");
const settingTemplateSelect = document.getElementById("setting-template-select");
const settingTemplateName   = document.getElementById("setting-template-name");
const settingTemplatePrompt = document.getElementById("setting-template-prompt");
const btnTemplateAdd        = document.getElementById("btn-template-add");
const btnTemplateDelete     = document.getElementById("btn-template-delete");
const btnSettingsCancel  = document.getElementById("btn-settings-cancel");
const btnSettingsSave    = document.getElementById("btn-settings-save");
const btnSettingsReset   = document.getElementById("btn-settings-reset");
const hotkeyHint         = document.getElementById("hotkey-hint");
const hfTokenHelpLink    = document.getElementById("hf-token-help-link");

// ── State ─────────────────────────────────────────────────────────────────
let ws = null;
let currentConfig = {};
let pendingHotkey = null;
let selectedFile = null;
let currentMdPath = null;
let currentTranscriptionId = null;
let isTranscribingFile = false;
let lastStatus = { state: "idle", message: null };

const TITLE_PREFIX_RE = /^(Transcription|Transcript) — /;

// ── Tab system ────────────────────────────────────────────────────────────
const TABS = {
  live:     { btn: tabBtnLive,     panel: tabLive },
  file:     { btn: tabBtnFile,     panel: tabFile },
  summary:  { btn: tabBtnSummary,  panel: tabSummary },
  settings: { btn: tabBtnSettings, panel: tabSettings },
};

function switchTab(tab) {
  Object.entries(TABS).forEach(([name, { btn, panel }]) => {
    const active = name === tab;
    panel.classList.toggle("hidden", !active);
    btn.classList.toggle("active", active);
  });

  if (tab === "live") loadLiveHistory();
  if (tab === "file") loadHistory();
  if (tab === "summary") {
    loadSummarySources();
    checkOllama();
  }
  if (tab === "settings") populateSettingsForm();
}

Object.entries(TABS).forEach(([name, { btn }]) => {
  btn.addEventListener("click", () => switchTab(name));
});

// ── WebSocket ─────────────────────────────────────────────────────────────
function connect() {
  ws = new WebSocket(WS_URL);
  ws.onopen = () => console.log("[ws] connected");
  ws.onmessage = ({ data }) => handleMessage(JSON.parse(data));
  ws.onclose = () => {
    console.log("[ws] disconnected — reconnecting in 2s");
    setTimeout(connect, 2000);
  };
  ws.onerror = (e) => console.error("[ws] error", e);
}

function send(msg) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg));
}

// ── Message handler ───────────────────────────────────────────────────────
function handleMessage(msg) {
  switch (msg.type) {
    case "status":
      applyStatus(msg.state, msg.message);
      break;
    case "download_progress":
      applyDownloadProgress(msg.percent, msg.speed_bps);
      break;
    case "transcription":
      transcript.value = msg.text;
      updateLiveButtons();
      applyStatus("idle");
      break;
    case "history_entry":
      prependLiveHistoryEntry(msg.entry);
      break;
    case "config":
      applyConfig(msg.data);
      if (awaitingSave) {
        awaitingSave = false;
        // L'URL Ollama a pu changer : recharge la liste des modèles
        populateSummaryModelSelect();
        populatePostProcessModelSelect();
      }
      if (awaitingReset) {
        awaitingReset = false;
        populateSettingsForm();
        btnSettingsReset.textContent = t("st.reset_done");
        setTimeout(() => (btnSettingsReset.textContent = t("st.reset")), 1500);
      }
      break;
    case "error":
      applyStatus("error", msg.message);
      break;
    case "file_status":
      applyStatus("processing", msg.message);
      break;
    case "file_progress":
      applyFileProgress(msg.percent);
      break;
    case "file_transcription_done":
      loadHistory();
      break;
    case "summary_chunk":
      summaryResultArea.classList.remove("hidden");
      summaryOutput.value += msg.text;
      summaryOutput.scrollTop = summaryOutput.scrollHeight;
      updateSummaryProgress();
      break;
  }
}

function applyFileProgress(percent) {
  downloadBar.classList.remove("hidden");
  downloadBarFill.style.width = `${percent}%`;
  downloadStats.textContent = `${percent.toFixed(1)}%`;
}

function applyDownloadProgress(percent, speedBps) {
  downloadBar.classList.remove("hidden");
  downloadBarFill.style.width = `${percent}%`;
  const speed = speedBps > 1024 * 1024
    ? `${(speedBps / 1024 / 1024).toFixed(1)} MB/s`
    : `${(speedBps / 1024).toFixed(0)} KB/s`;
  downloadStats.textContent = `${percent.toFixed(1)}% · ${speedBps > 0 ? speed : "—"}`;
}

// ── Status ────────────────────────────────────────────────────────────────
const STATUS = {
  idle:           { dot: "bg-pale",                 text: "text-fog" },
  recording:      { dot: "bg-red-500 animate-pulse", text: "text-red-500" },
  transcribing:   { dot: "bg-lav animate-pulse",     text: "text-lav" },
  downloading:    { dot: "bg-lav animate-pulse",     text: "text-lav" },
  processing:     { dot: "bg-lav animate-pulse",     text: "text-lav" },
  summarizing:    { dot: "bg-lav animate-pulse",     text: "text-lav" },
  postprocessing: { dot: "bg-lav animate-pulse",     text: "text-lav" },
  error:          { dot: "bg-red-600",               text: "text-red-600" },
};

function applyStatus(state, message) {
  lastStatus = { state, message };
  const s = STATUS[state] || STATUS.idle;
  const label = t(`status.${STATUS[state] ? state : "idle"}`);
  statusDot.className = `h-[7px] w-[7px] rounded-full ${s.dot}`;
  statusText.className = `text-xs font-medium ${s.text}`;
  statusText.textContent = message || label;

  const recording = state === "recording";
  btnRecord.textContent = recording ? t("live.stop") : t("live.start");
  btnRecord.classList.toggle("recording", recording);
  transcript.classList.toggle("recording", recording);

  if (state !== "downloading") {
    downloadBar.classList.add("hidden");
    downloadBarFill.style.width = "0%";
  }
}

// ── Config ────────────────────────────────────────────────────────────────
function applyConfig(cfg) {
  const languageChanged = cfg.ui_language !== currentConfig.ui_language;
  currentConfig = cfg;
  if (languageChanged) {
    applyI18n(cfg.ui_language || "fr");
    // Réapplique le dernier statut pour retraduire le bandeau et les boutons
    applyStatus(lastStatus.state, lastStatus.message);
  }
  hotkeyDisplay.textContent = pynputToDisplay(cfg.hotkey || "");
  micHotkey.textContent = pynputToDisplay(cfg.hotkey || "") || "—";
  fileLanguage.value = cfg.language || "auto";
  updateDiarizeWarning();
  populateSummaryTemplates(cfg.report_templates || []);
  summaryModelInfo.textContent = cfg.summary_engine === "cli"
    ? (cfg.summary_cli_command ? t("summary.cli_prefix") + cfg.summary_cli_command : "")
    : (cfg.summary_model ? t("summary.model_prefix") + cfg.summary_model : "");
}

function pynputToDisplay(hotkey) {
  return hotkey
    .replace(/<ctrl>/gi,  "Ctrl")
    .replace(/<shift>/gi, "Shift")
    .replace(/<alt>/gi,   "Alt")
    .replace(/<cmd>/gi,   "Cmd")
    .replace(/\+/g, " + ")
    .trim();
}

// ── Tab 1 actions ─────────────────────────────────────────────────────────
btnRecord.addEventListener("click", () => {
  send({ type: "toggle_recording" });
});

function updateLiveButtons() {
  const hasText = transcript.value.trim().length > 0;
  btnCopy.disabled  = !hasText;
  btnClear.disabled = !hasText;
}

btnCopy.addEventListener("click", () => {
  navigator.clipboard.writeText(transcript.value);
  btnCopy.textContent = t("live.copied");
  setTimeout(() => (btnCopy.textContent = t("live.copy")), 1500);
});

btnClear.addEventListener("click", () => {
  transcript.value = "";
  updateLiveButtons();
});

transcript.addEventListener("input", updateLiveButtons);

// ── Tab 1: Historique des dictées ────────────────────────────────────────
async function loadLiveHistory() {
  try {
    const resp = await fetch(`${API_URL}/history`);
    const data = await resp.json();
    renderLiveHistory(data.entries || []);
  } catch (err) {
    console.error("[live-history] load failed:", err);
  }
}

function renderLiveHistory(entries) {
  liveHistory.innerHTML = "";
  if (entries.length === 0) {
    liveHistoryEmpty.classList.remove("hidden");
    liveHistory.appendChild(liveHistoryEmpty);
    return;
  }
  liveHistoryEmpty.classList.add("hidden");
  entries.forEach((entry) => liveHistory.appendChild(createLiveHistoryItem(entry)));
}

function prependLiveHistoryEntry(entry) {
  liveHistoryEmpty.classList.add("hidden");
  if (liveHistoryEmpty.parentNode === liveHistory) liveHistory.removeChild(liveHistoryEmpty);
  liveHistory.prepend(createLiveHistoryItem(entry));
}

function createLiveHistoryItem(entry) {
  const div = document.createElement("div");
  div.className = "group flex items-start gap-1 px-2.5 py-2 rounded-[9px] hover:bg-white cursor-pointer transition-colors";

  const info = document.createElement("div");
  info.className = "flex-1 min-w-0";

  const text = document.createElement("p");
  text.className = "text-xs font-medium text-ink truncate";
  text.textContent = entry.text;
  text.title = entry.text;

  const date = document.createElement("p");
  date.className = "text-[10.5px] text-haze mt-0.5";
  date.textContent = formatDate(entry.date);

  const del = document.createElement("button");
  del.className = "flex-shrink-0 opacity-0 group-hover:opacity-100 text-haze hover:text-red-500 transition-opacity text-base leading-none px-1";
  del.textContent = "×";
  del.title = t("live.delete");

  info.append(text, date);
  div.append(info, del);

  div.addEventListener("click", (e) => {
    if (e.target === del) return;
    transcript.value = entry.text;
    updateLiveButtons();
  });

  del.addEventListener("click", async (e) => {
    e.stopPropagation();
    try {
      const resp = await fetch(`${API_URL}/history/${encodeURIComponent(entry.id)}`, { method: "DELETE" });
      if (resp.ok) {
        div.remove();
        if (!liveHistory.querySelector(".group")) {
          liveHistoryEmpty.classList.remove("hidden");
          liveHistory.appendChild(liveHistoryEmpty);
        }
      }
    } catch (err) {
      console.error("[live-history] delete failed:", err);
    }
  });

  return div;
}

// window.confirm() natif casse le focus clavier de la fenêtre sous Electron :
// on passe par un dialogue système via IPC.
async function confirmDialog(message) {
  if (window.meetmark?.confirmDialog) {
    return window.meetmark.confirmDialog({
      message,
      okLabel: t("confirm.ok"),
      cancelLabel: t("st.cancel"),
    });
  }
  return window.confirm(message);
}

btnClearLiveHistory.addEventListener("click", async () => {
  if (!(await confirmDialog(t("live.history_clear_confirm")))) return;
  try {
    await fetch(`${API_URL}/history`, { method: "DELETE" });
    renderLiveHistory([]);
  } catch (err) {
    console.error("[live-history] clear failed:", err);
  }
});

// ── Tab 2: Upload zone ────────────────────────────────────────────────────
uploadZone.addEventListener("click", () => audioFileInput.click());

uploadZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  uploadZone.classList.add("dragover");
});

uploadZone.addEventListener("dragleave", () => {
  uploadZone.classList.remove("dragover");
});

uploadZone.addEventListener("drop", (e) => {
  e.preventDefault();
  uploadZone.classList.remove("dragover");
  const file = e.dataTransfer.files[0];
  if (file) selectFile(file);
});

audioFileInput.addEventListener("change", (e) => {
  if (e.target.files[0]) selectFile(e.target.files[0]);
});

function selectFile(file) {
  selectedFile = file;
  uploadFilename.textContent = file.name;
  uploadFilename.removeAttribute("data-i18n");
  btnTranscribeFile.disabled = false;
  fileResultArea.classList.add("hidden");
}

// ── Tab 2: Diarize toggle ─────────────────────────────────────────────────
diarizeToggle.addEventListener("change", updateDiarizeWarning);

function updateDiarizeWarning() {
  const needsToken = diarizeToggle.checked && !currentConfig.hf_token;
  diarizeWarning.classList.toggle("hidden", !needsToken);
  numSpeakersInput.classList.toggle("hidden", !diarizeToggle.checked);
}

// ── Tab 2: Transcription ──────────────────────────────────────────────────
btnTranscribeFile.addEventListener("click", async () => {
  if (!selectedFile || isTranscribingFile) return;

  isTranscribingFile = true;
  btnTranscribeFile.disabled = true;
  btnTranscribeFile.textContent = t("file.transcribing");
  btnCancelTranscribe.disabled = false;
  btnCancelTranscribe.classList.remove("hidden");
  fileResultArea.classList.add("hidden");
  applyStatus("processing", t("file.sending"));

  try {
    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("diarize", diarizeToggle.checked ? "true" : "false");
    formData.append("language", fileLanguage.value);
    formData.append("num_speakers", diarizeToggle.checked ? numSpeakersInput.value : "");

    const resp = await fetch(`${API_URL}/transcribe-file`, {
      method: "POST",
      body: formData,
    });

    if (resp.status === 499) {
      // Annulée par l'utilisateur : retour silencieux à l'état initial
      applyStatus("idle");
      return;
    }
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: t("error.server") }));
      throw new Error(err.detail || t("error.server"));
    }

    const data = await resp.json();
    showFileResult({ id: data.markdown_id, content: data.content, path: data.path });
    applyStatus("idle");
  } catch (err) {
    applyStatus("error", err.message);
  } finally {
    isTranscribingFile = false;
    btnTranscribeFile.disabled = !selectedFile;
    btnTranscribeFile.textContent = t("file.transcribe");
    btnCancelTranscribe.classList.add("hidden");
  }
});

btnCancelTranscribe.addEventListener("click", async () => {
  if (!isTranscribingFile) return;
  btnCancelTranscribe.disabled = true;
  btnCancelTranscribe.textContent = t("file.cancelling");
  try {
    await fetch(`${API_URL}/transcribe-file/cancel`, { method: "POST" });
  } catch (_) {
    // le backend est injoignable : la requête principale échouera d'elle-même
  } finally {
    setTimeout(() => (btnCancelTranscribe.textContent = t("file.cancel")), 1500);
  }
});

function showFileResult(data) {
  currentTranscriptionId = data.id;
  currentMdPath = data.path;
  fileResultTitle.value = data.id || "";
  fileResultContent.value = data.content;
  renderSpeakerEditor(data.speakers || extractSpeakers(data.content));
  fileResultArea.classList.remove("hidden");
}

// ── Tab 2: Export ─────────────────────────────────────────────────────────
btnExportFile.addEventListener("click", async () => {
  if (!currentTranscriptionId) return;
  const fmt = exportFormat.value;
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(currentTranscriptionId)}/export/${fmt}`);
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: t("error.server") }));
      throw new Error(err.detail || t("error.server"));
    }
    const content = await resp.text();
    if (!window.meetmark?.saveFile) return;
    const savedPath = await window.meetmark.saveFile({
      defaultName: `${currentTranscriptionId}.${fmt}`,
      content,
    });
    if (!savedPath) return; // dialogue annulé
    btnExportFile.textContent = t("file.exported");
    setTimeout(() => (btnExportFile.textContent = t("file.export")), 1500);
  } catch (err) {
    applyStatus("error", err.message);
  }
});

// ── Tab 2: Speaker renaming ───────────────────────────────────────────────
function extractSpeakers(content) {
  const speakers = [];
  const re = /^\*\*(.+?)\*\* `/gm;
  let m;
  while ((m = re.exec(content))) {
    if (!speakers.includes(m[1])) speakers.push(m[1]);
  }
  return speakers;
}

function renderSpeakerEditor(speakers) {
  speakerInputs.innerHTML = "";
  speakerEditor.classList.toggle("hidden", speakers.length === 0);

  speakers.forEach((label) => {
    const input = document.createElement("input");
    input.type = "text";
    input.value = label;
    input.spellcheck = false;
    input.title = t("file.speaker_rename_title");
    input.className = "w-32 border border-ink/10 rounded-md px-2 py-1 text-xs bg-white text-night focus:outline-none focus:ring-2 focus:ring-lav/20 focus:border-lav/50";

    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") input.blur();
      if (e.key === "Escape") {
        input.value = label;
        input.blur();
      }
    });

    input.addEventListener("blur", async () => {
      const newLabel = input.value.trim();
      if (!newLabel || newLabel === label) {
        input.value = label;
        return;
      }
      await renameSpeaker(label, newLabel, input);
    });

    speakerInputs.appendChild(input);
  });
}

async function renameSpeaker(oldLabel, newLabel, input) {
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(currentTranscriptionId)}/speaker`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ old: oldLabel, new: newLabel }),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: t("error.server") }));
      throw new Error(err.detail || t("error.server"));
    }
    showFileResult(await resp.json());
  } catch (err) {
    input.value = oldLabel;
    applyStatus("error", err.message);
  }
}

// ── Tab 2: File renaming ──────────────────────────────────────────────────
fileResultTitle.addEventListener("keydown", (e) => {
  if (e.key === "Enter") fileResultTitle.blur();
  if (e.key === "Escape") {
    fileResultTitle.value = currentTranscriptionId || "";
    fileResultTitle.blur();
  }
});

fileResultTitle.addEventListener("blur", async () => {
  const newName = fileResultTitle.value.trim();
  if (!currentTranscriptionId || !newName || newName === currentTranscriptionId) {
    fileResultTitle.value = currentTranscriptionId || "";
    return;
  }
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(currentTranscriptionId)}/rename`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: newName }),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: t("error.server") }));
      throw new Error(err.detail || t("error.server"));
    }
    showFileResult(await resp.json());
    loadHistory();
  } catch (err) {
    fileResultTitle.value = currentTranscriptionId || "";
    applyStatus("error", err.message);
  }
});

btnCopyFileResult.addEventListener("click", () => {
  navigator.clipboard.writeText(fileResultContent.value);
  btnCopyFileResult.textContent = t("file.copied");
  setTimeout(() => (btnCopyFileResult.textContent = t("file.copy")), 1500);
});

btnOpenMd.addEventListener("click", () => {
  if (currentMdPath && window.meetmark) {
    window.meetmark.openPath(currentMdPath);
  }
});

// ── Tab 2: History + recherche ────────────────────────────────────────────
btnRefreshHistory.addEventListener("click", () => {
  historySearch.value = "";
  loadHistory();
});

let searchTimer = null;
historySearch.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    const q = historySearch.value.trim();
    if (!q) {
      loadHistory();
      return;
    }
    try {
      const resp = await fetch(`${API_URL}/transcriptions/search?q=${encodeURIComponent(q)}`);
      const data = await resp.json();
      renderSearchResults(data.results || []);
    } catch (err) {
      console.error("[history] search failed:", err);
    }
  }, 250);
});

function renderSearchResults(results) {
  transcriptionHistory.innerHTML = "";
  if (results.length === 0) {
    historyEmpty.textContent = t("file.no_results");
    historyEmpty.classList.remove("hidden");
    transcriptionHistory.appendChild(historyEmpty);
    return;
  }
  historyEmpty.classList.add("hidden");
  results.forEach((item) => {
    const div = document.createElement("div");
    div.className = "px-2.5 py-2 rounded-[9px] hover:bg-white cursor-pointer transition-colors";

    const title = document.createElement("p");
    title.className = "text-xs font-medium text-ink truncate";
    title.textContent = item.title.replace(TITLE_PREFIX_RE, "");
    title.title = item.title;

    const matches = document.createElement("p");
    matches.className = "text-[10.5px] text-haze mt-0.5";
    matches.textContent = t("file.matches", { n: item.match_count });

    const excerpt = document.createElement("p");
    excerpt.className = "text-[10.5px] text-mist mt-0.5 line-clamp-2";
    excerpt.textContent = item.excerpts[0] || "";

    div.append(title, matches, excerpt);
    div.addEventListener("click", () => loadTranscription(item.id));
    transcriptionHistory.appendChild(div);
  });
}

async function loadHistory() {
  try {
    const resp = await fetch(`${API_URL}/transcriptions`);
    const data = await resp.json();
    renderHistory(data.transcriptions || []);
  } catch (err) {
    console.error("[history] load failed:", err);
  }
}

function renderHistory(items) {
  transcriptionHistory.innerHTML = "";
  historyEmpty.textContent = t("file.history_empty");
  if (items.length === 0) {
    historyEmpty.classList.remove("hidden");
    transcriptionHistory.appendChild(historyEmpty);
    return;
  }
  historyEmpty.classList.add("hidden");
  items.forEach(item => transcriptionHistory.appendChild(createHistoryItem(item)));
}

function createHistoryItem(item) {
  const div = document.createElement("div");
  div.className = "group flex items-start gap-1 px-2.5 py-2 rounded-[9px] hover:bg-white cursor-pointer transition-colors";

  const info = document.createElement("div");
  info.className = "flex-1 min-w-0";

  const title = document.createElement("p");
  title.className = "text-xs font-medium text-ink truncate";
  title.textContent = item.title.replace(TITLE_PREFIX_RE, "");
  title.title = item.title;

  const date = document.createElement("p");
  date.className = "text-[10.5px] text-haze mt-0.5";
  date.textContent = formatDate(item.modified);

  const del = document.createElement("button");
  del.className = "flex-shrink-0 opacity-0 group-hover:opacity-100 text-haze hover:text-red-500 transition-opacity text-base leading-none px-1";
  del.textContent = "×";
  del.title = t("file.delete");

  info.append(title, date);
  div.append(info, del);

  div.addEventListener("click", async (e) => {
    if (e.target === del) return;
    await loadTranscription(item.id);
  });

  del.addEventListener("click", async (e) => {
    e.stopPropagation();
    await deleteHistoryItem(item.id, div);
  });

  return div;
}

async function loadTranscription(id) {
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(id)}`);
    if (!resp.ok) return;
    const data = await resp.json();
    showFileResult(data);
  } catch (err) {
    console.error("[history] load transcription failed:", err);
  }
}

async function deleteHistoryItem(id, element) {
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    if (resp.ok) {
      element.remove();
      if (!transcriptionHistory.querySelector(".group")) {
        historyEmpty.classList.remove("hidden");
        transcriptionHistory.appendChild(historyEmpty);
      }
    }
  } catch (err) {
    console.error("[history] delete failed:", err);
  }
}

function formatDate(isoString) {
  const d = new Date(isoString);
  return d.toLocaleDateString(t("date.locale"), {
    day:    "2-digit",
    month:  "2-digit",
    year:   "2-digit",
    hour:   "2-digit",
    minute: "2-digit",
  });
}

// ── Tab 3: Compte rendu ───────────────────────────────────────────────────
let isSummarizing = false;

function populateSummaryTemplates(templates) {
  const previous = summaryTemplate.value;
  summaryTemplate.innerHTML = "";
  templates.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = t.name;
    summaryTemplate.appendChild(opt);
  });
  if (templates.some((t) => t.id === previous)) summaryTemplate.value = previous;
}

async function loadSummarySources() {
  try {
    const resp = await fetch(`${API_URL}/transcriptions`);
    const data = await resp.json();
    const previous = summarySource.value;
    summarySource.innerHTML = "";
    const freeText = document.createElement("option");
    freeText.value = "";
    freeText.textContent = t("summary.free_text");
    summarySource.appendChild(freeText);
    (data.transcriptions || []).forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item.id;
      opt.textContent = item.title.replace(TITLE_PREFIX_RE, "");
      summarySource.appendChild(opt);
    });
    if ([...summarySource.options].some((o) => o.value === previous)) {
      summarySource.value = previous;
    }
  } catch (err) {
    console.error("[summary] load sources failed:", err);
  }
}

async function checkOllama() {
  if (currentConfig.summary_engine === "cli") {
    ollamaWarning.classList.add("hidden");
    return;
  }
  try {
    const resp = await fetch(`${API_URL}/ollama/models`);
    const data = await resp.json();
    ollamaWarning.classList.toggle("hidden", data.available);
  } catch (_) {
    ollamaWarning.classList.remove("hidden");
  }
}

btnRefreshSources.addEventListener("click", loadSummarySources);

summarySource.addEventListener("change", async () => {
  const id = summarySource.value;
  if (!id) return;
  try {
    const resp = await fetch(`${API_URL}/transcriptions/${encodeURIComponent(id)}`);
    if (!resp.ok) return;
    const data = await resp.json();
    summaryInput.value = data.content || "";
    updateSummaryButton();
  } catch (err) {
    console.error("[summary] load transcription failed:", err);
  }
});

function updateSummaryButton() {
  btnGenerateSummary.disabled = isSummarizing || summaryInput.value.trim().length === 0;
}

summaryInput.addEventListener("input", () => {
  summarySource.value = "";
  updateSummaryButton();
});

// ── Indicateur de progression de la génération ────────────────────────────
let summaryStartTime = null;
let summaryTimerId = null;

function updateSummaryProgress() {
  if (summaryStartTime === null) return;
  const seconds = Math.floor((Date.now() - summaryStartTime) / 1000);
  const chars = summaryOutput.value.length;
  summaryProgressStats.textContent = chars > 0
    ? `${seconds} s · ${chars.toLocaleString(t("date.locale"))} ${t("summary.chars")}`
    : `${seconds} s`;
}

function startSummaryProgress() {
  summaryStartTime = Date.now();
  updateSummaryProgress();
  summaryProgress.classList.remove("hidden");
  summaryTimerId = setInterval(updateSummaryProgress, 1000);
}

function stopSummaryProgress() {
  clearInterval(summaryTimerId);
  summaryTimerId = null;
  summaryStartTime = null;
  summaryProgress.classList.add("hidden");
}

btnGenerateSummary.addEventListener("click", async () => {
  const text = summaryInput.value.trim();
  if (!text || isSummarizing) return;

  isSummarizing = true;
  btnGenerateSummary.disabled = true;
  btnGenerateSummary.textContent = t("summary.generating");
  summaryOutput.value = "";
  summaryResultArea.classList.remove("hidden");
  startSummaryProgress();
  savedReportPath = null;
  btnOpenSummary.classList.add("hidden");
  btnSaveSummary.textContent = t("summary.save");

  try {
    const resp = await fetch(`${API_URL}/summarize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, template_id: summaryTemplate.value }),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: t("error.server") }));
      throw new Error(err.detail || t("error.server"));
    }
    const data = await resp.json();
    summaryOutput.value = data.text;
  } catch (err) {
    applyStatus("error", err.message);
  } finally {
    isSummarizing = false;
    btnGenerateSummary.textContent = t("summary.generate");
    stopSummaryProgress();
    updateSummaryButton();
  }
});

btnCopySummary.addEventListener("click", () => {
  navigator.clipboard.writeText(summaryOutput.value);
  btnCopySummary.textContent = t("summary.copied");
  setTimeout(() => (btnCopySummary.textContent = t("summary.copy")), 1500);
});

// ── Tab 3: Enregistrement du compte rendu ─────────────────────────────────
let savedReportPath = null;

function suggestedReportName() {
  const template = summaryTemplate.options[summaryTemplate.selectedIndex]?.textContent || t("summary.default_name");
  const source = summarySource.options[summarySource.selectedIndex];
  const sourceName = summarySource.value && source ? ` — ${source.textContent}` : "";
  return `${template}${sourceName}`;
}

btnSaveSummary.addEventListener("click", async () => {
  const text = summaryOutput.value.trim();
  if (!text || !window.meetmark) return;
  try {
    const savedPath = await window.meetmark.saveReport({
      defaultName: suggestedReportName(),
      content: summaryOutput.value,
    });
    if (!savedPath) return; // dialogue annulé
    savedReportPath = savedPath;
    btnOpenSummary.classList.remove("hidden");
    btnSaveSummary.textContent = t("summary.saved");
    setTimeout(() => (btnSaveSummary.textContent = t("summary.save")), 1500);
  } catch (err) {
    applyStatus("error", err.message);
  }
});

btnOpenSummary.addEventListener("click", () => {
  if (savedReportPath && window.meetmark) {
    window.meetmark.openPath(savedReportPath);
  }
});

// ── Settings ──────────────────────────────────────────────────────────────
let editingTemplates = [];

function slugify(name) {
  return name
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "") || "modele";
}

function uniqueTemplateId(name) {
  const base = slugify(name);
  let id = base;
  let n = 2;
  while (editingTemplates.some((t) => t.id === id)) id = `${base}-${n++}`;
  return id;
}

function renderTemplateEditor(selectedId) {
  settingTemplateSelect.innerHTML = "";
  editingTemplates.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = t.name;
    settingTemplateSelect.appendChild(opt);
  });

  const current = editingTemplates.find((t) => t.id === selectedId) || editingTemplates[0];
  if (current) {
    settingTemplateSelect.value = current.id;
    settingTemplateName.value = current.name;
    settingTemplatePrompt.value = current.prompt;
  } else {
    settingTemplateName.value = "";
    settingTemplatePrompt.value = "";
  }

  const hasTemplates = editingTemplates.length > 0;
  settingTemplateName.disabled = !hasTemplates;
  settingTemplatePrompt.disabled = !hasTemplates;
  btnTemplateDelete.disabled = !hasTemplates;
}

function currentEditingTemplate() {
  return editingTemplates.find((t) => t.id === settingTemplateSelect.value);
}

settingTemplateSelect.addEventListener("change", () => {
  renderTemplateEditor(settingTemplateSelect.value);
});

settingTemplateName.addEventListener("input", () => {
  const t = currentEditingTemplate();
  if (t) {
    t.name = settingTemplateName.value;
    settingTemplateSelect.options[settingTemplateSelect.selectedIndex].textContent = t.name;
  }
});

settingTemplatePrompt.addEventListener("input", () => {
  const t = currentEditingTemplate();
  if (t) t.prompt = settingTemplatePrompt.value;
});

btnTemplateAdd.addEventListener("click", () => {
  const name = t("st.new_template");
  const tpl = {
    id: uniqueTemplateId(name),
    name,
    prompt: t("st.new_template_prompt"),
  };
  editingTemplates.push(tpl);
  renderTemplateEditor(tpl.id);
  settingTemplateName.focus();
  settingTemplateName.select();
});

btnTemplateDelete.addEventListener("click", () => {
  const tpl = currentEditingTemplate();
  if (!tpl) return;
  editingTemplates = editingTemplates.filter((x) => x.id !== tpl.id);
  renderTemplateEditor(editingTemplates[0]?.id);
});

async function fetchOllamaModels() {
  try {
    const resp = await fetch(`${API_URL}/ollama/models`);
    const data = await resp.json();
    if (data.available) return data.models;
  } catch (_) {}
  return null;
}

async function populateSummaryModelSelect() {
  const currentModel = currentConfig.summary_model || "";
  settingSummaryModel.innerHTML = "";
  const models = await fetchOllamaModels();
  if (models && models.length > 0) {
    models.forEach((name) => {
      const opt = document.createElement("option");
      opt.value = name;
      opt.textContent = name;
      settingSummaryModel.appendChild(opt);
    });
    if (currentModel && !models.includes(currentModel)) {
      const opt = document.createElement("option");
      opt.value = currentModel;
      opt.textContent = `${currentModel} ${t("st.not_installed")}`;
      settingSummaryModel.appendChild(opt);
    }
    settingSummaryModel.value = currentModel || models[0];
    summaryModelHint.textContent = t("st.models_hint");
    return;
  }
  // Ollama injoignable : conserve la valeur actuelle
  const opt = document.createElement("option");
  opt.value = currentModel;
  opt.textContent = currentModel || "—";
  settingSummaryModel.appendChild(opt);
  settingSummaryModel.value = currentModel;
  summaryModelHint.textContent = t("st.models_unreachable");
}

async function populatePostProcessModelSelect() {
  const currentModel = currentConfig.post_process_model || "";
  settingPostProcessModel.innerHTML = "";
  const sameAsSummary = document.createElement("option");
  sameAsSummary.value = "";
  sameAsSummary.textContent = t("st.post_model_same");
  settingPostProcessModel.appendChild(sameAsSummary);
  const models = await fetchOllamaModels();
  (models || []).forEach((name) => {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    settingPostProcessModel.appendChild(opt);
  });
  if (currentModel && !(models || []).includes(currentModel)) {
    const opt = document.createElement("option");
    opt.value = currentModel;
    opt.textContent = `${currentModel} ${t("st.not_installed")}`;
    settingPostProcessModel.appendChild(opt);
  }
  settingPostProcessModel.value = currentModel;
}

async function populateInputDeviceSelect() {
  const currentDevice = currentConfig.input_device || "";
  settingInputDevice.innerHTML = "";
  const defaultOpt = document.createElement("option");
  defaultOpt.value = "";
  defaultOpt.textContent = t("st.input_default");
  settingInputDevice.appendChild(defaultOpt);
  try {
    const resp = await fetch(`${API_URL}/audio-devices`);
    const data = await resp.json();
    (data.devices || []).forEach((name) => {
      const opt = document.createElement("option");
      opt.value = name;
      opt.textContent = name;
      settingInputDevice.appendChild(opt);
    });
    if (currentDevice && !(data.devices || []).includes(currentDevice)) {
      const opt = document.createElement("option");
      opt.value = currentDevice;
      opt.textContent = currentDevice;
      settingInputDevice.appendChild(opt);
    }
    // Audio système indisponible : on grise les options concernées
    const loopback = Boolean(data.loopback_available);
    [...settingCaptureSource.options].forEach((opt) => {
      if (opt.value !== "mic") opt.disabled = !loopback;
    });
    captureSourceHint.textContent = loopback ? t("st.capture_hint") : t("st.capture_unavailable");
  } catch (err) {
    console.error("[settings] audio devices failed:", err);
  }
  settingInputDevice.value = currentDevice;
  if (settingInputDevice.value !== currentDevice) settingInputDevice.value = "";
}

// large-v3-turbo est distillé sans données de traduction : task=translate
// renvoie le texte dans la langue d'origine — on prévient l'utilisateur.
function updateTaskTurboWarning() {
  const broken = settingTask.value === "translate" && settingModel.value === "large-v3-turbo";
  taskTurboWarning.classList.toggle("hidden", !broken);
}

settingTask.addEventListener("change", updateTaskTurboWarning);
settingModel.addEventListener("change", updateTaskTurboWarning);

function updateEngineBlocks() {
  const isCli = settingSummaryEngine.value === "cli";
  summaryOllamaBlock.classList.toggle("hidden", isCli);
  summaryCliBlock.classList.toggle("hidden", !isCli);
}

settingSummaryEngine.addEventListener("change", updateEngineBlocks);

function updatePostProcessBlock() {
  postProcessBlock.classList.toggle("hidden", !settingPostProcess.checked);
}

settingPostProcess.addEventListener("change", updatePostProcessBlock);

function populateSettingsForm() {
  settingUiLanguage.value  = currentConfig.ui_language  || "fr";
  settingModel.value       = currentConfig.model        || "base";
  settingDevice.value      = currentConfig.device       || "auto";
  settingCaptureSource.value = currentConfig.capture_source || "mic";
  settingLanguage.value    = currentConfig.language     || "auto";
  settingTask.value        = currentConfig.task         || "transcribe";
  settingOutputMode.value  = currentConfig.output_mode  || "insert";
  settingHotkey.value      = pynputToDisplay(currentConfig.hotkey || "");
  settingHotkeyMode.value  = currentConfig.hotkey_mode  || "toggle";
  settingExtraPrompt.value = currentConfig.extra_prompt || "";
  settingHfToken.value     = currentConfig.hf_token     || "";
  settingPostProcess.checked = Boolean(currentConfig.post_process_enabled);
  settingPostProcessPrompt.value = currentConfig.post_process_prompt || "";
  settingSummaryEngine.value = currentConfig.summary_engine || "ollama";
  settingSummaryCli.value    = currentConfig.summary_cli_command || "";
  settingOllamaUrl.value     = currentConfig.ollama_url || "";
  updateEngineBlocks();
  updatePostProcessBlock();
  updateTaskTurboWarning();
  editingTemplates = JSON.parse(JSON.stringify(currentConfig.report_templates || []));
  renderTemplateEditor(editingTemplates[0]?.id);
  populateSummaryModelSelect();
  populatePostProcessModelSelect();
  populateInputDeviceSelect();
  pendingHotkey = null;
}

btnSettingsCancel.addEventListener("click", populateSettingsForm);

// ── Réinitialisation des paramètres ───────────────────────────────────────
let awaitingReset = false;
let awaitingSave = false;

btnSettingsReset.addEventListener("click", async () => {
  const ok = await confirmDialog(t("st.reset_confirm"));
  if (!ok) return;
  awaitingReset = true;
  send({ type: "reset_config" });
});

btnSettingsSave.addEventListener("click", () => {
  const newConfig = {
    ui_language:  settingUiLanguage.value,
    model:        settingModel.value,
    device:       settingDevice.value,
    input_device: settingInputDevice.value,
    capture_source: settingCaptureSource.value,
    language:     settingLanguage.value,
    task:         settingTask.value,
    output_mode:  settingOutputMode.value,
    hotkey:       pendingHotkey || currentConfig.hotkey,
    hotkey_mode:  settingHotkeyMode.value,
    extra_prompt: settingExtraPrompt.value.trim(),
    hf_token:     settingHfToken.value.trim(),
    post_process_enabled: settingPostProcess.checked,
    post_process_model:   settingPostProcessModel.value,
    post_process_prompt:  settingPostProcessPrompt.value.trim(),
    summary_engine: settingSummaryEngine.value,
    summary_model: settingSummaryModel.value,
    summary_cli_command: settingSummaryCli.value.trim(),
    // Vide → retour à l'instance Ollama locale par défaut
    ollama_url: settingOllamaUrl.value.trim().replace(/\/+$/, "") || "http://127.0.0.1:11434",
    report_templates: editingTemplates
      .filter((t) => t.name.trim())
      .map((t) => ({ id: t.id, name: t.name.trim(), prompt: t.prompt })),
  };
  awaitingSave = true;
  send({ type: "update_config", data: newConfig });
  pendingHotkey = null;
  btnSettingsSave.textContent = t("st.saved");
  setTimeout(() => (btnSettingsSave.textContent = t("st.save")), 1500);
});

// Afficher / masquer le token Hugging Face
const btnToggleHfToken = document.getElementById("btn-toggle-hf-token");
const hfEyeOpen   = document.getElementById("hf-eye-open");
const hfEyeClosed = document.getElementById("hf-eye-closed");

btnToggleHfToken.addEventListener("click", () => {
  const reveal = settingHfToken.type === "password";
  settingHfToken.type = reveal ? "text" : "password";
  hfEyeOpen.classList.toggle("hidden", reveal);
  hfEyeClosed.classList.toggle("hidden", !reveal);
});

hfTokenHelpLink.addEventListener("click", (e) => {
  e.preventDefault();
  if (window.meetmark) {
    window.meetmark.openExternal("https://huggingface.co/settings/tokens");
  }
});

// Hotkey capture in settings
settingHotkey.addEventListener("focus", () => {
  hotkeyHint.textContent = t("st.hotkey_hint_active");
  hotkeyHint.classList.replace("text-haze", "text-lav");
});

settingHotkey.addEventListener("blur", () => {
  hotkeyHint.textContent = t("st.hotkey_hint");
  hotkeyHint.classList.replace("text-lav", "text-haze");
});

settingHotkey.addEventListener("keydown", (e) => {
  e.preventDefault();
  const parts = [];
  if (e.ctrlKey)  parts.push("<ctrl>");
  if (e.shiftKey) parts.push("<shift>");
  if (e.altKey)   parts.push("<alt>");
  if (e.metaKey)  parts.push("<cmd>");

  const key = e.key;
  if (!["Control", "Shift", "Alt", "Meta"].includes(key)) {
    parts.push(key.toLowerCase());
  }

  if (parts.length > 1) {
    pendingHotkey = parts.join("+");
    settingHotkey.value = pynputToDisplay(pendingHotkey);
  }
});

// ── Quitter l'application ─────────────────────────────────────────────────
document.getElementById("btn-quit-app").addEventListener("click", () => {
  if (window.meetmark) window.meetmark.send("app-quit");
});

// ── Boot ──────────────────────────────────────────────────────────────────
applyI18n("fr");
connect();
loadLiveHistory();
