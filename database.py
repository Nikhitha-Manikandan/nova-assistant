import os
import sqlite3
import datetime

DB_NAME = os.getenv("DB_PATH", "nova.db")


def get_connection():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            done INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS command_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            command TEXT NOT NULL,
            reply TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------- Notes ----------
def add_note(user_id, content):
    conn = get_connection()
    conn.execute("INSERT INTO notes (user_id, content, created_at) VALUES (?, ?, ?)",
                 (user_id, content, _now()))
    conn.commit()
    conn.close()


def get_notes(user_id, limit=5):
    conn = get_connection()
    rows = conn.execute(
        "SELECT content FROM notes WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def clear_notes(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM notes WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# ---------- Reminders ----------
def add_reminder(user_id, content):
    conn = get_connection()
    conn.execute("INSERT INTO reminders (user_id, content, created_at) VALUES (?, ?, ?)",
                 (user_id, content, _now()))
    conn.commit()
    conn.close()


def get_reminders(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT content FROM reminders WHERE user_id = ? AND done = 0 ORDER BY id",
        (user_id,),
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def clear_reminders(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM reminders WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# ---------- Command history ----------
def log_command(user_id, command, reply):
    conn = get_connection()
    conn.execute(
        "INSERT INTO command_log (user_id, command, reply, created_at) VALUES (?, ?, ?, ?)",
        (user_id, command, reply, _now()),
    )
    conn.commit()
    conn.close()


def get_history(user_id, limit=5):
    conn = get_connection()
    rows = conn.execute(
        "SELECT command FROM command_log WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]