import asyncio
from dedalus_labs import AsyncDedalus, DedalusRunner
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template_string

load_dotenv()

app = Flask(__name__)

# TODOs, fill these out.
SYSTEM_PROMPT = """You are a helpful assistant."""
MODEL_ID = ""
MCP_SERVERS = [""]


async def call_dedalus(user_message: str) -> str:
    """
    Wraps the original runner logic, but prepends the system prompt
    to whatever the user typed in the web UI.
    """
    client = AsyncDedalus()
    runner = DedalusRunner(client)

    full_input = f"{SYSTEM_PROMPT}\n\nUser: {user_message}"

    result = await runner.run(
        input=full_input,
        model=MODEL_ID,
        mcp_servers=MCP_SERVERS,
    )

    return result.final_output


def run_dedalus_sync(user_message: str) -> str:
    """
    Run the async Dedalus call in a blocking way for Flask.
    """
    return asyncio.run(call_dedalus(user_message))


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Dedalus MCP Chat</title>
    <style>
        body {
            font-family: sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 1.5rem;
            background: #111;
            color: #eee;
        }
        h1 {
            text-align: center;
        }
        #chat-container {
            border: 1px solid #444;
            border-radius: 8px;
            padding: 1rem;
            height: 60vh;
            overflow-y: auto;
            background: #181818;
        }
        .message {
            margin-bottom: 0.75rem;
            padding: 0.5rem 0.75rem;
            border-radius: 6px;
            max-width: 80%;
            white-space: pre-wrap;
        }
        .user {
            background: #2b5cff;
            margin-left: auto;
        }
        .assistant {
            background: #333;
            margin-right: auto;
        }
        #input-container {
            margin-top: 1rem;
            display: flex;
            gap: 0.5rem;
        }
        #message-input {
            flex: 1;
            padding: 0.5rem;
            border-radius: 6px;
            border: 1px solid #444;
            background: #000;
            color: #eee;
        }
        button {
            padding: 0.5rem 1rem;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            background: #2b5cff;
            color: white;
            font-weight: 600;
        }
        button:disabled {
            opacity: 0.6;
            cursor: default;
        }
    </style>
</head>
<body>
    <h1>Dedalus MCP Chat</h1>
    <div id="chat-container"></div>

    <div id="input-container">
        <textarea id="message-input" rows="2" placeholder="Type your prompt..."></textarea>
        <button id="send-btn">Send</button>
    </div>

    <script>
        const chatContainer = document.getElementById("chat-container");
        const messageInput = document.getElementById("message-input");
        const sendBtn = document.getElementById("send-btn");

        function appendMessage(text, role) {
            const div = document.createElement("div");
            div.classList.add("message", role);
            div.textContent = text;
            chatContainer.appendChild(div);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }

        async function sendMessage() {
            const text = messageInput.value.trim();
            if (!text) return;

            appendMessage(text, "user");
            messageInput.value = "";
            sendBtn.disabled = true;

            try {
                const res = await fetch("/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message: text })
                });

                const data = await res.json();
                if (res.ok) {
                    appendMessage(data.response, "assistant");
                } else {
                    appendMessage("Error: " + (data.error || "Unknown error"), "assistant");
                }
            } catch (err) {
                appendMessage("Network error: " + err.message, "assistant");
            } finally {
                sendBtn.disabled = false;
                messageInput.focus();
            }
        }

        sendBtn.addEventListener("click", sendMessage);
        messageInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    </script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    try:
        response_text = run_dedalus_sync(user_message)
        return jsonify({"response": response_text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=4000)
