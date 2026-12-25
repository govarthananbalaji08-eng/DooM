
const API_URL = window.location.origin;

const input = document.getElementById("messageInput");
const messages = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const sendButton = document.getElementById("sendButton");
const conversationList = document.getElementById("conversationList");

let currentSessionId = null;


// API helper
async function apiRequest(endpoint, options = {}) {

    const response = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }

    return response.json();
}


// Display a message
function addMessage(role, content) {

    const div = document.createElement("div");
    div.className = `message ${role}`;

    const title = document.createElement("strong");
    title.textContent = role === "user" ? "YOU" : "DOOM";

    const body = document.createElement("div");
    body.textContent = content;

    div.append(title, body);
    messages.appendChild(div);

    div.scrollIntoView({
        behavior: "smooth",
        block: "end"
    });
}


// Load saved conversations
async function loadSessions() {

    try {

        const data = await apiRequest("/sessions");

        conversationList.replaceChildren();

        if (data.sessions.length === 0) {

            conversationList.innerHTML =
                '<p class="empty-conversations">No conversations yet.</p>';

            return data.sessions;
        }

        data.sessions.forEach(session => {

            const item = document.createElement("div");

            item.className = "conversation-item";

            if (session.id === currentSessionId) {
                item.classList.add("active");
            }

            const title = document.createElement("span");

            title.className = "conversation-title";
            title.textContent = session.title || "New conversation";

            title.title = title.textContent;

            title.addEventListener("click", () => {
                switchSession(session.id);
            });

            const deleteButton = document.createElement("button");

            deleteButton.className = "delete-chat";
            deleteButton.textContent = "×";
            deleteButton.title = "Delete conversation";

            deleteButton.addEventListener("click", event => {
                event.stopPropagation();
                deleteSession(session.id);
            });

            item.addEventListener("click", () => {
                switchSession(session.id);
            });

            item.append(title, deleteButton);

            conversationList.appendChild(item);

        });

        return data.sessions;

    } catch (error) {

        console.error("Could not load conversations:", error);

        conversationList.innerHTML =
            '<p class="empty-conversations">Unable to load conversations.</p>';

        return [];
    }
}


// Create a new conversation
async function newChat() {

    if (currentSessionId && messages.children.length > 0) {

        if (!confirm("Start a new conversation?")) {
            return;
        }
    }

    try {

        const data = await apiRequest("/sessions", {
            method: "POST"
        });

        currentSessionId = data.session_id;

        localStorage.setItem("doom_session_id", currentSessionId);

        messages.replaceChildren();

        welcome.style.display = "block";

        await loadSessions();

        input.focus();

    } catch (error) {

        console.error(error);

        alert("Could not create a new conversation.");

    }
}


// Switch to another conversation
async function switchSession(sessionId) {

    if (!sessionId) return;

    if (sessionId === currentSessionId) return;

    try {

        currentSessionId = sessionId;

        localStorage.setItem("doom_session_id", sessionId);

        messages.replaceChildren();

        welcome.style.display = "none";

        const data = await apiRequest(
            `/sessions/${sessionId}/messages`
        );

        messages.replaceChildren();

        if (data.messages.length === 0) {

            welcome.style.display = "block";

        } else {

            data.messages.forEach(message => {

                const role =
                    message.role === "user" ? "user" : "assistant";

                addMessage(role, message.content);

            });

        }

        await loadSessions();

    } catch (error) {

        console.error(error);

        alert("Could not load this conversation.");

    }
}


// Delete a conversation
async function deleteSession(sessionId) {

    if (!confirm("Delete this conversation permanently?")) {
        return;
    }

    try {

        await apiRequest(`/sessions/${sessionId}`, {
            method: "DELETE"
        });

        if (sessionId === currentSessionId) {

            currentSessionId = null;

            localStorage.removeItem("doom_session_id");

            messages.replaceChildren();

            welcome.style.display = "block";

        }

        const sessions = await loadSessions();

        if (!currentSessionId && sessions.length > 0) {

            await switchSession(sessions[0].id);

        } else if (!currentSessionId) {

            await newChat();

        }

    } catch (error) {

        console.error(error);

        alert("Could not delete the conversation.");

    }
}


// Send message to DOOM
async function sendMessage() {

    const message = input.value.trim();

    if (!message || sendButton.disabled) return;

    if (!currentSessionId) {

        alert("Please create a conversation first.");

        return;
    }

    welcome.style.display = "none";

    input.value = "";

    addMessage("user", message);

    sendButton.disabled = true;
    sendButton.textContent = "...";

    const loading = document.createElement("div");

    loading.className = "message assistant";
    loading.textContent = "DOOM is thinking...";

    messages.appendChild(loading);

    try {

        const data = await apiRequest("/chat", {

            method: "POST",

            body: JSON.stringify({
                message: message,
                session_id: currentSessionId
            })

        });

        loading.remove();

        addMessage("assistant", data.response);

        await loadSessions();

    } catch (error) {

        loading.textContent =
            "Connection failed. Check whether the DOOM API is running.";

        console.error(error);

    } finally {

        sendButton.disabled = false;
        sendButton.textContent = "↑";

        input.focus();

    }
}


// Suggestion buttons
function suggest(message) {

    input.value = message;

    sendMessage();

}


// Enter to send
function handleKey(event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendMessage();

    }

}


// Initial dashboard setup
async function initializeDashboard() {

    const sessions = await loadSessions();

    const savedSessionId = localStorage.getItem("doom_session_id");

    const savedSessionExists = sessions.some(
        session => session.id === savedSessionId
    );

    if (savedSessionExists) {

        await switchSession(savedSessionId);

    } else if (sessions.length > 0) {

        await switchSession(sessions[0].id);

    } else {

        await newChat();

    }

}


// Workspace navigation
document.querySelectorAll("nav a").forEach(link => {

    link.addEventListener("click", event => {

        event.preventDefault();

        document.querySelectorAll("nav a").forEach(item => {
            item.classList.remove("active");
        });

        link.classList.add("active");

        if (link.dataset.page !== "chat") {

            alert("This module will be implemented in a future version.");

        }

    });

});


// Start DOOM dashboard
initializeDashboard();
