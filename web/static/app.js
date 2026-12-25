
const API_URL = "http://127.0.0.1:8000";

const input = document.getElementById("messageInput");
const messages = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const sendButton = document.getElementById("sendButton");

function addMessage(role, content) {
    const div = document.createElement("div");
    div.className = `message ${role}`;

    const title = document.createElement("strong");
    title.textContent = role === "user" ? "YOU" : "DOOM";

    const body = document.createElement("div");
    body.textContent = content;

    div.append(title, body);
    messages.appendChild(div);
    div.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function sendMessage() {
    const message = input.value.trim();

    if (!message || sendButton.disabled) return;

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
        const response = await fetch(`${API_URL}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }

        const data = await response.json();

        loading.remove();
        addMessage("assistant", data.response);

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

function newChat() {
    if (!confirm("Start a new conversation?")) return;

    messages.replaceChildren();
    welcome.style.display = "block";
}

document.querySelectorAll("nav a").forEach(link => {
    link.addEventListener("click", event => {
        event.preventDefault();

        document.querySelectorAll("nav a").forEach(item => {
            item.classList.remove("active");
        });

        link.classList.add("active");

        alert("This module will be implemented in a future version.");
    });
});
