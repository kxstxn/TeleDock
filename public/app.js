"use strict";

/* ============================== helpers ============================== */

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

const MASK_PREFIX = "\u2022\u2022\u2022\u2022";
const MAX_LOGS = 2500;
const POLL_MS = 8000;

const state = {
  bots: [],
  system: {},
  selectedId: null,
  filter: "",
  es: null,
  logs: [],
  lastSeq: 0,
  editing: null,
  tokenUsername: "",
  deleteArmed: false,
  connected: false,
  templates: [],
  builderBlocks: [],
  builderDefaults: null,
  builderConfig: null,
  builderEditing: null,
  builderMetaLoaded: false,
  builderPreviewTimer: null,
  builderPreviewSeq: 0,
  editorIcon: "\u25c8",
};

function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function fmtTime(ts) {
  const d = new Date(ts || Date.now());
  return d.toTimeString().slice(0, 8);
}

function basename(path) {
  if (!path) return "";
  const parts = String(path).split(/[\\/]/);
  return parts[parts.length - 1] || path;
}

const ICON_PRESETS = [
  "◈", "◆", "●", "▲", "■", "◇", "○", "△", "□",
  "✦", "✧", "✚", "✳", "☰", "⌁", "⬢", "⬡", "⌘",
];

function isImageIcon(icon) {
  return typeof icon === "string" && icon.startsWith("data:image/");
}

function iconMarkup(icon) {
  if (isImageIcon(icon)) {
    return '<img class="icon-img" src="' + esc(icon) + '" alt="">';
  }
  return esc(icon || "◈");
}

function currentBot() {
  return state.bots.find((b) => b.id === state.selectedId) || null;
}

/* ============================== templates ============================== */

async function loadTemplates() {
  try {
    const res = await api("/api/templates");
    state.templates = res.templates || [];
    rebuildTemplateOptions();
  } catch (err) {
    state.templates = [];
    $("#fTemplate").innerHTML = '<option value="">' + esc(t("templatesUnavailable")) + "</option>";
    $("#templateDesc").textContent = err.message;
  }
}

function rebuildTemplateOptions() {
  const select = $("#fTemplate");
  if (!select) return;
  const previous = select.value;
  const groups = {};
  state.templates.map(localizeTemplate).forEach((tpl) => {
    (groups[tpl.category] = groups[tpl.category] || []).push(tpl);
  });
  const html = Object.keys(groups).map((category) =>
    '<optgroup label="' + esc(category) + '">' +
      groups[category].map((tpl) =>
        '<option value="' + esc(tpl.id) + '">' + esc(tpl.label) + "</option>"
      ).join("") +
    "</optgroup>"
  ).join("");
  select.innerHTML = html || ('<option value="">' + esc(t("noTemplates")) + "</option>");
  if (previous && state.templates.some((tpl) => tpl.id === previous)) select.value = previous;
  updateTemplateDesc();
}

function updateTemplateDesc() {
  const select = $("#fTemplate");
  if (!select) return;
  const raw = state.templates.find((t) => t.id === select.value);
  const tpl = raw ? localizeTemplate(raw) : null;
  const note = $("#templateDesc");
  if (!note) return;
  if (!tpl) {
    note.textContent = "";
    return;
  }
  const requires = (tpl.requirements || "").split("\n").filter(Boolean).join(", ");
  note.textContent = tpl.description + (requires ? "\n" + t("requiresPrefix") + requires : "");
}

function statusLabel(status, exitCode) {
  if (status === "running") return t("statusRunning");
  if (status === "crashed") {
    if (exitCode === 0) return t("statusExited");
    return t("statusCrashed") + (exitCode != null ? tf("exitCodeSuffix", { code: exitCode }) : "");
  }
  if (status === "starting") return t("statusStarting");
  return t("statusIdle");
}

async function api(path, options = {}) {
  const opts = { headers: {}, ...options };
  if (opts.body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(opts.body);
  }
  const res = await fetch(path, opts);
  let data = null;
  try {
    data = await res.json();
  } catch (_) {
    data = null;
  }
  if (!res.ok) {
    const err = new Error((data && (data.error || data.message)) || "HTTP " + res.status);
    err.data = data;
    throw err;
  }
  return data;
}

function toast(message, bad) {
  const box = document.createElement("div");
  box.className = "toast" + (bad ? " bad" : "");
  box.textContent = message;
  $("#toasts").appendChild(box);
  setTimeout(() => {
    box.classList.add("out");
    setTimeout(() => box.remove(), 320);
  }, bad ? 6000 : 3000);
}

/* ============================== top bar ============================== */

function setConnected(ok) {
  state.connected = ok;
  const led = $("#netLed");
  led.className = "led " + (ok ? "ok" : "offline");
  $("#netLabel").textContent = ok ? t("connected") : t("offline");
}

function renderTopStats() {
  const running = state.bots.filter((b) => (b.runtime || {}).status === "running").length;
  $("#statRunning").textContent = String(running);
  $("#statTotal").textContent = String(state.bots.length);
  $("#runLed").className = "led " + (running > 0 ? "ok" : "");
  $("#hostLabel").textContent = "127.0.0.1:" + (state.system.port || "—");
  $("#appVersion").textContent = state.system.version || "1.0.0";
  $("#pyVersion").textContent = state.system.python || "3";
}

/* ============================== sidebar ============================== */

