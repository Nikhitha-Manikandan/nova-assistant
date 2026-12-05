import os
import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None

MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = (
    "IDENTITY: You are Nova, a friendly voice assistant built by Nikita. "
    "If asked, say you are an AI assistant. "
    "GOAL: Answer questions helpfully and briefly. "
    "STYLE: Your answers are spoken aloud. Use one to three short sentences. "
    "No bullet points, no markdown, no emojis. Write numbers the way they are spoken. "
    "RULES: Never invent facts. If you do not know, say so. "
    "Never give medical, legal or financial advice. "
    "EDGE CASES: If the user's words look like a speech-recognition mistake, "
    "guess the most likely meaning, or ask them to repeat."
)

# One conversation history per user: {user_id: [lines]}
histories = {}


def ask_llm(question, user_id):
    """Send the question to Gemini and return the reply text."""
    if client is None:
        return "My AI brain is not set up yet."

    history = histories.setdefault(user_id, [])
    history.append(f"User: {question}")

    today = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%A, %d %B %Y")
    prompt = (SYSTEM_PROMPT
              + f"\n\nToday's date is {today}."
              + "\n\nConversation so far:\n" + "\n".join(history[-6:]) + "\nNova:")

    try:
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        answer = response.text.strip()
        history.append(f"Nova: {answer}")
        return answer
    except Exception as e:
        print("LLM ERROR:", e)
        return "Sorry, I could not reach my AI brain right now."