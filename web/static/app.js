const API_URL = window.location.origin;

const input = document.getElementById("messageInput");
const messages = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const sendButton = document.getElementById("sendButton");
const conversationList = document.getElementById("conversationList");

let currentSessionId = null;
let isSending = false;

marked.setOptions({ gfm: true, breaks: true });

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    if (!response.ok) {
        let detail = `API error: ${response.status}`;
        try {
            const errorData = await response.json();
            detail = errorData.detail || detail;
        } catch (_) {
            // Keep the fallback message when the response is not JSON.
        }
        throw new Error(detail);
    }

    return response.json();
}

function addMessage(role, content) {
    const messageElement = document.createElement("div");
    messageElement.className = `message ${role}`;

    const title = document.createElement("strong");
    title.textContent = role === "user" ? "YOU" : "DOOM";

    const body = document.createElement("div");
    body.innerHTML = DOMPurify.sanitize(marked.parse(String(content ?? "")));

    body.querySelectorAll("pre > code").forEach(code => {
        const pre = code.parentElement;
        if (!pre || !pre.parentNode) return;

        const languageClass = [...code.classList].find(name => name.startsWith("language-"));
        const language = languageClass ? languageClass.slice("language-".length) : "code";

        if (window.hljs) {
            if (language && window.hljs.getLanguage(language)) {
                window.hljs.highlightElement(code);
            } else {
                window.hljs.highlightElement(code);
            }
        }

        const wrapper = document.createElement("div");
        wrapper.className = "code-block";

        const header = document.createElement("div");
        header.className = "code-block-header";

        const label = document.createElement("span");
        label.className = "code-language";
        label.textContent = language.toUpperCase();

        const copyButton = document.createElement("button");
        copyButton.type = "button";
        copyButton.className = "copy-code";
        copyButton.textContent = "Copy";
        copyButton.addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(code.textContent || "");
                copyButton.textContent = "Copied!";
                copyButton.classList.add("copied");
                window.setTimeout(() => {
                    copyButton.textContent = "Copy";
                    copyButton.classList.remove("copied");
                }, 1800);
            } catch (error) {
                console.error("Could not copy code:", error);
                copyButton.textContent = "Copy failed";
            }
        });

        header.append(label, copyButton);
        pre.parentNode.insertBefore(wrapper, pre);
        wrapper.append(header, pre);
    });

    messageElement.append(title, body);
    messages.appendChild(messageElement);
    messageElement.scrollIntoView({ behavior: "smooth", block: "end" });
    return messageElement;
}

async function loadSessions() {
    try {
        const data = await apiRequest("/sessions");
        conversationList.replaceChildren();

        if (!data.sessions.length) {
            const empty = document.createElement("p");
            empty.className = "empty-conversations";
            empty.textContent = "Your saved conversations will appear here.";
            conversationList.appendChild(empty);
            return data.sessions;
        }

        data.sessions.forEach(session => {
            const item = document.createElement("div");
            item.className = "conversation-item";
            if (session.id === currentSessionId) item.classList.add("active");

            const title = document.createElement("span");
            title.className = "conversation-title";
            title.textContent = session.title || "Conversation";
            title.title = title.textContent;

            const deleteButton = document.createElement("button");
            deleteButton.type = "button";
            deleteButton.className = "delete-chat";
            deleteButton.textContent = "×";
            deleteButton.title = "Delete conversation";
            deleteButton.setAttribute("aria-label", `Delete ${title.textContent}`);
            deleteButton.disabled = isSending;
            deleteButton.addEventListener("click", event => {
                event.stopPropagation();
                deleteSession(session.id);
            });

            item.append(title, deleteButton);
            item.addEventListener("click", () => switchSession(session.id));
            item.setAttribute("role", "button");
            item.tabIndex = 0;
            item.addEventListener("keydown", event => {
                if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    switchSession(session.id);
                }
            });
            conversationList.appendChild(item);
        });

        return data.sessions;
    } catch (error) {
        console.error("Could not load conversations:", error);
        conversationList.replaceChildren();
        const message = document.createElement("p");
        message.className = "empty-conversations";
        message.textContent = "Unable to load conversations. Check that DOOM is running.";
        conversationList.appendChild(message);
        return [];
    }
}

