const API_URL = "http://127.0.0.1:8000";
const modelSelect = document.getElementById("model-select");

let selectedModel = "";
let currentSessionId = null;
let isSending = false;
let recognition = null;
let currentMenu = null;
let webSearchMode = localStorage.getItem("sureai-web-search") || "auto";

const webSearchToggle = document.getElementById("web-search-toggle");
const webSearchModeLabel = document.getElementById("web-search-mode");

function applyWebSearchMode(mode) {
  webSearchMode = ["auto", "on", "off"].includes(mode) ? mode : "auto";
  const label = webSearchMode === "on" ? "On" : webSearchMode === "off" ? "Off" : "Auto";
  webSearchModeLabel.textContent = label;
  webSearchToggle.title = `Web search: ${label} (click to change)`;
  webSearchToggle.classList.toggle("active", webSearchMode === "on");
  webSearchToggle.classList.toggle("off", webSearchMode === "off");
  localStorage.setItem("sureai-web-search", webSearchMode);
}

applyWebSearchMode(webSearchMode);
webSearchToggle.addEventListener("click", () => {
  const next = webSearchMode === "auto" ? "on" : webSearchMode === "on" ? "off" : "auto";
  applyWebSearchMode(next);
  showToast(`Web search: ${next.toUpperCase()}`);
});

function appendSources(row, sources) {
  if (!sources || !sources.length) return;
  const bar = document.createElement("div");
  bar.className = "web-sources";
  const label = document.createElement("span");
  label.textContent = "Sources:";
  bar.appendChild(label);

  sources.slice(0, 4).forEach((source, index) => {
    const link = document.createElement("a");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = `[${index + 1}] ${source.source || "Web"}`;
    link.title = source.title || source.url;
    bar.appendChild(link);
  });
  row.appendChild(bar);
}

const sidebar = document.getElementById("sidebar");
const chatMessages = document.getElementById("chat-messages");
const welcomeScreen = document.getElementById("welcome-screen");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const newChatBtn = document.getElementById("new-chat-btn");
const chatHistory = document.getElementById("chat-history");
const toast = document.getElementById("toast");
const voiceStatus = document.getElementById("voice-status");
const themeToggle = document.getElementById("theme-toggle");

function applyTheme(theme) {
  const selectedTheme = theme === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = selectedTheme;
  const nextTheme = selectedTheme === "dark" ? "light" : "dark";
  const icon = selectedTheme === "dark"
    ? '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></svg>'
    : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.9 13A8.5 8.5 0 0 1 11 3.1 8.5 8.5 0 1 0 20.9 13Z"/></svg>';

  themeToggle.innerHTML = icon;
  themeToggle.setAttribute("aria-label", `Switch to ${nextTheme} theme`);
  themeToggle.title = `Switch to ${nextTheme} theme`;
  localStorage.setItem("sureai-theme", selectedTheme);
}

applyTheme(localStorage.getItem("sureai-theme") || "dark");
themeToggle.addEventListener("click", () => {
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});

// Utilities

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");

  setTimeout(() => {
    toast.classList.remove("show");
  }, 2200);
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `HTTP ${response.status}`);
  }

  return response.json();
}

function formatTime(timestamp) {
  if (!timestamp) return "";

  const normalized = timestamp.includes("T")
    ? timestamp
    : timestamp.replace(" ", "T") + "Z";

  const date = new Date(normalized);

  if (Number.isNaN(date.getTime())) return "";

  return date.toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function scrollToBottom() {
  const area = document.getElementById("chat-area");
  area.scrollTop = area.scrollHeight;
}

// Message UI

function createMessage(role, content, timestamp = null) {
  const row = document.createElement("div");
  row.className = `message-row ${role}`;

  const body = document.createElement("div");
  body.className = "message-content";
  body.textContent = content;

  const meta = document.createElement("div");
  meta.className = "message-meta";
  meta.textContent = formatTime(timestamp);

  const actions = document.createElement("div");
  actions.className = "message-actions";

  const copyBtn = document.createElement("button");
  copyBtn.className = "message-action";
  copyBtn.textContent = "Copy";
  copyBtn.title = "Copy message";

  copyBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(content);
      showToast("Copied to clipboard");
    } catch {
      showToast("Clipboard access unavailable");
    }
  });

  actions.appendChild(copyBtn);

  if (role === "assistant") {
    const listenBtn = document.createElement("button");
    listenBtn.className = "message-action";
    listenBtn.textContent = "Listen";
    listenBtn.title = "Listen to this answer";

    listenBtn.addEventListener("click", () => {
      speakMessage(content, listenBtn);
    });

    actions.appendChild(listenBtn);
  }

  row.append(body, meta, actions);
  chatMessages.appendChild(row);

  return row;
}

