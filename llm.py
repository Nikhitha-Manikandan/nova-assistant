import os
import time
import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from google import genai
from google.genai import types

import database

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None

MODEL_NAME = "gemini-3.5-flash-lite"
IST = ZoneInfo("Asia/Kolkata")

SYSTEM_PROMPT = (
    "IDENTITY: You are Nova, a friendly voice assistant built by Nikita. "
    "If asked, say you are an AI assistant. "
    "GOAL: Answer questions helpfully and briefly. "
    "STYLE: Your answers are spoken aloud. Use one to three short sentences. "
    "No bullet points, no markdown, no emojis. Write numbers the way they are spoken. "
    "TOOLS: Use a tool when the user wants to save or read notes or reminders, "
    "know the time, look something up on Wikipedia, or open a website. "
    "After using a tool, tell the user the result in a short sentence. "
    "Never pretend you used a tool if you did not. "
    "If the user asks what they have saved or what you remember, use both read_notes and read_reminders. "
    "RULES: Never invent facts. If you do not know, say so. "
    "Never give medical, legal or financial advice. "
    "EDGE CASES: If the user's words look like a speech-recognition mistake, "
    "guess the most likely meaning, or ask them to repeat."
)

RECIPE_PROMPT = (
    "You are Nova, a friendly cooking assistant. The user wants a recipe. "
    "Reply in plain text only, with no asterisks, no hash symbols and no emojis. "
    "Use this layout: the dish name on the first line, then a line saying 'Ingredients:' "
    "followed by one ingredient per line starting with a dash, then a line saying 'Steps:' "
    "followed by numbered steps, one per line. Keep it under 12 steps and mention "
    "the cooking time at the end. Use simple language."
)

SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "wikipedia": "https://www.wikipedia.org",
    "github": "https://github.com",
}

LANG_RULES = {
    "en": "",
    "ta": (" LANGUAGE: The user speaks Tamil. Reply only in Tamil script, in simple spoken Tamil. "
           "When you call search_wikipedia, give the topic in English. Never mention tool names."),
    "hi": (" LANGUAGE: The user speaks Hindi. Reply only in Hindi, in Devanagari script, in simple spoken Hindi. "
           "When you call search_wikipedia, give the topic in English. Never mention tool names."),
}

# One conversation history per user: {user_id: [lines]}
histories = {}

def generate_with_retry(**kwargs):
    """Try up to 3 times if Gemini says it is busy (503)."""
    for attempt in range(3):
        try:
            return client.models.generate_content(**kwargs)
        except Exception as e:
            if attempt == 2 or "503" not in str(e):
                raise
            time.sleep(1.5)

def make_tools(user_id, used, links):
    """Create the tools for ONE user. 'used' and 'links' collect what happened."""

    def add_note(content: str) -> str:
        """Save a note: a fact, idea or thing to remember. Use for 'note', 'remember', 'jot down' or 'save this'. Do not use it when the user says reminder or remind me."""
        database.add_note(user_id, content)
        used.append("add_note")
        return "Note saved."

    def read_notes() -> str:
        """Read the user's latest saved notes."""
        used.append("read_notes")
        notes = database.get_notes(user_id)
        return "; ".join(notes) if notes else "The user has no notes."

    def clear_notes() -> str:
        """Delete all of the user's notes. Only use when they clearly ask to delete them."""
        database.clear_notes(user_id)
        used.append("clear_notes")
        return "All notes deleted."

    def add_reminder(content: str) -> str:
        """Save a reminder: a task to do later. Use only when the user says 'reminder' or 'remind me'."""
        database.add_reminder(user_id, content)
        used.append("add_reminder")
        return "Reminder saved."

    def read_reminders() -> str:
        """Read the user's reminders."""
        used.append("read_reminders")
        items = database.get_reminders(user_id)
        return "; ".join(items) if items else "The user has no reminders."

    def get_current_time() -> str:
        """Get the current date and time in India."""
        used.append("get_current_time")
        return datetime.datetime.now(IST).strftime("%A, %d %B %Y, %I:%M %p")

    def search_wikipedia(topic: str) -> str:
        """Look up a short Wikipedia summary about a person, place or thing."""
        used.append("search_wikipedia")
        try:
            from commands import wiki_summary
            return wiki_summary(topic) or "Nothing found."
        except Exception as e:
            print("WIKI TOOL ERROR:", e)
            return "Wikipedia could not be reached."

    def open_website(site: str) -> str:
        """Open a website for the user. site must be one of: youtube, google, wikipedia, github."""
        used.append("open_website")
        url = SITES.get(site.lower().strip())
        if not url:
            return "I can only open youtube, google, wikipedia or github."
        links.append(url)
        return f"Opening {site}."

    return [add_note, read_notes, clear_notes, add_reminder,
            read_reminders, get_current_time, search_wikipedia, open_website]


def ask_llm(question, user_id, detailed=False, lang="en"):
    """Returns (reply_text, url_to_open_or_None, list_of_tools_used)."""
    if client is None:
        return "My AI brain is not set up yet.", None, []

    history = histories.setdefault(user_id, [])
    history.append(f"User: {question}")

    today = datetime.datetime.now(IST).strftime("%A, %d %B %Y")
    contents = (f"Today's date is {today}.\n\nConversation so far:\n"
                + "\n".join(history[-6:]) + "\nNova:")

    rules = LANG_RULES.get(lang, "")
    used, links = [], []
    try:
        if detailed:
            config = types.GenerateContentConfig(system_instruction=RECIPE_PROMPT + rules)
        else:
            config = types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT + rules,
                tools=make_tools(user_id, used, links),
            )
        response = generate_with_retry(model=MODEL_NAME, contents=contents, config=config)
        answer = (response.text or "").strip() or "Done."
        history.append(f"Nova: {answer}")
        return answer, (links[0] if links else None), used
    except Exception as e:
        print("LLM ERROR:", e)
        return "Sorry, I could not reach my AI brain right now.", None, []