// A new conversation is only a browser-side draft. No API call or DB row is created.
async function newChat() {
    if (isSending) return;
    currentSessionId = null;
    localStorage.removeItem("doom_session_id");
    input.value = "";
    messages.replaceChildren();
    welcome.style.display = "block";
    await loadSessions();
    input.focus();
}

async function switchSession(sessionId) {
    if (!sessionId || sessionId === currentSessionId || isSending) return;

    const previousSessionId = currentSessionId;
    currentSessionId = sessionId;
    input.value = "";
    messages.replaceChildren();
    welcome.style.display = "none";

    try {
        const data = await apiRequest(`/sessions/${encodeURIComponent(sessionId)}/messages`);
        if (currentSessionId !== sessionId) return;
        messages.replaceChildren();

        if (!data.messages.length) {
            // Empty legacy rows are not listed, but keep the screen safe if one is opened.
            currentSessionId = null;
            welcome.style.display = "block";
        } else {
            data.messages.forEach(message => {
                addMessage(message.role === "user" ? "user" : "assistant", message.content);
            });
        }
        await loadSessions();
    } catch (error) {
        console.error("Could not load conversation:", error);
        currentSessionId = null;
        messages.replaceChildren();
        if (previousSessionId) {
            await switchSession(previousSessionId);
        } else {
            welcome.style.display = "block";
            alert("Could not load this conversation.");
        }
    }
}

async function deleteSession(sessionId) {
    if (isSending) return;
    if (!confirm("Delete this conversation permanently? This cannot be undone.")) return;

    try {
        await apiRequest(`/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
        if (sessionId === currentSessionId) {
            currentSessionId = null;
            input.value = "";
            messages.replaceChildren();
            welcome.style.display = "block";
        }
        await loadSessions();
        input.focus();
    } catch (error) {
        console.error("Could not delete conversation:", error);
        alert(`Could not delete the conversation: ${error.message}`);
    }
}

async function sendMessage() {
    const message = input.value.trim();
    if (!message || isSending) return;

    const sessionIdAtSend = currentSessionId;
    welcome.style.display = "none";
    input.value = "";
    addMessage("user", message);

    isSending = true;
    sendButton.disabled = true;
    sendButton.textContent = "…";
    input.disabled = true;

    const loading = document.createElement("div");
    loading.className = "message assistant loading-message";
    loading.textContent = "DOOM is thinking…";
    messages.appendChild(loading);

    try {
        const data = await apiRequest("/chat", {
            method: "POST",
            body: JSON.stringify({ message, session_id: sessionIdAtSend })
        });

        loading.remove();
        currentSessionId = data.session_id;
        addMessage("assistant", data.response);
        await loadSessions();
    } catch (error) {
        loading.textContent = `DOOM couldn't complete that request: ${error.message}`;
        console.error("DOOM chat request failed:", error);
    } finally {
        isSending = false;
        sendButton.disabled = false;
        sendButton.textContent = "↑";
        input.disabled = false;
        input.focus();
    }
}

function suggest(message) {
    input.value = message;
    sendMessage();
}

function handleKey(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

async function initializeDashboard() {
    // Each page launch begins with a clean, unsaved draft. History stays in the sidebar.
    currentSessionId = null;
    localStorage.removeItem("doom_session_id");
    messages.replaceChildren();
    welcome.style.display = "block";
    await loadSessions();
    input.focus();
}

// Workspace navigation remains visible; non-chat modules are clearly marked as planned.
document.querySelectorAll("nav a").forEach(link => {
    link.addEventListener("click", event => {
        event.preventDefault();
        document.querySelectorAll("nav a").forEach(item => item.classList.remove("active"));
        link.classList.add("active");

        if (link.dataset.page !== "chat") {
            alert(`${link.textContent.trim()} will be available in a future DOOM module update.`);
        }
    });
});

initializeDashboard();