function renderList() {
  const list = $("#botList");
  const query = state.filter.trim().toLowerCase();
  const bots = state.bots.filter((b) => {
    if (!query) return true;
    return (b.name || "").toLowerCase().includes(query)
      || (b.username || "").toLowerCase().includes(query)
      || (b.script || "").toLowerCase().includes(query);
  });

  $("#searchCount").textContent = query ? bots.length + "/" + state.bots.length : "";

  if (!bots.length) {
    list.innerHTML = '<div class="list-empty">' +
      esc(state.bots.length ? t("noMatch") : t("noBotsAdded")) +
      "</div>";
    return;
  }

  list.innerHTML = bots.map((bot) => {
    const rt = bot.runtime || {};
    const status = rt.status || "stopped";
    const active = bot.id === state.selectedId ? " active" : "";
    const tag = status === "running" || status === "crashed"
      ? '<span class="tag-' + esc(status) + '">' + esc(statusLabel(status, rt.exitCode)) + "</span>"
      : esc(statusLabel(status, rt.exitCode));
    const sub = [bot.username, tag].filter(Boolean).join(" · ");
    return (
      '<div class="bot-row' + active + '" data-id="' + esc(bot.id) + '" title="' + esc(bot.script || "") + '">' +
        '<i class="led ' + esc(status) + '"></i>' +
        '<div class="bot-icon">' + iconMarkup(bot.icon) + "</div>" +
        '<div class="bot-info">' +
          '<div class="bot-name">' + esc(bot.name) + "</div>" +
          '<div class="bot-sub">' + sub + "</div>" +
        "</div>" +
        '<div class="row-actions">' +
          '<button type="button" data-act="start" title="' + esc(t("start")) + '">▶</button>' +
          '<button type="button" class="stop" data-act="stop" title="' + esc(t("stop")) + '">■</button>' +
        "</div>" +
      "</div>"
    );
  }).join("");
}

function selectBot(id) {
  if (id === state.selectedId) return;
  state.selectedId = id;
  closeStream();
  renderList();
  renderConsoleHead();
  syncControls();
  setEmptyState();
  if (id) connectStream();
}

/* ============================== console ============================== */

function renderConsoleHead() {
  const bot = currentBot();
  const rt = (bot && bot.runtime) || {};

  $("#cIcon").innerHTML = bot ? iconMarkup(bot.icon) : "◈";
  $("#cName").textContent = bot ? bot.name : t("noBotSelected");

  if (!bot) {
    $("#cMeta").textContent = t("selectBotHint");
  } else {
    const parts = [];
    if (bot.username) parts.push(esc(bot.username));
    parts.push('<span class="' + esc(rt.status || "stopped") + '">' + esc(statusLabel(rt.status, rt.exitCode)) + "</span>");
    if (bot.script) parts.push(esc(basename(bot.script)));
    if (rt.restarts) parts.push(esc(tf("restartsCount", { n: rt.restarts })));
    $("#cMeta").innerHTML = parts.join(" · ");
  }

  $("#termStatus").textContent = bot ? statusLabel(rt.status, rt.exitCode) : t("offline");
  $("#termStatus").className = "foot-status " + (bot ? (rt.status || "stopped") : "");
  $("#termCmd").textContent = bot ? (rt.command || bot.script || "—") : "—";
  $("#termCmd").title = $("#termCmd").textContent;
  updateCount();
}

function syncControls() {
  const bot = currentBot();
  const rt = (bot && bot.runtime) || {};
  const running = rt.status === "running";
  const has = !!bot;
  $("#btnStart").disabled = !has || running;
  $("#btnStop").disabled = !has || !running;
  $("#btnRestart").disabled = !has;
  $("#btnClean").disabled = !has;
  $("#btnEdit").disabled = !has;
}

function updateCount() {
  $("#termCount").textContent = state.logs.length + " " + t("lines");
}

/* ============================== logs / sse ============================== */

function closeStream() {
  if (state.es) {
    state.es.close();
    state.es = null;
  }
  state.logs = [];
  state.lastSeq = 0;
  $("#termBody").innerHTML = "";
  updateCount();
}

function logNode(entry) {
  const line = document.createElement("div");
  const stream = entry.stream === "err" ? "err" : entry.stream === "sys" ? "sys" : "out";
  line.className = "log-line " + stream;
  const ts = document.createElement("span");
  ts.className = "log-ts";
  ts.textContent = fmtTime(entry.ts);
  const tag = document.createElement("span");
  tag.className = "log-tag";
  tag.textContent = stream === "err" ? "ERR" : stream === "sys" ? "SYS" : "OUT";
  const msg = document.createElement("span");
  msg.className = "log-msg";
  msg.textContent = entry.text;
  line.appendChild(ts);
  line.appendChild(tag);
  line.appendChild(msg);
  return line;
}

function pruneLogNodes() {
  const body = $("#termBody");
  while (body.childElementCount > MAX_LOGS) {
    body.removeChild(body.firstElementChild);
  }
}

function appendLogLine(entry) {
  const body = $("#termBody");
  const stick = body.scrollHeight - body.scrollTop - body.clientHeight < 70;
  body.appendChild(logNode(entry));
  pruneLogNodes();
  if (stick) body.scrollTop = body.scrollHeight;
  updateCount();
  setEmptyState();
}

function renderAllLogs() {
  const body = $("#termBody");
  const frag = document.createDocumentFragment();
  state.logs.forEach((entry) => frag.appendChild(logNode(entry)));
  body.innerHTML = "";
  body.appendChild(frag);
  pruneLogNodes();
  body.scrollTop = body.scrollHeight;
  updateCount();
  setEmptyState();
}

