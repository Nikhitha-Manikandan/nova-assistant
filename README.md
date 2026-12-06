# Nova: AI Voice Assistant (Web)

Nova is a chat-style AI assistant you can talk to or type to. Replies appear as text and are also spoken aloud.

**Live demo:** https://nova-assistant-w7ah.onrender.com

> The demo runs on a free plan, so the first load can take up to a minute. Use Chrome or Edge for voice input. Other browsers can still type.

## Features
- Voice input (microphone) and typed input
- Replies as text and as speech, with a Voice on/off toggle
- Built-in commands: time and date (India time), jokes, Wikipedia summaries, open YouTube or Google
- Notes, reminders and command history stored in SQLite, separate for each user
- Gemini AI fallback for questions the built-in commands cannot answer
- Rate limiting to protect the shared API key
Continuous voice conversation: the recogniser restarts after each phrase and pauses while Nova speaks, to avoid echo.
Recipe mode: detailed answers are shown as text with line breaks, and only a short line is spoken, because long lists are tiring to listen to.

## How it works
Browser microphone -> Web Speech API -> Flask server (/chat) -> built-in commands or Gemini -> reply as text -> Browser speech synthesis

## Tech stack
Python, Flask, SQLite, Google Gemini API, HTML, CSS, JavaScript, Gunicorn, Render

## Project structure
- `app.py`: Flask server, chat route and rate limiting
- `commands.py`: built-in command handling
- `database.py`: SQLite storage with a user_id on every row
- `llm.py`: Gemini calls with a separate conversation history per user
- `templates/index.html`: chat page, microphone and speech output

## Run it locally
1. Install Python 3.10+
2. `python -m venv venv` then `venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. Create a `.env` file with `GEMINI_API_KEY=your_key_here`
5. `python app.py`, then open http://127.0.0.1:5000 in Chrome

## Challenges I solved
- Speech recognition misheard short commands, so I normalise common mishearings before matching
- The LLM guessed the wrong date, so I pass today's date into the prompt
- The cloud server used UTC, so I set the time zone to Asia/Kolkata
- Many users share one server, so notes and chat history are stored per user
- Keyword matching sent "what is 2+2" to Wikipedia, so maths now goes to the LLM

## Future improvements
- Tamil voice input and replies
- Permanent database for notes
- Restaurant order mode with Pandas export

Built by Nikhitha Manikandan. The terminal version is in the [voice_assistant repository](https://github.com/Nikhitha-Manikandan/nova-voice-assistant).
**Web version:** https://github.com/Nikhitha-Manikandan/nova-assistant (live demo inside)