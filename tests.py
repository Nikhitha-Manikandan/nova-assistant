import re
import time
import uuid

import requests

URL = "http://127.0.0.1:5000/chat"
TAMIL = re.compile(r"[\u0b80-\u0bff]")

notes_user = "test_" + uuid.uuid4().hex[:8]
lang_user = "test_" + uuid.uuid4().hex[:8]

# (what to say, words where any one is enough, tool expected, needs link, language, user, Tamil letters?)
TESTS = [
    ("what is python used for in software",
     ["programming", "language", "code", "web", "data", "automation", "software", "develop"],
     None, False, "en", None, None),
    ("how long can a python snake grow", ["snake", "feet", "meter", "metre", "foot"], None, False, "en", None, None),
    ("what is 2+2", ["4", "four"], None, False, "en", None, None),
    ("what is your name", ["nova"], None, False, "en", None, None),
    ("what is the time now", [], "get_current_time", False, "en", None, None),
    ("give me a recipe for tea", ["ingredients"], None, False, "en", None, None),
    ("give the code to print hello world in python", ["print"], None, False, "en", None, None),
    ("take me to youtube", [], None, True, "en", None, None),
    ("tell me about Marina Beach", ["chennai", "beach"], None, False, "en", None, None),
    ("add note buy milk", [], "add_note", False, "en", notes_user, None),
    ("what have I saved", ["milk"], "read_notes", False, "en", notes_user, None),
    ("இன்று என்ன தேதி", [], None, False, "ta", lang_user, True),
    ("tell me about sunset", [], None, False, "en", lang_user, False),
]


def ask(message, uid, lang):
    """Ask Nova. If Gemini is busy, wait and try once more."""
    for attempt in range(2):
        data = requests.post(URL, json={"message": message, "user_id": uid, "lang": lang}, timeout=120).json()
        if "could not reach my AI brain" not in data.get("reply", "") or attempt == 1:
            return data
        time.sleep(12)


passed = 0
for message, words, tool, needs_link, lang, user, tamil in TESTS:
    uid = user or ("test_" + uuid.uuid4().hex[:8])
    try:
        data = ask(message, uid, lang)
        reply = data.get("reply", "")
        ok = True
        if words and not any(w in reply.lower() for w in words):
            ok = False
        if tool and tool not in data.get("tools", []):
            ok = False
        if needs_link and not data.get("open_url"):
            ok = False
        if tamil is True and not TAMIL.search(reply):
            ok = False
        if tamil is False and TAMIL.search(reply):
            ok = False
    except Exception as e:
        reply, ok = "ERROR: " + str(e), False

    passed += ok
    print(("PASS  " if ok else "FAIL  ") + message)
    if not ok:
        print("      Nova said:", reply[:150].replace("\n", " "))
    time.sleep(6)

print(f"\n{passed} of {len(TESTS)} passed")