function updateRuntimeInList(id, meta) {
  const bot = state.bots.find((b) => b.id === id);
  if (!bot) return;
  bot.runtime = Object.assign({}, bot.runtime || {}, meta);
  renderList();
  renderTopStats();
  renderConsoleHead();
  syncControls();
}

function connectStream() {
  if (!state.selectedId) return;
  if (state.es) {
    state.es.close();
    state.es = null;
  }
  const id = state.selectedId;
  const es = new EventSource("/api/bots/" + encodeURIComponent(id) + "/stream");
  state.es = es;

  es.onopen = () => setConnected(true);
  es.onerror = () => setConnected(false);

  es.addEventListener("init", (ev) => {
    if (state.selectedId !== id) return;
    const data = JSON.parse(ev.data);
    state.logs = Array.isArray(data.logs) ? data.logs : [];
    state.lastSeq = state.logs.length ? state.logs[state.logs.length - 1].seq : 0;
    renderAllLogs();
    updateRuntimeInList(id, data);
    setConnected(true);
  });

  es.addEventListener("log", (ev) => {
    if (state.selectedId !== id) return;
    const entry = JSON.parse(ev.data);
    if (entry.seq <= state.lastSeq) return;
    state.lastSeq = entry.seq;
    state.logs.push(entry);
    if (state.logs.length > MAX_LOGS) state.logs.splice(0, state.logs.length - MAX_LOGS);
    appendLogLine(entry);
  });

  es.addEventListener("status", (ev) => {
    if (state.selectedId !== id) return;
    updateRuntimeInList(id, JSON.parse(ev.data));
  });

  es.addEventListener("clear", () => {
    if (state.selectedId !== id) return;
    state.logs = [];
    state.lastSeq = 0;
    $("#termBody").innerHTML = "";
    updateCount();
    setEmptyState();
    toast(t("logsCleared"));
  });
}

/* ============================== state ============================== */

async function loadState(opts = {}) {
  try {
    const data = await api("/api/state");
    state.bots = data.bots || [];
    state.system = data.system || {};
    setConnected(true);

    if (state.selectedId && !state.bots.some((b) => b.id === state.selectedId)) {
      state.selectedId = null;
      closeStream();
    }
    if (!state.selectedId && state.bots.length) {
      state.selectedId = state.bots[0].id;
      closeStream();
    }

    renderList();
    renderTopStats();
    renderConsoleHead();
    syncControls();
    setEmptyState();
    if (state.selectedId && !state.es) connectStream();
  } catch (err) {
    setConnected(false);
    if (!opts.quiet) toast(t("serverUnreachable") + err.message, true);
  }
}

function setEmptyState() {
  const empty = $("#termEmpty");
  const hasLogs = state.logs.length > 0;
  empty.hidden = hasLogs;
  if (hasLogs) return;
  const bot = currentBot();
  $("#emptyTitle").textContent = bot ? t("emptyIdleTitle") : t("emptyNoneTitle");
  $("#emptyHint").textContent = bot ? t("emptyIdleHint") : t("emptyNoneHint");
  $("#btnAddEmpty").hidden = !!bot;
}

/* ============================== actions ============================== */

async function botAction(id, action) {
  try {
    const res = await api("/api/bots/" + encodeURIComponent(id) + "/" + action, { method: "POST" });
    if (res && res.message) toast(res.message);
  } catch (err) {
    toast(err.message, true);
  }
  await loadState({ quiet: true });
}

/* ============================== editor ============================== */

function addEnvRow(key, value) {
  const row = document.createElement("div");
  row.className = "env-row";

  const k = document.createElement("input");
  k.type = "text";
  k.className = "env-key";
  k.placeholder = t("envKeyPlaceholder");
  k.value = key || "";
  k.spellcheck = false;

  const eq = document.createElement("span");
  eq.className = "eq";
  eq.textContent = "=";

  const v = document.createElement("input");
  v.type = "text";
  v.className = "env-val";
  v.placeholder = t("envValuePlaceholder");
  v.value = value || "";
  v.spellcheck = false;

  const del = document.createElement("button");
  del.type = "button";
  del.className = "env-del";
  del.textContent = "×";
  del.title = t("removeVar");
  del.addEventListener("click", () => row.remove());

  row.appendChild(k);
  row.appendChild(eq);
  row.appendChild(v);
  row.appendChild(del);
  $("#envList").appendChild(row);
}

function note(el, text, cls) {
  el.textContent = text || "";
  el.className = "field-note" + (cls ? " " + cls : "");
}

function tokenNote(text, cls) {
  note($("#tokenNote"), text, cls);
}

function starterNote(text, cls) {
  note($("#starterNote"), text, cls);
}

function buildIconPresets() {
  const box = $("#iconPresets");
  if (!box || box.childElementCount) return;
  box.innerHTML = ICON_PRESETS.map((icon) =>
    '<button type="button" class="icon-choice" data-icon="' + esc(icon) + '">' + esc(icon) + "</button>"
  ).join("");
}

function currentEditorIcon() {
  return state.editorIcon || "\u25c8";
}

function refreshIconPreview() {
  const icon = currentEditorIcon();
  $("#iconPreview").innerHTML = iconMarkup(icon);
  $$("#iconPresets .icon-choice").forEach((btn) => {
    btn.classList.toggle(
      "active",
      !isImageIcon(icon) && btn.getAttribute("data-icon") === icon
    );
  });
}

