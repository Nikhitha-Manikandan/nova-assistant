import time
from collections import defaultdict, deque

from flask import Flask, request, jsonify, render_template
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

    if not message:
        return jsonify({"reply": "I did not catch that.", "open_url": None}), 400

    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if too_many_requests(ip):
        return jsonify({"reply": "You are sending messages too fast. Please wait a minute.", "open_url": None}), 429

    reply, url = handle_command(message.lower(), user_id)
    if reply is None:
        reply = ask_llm(message, user_id)

    database.log_command(user_id, message, reply)
    return jsonify({"reply": reply, "open_url": url})


if __name__ == "__main__":
    app.run(debug=True)