function renderHistory(messages) {
  chatMessages.innerHTML = "";
  welcomeScreen.style.display = messages.length ? "none" : "block";

  messages.forEach((message) => {
    createMessage(
      message.role === "assistant" ? "assistant" : "user",
      message.content,
      message.created_at,
    );
  });
  updateChatCopyButton();
  scrollToBottom();
}

// Speech playback

function speakMessage(content, button) {
  if (!("speechSynthesis" in window)) {
    showToast("Speech playback is not supported in this browser");
    return;
  }

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    showToast("Speech stopped");
    return;
  }

  const utterance = new SpeechSynthesisUtterance(content);
  utterance.lang = "en-IN";
  utterance.rate = 1;

  const setButtonLabel = (label) => {
    const text = button.querySelector("span");
    if (text) text.textContent = label;
    else button.textContent = label;
  };

  utterance.onstart = () => {
    setButtonLabel("Stop");
  };

  utterance.onend = () => {
    setButtonLabel("Listen");
  };

  utterance.onerror = () => {
    setButtonLabel("Listen");
  };

  window.speechSynthesis.speak(utterance);
}

// New conversation

async function createNewChat() {
  try {
    window.speechSynthesis?.cancel();

    const data = await apiRequest("/sessions", {
      method: "POST",
    });

    currentSessionId = data.session_id;

    userInput.value = "";
    userInput.focus();

    renderHistory([]);

    document.querySelectorAll(".history-row").forEach((row) => {
      row.classList.remove("active");
    });

    if (window.innerWidth <= 700) {
      sidebar.classList.add("closed");
    }

    return true;
  } catch (error) {
    console.error(error);
    showToast("Could not create a new chat");
    return false;
  }
}

// Load sidebar history

async function loadSessions() {
  try {
    const data = await apiRequest("/sessions");

    chatHistory.innerHTML = "";

    data.sessions.forEach((session) => {
      const row = document.createElement("div");
      row.className = "history-row";

      if (session.session_id === currentSessionId) {
        row.classList.add("active");
      }

      const openBtn = document.createElement("button");
      openBtn.className = "history-open";
      openBtn.textContent = session.title || "New Chat";
      openBtn.title = session.title || "New Chat";

      openBtn.addEventListener("click", () => {
        openChat(session.session_id);
      });

      const menuBtn = document.createElement("button");
      menuBtn.className = "history-menu-btn";
      menuBtn.type = "button";
      menuBtn.setAttribute("aria-label", "Chat options");
      menuBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg>';
      menuBtn.title = "Chat options";

      menuBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        showChatMenu(row, session);
      });

      row.append(openBtn, menuBtn);
      chatHistory.appendChild(row);
    });
  } catch (error) {
    console.error("Session list error:", error);
    showToast("Could not load chat history");
  }
}

// Open previous chat

async function openChat(sessionId) {
  try {
    window.speechSynthesis?.cancel();

    const data = await apiRequest(
      `/sessions/${encodeURIComponent(sessionId)}/history`,
    );

    currentSessionId = sessionId;
    renderHistory(data.history || []);

    await loadSessions();

    if (window.innerWidth <= 700) {
      sidebar.classList.add("closed");
    }
  } catch (error) {
    console.error(error);
    showToast("Could not open conversation");
  }
}

// Send a message

