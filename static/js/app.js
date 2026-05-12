/**
 * Campus Chat — vanilla JS client for the FastAPI backend (see main.py for paired API routes).
 */

const STORAGE_USER = "campus_chat_user";
const STORAGE_THEME = "campus_chat_theme";

const EMOJIS = [
  "😀",
  "😁",
  "😂",
  "🤣",
  "😊",
  "😍",
  "🥰",
  "😘",
  "😎",
  "🤓",
  "🤔",
  "🤨",
  "😴",
  "🤯",
  "🤖",
  "👍",
  "👎",
  "🙏",
  "👏",
  "🔥",
  "✨",
  "💡",
  "💬",
  "📎",
  "📚",
  "☕",
  "🍕",
  "🚀",
  "🛠️",
  "❤️",
  "💙",
  "🎉",
  "✅",
  "⚠️",
  "🧪",
  "🧠",
  "🌙",
  "🌈",
  "🐱",
  "🐶",
  "🦊",
  "🐸",
  "🦄",
];

let currentUser = null;
let selectedPeerId = null;
let selectedPeerUser = null;
let messageSearchDebounce = null;
let regAvatarB64 = null;
let pendingImageB64 = null;
let heartbeatTimer = null;
let typingPollTimer = null;
let typingPingTimer = null;
let lastMessages = [];
let quickReplyCacheKey = "";

function $(id) {
  return document.getElementById(id);
}

function authHeaders() {
  if (!currentUser) return {};
  return { "X-User-Id": String(currentUser.id) };
}

