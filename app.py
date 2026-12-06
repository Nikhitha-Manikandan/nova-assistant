import time
from collections import defaultdict, deque

import io
from flask import Flask, request, jsonify, render_template, Response
from gtts import gTTS
from dotenv import load_dotenv

load_dotenv()

import database
from commands import handle_command
from llm import ask_llm

app = Flask(__name__)
database.init_db()

hits = defaultdict(deque)
LIMIT = 20      # messages allowed
WINDOW = 60     # per this many seconds
RECIPE_WORDS = ["recipe", "how to cook", "how to make", "how do i cook", "how do i make", "ingredients for"]
LANGUAGES = ("en", "ta", "hi")


def too_many_requests(key):
    now = time.time()
    q = hits[key]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        return True
    q.append(now)
    return False


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()[:300]
    user_id = (data.get("user_id") or "guest").strip()[:64]
    lang = (data.get("lang") or "en").strip()[:5]
    if lang not in LANGUAGES:
        lang = "en"

    if not message:
        return jsonify({"reply": "I did not catch that.", "open_url": None}), 400

    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if too_many_requests(ip):
        return jsonify({"reply": "You are sending messages too fast. Please wait a minute.", "open_url": None}), 429

    lowered = message.lower()
    is_note = lowered.startswith("add note") or lowered.startswith("add reminder")
    if lang == "en" and not is_note and any(w in lowered for w in RECIPE_WORDS):
        recipe, _, _ = ask_llm(message, user_id, detailed=True)
        database.log_command(user_id, message, recipe)
        return jsonify({
            "reply": recipe,
            "open_url": None,
            "tools": [],
            "speak": "Here is the recipe. You can read the steps on the screen.",
        })

    # The keyword commands only understand English, so other languages go straight to the AI
    if lang == "en":
        reply, url = handle_command(lowered, user_id)
    else:
        reply, url = None, None

    tools = []
    if reply is None:
        reply, url, tools = ask_llm(message, user_id, lang=lang)

    database.log_command(user_id, message, reply)
    return jsonify({"reply": reply, "open_url": url, "tools": tools})

@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()[:500]
    lang = data.get("lang")
    if lang not in ("ta", "hi") or not text:
        return jsonify({"error": "bad request"}), 400

    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if too_many_requests("tts:" + ip):
        return jsonify({"error": "too many requests"}), 429

    try:
        buffer = io.BytesIO()
        gTTS(text=text, lang=lang).write_to_fp(buffer)
        return Response(buffer.getvalue(), mimetype="audio/mpeg")
    except Exception as e:
        print("TTS ERROR:", e)
        return jsonify({"error": "tts failed"}), 500
    
if __name__ == "__main__":
    app.run(debug=True)