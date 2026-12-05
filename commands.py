import datetime
from zoneinfo import ZoneInfo
import random
import requests
import database
from urllib.parse import quote

HEADERS = {"User-Agent": "NovaVoiceAssistant/1.0 (student learning project)"}
IST = ZoneInfo("Asia/Kolkata")
JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "Why did the developer go broke? Because he used up all his cache.",
    "I would tell you a UDP joke, but you might not get it.",
    "There are only 10 kinds of people in the world: those who understand binary and those who don't.",
]


def matches(command, phrases):
    """True if any phrase appears in the command."""
    return any(p in command for p in phrases)


def clean_command(command):
    """Fix common mishearings so matching works."""
    fixes = {
        "add not ": "add note ",
        "ad note": "add note",
        "ad not ": "add note ",
        "read my not ": "read my notes ",
        "show reminder ": "show reminders ",
    }
    command = command.strip()
    for wrong, right in fixes.items():
        if wrong in command:
            command = command.replace(wrong, right)
    if command == "read my":
        command = "read my notes"
    return command


def wiki_summary(topic, sentences=2):
    """Search Wikipedia and return a short summary, or None if nothing found."""
    search = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": topic,
                "format": "json", "srlimit": 1},
        headers=HEADERS, timeout=8,
    )
    search.raise_for_status()
    results = search.json()["query"]["search"]
    if not results:
        return None

    title = results[0]["title"]
    page = requests.get(
        "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(title),
        headers=HEADERS, timeout=8,
    )
    page.raise_for_status()
    extract = page.json().get("extract", "")
    parts = extract.split(". ")
    return ". ".join(parts[:sentences]).strip()


def handle_command(command, user_id):
    """
    Takes the user's text and returns (reply, url).
    reply is None if no built-in command matched.
    url is a website for the browser to open, or None.
    """
    command = clean_command(command)

    # ===== ADD commands first =====
    if command.startswith("add note") or command.startswith("note "):
        content = command
        for prefix in ("add note", "note"):
            if content.startswith(prefix):
                content = content[len(prefix):]
                break
        content = content.strip()
        if content == "":
            return "What should I note down?", None
        database.add_note(user_id, content)
        return f"Saved your note: {content}", None

    if command.startswith("add reminder") or command.startswith("remind me"):
        content = (command.replace("add reminder", "", 1)
                          .replace("remind me", "", 1).strip())
        if content == "":
            return "What should I remind you about?", None
        database.add_reminder(user_id, content)
        return f"Reminder saved: {content}", None

    # ===== READ / SHOW / CLEAR commands =====
    if matches(command, ["clear notes", "delete notes"]):
        database.clear_notes(user_id)
        return "All notes deleted.", None

    if matches(command, ["clear reminders", "delete reminders"]):
        database.clear_reminders(user_id)
        return "All reminders deleted.", None

    if matches(command, ["read my notes", "read notes", "show notes",
                         "show my notes", "my notes", "short notes"]):
        notes = database.get_notes(user_id)
        if not notes:
            return "You have no notes yet.", None
        return "Your latest notes are: " + ". ".join(notes), None

    if matches(command, ["show reminders", "show reminder", "my reminders",
                         "read reminders", "list reminders", "reminders"]):
        items = database.get_reminders(user_id)
        if not items:
            return "You have no reminders.", None
        return "Your reminders are: " + ". ".join(items), None

    if "history" in command:
        items = database.get_history(user_id)
        if not items:
            return "No history yet.", None
        return "Your last commands were: " + ". ".join(items), None

    # ----- Time and date (India time) -----
    if "time" in command:
        now = datetime.datetime.now(IST).strftime("%I:%M %p")
        return f"The time is {now}", None

    if "date" in command or "today" in command:
        today = datetime.datetime.now(IST).strftime("%A, %d %B %Y")
        return f"Today is {today}", None

    # ----- Open websites (the browser opens the link) -----
    if "open youtube" in command:
        return "Opening YouTube", "https://www.youtube.com"

    if "open google" in command:
        return "Opening Google", "https://www.google.com"
        # ----- Questions about Nova herself -----
    if matches(command, ["your name", "who are you", "who made you", "who created you"]):
        return "I am Nova, an AI voice assistant built by Nikita.", None
    
    # ----- Wikipedia -----
    is_math = any(ch.isdigit() for ch in command)
    if "wikipedia" in command or (("who is" in command or "what is" in command) and not is_math):
        topic = (command.replace("wikipedia", "")
                        .replace("search for", "")
                        .replace("search", "")
                        .replace("who is", "")
                        .replace("what is", "")
                        .strip())
        if topic == "":
            return "What should I search for?", None
        try:
            summary = wiki_summary(topic)
            if not summary:
                return f"Sorry, I could not find anything about {topic}.", None
            return summary, None
        except requests.exceptions.RequestException as e:
            print("WIKIPEDIA ERROR:", e)
            return "Sorry, I could not reach Wikipedia right now.", None
        except Exception as e:
            print("WIKIPEDIA ERROR:", e)
            return "Sorry, I had trouble searching Wikipedia.", None

    # ----- Joke -----
    if "joke" in command:
        return random.choice(JOKES), None

    # Nothing matched
    return None, None