async function api(path, options = {}) {
  const opts = { ...options };
  const headers = { ...(opts.headers || {}) };
  let body = opts.body;
  const isForm = body instanceof FormData;
  if (body !== undefined && body !== null && !isForm && typeof body === "object") {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
    body = JSON.stringify(body);
  }

  const res = await fetch(path, { ...opts, headers, body });
  if (res.status === 204) return null;
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    const detail = data && data.detail ? (Array.isArray(data.detail) ? data.detail[0].msg : data.detail) : res.statusText;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

async function heartbeatPing() {
  if (!currentUser) return;
  try {
    await fetch("/api/presence/heartbeat", { method: "POST", headers: authHeaders() });
  } catch {
    /* ignore */
  }
}

async function typingPing() {
  if (!currentUser || !selectedPeerId) return;
  try {
    await api("/api/presence/typing", { method: "POST", headers: authHeaders(), body: { peer_id: selectedPeerId } });
  } catch {
    /* ignore */
  }
}

async function pollTyping() {
  if (!currentUser || !selectedPeerId) return;
  try {
    const data = await api(`/api/presence/typing-from/${selectedPeerId}`, { headers: authHeaders() });
    const el = $("typing-indicator");
    if (data && data.typing) {
      const name = selectedPeerUser ? selectedPeerUser.username : "User";
      el.textContent = `${name} is typing…`;
      el.classList.remove("hidden");
    } else {
      el.classList.add("hidden");
    }
  } catch {
    $("typing-indicator").classList.add("hidden");
  }
}

function saveUser(user) {
  currentUser = user;
  localStorage.setItem(STORAGE_USER, JSON.stringify(user));
}

function loadStoredUser() {
  try {
    const raw = localStorage.getItem(STORAGE_USER);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function applyTheme(mode) {
  const root = document.documentElement;
  if (mode === "dark") root.classList.add("dark");
  else root.classList.remove("dark");
  localStorage.setItem(STORAGE_THEME, mode);
}

function initTheme() {
  const stored = localStorage.getItem(STORAGE_THEME);
  if (stored === "dark" || stored === "light") {
    applyTheme(stored);
    return;
  }
  if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    applyTheme("dark");
  } else {
    applyTheme("light");
  }
}

function showAuth(show) {
  $("auth-overlay").classList.toggle("hidden", !show);
  $("app-shell").classList.toggle("hidden", show);
}

function setAuthTab(mode) {
  const tabLogin = $("tab-login");
  const tabRegister = $("tab-register");
  const formLogin = $("form-login");
  const formRegister = $("form-register");
  if (mode === "login") {
    tabLogin.className =
      "flex-1 rounded-md bg-white px-3 py-2 text-sm font-semibold text-slate-900 shadow-sm dark:bg-slate-700 dark:text-white";
    tabRegister.className =
      "flex-1 rounded-md px-3 py-2 text-sm font-medium text-slate-600 transition dark:text-slate-300";
    formLogin.classList.remove("hidden");
    formRegister.classList.add("hidden");
  } else {
    tabRegister.className =
      "flex-1 rounded-md bg-white px-3 py-2 text-sm font-semibold text-slate-900 shadow-sm dark:bg-slate-700 dark:text-white";
    tabLogin.className =
      "flex-1 rounded-md px-3 py-2 text-sm font-medium text-slate-600 transition dark:text-slate-300";
    formRegister.classList.remove("hidden");
    formLogin.classList.add("hidden");
  }
}

function defaultAvatarDataUrl(name) {
  const ch = (name || "?").trim().charAt(0).toUpperCase() || "?";
  const sz = 64;
  const c = document.createElement("canvas");
  c.width = sz;
  c.height = sz;
  const ctx = c.getContext("2d");
  const grd = ctx.createLinearGradient(0, 0, sz, sz);
  grd.addColorStop(0, "#0ea5e9");
  grd.addColorStop(1, "#6366f1");
  ctx.fillStyle = grd;
  ctx.fillRect(0, 0, sz, sz);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 28px Inter, system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(ch, sz / 2, sz / 2 + 1);
  return c.toDataURL("image/png");
}

function avatarForUser(u) {
  if (u && u.avatar_b64 && String(u.avatar_b64).trim().length) {
    const raw = String(u.avatar_b64).trim();
    return raw.startsWith("data:") ? raw : `data:image/jpeg;base64,${raw}`;
  }
  return defaultAvatarDataUrl(u ? u.username : "?");
}

function mediaSrc(b64) {
  if (!b64) return "";
  const s = String(b64).trim();
  if (s.startsWith("data:")) return s;
  return `data:image/png;base64,${s}`;
}

async function loadUsers(query) {
  const url = query && query.trim() ? `/api/users/search?q=${encodeURIComponent(query.trim())}` : "/api/users";
  const users = await api(url);
  const list = $("user-list");
  list.innerHTML = "";
  const filtered = users.filter((u) => !currentUser || u.id !== currentUser.id);
  if (!filtered.length) {
    list.innerHTML =
      '<li class="px-3 py-4 text-center text-sm text-slate-500 dark:text-slate-400">No users found.</li>';
    return;
  }
  for (const u of filtered) {
    const li = document.createElement("li");
    li.className =
      "mb-1 flex cursor-pointer items-center gap-2 rounded-lg px-2 py-2 text-sm hover:bg-slate-100 dark:hover:bg-slate-800 " +
      (selectedPeerId === u.id ? "bg-sky-50 font-semibold text-sky-900 dark:bg-sky-950/40 dark:text-sky-100" : "");

    const av = document.createElement("img");
    av.src = avatarForUser(u);
    av.alt = "";
    av.className = "h-8 w-8 shrink-0 rounded-full border border-slate-200 object-cover dark:border-slate-700";

    const dot = document.createElement("span");
    dot.className = "h-2 w-2 shrink-0 rounded-full " + (u.online ? "bg-emerald-500" : "bg-slate-300 dark:bg-slate-600");
    dot.title = u.online ? "Online" : "Offline";

    const name = document.createElement("span");
    name.className = "min-w-0 flex-1 truncate";
    name.textContent = u.username;

    li.appendChild(av);
    li.appendChild(dot);
    li.appendChild(name);
    li.addEventListener("click", () => selectPeer(u));
    list.appendChild(li);
  }
}

function formatTime(iso) {
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function setHeaderPeerAvatar(u) {
  const wrap = $("header-peer-avatar");
  wrap.innerHTML = "";
  if (!u) {
    wrap.classList.add("hidden");
    return;
  }
  wrap.classList.remove("hidden");
  const img = document.createElement("img");
  img.src = avatarForUser(u);
  img.alt = "";
  img.className = "h-full w-full object-cover";
  wrap.appendChild(img);
}

async function translateLine(text, target) {
  const t = (text || "").trim() || "(image)";
  const res = await api("/api/ai/translate", { method: "POST", body: { text: t, target } });
  return res.translated;
}

async function onTranslateClick(rowEl, message, target) {
  try {
    const line = await translateLine(message.body || (message.image_b64 ? "[image]" : ""), target);
    let box = rowEl.querySelector(".js-translation");
    if (!box) {
      box = document.createElement("div");
      box.className =
        "js-translation mt-2 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200";
      rowEl.appendChild(box);
    }
    box.textContent = `${target.toUpperCase()} (simulated): ${line}`;
  } catch (e) {
    alert(e.message);
  }
}

async function refreshQuickReplies(messages) {
  const host = $("quick-replies");
  host.innerHTML = "";
  if (!selectedPeerId || !messages || !messages.length) return;
  const incoming = [...messages].reverse().find((m) => m.sender_id !== currentUser.id);
  const seed = incoming ? incoming.body || "" : "";
  const cacheKey = incoming ? `${incoming.id}:${seed}` : "__none__";
  if (cacheKey === quickReplyCacheKey) return;
  quickReplyCacheKey = cacheKey;
  try {
    const res = await api("/api/ai/quick-replies", { method: "POST", body: { last_message: seed } });
    for (const s of res.suggestions || []) {
      const b = document.createElement("button");
      b.type = "button";
      b.className =
        "rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-800 hover:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700";
      b.textContent = s;
      b.addEventListener("click", () => {
        $("message-input").value = s;
        $("message-input").focus();
      });
      host.appendChild(b);
    }
  } catch {
    /* optional */
  }
}

function renderMessages(items) {
  lastMessages = items || [];
  const box = $("messages");
  box.innerHTML = "";
  if (!selectedPeerId) {
    box.innerHTML =
      '<p class="text-center text-sm text-slate-500 dark:text-slate-400">Pick someone from the list to chat.</p>';
    quickReplyCacheKey = "";
    refreshQuickReplies([]);
    return;
  }
  if (!items.length) {
    box.innerHTML =
      '<p class="text-center text-sm text-slate-500 dark:text-slate-400">No messages yet. Say hello!</p>';
    quickReplyCacheKey = "";
    refreshQuickReplies([]);
    return;
  }

  for (const m of items) {
    const mine = m.sender_id === currentUser.id;
    const wrap = document.createElement("div");
    wrap.className = "flex " + (mine ? "justify-end" : "justify-start");

    const col = document.createElement("div");
    col.className = "max-w-[min(92vw,28rem)]";

    const bubble = document.createElement("div");
    bubble.className =
      "rounded-2xl px-3 py-2 text-sm shadow-sm " +
      (mine
        ? "rounded-br-md bg-sky-600 text-white"
        : "rounded-bl-md border border-slate-200 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100");

    const meta = document.createElement("div");
    meta.className =
      "mb-1 flex flex-wrap items-center gap-2 text-[10px] uppercase tracking-wide " +
      (mine ? "text-sky-100" : "text-slate-500 dark:text-slate-400");
    const edited = m.edited_at ? " · edited" : "";
    meta.textContent = `${mine ? "You" : m.sender_username} · ${formatTime(m.created_at)}${edited}`;

    bubble.appendChild(meta);

    if (m.image_b64) {
      const img = document.createElement("img");
      img.src = mediaSrc(m.image_b64);
      img.alt = "attachment";
      img.className = "mb-2 max-h-56 w-full rounded-lg border border-white/20 object-contain dark:border-slate-700";
      bubble.appendChild(img);
    }
    if (m.body && m.body.trim()) {
      const body = document.createElement("div");
      body.className = "whitespace-pre-wrap break-words";
      body.textContent = m.body;
      bubble.appendChild(body);
    }

    col.appendChild(bubble);

    const actions = document.createElement("div");
    actions.className = "mt-1 flex flex-wrap items-center gap-2 " + (mine ? "justify-end" : "justify-start");

    const bEn = document.createElement("button");
    bEn.type = "button";
    bEn.className =
      "rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800";
    bEn.textContent = "Translate · EN";
    bEn.addEventListener("click", () => onTranslateClick(col, m, "en"));

    const bRu = document.createElement("button");
    bRu.type = "button";
    bRu.className =
      "rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800";
    bRu.textContent = "Translate · RU";
    bRu.addEventListener("click", () => onTranslateClick(col, m, "ru"));

    actions.appendChild(bEn);
    actions.appendChild(bRu);

    if (mine) {
      const bEdit = document.createElement("button");
      bEdit.type = "button";
      bEdit.className =
        "rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[10px] hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800";
      bEdit.title = "Edit";
      bEdit.textContent = "✎";
      bEdit.addEventListener("click", async () => {
        const next = prompt("Edit message text", m.body || "");
        if (next === null) return;
        const t = next.trim();
        if (!t) return;
        try {
          await api(`/api/messages/${m.id}`, { method: "PATCH", headers: authHeaders(), body: { body: t } });
          await refreshMessages();
        } catch (e) {
          alert(e.message);
        }
      });

      const bDel = document.createElement("button");
      bDel.type = "button";
      bDel.className =
        "rounded-md border border-red-200 bg-white px-2 py-0.5 text-[10px] text-red-700 hover:bg-red-50 dark:border-red-900/40 dark:bg-slate-900 dark:text-red-300 dark:hover:bg-red-950/30";
      bDel.title = "Delete";
      bDel.textContent = "🗑";
      bDel.addEventListener("click", async () => {
        if (!confirm("Delete this message for everyone in this chat?")) return;
        try {
          await api(`/api/messages/${m.id}`, { method: "DELETE", headers: authHeaders() });
          await refreshMessages();
        } catch (e) {
          alert(e.message);
        }
      });

      actions.appendChild(bEdit);
      actions.appendChild(bDel);
    }

    col.appendChild(actions);
    wrap.appendChild(col);
    box.appendChild(wrap);
  }
  box.scrollTop = box.scrollHeight;
  refreshQuickReplies(items);
}

async function refreshMessages() {
  if (!selectedPeerId) {
    renderMessages([]);
    return;
  }
  const q = $("message-search").value.trim();
  const qs = q ? `?q=${encodeURIComponent(q)}` : "";
  const data = await api(`/api/messages/conversation/${selectedPeerId}${qs}`, { headers: authHeaders() });
  renderMessages(data);
}

async function selectPeer(user) {
  selectedPeerId = user.id;
  selectedPeerUser = user;
  quickReplyCacheKey = "";
  $("chat-title").textContent = user.username;
  $("chat-subtitle").textContent =
    user.username === "AI Assistant" ? "Smart keyword bot + instant replies" : "Direct message · presence enabled";
  setHeaderPeerAvatar(user);
  await loadUsers($("user-search").value);
  await refreshMessages();
  closeSidebarMobile();
}

async function sendMessage(body, imageB64) {
  if (!selectedPeerId) return;
  const text = (body || "").trim();
  const img = imageB64 || null;
  if (!text && !img) return;
  await api("/api/messages", {
    method: "POST",
    headers: authHeaders(),
    body: { recipient_id: selectedPeerId, body: text, image_b64: img },
  });
  $("message-input").value = "";
  pendingImageB64 = null;
  $("pending-attach-preview").classList.add("hidden");
  $("pending-attach-preview").textContent = "";
  await refreshMessages();
}

function openSidebarMobile() {
  $("sidebar").classList.remove("-translate-x-full");
  $("sidebar-backdrop").classList.remove("hidden");
}

function closeSidebarMobile() {
  $("sidebar").classList.add("-translate-x-full");
  $("sidebar-backdrop").classList.add("hidden");
}

function buildEmojiPanel() {
  const panel = $("emoji-panel");
  panel.innerHTML = "";
  for (const ch of EMOJIS) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "m-0.5 rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-700";
    b.textContent = ch;
    b.addEventListener("click", () => {
      const ta = $("message-input");
      ta.value += ch;
      ta.focus();
    });
    panel.appendChild(b);
  }
}

function readFileAsDataUrl(file, maxBytes) {
  return new Promise((resolve, reject) => {
    if (!file) return resolve(null);
    if (file.size > maxBytes) return reject(new Error("File is too large for this demo (max ~600KB)."));
    const fr = new FileReader();
    fr.onload = () => resolve(String(fr.result));
    fr.onerror = () => reject(new Error("Could not read file."));
    fr.readAsDataURL(file);
  });
}

function startPresenceLoops() {
  stopPresenceLoops();
  heartbeatPing();
  pollTyping();
  heartbeatTimer = window.setInterval(heartbeatPing, 20000);
  typingPollTimer = window.setInterval(pollTyping, 1500);
}

function stopPresenceLoops() {
  if (heartbeatTimer) window.clearInterval(heartbeatTimer);
  if (typingPollTimer) window.clearInterval(typingPollTimer);
  if (typingPingTimer) window.clearTimeout(typingPingTimer);
  heartbeatTimer = null;
  typingPollTimer = null;
  typingPingTimer = null;
  $("typing-indicator").classList.add("hidden");
}

function wireEvents() {
  $("tab-login").addEventListener("click", () => setAuthTab("login"));
  $("tab-register").addEventListener("click", () => setAuthTab("register"));

  $("reg-avatar-file").addEventListener("change", async (e) => {
    const f = e.target.files && e.target.files[0];
    $("reg-avatar-clear").classList.toggle("hidden", !f);
    if (!f) {
      regAvatarB64 = null;
      $("reg-avatar-preview").classList.add("hidden");
      return;
    }
    try {
      regAvatarB64 = await readFileAsDataUrl(f, 600_000);
      $("reg-avatar-preview").src = regAvatarB64;
      $("reg-avatar-preview").classList.remove("hidden");
    } catch (err) {
      alert(err.message);
      regAvatarB64 = null;
      $("reg-avatar-preview").classList.add("hidden");
    }
  });

  $("reg-avatar-clear").addEventListener("click", () => {
    regAvatarB64 = null;
    $("reg-avatar-file").value = "";
    $("reg-avatar-preview").classList.add("hidden");
    $("reg-avatar-clear").classList.add("hidden");
  });

  $("form-register").addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("auth-error");
    err.classList.add("hidden");
    try {
      const username = $("reg-username").value.trim();
      const password = $("reg-password").value;
      const data = await api("/api/users/register", {
        method: "POST",
        body: { username, password, avatar_b64: regAvatarB64 },
      });
      saveUser(data.user);
      showAuth(false);
      startPresenceLoops();
      await loadUsers("");
    } catch (ex) {
      err.textContent = ex.message;
      err.classList.remove("hidden");
    }
  });

  $("form-login").addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("login-error");
    err.classList.add("hidden");
    try {
      const username = $("login-username").value.trim();
      const password = $("login-password").value;
      const data = await api("/api/auth/login", {
        method: "POST",
        body: { username, password },
      });
      saveUser(data.user);
      showAuth(false);
      startPresenceLoops();
      await loadUsers("");
    } catch (ex) {
      err.textContent = ex.message;
      err.classList.remove("hidden");
    }
  });

  $("user-search").addEventListener("input", () => {
    const v = $("user-search").value;
    loadUsers(v).catch(console.error);
  });

  $("message-search").addEventListener("input", () => {
    clearTimeout(messageSearchDebounce);
    messageSearchDebounce = setTimeout(() => refreshMessages().catch(console.error), 350);
  });

  $("btn-clear-msg-search").addEventListener("click", () => {
    $("message-search").value = "";
    refreshMessages().catch(console.error);
  });

  $("btn-attach").addEventListener("click", () => {
    $("chat-attach-file").click();
  });

  $("chat-attach-file").addEventListener("change", async (e) => {
    const f = e.target.files && e.target.files[0];
    e.target.value = "";
    if (!f) return;
    try {
      pendingImageB64 = await readFileAsDataUrl(f, 500_000);
      const prev = $("pending-attach-preview");
      prev.textContent = `Attached: ${f.name} (ready to send)`;
      prev.classList.remove("hidden");
    } catch (err) {
      alert(err.message);
      pendingImageB64 = null;
    }
  });

  $("send-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const ta = $("message-input");
    const text = ta.value.trim();
    if ((!text && !pendingImageB64) || !selectedPeerId) return;
    try {
      await sendMessage(text, pendingImageB64);
    } catch (ex) {
      alert(ex.message);
    }
  });

  $("message-input").addEventListener("input", () => {
    if (!selectedPeerId) return;
    clearTimeout(typingPingTimer);
    typingPingTimer = window.setTimeout(() => typingPing(), 250);
  });

  $("btn-logout").addEventListener("click", () => {
    stopPresenceLoops();
    localStorage.removeItem(STORAGE_USER);
    currentUser = null;
    selectedPeerId = null;
    selectedPeerUser = null;
    regAvatarB64 = null;
    pendingImageB64 = null;
    setHeaderPeerAvatar(null);
    showAuth(true);
    setAuthTab("login");
  });

  $("toggle-theme").addEventListener("click", () => {
    const next = document.documentElement.classList.contains("dark") ? "light" : "dark";
    applyTheme(next);
  });

  $("btn-open-sidebar").addEventListener("click", openSidebarMobile);
  $("btn-close-sidebar").addEventListener("click", closeSidebarMobile);
  $("sidebar-backdrop").addEventListener("click", closeSidebarMobile);

  $("btn-emoji").addEventListener("click", () => {
    $("emoji-panel").classList.toggle("hidden");
  });

  document.addEventListener("click", (ev) => {
    if (!ev.target.closest("#btn-emoji") && !ev.target.closest("#emoji-panel")) {
      $("emoji-panel").classList.add("hidden");
    }
  });
}

async function boot() {
  initTheme();
  buildEmojiPanel();
  wireEvents();
  setAuthTab("register");

  currentUser = loadStoredUser();
  if (currentUser) {
    showAuth(false);
    try {
      startPresenceLoops();
      await loadUsers("");
    } catch {
      stopPresenceLoops();
      localStorage.removeItem(STORAGE_USER);
      currentUser = null;
      showAuth(true);
    }
  } else {
    showAuth(true);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  boot().catch(console.error);
});