async function sendMessage() {
  const message = userInput.value.trim();

  if (!message || isSending) return;

  if (!currentSessionId) {
    const created = await createNewChat();
    if (!created) return;
  }

  isSending = true;
  sendBtn.disabled = true;

  welcomeScreen.style.display = "none";

  const userTimestamp = new Date().toISOString();
  createMessage("user", message, userTimestamp);
  updateChatCopyButton();
  userInput.value = "";
  userInput.style.height = "auto";

  const loading = document.createElement("div");
  loading.className = "message-row assistant";

  const loadingText = document.createElement("div");
  loadingText.className = "typing-indicator";
  loadingText.textContent = "SureAI is thinking...";

  loading.appendChild(loadingText);
  chatMessages.appendChild(loading);

  scrollToBottom();

  try {
    const data = await apiRequest("/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: message,
        session_id: currentSessionId,
        model_id: selectedModel,
        web_search: webSearchMode,
      }),
    });

    loading.remove();

    const replyRow = createMessage("assistant", data.ai_response, new Date().toISOString());
    appendSources(replyRow, data.web_sources);

    await loadSessions();
  } catch (error) {
    console.error(error);
    loadingText.textContent = "Unable to get a response. Please try again.";
    showToast("AI request failed");
  } finally {
    isSending = false;
    sendBtn.disabled = false;
    userInput.focus();
    scrollToBottom();
  }
}

// Rename and delete chat menu