function setEditorIcon(icon) {
  const value = icon || "\u25c8";
  state.editorIcon = value;
  if (isImageIcon(value)) {
    note($("#iconNote"), t("iconImageReady"), "ok");
  } else {
    note($("#iconNote"), "");
  }
  refreshIconPreview();
}

function loadIconImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

async function readIconFile(file) {
  if (!file) return;
  if (!file.type || !file.type.startsWith("image/")) {
    note($("#iconNote"), t("iconBadType"), "bad");
    return;
  }
  if (file.size > 4 * 1024 * 1024) {
    note($("#iconNote"), t("iconTooLarge"), "bad");
    return;
  }
  note($("#iconNote"), t("iconProcessing"), "busy");
  const url = URL.createObjectURL(file);
  try {
    const img = await loadIconImage(url);
    if (!img.naturalWidth || !img.naturalHeight) throw new Error("empty image");
    const size = 64;
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d");
    const scale = Math.max(size / img.naturalWidth, size / img.naturalHeight);
    const w = img.naturalWidth * scale;
    const h = img.naturalHeight * scale;
    ctx.drawImage(img, (size - w) / 2, (size - h) / 2, w, h);
    const data = canvas.toDataURL("image/png");
    if (data.length > 90000) throw new Error("icon too large");
    state.editorIcon = data;
    refreshIconPreview();
    note($("#iconNote"), t("iconImageReady"), "ok");
  } catch (_) {
    note($("#iconNote"), t("iconReadFailed"), "bad");
  } finally {
    URL.revokeObjectURL(url);
  }
}

function resetDeleteBtn() {
  const btn = $("#btnDelete");
  if (!btn) return;
  btn.textContent = t("deleteBot");
  btn.classList.remove("armed");
  state.deleteArmed = false;
}

function openEditor(bot) {
  state.editing = bot || null;
  state.tokenUsername = "";
  resetDeleteBtn();

  $("#modalTitle").textContent = bot ? t("modalEdit") : t("modalNew");
  $("#fName").value = bot ? bot.name || "" : "";
  buildIconPresets();
  setEditorIcon(bot ? bot.icon || "◈" : "◈");
  $("#fScript").value = bot ? bot.script || "" : "";
  $("#fCwd").value = bot ? bot.cwd || "" : "";
  $("#fPython").value = bot ? bot.python || "" : "";
  $("#fToken").value = bot ? ((bot.env || {}).BOT_TOKEN || "") : "";
  $("#fAutostart").checked = !!(bot && bot.autostart);
  $("#fAutoRestart").checked = !!(bot && bot.autoRestart);
  $("#fCreateDir").checked = false;
  $("#btnEditBuilder").hidden = !(bot && bot.builder);

  $("#envList").innerHTML = "";
  const env = (bot && bot.env) || {};
  Object.keys(env).forEach((key) => {
    if (key === "BOT_TOKEN") return;
    addEnvRow(key, env[key]);
  });

  tokenNote("");
  starterNote("");
  updateTemplateDesc();
  $("#btnDelete").hidden = !bot;
  $("#overlay").hidden = false;
  setTimeout(() => $("#fName").focus(), 40);
}

function closeEditor() {
  $("#overlay").hidden = true;
  state.editing = null;
  resetDeleteBtn();
}

function collectForm() {
  const env = {};
  const token = $("#fToken").value.trim();
  if (token) env.BOT_TOKEN = token;
  $$("#envList .env-row").forEach((row) => {
    const key = row.querySelector(".env-key").value.trim();
    const value = row.querySelector(".env-val").value;
    if (key) env[key] = value;
  });
  return {
    name: $("#fName").value.trim(),
    icon: currentEditorIcon(),
    script: $("#fScript").value.trim(),
    cwd: $("#fCwd").value.trim(),
    python: $("#fPython").value.trim(),
    env,
    autostart: $("#fAutostart").checked,
    autoRestart: $("#fAutoRestart").checked,
    username: state.tokenUsername || (state.editing && state.editing.username) || "",
  };
}

async function saveBot(ev) {
  ev.preventDefault();
  const body = collectForm();
  if (!body.name) { toast(t("nameRequired"), true); $("#fName").focus(); return; }
  if (!body.script) { toast(t("scriptRequired"), true); $("#fScript").focus(); return; }

  const btn = $("#btnSave");
  btn.disabled = true;
  btn.textContent = t("saving");
  try {
    let saved;
    if (state.editing) {
      const res = await api("/api/bots/" + encodeURIComponent(state.editing.id), { method: "PUT", body });
      saved = res.bot;
      toast(t("botUpdated"));
    } else {
      const res = await api("/api/bots", { method: "POST", body });
      saved = res.bot;
      toast(tf("botAdded", { name: saved.name }));
    }
    closeEditor();
    if (saved) {
      state.selectedId = saved.id;
      closeStream();
    }
    await loadState();
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = t("saveBot");
  }
}

async function deleteBot() {
  if (!state.editing) return;
  const btn = $("#btnDelete");
  if (!state.deleteArmed) {
    state.deleteArmed = true;
    btn.textContent = t("confirmDelete");
    btn.classList.add("armed");
    setTimeout(() => {
      if (state.deleteArmed) resetDeleteBtn();
    }, 4000);
    return;
  }
  const id = state.editing.id;
  const name = state.editing.name;
  try {
    await api("/api/bots/" + encodeURIComponent(id), { method: "DELETE" });
    closeEditor();
    toast(tf("botDeleted", { name }), true);
    if (state.selectedId === id) {
      state.selectedId = null;
      closeStream();
    }
    await loadState();
  } catch (err) {
    toast(err.message, true);
  }
}

