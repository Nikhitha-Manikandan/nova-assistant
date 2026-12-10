import io
import time
from collections import defaultdict, deque

from flask import Flask, request, jsonify, render_template, Response
from gtts import gTTS
from dotenv import load_dotenv

load_dotenv()

import database
from llm import ask_llm

app = Flask(__name__)
database.init_db()

hits = defaultdict(deque)
LIMIT = 20      # messages allowed
WINDOW = 60     # per this many seconds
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


def client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()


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

    if too_many_requests(client_ip()):
        return jsonify({"reply": "You are sending messages too fast. Please wait a minute.",
                        "open_url": None}), 429

    screen, spoken, url, tools = ask_llm(message, user_id, lang)

    database.log_command(user_id, message, screen)
    return jsonify({"reply": screen, "speak": spoken, "open_url": url, "tools": tools})


@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()[:500]
    lang = data.get("lang")
    if lang not in ("ta", "hi") or not text:
        return jsonify({"error": "bad request"}), 400

    if too_many_requests("tts:" + client_ip()):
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