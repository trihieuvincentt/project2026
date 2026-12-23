/* Chat UI backed by the existing search and document-ingestion APIs. */
(() => {
  "use strict";

  const STORAGE_KEY = "hybrid-chat-conversations-v1";
  const SETTINGS_KEY = "hybrid-chat-settings-v1";
  const $ = (selector) => document.querySelector(selector);
  const app = $("#app");
  const historyList = $("#history-list");
  const messageList = $("#message-list");
  const conversationView = $("#conversation");
  const input = $("#message-input");
  const sendButton = $("#send-button");
  const stopButton = $("#stop-button");
  const toast = $("#toast");
  let toastTimer;
  let uploadTimer;
  let voiceRecognition = null;
  let generation = null;
  let chats = loadChats();
  let activeChatId = chats[0]?.id || createChat().id;
  let settings = loadSettings();

  const icons = {
    copy: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></svg>',
    copied: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>',
    regenerate: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.5 9A7 7 0 0 1 17 6.5L20 12M4 12l3 5.5A7 7 0 0 0 18.5 15"/></svg>',
    trash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>',
    sun: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></svg>',
    moon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5 8.5 8.5 0 1 0 20.5 14.2Z"/></svg>',
  };

  function makeId() {
    return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  }

  function loadChats() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      if (!Array.isArray(saved)) return [];
      return saved.filter((chat) => (
        chat && typeof chat.id === "string" &&
        Array.isArray(chat.messages) &&
        chat.messages.every((message) => (
          message && typeof message.id === "string" &&
          ["user", "assistant"].includes(message.role) &&
          typeof message.content === "string"
        ))
      )).map((chat) => ({
        id: chat.id,
        title: typeof chat.title === "string" ? chat.title : "New chat",
        createdAt: Number.isFinite(chat.createdAt) ? chat.createdAt : Date.now(),
        updatedAt: Number.isFinite(chat.updatedAt) ? chat.updatedAt : Date.now(),
        messages: chat.messages,
      }));
    } catch (error) {
      console.warn("Could not restore saved conversations.", error);
      return [];
    }
  }

  function loadSettings() {
    try {
      const saved = JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}");
      return {
        theme: saved.theme === "dark" ? "dark" : "light",
        mode: saved.mode === "search" ? "search" : "auto",
        collapsed: saved.collapsed === true,
      };
    } catch (error) {
      console.warn("Could not restore saved preferences.", error);
      return { theme: "light", mode: "auto", collapsed: false };
    }
  }

  function saveChats() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chats));
    } catch (error) {
      console.error("Could not save conversations.", error);
      showToast("Your browser could not save this conversation.");
    }
  }

  function saveSettings() {
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
    } catch (error) {
      console.error("Could not save preferences.", error);
      showToast("Your browser could not save this preference.");
    }
  }

  function createChat() {
    const chat = { id: makeId(), title: "New chat", createdAt: Date.now(), updatedAt: Date.now(), messages: [] };
    chats.unshift(chat);
    saveChats();
    return chat;
  }

  function currentChat() {
    return chats.find((chat) => chat.id === activeChatId);
  }

  function getChat(id) {
    return chats.find((chat) => chat.id === id);
  }

  function showToast(message) {
    toast.textContent = message;
    toast.hidden = false;
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => { toast.hidden = true; }, 3600);
  }

  function updateTheme() {
    app.dataset.theme = settings.theme;
    $("#theme-icon").innerHTML = settings.theme === "dark" ? icons.sun : icons.moon;
    $("#theme-toggle").setAttribute(
      "aria-label",
      settings.theme === "dark" ? "Switch to light theme" : "Switch to dark theme",
    );
    document.querySelector('meta[name="theme-color"]').content = settings.theme === "dark" ? "#212121" : "#ffffff";
  }

  function historyGroup(timestamp) {
    const now = new Date();
    const date = new Date(timestamp);
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    const yesterday = today - 86400000;
    const chatDate = new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
    if (chatDate === today) return "Today";
    if (chatDate === yesterday) return "Yesterday";
    if (chatDate >= today - 6 * 86400000) return "Previous 7 Days";
    return "Older";
  }

  function renderHistory() {
    historyList.replaceChildren();
    const query = $("#chat-search").value.trim().toLocaleLowerCase();
    const filtered = [...chats]
      .sort((a, b) => b.updatedAt - a.updatedAt)
      .filter((chat) => (
        !query ||
        chat.title.toLocaleLowerCase().includes(query) ||
        chat.messages.some((message) => message.content.toLocaleLowerCase().includes(query))
      ));
    const groups = new Map();
    for (const chat of filtered) {
      const label = historyGroup(chat.updatedAt);
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(chat);
    }

    for (const label of ["Today", "Yesterday", "Previous 7 Days", "Older"]) {
      const items = groups.get(label);
      if (!items?.length) continue;
      const group = document.createElement("section");
      group.className = "history-group";
      const heading = document.createElement("h2");
      heading.className = "history-group-title";
      heading.textContent = label;
      group.appendChild(heading);
      for (const chat of items) {
        const row = document.createElement("div");
        row.className = `history-item${chat.id === activeChatId ? " active" : ""}`;
        row.dataset.chatId = chat.id;
        const select = document.createElement("button");
        select.className = "history-select";
        select.type = "button";
        select.dataset.action = "select";
        select.textContent = chat.title || "New chat";
        select.title = chat.title || "New chat";
        const remove = document.createElement("button");
        remove.className = "delete-chat";
        remove.type = "button";
        remove.dataset.action = "delete";
        remove.setAttribute("aria-label", `Delete ${chat.title || "New chat"}`);
        remove.title = "Delete chat";
        remove.innerHTML = icons.trash;
        row.append(select, remove);
        group.appendChild(row);
      }
      historyList.appendChild(group);
    }
    $("#empty-history").hidden = filtered.length !== 0;
  }

  function renderMarkdown(element, text, retries = 20) {
    if (window.marked?.parse && window.DOMPurify?.sanitize) {
      element.innerHTML = window.DOMPurify.sanitize(window.marked.parse(text));
    } else {
      element.textContent = text;
    }
    if (window.renderMathInElement && window.katex) {
      window.renderMathInElement(element, {
        delimiters: [
          {left: "$$", right: "$$", display: true},
          {left: "$", right: "$", display: false},
          {left: "\\(", right: "\\)", display: false},
          {left: "\\[", right: "\\]", display: true},
        ],
        throwOnError: false,
      });
    }
    if (window.katex) {
      renderLatexTextNodes(element);
    } else {
      if (retries > 0) {
        window.setTimeout(() => renderMarkdown(element, text, retries - 1), 50);
      }
    }
  }

  function renderLatexTextNodes(element) {
    if (!window.katex) return;
    const pattern = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$|\\\[([\s\S]+?)\\\]|\\\((.+?)\\\)/g;
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);

    for (const node of nodes) {
      if (!node.nodeValue || node.parentElement?.closest(".katex")) continue;
      pattern.lastIndex = 0;
      let match;
      let cursor = 0;
      const fragment = document.createDocumentFragment();
      let changed = false;
      while ((match = pattern.exec(node.nodeValue)) !== null) {
        changed = true;
        if (match.index > cursor) {
          fragment.append(document.createTextNode(node.nodeValue.slice(cursor, match.index)));
        }
        const displayMode = Boolean(match[1] || match[3]);
        const latex = match[1] ?? match[2] ?? match[3] ?? match[4] ?? "";
        const wrapper = document.createElement("span");
        wrapper.innerHTML = window.katex.renderToString(latex, {
          throwOnError: false,
          displayMode,
        });
        fragment.append(wrapper);
        cursor = pattern.lastIndex;
      }
      if (changed) {
        if (cursor < node.nodeValue.length) {
          fragment.append(document.createTextNode(node.nodeValue.slice(cursor)));
        }
        node.replaceWith(fragment);
      }
    }
  }

  function addResultDetails(container, results) {
    if (!Array.isArray(results) || results.length === 0) return;
    const details = document.createElement("details");
    details.className = "result-details";
    const summary = document.createElement("summary");
    summary.textContent = `Sources (${results.length})`;
    details.appendChild(summary);
    for (const result of results) {
      const card = document.createElement("article");
      card.className = "result-card";
      const meta = document.createElement("div");
      meta.className = "result-meta";
      const payload = result.payload || {};
      const page = payload.page == null ? "?" : payload.page;
      meta.textContent = `${payload.filename || "Document"} · page ${page}`;
      card.appendChild(meta);
      const snippet = document.createElement("div");
      snippet.className = "result-snippet";
      renderMarkdown(snippet, result.snippet || "");
      card.appendChild(snippet);
      if (payload.content_type === "image" && payload.image_ref) {
        const image = document.createElement("img");
        image.className = "result-image";
        image.alt = payload.caption || "Document image";
        image.src = `/images/${encodeURIComponent(payload.image_ref)}`;
        card.appendChild(image);
      }
      details.appendChild(card);
    }
    container.appendChild(details);
  }

  function addSourceChips(container, sources) {
    if (!Array.isArray(sources) || sources.length === 0) return;
    const list = document.createElement("div");
    list.className = "source-list";
    for (const source of sources) {
      const chip = document.createElement("span");
      chip.className = "source-chip";
      chip.textContent = source.filename ? `[${source.index ?? ""}] ${source.filename}` : `Source ${source.index ?? ""}`;
      list.appendChild(chip);
    }
    container.appendChild(list);
  }

  function createMessageRow(message, index, chat) {
    const row = document.createElement("article");
    row.className = `message-row ${message.role}`;
    row.dataset.messageId = message.id;
    const content = document.createElement("div");
    content.className = "message-content";
    const bubble = document.createElement("div");
    bubble.className = `message-bubble${message.error ? " error-message" : ""}`;
    renderMarkdown(bubble, message.content);
    content.appendChild(bubble);
    if (message.role === "assistant") {
      addSourceChips(content, message.sources);
      addResultDetails(content, message.results);
      if (!message.error && !message.stopped) {
        const tools = document.createElement("div");
        tools.className = "message-tools";
        const copy = document.createElement("button");
        copy.className = "message-tool";
        copy.type = "button";
        copy.dataset.action = "copy";
        copy.dataset.messageId = message.id;
        copy.setAttribute("aria-label", "Copy response");
        copy.title = "Copy";
        copy.innerHTML = icons.copy;
        const regenerate = document.createElement("button");
        regenerate.className = "message-tool";
        regenerate.type = "button";
        regenerate.dataset.action = "regenerate";
        regenerate.dataset.chatId = chat.id;
        regenerate.dataset.messageIndex = String(index);
        regenerate.setAttribute("aria-label", "Regenerate response");
        regenerate.title = "Regenerate response";
        regenerate.innerHTML = icons.regenerate;
        tools.append(copy, regenerate);
        content.appendChild(tools);
      }
    }
    row.appendChild(content);
    return row;
  }

  function renderConversation(shouldScroll = false) {
    const chat = currentChat();
    const messages = chat?.messages || [];
    $("#welcome-screen").hidden = messages.length > 0;
    messageList.replaceChildren();
    if (chat) {
      messages.forEach((message, index) => {
        messageList.appendChild(createMessageRow(message, index, chat));
      });
    }
    if (generation?.chatId === activeChatId) {
      const row = document.createElement("article");
      row.className = "message-row assistant";
      const content = document.createElement("div");
      content.className = "message-content";
      const indicator = document.createElement("div");
      indicator.className = "typing-indicator";
      indicator.setAttribute("aria-label", "Thinking");
      indicator.innerHTML = "<span></span><span></span><span></span>";
      content.appendChild(indicator);
      row.appendChild(content);
      messageList.appendChild(row);
    }
    stopButton.hidden = !generation;
    sendButton.hidden = Boolean(generation);
    if (shouldScroll) requestAnimationFrame(() => { conversationView.scrollTop = conversationView.scrollHeight; });
  }

  function render() {
    app.classList.toggle("sidebar-collapsed", settings.collapsed && window.innerWidth > 760);
    $("#collapse-sidebar").setAttribute(
      "aria-label",
      settings.collapsed && window.innerWidth > 760 ? "Expand sidebar" : "Collapse sidebar",
    );
    $("#collapse-sidebar").title = settings.collapsed && window.innerWidth > 760 ? "Expand sidebar" : "Collapse sidebar";
    updateTheme();
    renderHistory();
    renderConversation();
    $("#response-mode").value = settings.mode;
    resizeInput();
  }

  function resizeInput() {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 220)}px`;
    input.style.overflowY = input.scrollHeight > 220 ? "auto" : "hidden";
  }

  function updateTitle(chat, firstMessage) {
    if (chat.messages.some((message) => message.role === "user")) return;
    const title = firstMessage.replace(/\s+/g, " ").trim();
    chat.title = title.length > 38 ? `${title.slice(0, 38).trimEnd()}…` : title || "New chat";
  }

  function addMessage(chat, role, content, extra = {}) {
    const message = { id: makeId(), role, content, ...extra };
    chat.messages.push(message);
    chat.updatedAt = Date.now();
    return message;
  }

  async function readJson(response) {
    let data;
    try {
      data = await response.json();
    } catch (error) {
      throw new Error("The server returned an unreadable response.");
    }
    if (!response.ok) {
      const reason = typeof data.detail === "string" ? data.detail : `Request failed (${response.status}).`;
      throw new Error(reason);
    }
    return data;
  }

  // Calls the existing RAG search API and stores the answer with its citations.
  async function requestAnswer(chat, query) {
    if (generation) stopGeneration("Stopped because a new request was started.");
    const request = { chatId: chat.id, controller: new AbortController() };
    generation = request;
    renderConversation(true);
    renderHistory();
    try {
      const response = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, top_k: 8 }),
        signal: request.controller.signal,
      });
      const data = await readJson(response);
      if (generation !== request) return;
      const results = Array.isArray(data.results) ? data.results : [];
      const sources = Array.isArray(data.answer_sources) ? data.answer_sources : [];
      let answer;
      if (settings.mode === "search") {
        answer = results.length
          ? `I found ${results.length} relevant source${results.length === 1 ? "" : "s"} in your knowledge base.`
          : "I couldn't find any matching documents in your knowledge base.";
      } else {
        answer = typeof data.answer === "string" && data.answer.trim()
          ? data.answer
          : results.length
            ? `I found ${results.length} relevant source${results.length === 1 ? "" : "s"}. The passages below may help answer your question.`
            : "I couldn't find relevant information in your knowledge base.";
      }
      const target = getChat(chat.id);
      if (!target) return;
      addMessage(target, "assistant", answer, { results, sources });
      target.updatedAt = Date.now();
      saveChats();
    } catch (error) {
      if (error.name !== "AbortError" && generation === request) {
        const target = getChat(chat.id);
        if (target) {
          addMessage(target, "assistant", `I couldn't complete that request: ${error.message}`, { error: true });
          saveChats();
        }
      }
    } finally {
      if (generation === request) {
        generation = null;
        renderHistory();
        if (activeChatId === chat.id) renderConversation(true);
        else renderConversation();
      }
    }
  }

  function stopGeneration(reason = "Generation stopped.") {
    if (!generation) return;
    const request = generation;
    generation = null;
    request.controller.abort();
    const chat = getChat(request.chatId);
    if (chat) {
      addMessage(chat, "assistant", reason, { stopped: true });
      saveChats();
    }
    renderHistory();
    renderConversation(true);
  }

  async function submitMessage(text) {
    const query = text.trim();
    if (!query) return;
    const chat = currentChat() || createChat();
    activeChatId = chat.id;
    updateTitle(chat, query);
    addMessage(chat, "user", query);
    saveChats();
    input.value = "";
    resizeInput();
    renderHistory();
    renderConversation(true);
    await requestAnswer(chat, query);
  }

  async function regenerate(chatId, messageIndex) {
    const chat = getChat(chatId);
    if (!chat) return;
    let userIndex = messageIndex - 1;
    while (userIndex >= 0 && chat.messages[userIndex].role !== "user") userIndex -= 1;
    if (userIndex < 0) return;
    const query = chat.messages[userIndex].content;
    chat.messages.splice(userIndex + 1);
    activeChatId = chat.id;
    saveChats();
    render();
    await requestAnswer(chat, query);
  }

  async function refreshHealth() {
    const health = $("#health");
    const label = health.querySelector(".health-text");
    try {
      const response = await fetch("/api/health");
      const data = await readJson(response);
      health.dataset.state = "ok";
      label.textContent = `Ready · ${data.documents_count ?? 0} documents`;
      health.title = `${data.points_count ?? 0} indexed passages`;
      $("#topbar-status").textContent = `${data.documents_count ?? 0} documents in your knowledge base`;
    } catch (error) {
      health.dataset.state = "error";
      label.textContent = "Knowledge base unavailable";
      health.title = error.message;
      $("#topbar-status").textContent = "Knowledge base unavailable";
    }
  }

  async function uploadFiles(files) {
    if (!files.length) return;
    const notice = $("#upload-notice");
    notice.hidden = false;
    notice.classList.remove("has-error");
    notice.textContent = `Adding ${files.length} document${files.length === 1 ? "" : "s"}…`;
    const formData = new FormData();
    for (const file of files) formData.append("files", file);
    try {
      const response = await fetch("/api/ingest", { method: "POST", body: formData });
      const data = await readJson(response);
      const results = Array.isArray(data.results) ? data.results : [];
      const succeeded = results.filter((result) => !result.error);
      const failed = results.filter((result) => result.error);
      const detail = [
        ...succeeded.map((result) => `${result.filename}: ${result.chunks_count} chunks added`),
        ...failed.map((result) => `${result.filename}: ${result.error}`),
      ];
      notice.textContent = detail.join(" · ") || "No documents were processed.";
      notice.classList.toggle("has-error", failed.length > 0);
      window.clearTimeout(uploadTimer);
      uploadTimer = window.setTimeout(() => { notice.hidden = true; }, 9000);
      if (failed.length) showToast(`${failed.length} document${failed.length === 1 ? "" : "s"} could not be added.`);
      else showToast(`${succeeded.length} document${succeeded.length === 1 ? "" : "s"} added.`);
      await refreshHealth();
    } catch (error) {
      notice.textContent = `Could not add documents: ${error.message}`;
      notice.classList.add("has-error");
      showToast(`Document upload failed: ${error.message}`);
    }
  }

  async function copyMessage(messageId) {
    const chat = currentChat();
    const message = chat?.messages.find((item) => item.id === messageId);
    if (!message) return;
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(message.content);
      } else {
        const helper = document.createElement("textarea");
        helper.value = message.content;
        helper.style.position = "fixed";
        helper.style.opacity = "0";
        document.body.appendChild(helper);
        helper.select();
        const copied = document.execCommand("copy");
        helper.remove();
        if (!copied) throw new Error("Clipboard access is unavailable.");
      }
      showToast("Response copied.");
    } catch (error) {
      showToast(`Couldn't copy response: ${error.message}`);
    }
  }

  function closeMobileSidebar() {
    app.classList.remove("mobile-sidebar-open");
  }

  $("#new-chat").addEventListener("click", () => {
    activeChatId = createChat().id;
    closeMobileSidebar();
    render();
    input.focus();
  });

  $("#toggle-search").addEventListener("click", () => {
    if (settings.collapsed && window.innerWidth > 760) {
      settings.collapsed = false;
      saveSettings();
      render();
    }
    const wrap = $("#chat-search-wrap");
    wrap.hidden = !wrap.hidden;
    if (wrap.hidden) {
      $("#chat-search").value = "";
      renderHistory();
    } else {
      $("#chat-search").focus();
    }
  });
  $("#chat-search").addEventListener("input", renderHistory);

  historyList.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    const row = event.target.closest(".history-item");
    if (!button || !row) return;
    const chat = getChat(row.dataset.chatId);
    if (!chat) return;
    if (button.dataset.action === "delete") {
      if (!window.confirm(`Delete "${chat.title || "New chat"}"?`)) return;
      chats = chats.filter((item) => item.id !== chat.id);
      if (activeChatId === chat.id) activeChatId = (chats[0] || createChat()).id;
      saveChats();
      render();
      return;
    }
    activeChatId = chat.id;
    closeMobileSidebar();
    render();
  });

  $("#collapse-sidebar").addEventListener("click", () => {
    if (window.innerWidth <= 760) {
      closeMobileSidebar();
      return;
    }
    settings.collapsed = !settings.collapsed;
    saveSettings();
    render();
    $("#collapse-sidebar").setAttribute(
      "aria-label",
      settings.collapsed ? "Expand sidebar" : "Collapse sidebar",
    );
    $("#collapse-sidebar").title = settings.collapsed ? "Expand sidebar" : "Collapse sidebar";
  });
  $("#mobile-menu").addEventListener("click", () => app.classList.add("mobile-sidebar-open"));
  $("#sidebar-backdrop").addEventListener("click", closeMobileSidebar);
  $("#theme-toggle").addEventListener("click", () => {
    settings.theme = settings.theme === "dark" ? "light" : "dark";
    saveSettings();
    updateTheme();
  });
  $("#response-mode").addEventListener("change", (event) => {
    settings.mode = event.target.value === "search" ? "search" : "auto";
    saveSettings();
  });

  $("#upload-documents").addEventListener("click", () => $("#files").click());
  $("#attach-button").addEventListener("click", () => $("#files").click());
  $("#files").addEventListener("change", async (event) => {
    await uploadFiles(Array.from(event.target.files || []));
    event.target.value = "";
  });

  $("#message-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    await submitMessage(input.value);
  });
  input.addEventListener("input", resizeInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      $("#message-form").requestSubmit();
    }
  });
  stopButton.addEventListener("click", () => stopGeneration());

  document.querySelector(".suggestion-grid").addEventListener("click", (event) => {
    const suggestion = event.target.closest("[data-prompt]");
    if (suggestion) void submitMessage(suggestion.dataset.prompt);
  });

  messageList.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    if (button.dataset.action === "copy") await copyMessage(button.dataset.messageId);
    if (button.dataset.action === "regenerate") {
      await regenerate(button.dataset.chatId, Number(button.dataset.messageIndex));
    }
  });

  $("#voice-button").addEventListener("click", () => {
    if (voiceRecognition) {
      voiceRecognition.stop();
      voiceRecognition = null;
      $("#voice-button").classList.remove("recording");
      return;
    }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      showToast("Voice input is not supported by this browser.");
      return;
    }
    voiceRecognition = new SpeechRecognition();
    voiceRecognition.lang = navigator.language || "en-US";
    voiceRecognition.interimResults = false;
    voiceRecognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript;
      if (transcript) {
        input.value = `${input.value}${input.value ? " " : ""}${transcript}`;
        resizeInput();
        input.focus();
      }
    };
    voiceRecognition.onerror = (event) => showToast(`Voice input error: ${event.error || "recognition failed"}`);
    voiceRecognition.onend = () => {
      voiceRecognition = null;
      $("#voice-button").classList.remove("recording");
    };
    voiceRecognition.start();
    $("#voice-button").classList.add("recording");
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeMobileSidebar();
  });
  window.addEventListener("resize", () => {
    const collapsed = settings.collapsed && window.innerWidth > 760;
    app.classList.toggle("sidebar-collapsed", collapsed);
    $("#collapse-sidebar").setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
    $("#collapse-sidebar").title = collapsed ? "Expand sidebar" : "Collapse sidebar";
  });

  render();
  void refreshHealth();
})();