function showChatMenu(row, session) {
  closeChatMenu();

  const menu = document.createElement("div");
  menu.className = "chat-context-menu";

  const renameBtn = document.createElement("button");
  renameBtn.textContent = "Rename";

  renameBtn.addEventListener("click", async () => {
    closeChatMenu();

    const newTitle = prompt("Enter a new chat name:", session.title);

    if (!newTitle || !newTitle.trim()) return;

    try {
      await apiRequest(`/sessions/${encodeURIComponent(session.session_id)}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: newTitle.trim(),
        }),
      });

      await loadSessions();
      showToast("Chat renamed");
    } catch (error) {
      console.error(error);
      showToast("Rename API is not available yet");
    }
  });

  const deleteBtn = document.createElement("button");
  deleteBtn.textContent = "Delete";
  deleteBtn.className = "delete";

  deleteBtn.addEventListener("click", async () => {
    closeChatMenu();

    if (!confirm(`Delete "${session.title}" permanently?`)) return;

    try {
      await apiRequest(`/sessions/${encodeURIComponent(session.session_id)}`, {
        method: "DELETE",
      });

      if (currentSessionId === session.session_id) {
        currentSessionId = null;
        renderHistory([]);
      }

      await loadSessions();
      showToast("Chat deleted");
    } catch (error) {
      console.error(error);
      showToast("Delete API is not available yet");
    }
  });

  menu.append(renameBtn, deleteBtn);
  row.appendChild(menu);
  currentMenu = menu;
}

function closeChatMenu() {
  if (currentMenu) {
    currentMenu.remove();
    currentMenu = null;
  }
}

document.addEventListener("click", (event) => {
  if (
    !event.target.closest(".history-menu-btn") &&
    !event.target.closest(".chat-context-menu")
  ) {
    closeChatMenu();
  }
});

document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    createNewChat();
  }
});

// Voice input

function setupVoiceInput() {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    document.getElementById("voice-input-btn").disabled = true;
    showToast("Voice input is not supported in this browser");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.continuous = false;
  recognition.interimResults = true;

  recognition.onstart = () => {
    voiceStatus.textContent = "Listening...";
    voiceStatus.classList.add("recording");
  };

  recognition.onresult = (event) => {
    let transcript = "";

    for (let i = 0; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript;
    }

    userInput.value = transcript;
    userInput.style.height = "auto";
    userInput.style.height = `${userInput.scrollHeight}px`;
  };

  recognition.onend = () => {
    voiceStatus.textContent = "";
    voiceStatus.classList.remove("recording");
  };

  recognition.onerror = (event) => {
    console.error("Speech recognition error:", event.error);
    showToast("Microphone input failed");
  };
}

document.getElementById("voice-input-btn").addEventListener("click", () => {
  if (!recognition) {
    showToast("Voice input is unavailable");
    return;
  }

  try {
    recognition.start();
  } catch (error) {
    console.error(error);
  }
});

// Sidebar controls

document.getElementById("collapse-sidebar").addEventListener("click", () => {
  sidebar.classList.add("closed");
  document.getElementById("open-sidebar").classList.remove("hidden");
});

document.getElementById("open-sidebar").addEventListener("click", () => {
  sidebar.classList.remove("closed");
  document.getElementById("open-sidebar").classList.add("hidden");
});

// Input controls

sendBtn.addEventListener("click", sendMessage);
newChatBtn.addEventListener("click", createNewChat);

userInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});

userInput.addEventListener("input", () => {
  userInput.style.height = "auto";
  userInput.style.height = `${Math.min(userInput.scrollHeight, 200)}px`;
});

// Start app

async function initializeApp() {
  setupVoiceInput();
  await loadSessions();
  loadModels();
}

initializeApp();

function renderMarkdown(content) {
  // Keep replies readable if a CDN script is unavailable.
  if (!window.marked || !window.DOMPurify) {
    const fallback = renderBasicMarkdown(content);
    decorateMarkdown(fallback);
    return fallback;
  }

  // Convert Markdown into HTML safely
  const html = marked.parse(content, {
    gfm: true,
    breaks: true,
  });

  const safeHTML = DOMPurify.sanitize(html);

  const wrapper = document.createElement("div");
  wrapper.innerHTML = safeHTML;

  decorateMarkdown(wrapper);
  return wrapper;
}

function decorateMarkdown(root) {
  root.querySelectorAll("pre").forEach((pre) => {
    const code = pre.querySelector("code");
    if (!code) return;

    const languageClass = [...code.classList].find((name) =>
      name.startsWith("language-"),
    );

    const language = languageClass
      ? languageClass.replace("language-", "")
      : "Code";

    const container = document.createElement("div");
    container.className = "code-container";

    const toolbar = document.createElement("div");
    toolbar.className = "code-toolbar";

    const languageLabel = document.createElement("span");
    languageLabel.className = "code-language";
    languageLabel.textContent = language;

    const copyButton = document.createElement("button");
    copyButton.className = "copy-code-btn";
    copyButton.textContent = "Copy code";

    copyButton.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        copyButton.textContent = "Copied!";
        showToast("Code copied");

        setTimeout(() => {
          copyButton.textContent = "Copy code";
        }, 1500);
      } catch (error) {
        showToast("Unable to copy code");
      }
    });

    toolbar.append(languageLabel, copyButton);

    const parent = pre.parentNode;
    parent.insertBefore(container, pre);

    container.append(toolbar, pre);
  });

  // Syntax highlighting
  root.querySelectorAll("pre code").forEach((block) => {
    if (window.hljs) {
      hljs.highlightElement(block);
    }
  });

}

function appendInlineMarkdown(parent, source) {
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|~~[^~]+~~|\*[^*]+\*|\[[^\]]+\]\(https?:\/\/[^\s)]+\))/g;
  let cursor = 0;

  for (const match of source.matchAll(pattern)) {
    const value = match[0];
    const index = match.index;
    if (index > cursor) parent.append(document.createTextNode(source.slice(cursor, index)));

    let node;
    if (value.startsWith("`")) {
      node = document.createElement("code");
      node.textContent = value.slice(1, -1);
    } else if (value.startsWith("**") || value.startsWith("__")) {
      node = document.createElement("strong");
      node.textContent = value.slice(2, -2);
    } else if (value.startsWith("~~")) {
      node = document.createElement("del");
      node.textContent = value.slice(2, -2);
    } else if (value.startsWith("*")) {
      node = document.createElement("em");
      node.textContent = value.slice(1, -1);
    } else {
      const link = value.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
      node = document.createElement("a");
      node.textContent = link[1];
      node.href = link[2];
      node.target = "_blank";
      node.rel = "noopener noreferrer";
    }
    parent.append(node);
    cursor = index + value.length;
  }

  if (cursor < source.length) parent.append(document.createTextNode(source.slice(cursor)));
}

function renderBasicMarkdown(source) {
  const root = document.createElement("div");
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  let index = 0;

  const isBoundary = (line) =>
    /^\s*(```|#{1,6}\s|>\s?|[-*+]\s+|\d+[.)]\s+|\|.*\|\s*$|---+\s*$)/.test(line);

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) { index++; continue; }

    if (/^\s*```/.test(line)) {
      const language = line.trim().slice(3).trim();
      const codeLines = [];
      index++;
      while (index < lines.length && !/^\s*```/.test(lines[index])) codeLines.push(lines[index++]);
      if (index < lines.length) index++;
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      if (language) code.className = `language-${language.replace(/[^a-z0-9_-]/gi, "")}`;
      code.textContent = codeLines.join("\n");
      pre.append(code);
      root.append(pre);
      continue;
    }

    const heading = line.match(/^\s*(#{1,6})\s+(.+)$/);
    if (heading) {
      const title = document.createElement(`h${heading[1].length}`);
      appendInlineMarkdown(title, heading[2]);
      root.append(title);
      index++;
      continue;
    }

    if (/^\s*(---+|___+|\*\*\*+)\s*$/.test(line)) {
      root.append(document.createElement("hr"));
      index++;
      continue;
    }

    if (/^\s*>/.test(line)) {
      const quote = document.createElement("blockquote");
      while (index < lines.length && /^\s*>/.test(lines[index])) {
        const p = document.createElement("p");
        appendInlineMarkdown(p, lines[index++].replace(/^\s*>\s?/, ""));
        quote.append(p);
      }
      root.append(quote);
      continue;
    }

    if (/^\s*\|.*\|\s*$/.test(line) && index + 1 < lines.length && /^\s*\|?\s*:?-{2,}/.test(lines[index + 1])) {
      const table = document.createElement("table");
      const rows = [line];
      index += 2;
      while (index < lines.length && /^\s*\|.*\|\s*$/.test(lines[index])) rows.push(lines[index++]);
      rows.forEach((rowText, rowIndex) => {
        const tr = document.createElement("tr");
        rowText.trim().replace(/^\||\|$/g, "").split("|").forEach((cellText) => {
          const cell = document.createElement(rowIndex === 0 ? "th" : "td");
          appendInlineMarkdown(cell, cellText.trim());
          tr.append(cell);
        });
        table.append(tr);
      });
      root.append(table);
      continue;
    }

    const listMatch = line.match(/^\s*([-*+]|\d+[.)])\s+(.+)$/);
    if (listMatch) {
      const ordered = /^\d/.test(listMatch[1]);
      const list = document.createElement(ordered ? "ol" : "ul");
      while (index < lines.length) {
        const item = lines[index].match(/^\s*([-*+]|\d+[.)])\s+(.+)$/);
        if (!item || /^\d/.test(item[1]) !== ordered) break;
        const li = document.createElement("li");
        appendInlineMarkdown(li, item[2]);
        list.append(li);
        index++;
      }
      root.append(list);
      continue;
    }

    const paragraph = document.createElement("p");
    const paragraphLines = [];
    while (index < lines.length && lines[index].trim() && (paragraphLines.length === 0 || !isBoundary(lines[index]))) {
      paragraphLines.push(lines[index++]);
    }
    paragraphLines.forEach((text, lineIndex) => {
      if (lineIndex) paragraph.append(document.createElement("br"));
      appendInlineMarkdown(paragraph, text);
    });
    root.append(paragraph);
  }
  return root;
}

// Create individual chat message
function createMessage(role, content, timestamp = null) {
  const row = document.createElement("div");
  row.className = `message-row ${role}`;

  const body = document.createElement("div");
  body.className = "message-content";

  if (role === "assistant") {
    body.appendChild(renderMarkdown(content));
  } else {
    // User messages are displayed as plain text
    body.textContent = content;
  }

  const actions = document.createElement("div");
  actions.className = "message-actions";

  const makeAction = (label, icon, onClick) => {
    const button = document.createElement("button");
    button.className = "message-action";
    button.type = "button";
    button.title = label;
    button.setAttribute("aria-label", label);
    button.innerHTML = `${icon}<span>${label}</span>`;
    button.addEventListener("click", onClick);
    return button;
  };

  const copyButton = makeAction("Copy", '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></svg>', async () => {
    try {
      await navigator.clipboard.writeText(content);
      copyButton.querySelector("span").textContent = "Copied";
      showToast("Message copied");

      setTimeout(() => {
        copyButton.querySelector("span").textContent = "Copy";
      }, 1500);
    } catch {
      showToast("Clipboard access unavailable");
    }
  });
  actions.append(copyButton);

  const time = document.createElement("span");
  time.className = "message-time";
  const timeIcon = document.createElement("span");
  timeIcon.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';
  const timeText = document.createElement("span");
  time.append(timeIcon.firstElementChild, timeText);
  time.title = formatTime(timestamp) || new Date().toLocaleString();
  timeText.textContent = time.title;
  actions.append(time);

  actions.append(makeAction("Listen", '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4zM15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>', () => {
    speakMessage(content, actions.querySelector('[aria-label="Listen"]'));
  }));

  actions.append(makeAction("Download", '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M5 17v4h14v-4"/></svg>', () => {
    const dateValue = timestamp
      ? new Date(timestamp.includes("T") ? timestamp : `${timestamp.replace(" ", "T")}Z`)
      : new Date();
    const date = (Number.isNaN(dateValue.getTime()) ? new Date() : dateValue).toISOString().replace(/[:.]/g, "-");
    downloadText(`sureai-${role}-${date}.txt`, content);
  }));

  if (role === "assistant") {
    const contentHash = [...content].reduce((hash, char) => (Math.imul(hash, 31) + char.charCodeAt(0)) | 0, 0).toString(36);
    const likeKey = `sureai-like:${currentSessionId || "session"}:${contentHash}`;
    const likeButton = makeAction("Like", '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10v11H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2zm0 0 4-8a3 3 0 0 1 2 3v5h5a3 3 0 0 1 3 3l-1.5 6a3 3 0 0 1-3 2H7"/></svg>', () => {
      const liked = likeButton.getAttribute("aria-pressed") === "true";
      likeButton.setAttribute("aria-pressed", String(!liked));
      localStorage.setItem(likeKey, liked ? "0" : "1");
      showToast(liked ? "Like removed" : "Response liked");
    });
    const liked = localStorage.getItem(likeKey) === "1";
    likeButton.setAttribute("aria-pressed", String(liked));
    likeButton.classList.toggle("liked", liked);
    likeButton.addEventListener("click", () => likeButton.classList.toggle("liked", likeButton.getAttribute("aria-pressed") === "true"));
    actions.append(likeButton);
  }

  row.append(body, actions);
  chatMessages.appendChild(row);

  return row;
}

function downloadText(filename, text) {
  const file = new Blob([text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Copy the entire current conversation
async function copyEntireChat() {
  const text = getConversationText();

  if (!text) {
    showToast("No messages to copy");
    return;
  }

  try {
    await navigator.clipboard.writeText(text);
    showToast("Entire conversation copied");
  } catch {
    showToast("Unable to copy conversation");
  }
}

function getConversationText() {
  return [...document.querySelectorAll(".message-row")].map((row) => {
    const role = row.classList.contains("user") ? "You" : "SureAI";
    const timestamp = row.querySelector(".message-time")?.textContent;
    const content = row.querySelector(".message-content")?.innerText || "";
    return `${role}${timestamp ? ` - ${timestamp}` : ""}:\n${content}`;
  }).join("\n\n");
}

// Show separate conversation copy option
function updateChatCopyButton() {
  let toolbar = document.getElementById("chat-copy-toolbar");

  if (document.querySelectorAll(".message-row").length === 0) {
    toolbar?.remove();
    return;
  }

  if (!toolbar) {
    toolbar = document.createElement("div");
    toolbar.id = "chat-copy-toolbar";
    toolbar.className = "chat-copy-toolbar";

    const copyButton = document.createElement("button");
    copyButton.className = "chat-copy-btn";
    copyButton.textContent = "Copy chat";
    copyButton.addEventListener("click", copyEntireChat);

    const downloadButton = document.createElement("button");
    downloadButton.className = "chat-copy-btn";
    downloadButton.textContent = "Download chat";
    downloadButton.addEventListener("click", () => {
      const text = getConversationText();
      if (text) downloadText(`sureai-chat-${new Date().toISOString().replace(/[:.]/g, "-")}.txt`, text);
    });

    toolbar.append(copyButton, downloadButton);
    chatMessages.prepend(toolbar);
  }
}

async function loadModels() {
  try {
    const response = await fetch(`${API_URL}/models`);

    if (!response.ok) {
      throw new Error("Unable to load models");
    }

    const data = await response.json();

    modelSelect.innerHTML = "";

    if (!data.models || data.models.length === 0) {
      modelSelect.innerHTML = '<option value="">No models installed</option>';
      return;
    }

    data.models.forEach((model) => {
      const option = document.createElement("option");

      option.value = model.id;
      option.textContent = model.name;

      modelSelect.appendChild(option);
    });

    selectedModel = modelSelect.value;
  } catch (error) {
    console.error("Model loading error:", error);
    modelSelect.innerHTML = '<option value="">Failed to load models</option>';
  }
}
modelSelect.addEventListener("change", () => {
  selectedModel = modelSelect.value;
  showToast(
    `Selected model: ${modelSelect.options[modelSelect.selectedIndex].text}`,
  );
});
