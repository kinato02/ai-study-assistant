"""
database/db.py
----------------
SQLite database layer for the AI Study Assistant.

This module is intentionally dependency-free (only the Python standard
library `sqlite3`) so it can be imported and tested even before the rest
of the stack (Streamlit, PyMuPDF, etc.) is installed.
"""

import sqlite3
import os
import datetime
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "study_assistant.db")


def _ensure_data_dir():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


@contextmanager
def get_conn():
    """Context manager that yields a sqlite3 connection with row access by column name."""
    _ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    subject TEXT NOT NULL,
    filetype TEXT NOT NULL,
    full_text TEXT NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER,
    content TEXT NOT NULL,
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    topic TEXT,
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER,
    subject TEXT NOT NULL,
    topic TEXT NOT NULL,
    question TEXT NOT NULL,
    options TEXT,
    correct_answer TEXT NOT NULL,
    selected_answer TEXT,
    is_correct INTEGER NOT NULL,
    attempted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS study_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_date TEXT NOT NULL,
    subjects TEXT NOT NULL,
    plan_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS streak (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_streak INTEGER NOT NULL DEFAULT 0,
    longest_streak INTEGER NOT NULL DEFAULT 0,
    last_active_date TEXT
);
"""


def init_db():
    """Create all tables if they do not already exist."""
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO streak (id, current_streak, longest_streak, last_active_date) "
            "VALUES (1, 0, 0, NULL)"
        )


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def add_material(filename, subject, filetype, full_text):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO materials (filename, subject, filetype, full_text, uploaded_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (filename, subject, filetype, full_text, datetime.datetime.now().isoformat()),
        )
        return cur.lastrowid


def get_materials(subject=None):
    with get_conn() as conn:
        if subject and subject != "All":
            rows = conn.execute(
                "SELECT * FROM materials WHERE subject = ? ORDER BY uploaded_at DESC", (subject,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM materials ORDER BY uploaded_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_material(material_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        return dict(row) if row else None


def get_subjects():
    with get_conn() as conn:
        rows = conn.execute("SELECT DISTINCT subject FROM materials ORDER BY subject").fetchall()
        return [r["subject"] for r in rows]


def delete_material(material_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM materials WHERE id = ?", (material_id,))


# ---------------------------------------------------------------------------
# Chunks (used for retrieval / semantic search)
# ---------------------------------------------------------------------------
def add_chunks(material_id, chunks):
    """chunks: list of dicts with keys 'content' and optional 'page_number'."""
    with get_conn() as conn:
        for i, ch in enumerate(chunks):
            conn.execute(
                "INSERT INTO chunks (material_id, chunk_index, page_number, content) VALUES (?, ?, ?, ?)",
                (material_id, i, ch.get("page_number"), ch["content"]),
            )


def get_chunks(material_id=None):
    with get_conn() as conn:
        if material_id is not None:
            rows = conn.execute(
                "SELECT chunks.*, materials.filename, materials.subject FROM chunks "
                "JOIN materials ON chunks.material_id = materials.id "
                "WHERE material_id = ? ORDER BY chunk_index", (material_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT chunks.*, materials.filename, materials.subject FROM chunks "
                "JOIN materials ON chunks.material_id = materials.id"
            ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Flashcards
# ---------------------------------------------------------------------------
def add_flashcards(material_id, topic, cards):
    """cards: list of (front, back) tuples."""
    with get_conn() as conn:
        now = datetime.datetime.now().isoformat()
        for front, back in cards:
            conn.execute(
                "INSERT INTO flashcards (material_id, topic, front, back, created_at) VALUES (?, ?, ?, ?, ?)",
                (material_id, topic, front, back, now),
            )


def get_flashcards(material_id=None):
    with get_conn() as conn:
        if material_id is not None:
            rows = conn.execute(
                "SELECT * FROM flashcards WHERE material_id = ? ORDER BY id", (material_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM flashcards ORDER BY id").fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Quiz attempts / performance
# ---------------------------------------------------------------------------
def record_quiz_attempt(subject, topic, question, options, correct_answer,
                         selected_answer, is_correct, material_id=None):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO quiz_attempts "
            "(material_id, subject, topic, question, options, correct_answer, "
            " selected_answer, is_correct, attempted_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (material_id, subject, topic, question, options, correct_answer,
             selected_answer, int(is_correct), datetime.datetime.now().isoformat()),
        )
    _bump_streak()


def get_quiz_attempts(subject=None):
    with get_conn() as conn:
        if subject and subject != "All":
            rows = conn.execute(
                "SELECT * FROM quiz_attempts WHERE subject = ? ORDER BY attempted_at", (subject,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM quiz_attempts ORDER BY attempted_at").fetchall()
        return [dict(r) for r in rows]


def topic_performance(subject=None):
    """Returns list of dicts: topic, attempts, correct, accuracy."""
    attempts = get_quiz_attempts(subject)
    stats = {}
    for a in attempts:
        t = a["topic"]
        stats.setdefault(t, {"topic": t, "attempts": 0, "correct": 0})
        stats[t]["attempts"] += 1
        stats[t]["correct"] += a["is_correct"]
    result = []
    for t, s in stats.items():
        acc = round(100 * s["correct"] / s["attempts"], 1) if s["attempts"] else 0.0
        result.append({"topic": t, "attempts": s["attempts"], "correct": s["correct"], "accuracy": acc})
    return sorted(result, key=lambda x: x["accuracy"])


def weak_topics(subject=None, threshold=60.0):
    return [t for t in topic_performance(subject) if t["accuracy"] < threshold]


# ---------------------------------------------------------------------------
# Streak tracking
# ---------------------------------------------------------------------------
def _bump_streak():
    today = datetime.date.today().isoformat()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM streak WHERE id = 1").fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO streak (id, current_streak, longest_streak, last_active_date) VALUES (1, 1, 1, ?)",
                (today,),
            )
            return
        last = row["last_active_date"]
        current = row["current_streak"]
        longest = row["longest_streak"]
        if last == today:
            pass  # already counted today
        elif last == (datetime.date.today() - datetime.timedelta(days=1)).isoformat():
            current += 1
        else:
            current = 1
        longest = max(longest, current)
        conn.execute(
            "UPDATE streak SET current_streak = ?, longest_streak = ?, last_active_date = ? WHERE id = 1",
            (current, longest, today),
        )


def get_streak():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM streak WHERE id = 1").fetchone()
        return dict(row) if row else {"current_streak": 0, "longest_streak": 0, "last_active_date": None}


# ---------------------------------------------------------------------------
# Study plans
# ---------------------------------------------------------------------------
def save_study_plan(exam_date, subjects, plan_json):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO study_plans (exam_date, subjects, plan_json, created_at) VALUES (?, ?, ?, ?)",
            (exam_date, ",".join(subjects), plan_json, datetime.datetime.now().isoformat()),
        )


def get_latest_study_plan():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM study_plans ORDER BY created_at DESC LIMIT 1").fetchone()
        return dict(row) if row else None