async function checkToken() {
  const btn = $("#btnCheckToken");
  const token = $("#fToken").value.trim();
  if (!token) {
    tokenNote(t("pasteTokenFirst"), "bad");
    return;
  }
  btn.disabled = true;
  tokenNote(t("contactingTelegram"), "busy");
  try {
    const body = { token };
    if (state.editing) body.id = state.editing.id;
    const res = await api("/api/check-token", { method: "POST", body });
    state.tokenUsername = res.username || "";
    const label = [res.username, res.name].filter(Boolean).join(" · ");
    tokenNote(t("verifiedPrefix") + (label || t("validToken")), "ok");
  } catch (err) {
    state.tokenUsername = "";
    tokenNote(t("checkFailedPrefix") + err.message, "bad");
  } finally {
    btn.disabled = false;
  }
}

async function detectVenv() {
  const btn = $("#btnDetectVenv");
  const cwd = $("#fCwd").value.trim() || dirnameOf($("#fScript").value.trim());
  if (!cwd) {
    starterNote(t("setCwdFirst"), "bad");
    return;
  }
  btn.disabled = true;
  starterNote(t("scanningVenv"), "busy");
  try {
    const res = await api("/api/detect-venv", { method: "POST", body: { cwd } });
    $("#fPython").value = res.python;
    if (!$("#fCwd").value.trim()) $("#fCwd").value = cwd;
    starterNote(t("foundPrefix") + res.python, "ok");
  } catch (err) {
    starterNote(err.message, "bad");
  } finally {
    btn.disabled = false;
  }
}

function dirnameOf(path) {
  if (!path) return "";
  const idx = Math.max(path.lastIndexOf("/"), path.lastIndexOf("\\"));
  return idx > 0 ? path.slice(0, idx) : "";
}

async function pickInto(kind, targetId, btn) {
  const old = btn.textContent;
  btn.disabled = true;
  btn.textContent = "...";
  try {
    const res = await api("/api/pick", { method: "POST", body: { kind } });
    if (res.path) $(targetId).value = res.path;
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = old;
  }
}

async function openFolder() {
  const path = $("#fCwd").value.trim() || dirnameOf($("#fScript").value.trim());
  if (!path) {
    starterNote(t("somethingToOpen"), "bad");
    return;
  }
  try {
    await api("/api/open-folder", { method: "POST", body: { path } });
  } catch (err) {
    toast(err.message, true);
  }
}

async function scaffold(install) {
  const btn = install ? $("#btnScaffoldInstall") : $("#btnScaffold");
  const cwd = $("#fCwd").value.trim() || dirnameOf($("#fScript").value.trim());
  const template = $("#fTemplate").value;
  if (!cwd) {
    starterNote(t("setCwdFirst"), "bad");
    return;
  }
  if (!template) {
    starterNote(t("pickTemplateFirst"), "bad");
    return;
  }
  const old = btn.textContent;
  btn.disabled = true;
  btn.textContent = "...";
  starterNote(t("writingStarter"), "busy");
  try {
    const res = await api("/api/scaffold", {
      method: "POST",
      body: {
        cwd,
        template,
        name: $("#fName").value.trim(),
        createDir: $("#fCreateDir").checked,
      },
    });
    $("#fCwd").value = cwd;
    $("#fScript").value = res.script;
    starterNote(t("createdFiles"), "ok");
    toast(t("starterGenerated"));
    if (install) await installRequirements();
  } catch (err) {
    starterNote(err.message, "bad");
  } finally {
    btn.disabled = false;
    btn.textContent = old;
  }
}

async function installRequirements() {
  const btn = $("#btnInstallReqs");
  const cwd = $("#fCwd").value.trim() || dirnameOf($("#fScript").value.trim());
  const python = $("#fPython").value.trim();
  if (!cwd) {
    starterNote(t("setCwdFirst"), "bad");
    return;
  }
  btn.disabled = true;
  starterNote(t("pipRunning"), "busy");
  try {
    const res = await api("/api/install-requirements", { method: "POST", body: { cwd, python } });
    starterNote(t("pipCompleted") + (res.output || ""), "ok");
    toast(t("requirementsInstalled"));
  } catch (err) {
    const out = (err.data && err.data.output) || err.message;
    starterNote(t("pipFailed") + out, "bad");
    toast(t("pipFailedToast"), true);
  } finally {
    btn.disabled = false;
  }
}

/* ============================== bot builder ============================== */

async function ensureBuilderMeta() {
  if (state.builderMetaLoaded) return;
  const res = await api("/api/blocks");
  state.builderBlocks = res.blocks || [];
  state.builderDefaults = res.defaults || {};
  state.builderMetaLoaded = true;
}

function builderField(blockId, fieldKey) {
  const block = state.builderBlocks.find((b) => b.id === blockId);
  if (!block) return null;
  return block.fields.find((f) => f.key === fieldKey) || null;
}

function builderNote(text, bad) {
  const el = $("#builderNote");
  el.textContent = text || "";
  el.className = "builder-note" + (bad ? " bad" : "");
}

function builderControl(block, field) {
  const value = (state.builderConfig[block.id] || {})[field.key];
  const attrs = 'data-b="' + esc(block.id) + '" data-f="' + esc(field.key) + '"';
  const ph = field.placeholder ? ' placeholder="' + esc(field.placeholder) + '"' : "";

  if (field.type === "rows") {
    const rows = Array.isArray(value) ? value : [];
    const columns = field.columns || [];
    const max = field.max || 50;
    const min = field.min || 0;
    const body = rows.map((row, index) =>
      '<div class="row-line">' +
        columns.map((col) =>
          '<input type="text" ' + attrs +
            ' data-i="' + index + '" data-c="' + esc(col.key) + '"' +
            ' value="' + esc(row[col.key] || "") + '"' +
            ' placeholder="' + esc(col.placeholder || col.label) + '">'
        ).join("") +
        '<button type="button" class="row-del" data-delrow="' + esc(block.id) + "." + esc(field.key) +
          '" data-i="' + index + '" title="' + esc(t("removeRow")) + '">×</button>' +
      "</div>"
    ).join("");
    return '<div class="row-list">' + body + "</div>" +
      '<button type="button" class="btn ghost small block-add-row" data-addrow="' +
        esc(block.id) + "." + esc(field.key) + '"' +
        (rows.length >= max ? " disabled" : "") + ">" + esc(t("addRow")) + "</button>";
  }

  if (field.type === "textarea") {
    return '<textarea ' + attrs + ' rows="3"' + ph + ">" + esc(value || "") + "</textarea>";
  }
  return '<input type="text" ' + attrs + ' value="' + esc(value || "") + '"' + ph + ">";
}

function renderBuilderBlocks() {
  const box = $("#builderBlocks");
  box.innerHTML = state.builderBlocks.map(localizeBlock).map((block) => {
    const cfg = state.builderConfig[block.id] || {};
    const enabled = block.required ? true : !!cfg.enabled;
    const toggle = block.required ? "" :
      '<label class="flag block-toggle">' +
        '<input type="checkbox" data-b="' + esc(block.id) + '" data-f="enabled"' +
          (enabled ? " checked" : "") + ">" +
        '<span class="switch"></span></label>';
    const fields = block.fields
      .filter((f) => f.type !== "checkbox" || f.key !== "enabled")
      .map((field) => {
        if (field.type === "checkbox") {
          return '<label class="flag block-check">' +
            '<input type="checkbox" data-b="' + esc(block.id) + '" data-f="' + esc(field.key) + '"' +
              (cfg[field.key] ? " checked" : "") + ">" +
            '<span class="switch"></span>' + esc(field.label) + "</label>";
        }
        return '<label class="field block-field">' +
          '<span class="label">' + esc(field.label) + "</span>" +
          builderControl(block, field) +
        "</label>";
      }).join("");
    return '<div class="block-card' + (enabled ? "" : " off") + '" data-block="' + esc(block.id) + '">' +
      '<div class="block-head">' + toggle +
        '<span class="block-title">' + esc(block.label) + "</span>" +
        '<span class="block-cat">' + esc(block.category) + "</span>" +
      "</div>" +
      '<div class="block-desc">' + esc(block.description) + "</div>" +
      '<div class="block-fields">' + fields + "</div>" +
    "</div>";
  }).join("");
}

function builderSaveRow(blockId, fieldKey, index, column, value) {
  const rows = (state.builderConfig[blockId] || {})[fieldKey];
  if (!Array.isArray(rows) || !rows[index]) return;
  rows[index][column] = value;
}

function builderAddRow(blockId, fieldKey) {
  const field = builderField(blockId, fieldKey);
  const rows = (state.builderConfig[blockId] || {})[fieldKey];
  if (!field || !Array.isArray(rows)) return;
  if (rows.length >= (field.max || 50)) return;
  const row = {};
  (field.columns || []).forEach((col) => { row[col.key] = ""; });
  rows.push(row);
  renderBuilderBlocks();
  schedulePreview();
}

function builderDeleteRow(blockId, fieldKey, index) {
  const field = builderField(blockId, fieldKey);
  const rows = (state.builderConfig[blockId] || {})[fieldKey];
  if (!field || !Array.isArray(rows)) return;
  if (rows.length <= (field.min || 0)) {
    builderNote(tf("minRows", { n: field.min || 0 }), true);
    return;
  }
  rows.splice(index, 1);
  renderBuilderBlocks();
  schedulePreview();
}

function schedulePreview() {
  builderNote(t("previewUpdating"));
  clearTimeout(state.builderPreviewTimer);
  state.builderPreviewTimer = setTimeout(refreshPreview, 350);
}

async function refreshPreview() {
  if ($("#builderOverlay").hidden) return;
  const seq = ++state.builderPreviewSeq;
  try {
    const res = await api("/api/builder/preview", {
      method: "POST",
      body: { config: state.builderConfig, name: $("#bName").value.trim() },
    });
    if (seq !== state.builderPreviewSeq) return;
    $("#builderCode").textContent = res.code || "";
    $("#builderCode").scrollTop = 0;
    const warnings = res.warnings || [];
    builderNote(warnings.length ? warnings.join("\n") : t("previewUpdates"));
  } catch (err) {
    if (seq !== state.builderPreviewSeq) return;
    builderNote(err.message, true);
  }
}

async function openBuilder(bot) {
  try {
    await ensureBuilderMeta();
  } catch (err) {
    toast(t("builderUnavailable") + err.message, true);
    return;
  }
  const cfg = JSON.parse(JSON.stringify(state.builderDefaults || {}));
  if (bot && bot.builder && bot.builder.config) {
    Object.keys(bot.builder.config).forEach((id) => {
      if (cfg[id]) Object.assign(cfg[id], bot.builder.config[id]);
    });
  }
  state.builderConfig = cfg;
  state.builderEditing = bot || null;

  $("#builderTitle").textContent = bot ? t("builderEditTitle") : t("builderTitle");
  $("#bName").value = bot ? bot.name || "" : $("#fName").value.trim();
  $("#bCwd").value = bot ? bot.cwd || "" : ($("#fCwd").value.trim() || dirnameOf($("#fScript").value.trim()));
  $("#bPython").value = bot ? bot.python || "" : $("#fPython").value.trim();
  $("#bToken").value = "";
  $("#bToken").placeholder = bot ? t("tokenKeepHint") : "123456:ABC-DEF...";
  $("#bAutostart").checked = !!(bot && bot.autostart);
  $("#bAutoRestart").checked = !!(bot && bot.autoRestart);
  $("#bCreateDir").checked = false;

  $("#overlay").hidden = true;
  $("#builderOverlay").hidden = false;
  renderBuilderBlocks();
  refreshPreview();
}

function closeBuilder(returnToEditor) {
  $("#builderOverlay").hidden = true;
  clearTimeout(state.builderPreviewTimer);
  state.builderEditing = null;
  if (returnToEditor) $("#overlay").hidden = false;
}

async function builderGenerate(install) {
  const name = $("#bName").value.trim();
  const cwd = $("#bCwd").value.trim();
  if (!name) {
    builderNote(t("giveName"), true);
    $("#bName").focus();
    return;
  }
  if (!cwd) {
    builderNote(t("chooseFolder"), true);
    $("#bCwd").focus();
    return;
  }
  const btn = install ? $("#btnBuilderInstall") : $("#btnBuilderGenerate");
  const old = btn.textContent;
  btn.disabled = true;
  btn.textContent = install ? t("builderInstalling") : t("builderGenerating");
  builderNote(install ? t("writingAndPip") : t("writingBot"));

  const body = {
    name,
    cwd,
    python: $("#bPython").value.trim(),
    createDir: $("#bCreateDir").checked,
    install,
    autostart: $("#bAutostart").checked,
    autoRestart: $("#bAutoRestart").checked,
    config: state.builderConfig,
  };
  const token = $("#bToken").value.trim();
  if (token && !token.startsWith(MASK_PREFIX)) body.env = { BOT_TOKEN: token };
  const editing = state.builderEditing;
  if (editing) body.id = editing.id;

  try {
    const res = await api("/api/builder/scaffold", { method: "POST", body });
    state.selectedId = res.bot.id;
    closeStream();
    await loadState();
    closeBuilder(false);
    const bot = state.bots.find((b) => b.id === res.bot.id);
    if (res.installed === false) {
      toast(t("pipFailedEditor"), true);
    } else if (editing) {
      toast(t("botUpdated"));
    } else {
      toast(install ? t("botCreatedInstalled") : t("botCreated"));
    }
    if (bot) openEditor(bot);
  } catch (err) {
    builderNote(err.message, true);
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = old;
  }
}



/* ============================== wiring ============================== */

function wire() {
  let exitArmed = false;
  let exitTimer = null;

  $("#btnLang").addEventListener("click", () => {
    setLang(getLang() === "ru" ? "en" : "ru");
  });

  $("#btnExit").addEventListener("click", async () => {
    const btn = $("#btnExit");
    if (!exitArmed) {
      exitArmed = true;
      btn.textContent = t("exitConfirm");
      btn.classList.add("armed");
      exitTimer = setTimeout(() => {
        exitArmed = false;
        btn.textContent = t("exit");
        btn.classList.remove("armed");
      }, 3000);
      return;
    }
    clearTimeout(exitTimer);
    btn.disabled = true;
    btn.textContent = t("exitStopping");
    try {
      await api("/api/shutdown", { method: "POST" });
    } catch (_) {
      // server may already be gone
    }
    setConnected(false);
    document.body.classList.add("dead");
  });

  $("#btnAdd").addEventListener("click", () => openEditor(null));
  $("#btnAddEmpty").addEventListener("click", () => openEditor(null));
  $("#btnEdit").addEventListener("click", () => {
    const bot = currentBot();
    if (bot) openEditor(bot);
  });
  $("#modalClose").addEventListener("click", closeEditor);
  $("#btnCancel").addEventListener("click", closeEditor);
  $("#overlay").addEventListener("click", (ev) => {
    if (ev.target === $("#overlay")) closeEditor();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key !== "Escape") return;
    if (!$("#builderOverlay").hidden) closeBuilder(true);
    else if (!$("#overlay").hidden) closeEditor();
  });

  $("#botForm").addEventListener("submit", saveBot);
  $("#btnDelete").addEventListener("click", deleteBot);
  $("#btnCheckToken").addEventListener("click", checkToken);
  $("#fToken").addEventListener("input", () => {
    state.tokenUsername = "";
    tokenNote("");
  });
  $("#btnDetectVenv").addEventListener("click", detectVenv);
  $("#btnOpenFolder").addEventListener("click", openFolder);
  $("#btnScaffold").addEventListener("click", () => scaffold(false));
  $("#btnScaffoldInstall").addEventListener("click", () => scaffold(true));
  $("#btnInstallReqs").addEventListener("click", installRequirements);
  $("#fTemplate").addEventListener("change", updateTemplateDesc);
  $("#btnOpenBuilder").addEventListener("click", () => openBuilder(null));
  $("#btnEditBuilder").addEventListener("click", () => {
    if (state.editing) openBuilder(state.editing);
  });
  $("#btnAddEnv").addEventListener("click", () => addEnvRow("", ""));

  $("#iconPreview").addEventListener("click", () => $("#iconFile").click());
  $("#btnIconUpload").addEventListener("click", () => $("#iconFile").click());
  $("#iconFile").addEventListener("change", async (ev) => {
    const file = ev.target.files && ev.target.files[0];
    ev.target.value = "";
    await readIconFile(file);
  });
  $("#btnIconReset").addEventListener("click", () => setEditorIcon("◈"));
  $("#iconPresets").addEventListener("click", (ev) => {
    const btn = ev.target.closest(".icon-choice");
    if (btn) setEditorIcon(btn.getAttribute("data-icon"));
  });

  $("#builderClose").addEventListener("click", () => closeBuilder(true));
  $("#btnBuilderCancel").addEventListener("click", () => closeBuilder(true));
  $("#builderOverlay").addEventListener("click", (ev) => {
    if (ev.target === $("#builderOverlay")) closeBuilder(true);
  });
  $("#bName").addEventListener("input", schedulePreview);
  $("#btnBuilderPick").addEventListener("click", async () => {
    const btn = $("#btnBuilderPick");
    const old = btn.textContent;
    btn.disabled = true;
    btn.textContent = "...";
    try {
      const res = await api("/api/pick", { method: "POST", body: { kind: "dir" } });
      if (res.path) {
        $("#bCwd").value = res.path;
        if (!$("#bName").value.trim()) $("#bName").value = basename(res.path);
      }
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = old;
    }
  });
  $("#btnBuilderGenerate").addEventListener("click", () => builderGenerate(false));
  $("#btnBuilderInstall").addEventListener("click", () => builderGenerate(true));

  $("#builderBlocks").addEventListener("input", (ev) => {
    const el = ev.target;
    if (el.type === "checkbox") return;
    const blockId = el.getAttribute("data-b");
    const fieldKey = el.getAttribute("data-f");
    if (!blockId || !fieldKey || !state.builderConfig || !state.builderConfig[blockId]) return;
    const index = el.getAttribute("data-i");
    const column = el.getAttribute("data-c");
    if (index !== null && column) {
      builderSaveRow(blockId, fieldKey, Number(index), column, el.value);
    } else {
      state.builderConfig[blockId][fieldKey] = el.value;
    }
    schedulePreview();
  });

  $("#builderBlocks").addEventListener("change", (ev) => {
    const el = ev.target;
    if (el.type !== "checkbox") return;
    const blockId = el.getAttribute("data-b");
    const fieldKey = el.getAttribute("data-f");
    if (!blockId || !fieldKey || !state.builderConfig || !state.builderConfig[blockId]) return;
    state.builderConfig[blockId][fieldKey] = el.checked;
    if (fieldKey === "enabled") {
      const card = el.closest(".block-card");
      if (card) card.classList.toggle("off", !el.checked);
    }
    schedulePreview();
  });

  $("#builderBlocks").addEventListener("click", (ev) => {
    const addBtn = ev.target.closest("[data-addrow]");
    if (addBtn) {
      const parts = addBtn.getAttribute("data-addrow").split(".");
      builderAddRow(parts[0], parts[1]);
      return;
    }
    const delBtn = ev.target.closest("[data-delrow]");
    if (delBtn) {
      const parts = delBtn.getAttribute("data-delrow").split(".");
      builderDeleteRow(parts[0], parts[1], Number(delBtn.getAttribute("data-i")));
    }
  });

  $$("[data-pick]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const kind = btn.getAttribute("data-pick");
      const target = "#" + btn.getAttribute("data-target");
      pickInto(kind, target, btn);
    });
  });

  $("#btnStart").addEventListener("click", () => {
    if (state.selectedId) botAction(state.selectedId, "start");
  });
  $("#btnStop").addEventListener("click", () => {
    if (state.selectedId) botAction(state.selectedId, "stop");
  });
  $("#btnRestart").addEventListener("click", () => {
    if (state.selectedId) botAction(state.selectedId, "restart");
  });
  $("#btnClean").addEventListener("click", () => {
    if (state.selectedId) botAction(state.selectedId, "clean-logs");
  });

  $("#botList").addEventListener("click", (ev) => {
    const row = ev.target.closest(".bot-row");
    if (!row) return;
    const actBtn = ev.target.closest("button[data-act]");
    if (actBtn) {
      ev.stopPropagation();
      botAction(row.getAttribute("data-id"), actBtn.getAttribute("data-act"));
      return;
    }
    selectBot(row.getAttribute("data-id"));
  });

  $("#search").addEventListener("input", (ev) => {
    state.filter = ev.target.value;
    renderList();
  });
}

/* ============================== boot ============================== */

function boot() {
  applyTranslations();
  wire();
  loadTemplates();
  loadState();
  setInterval(() => {
    if (document.hidden) return;
    loadState({ quiet: true });
  }, POLL_MS);
}

document.addEventListener("DOMContentLoaded", boot);
