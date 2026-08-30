"""
app.py
--------
AI Study Assistant - Home page.

Run with:  streamlit run app.py

This is the entry point of the Streamlit multi-page app. All the
feature pages (Upload Material, Ask Questions, Notes Generator, etc.)
live in the `pages/` folder and are automatically added to the
sidebar navigation by Streamlit.
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from database import db

st.set_page_config(
    page_title="AI Study Assistant",
    page_icon="🎓",
    layout="wide",
)

db.init_db()

st.title("🎓 AI Study Assistant")
st.caption("Turn your study material into a complete, personalized learning system.")

streak = db.get_streak()
materials = db.get_materials()
attempts = db.get_quiz_attempts()

col1, col2, col3, col4 = st.columns(4)
col1.metric("📚 Materials Uploaded", len(materials))
col2.metric("📝 Quiz Questions Attempted", len(attempts))
correct = sum(a["is_correct"] for a in attempts)
accuracy = round(100 * correct / len(attempts), 1) if attempts else 0.0
col3.metric("✅ Overall Accuracy", f"{accuracy}%")
col4.metric("🔥 Study Streak", f"{streak['current_streak']} day(s)")

st.divider()

st.subheader("How it works")
st.markdown(
    """
    1. **📚 Materials** — Upload your PDF / DOCX / TXT notes and textbooks.
    2. **💬 Ask Questions** — Ask anything about your material and get an answer with the exact source page.
    3. **📝 Notes Generator** — Turn a long chapter into Quick / Short / Detailed revision notes.
    4. **❓ Question Generator** — Generate exam-style questions by difficulty.
    5. **🔠 MCQ Quiz** — Take an auto-generated multiple-choice quiz and get instant scoring.
    6. **🃏 Flashcards** — Revise key concepts with flip-style flashcards.
    7. **📊 Dashboard** — See your progress, strengths, and weak topics.
    8. **🗓️ Study Planner** — Get a day-by-day revision plan before your exam.
    9. **🧠 Explain Modes** — Get any concept explained at the level you need.
    """
)

st.divider()

if not materials:
    st.info("👉 Start by going to the **📚 Materials** page in the sidebar and uploading your first document.")
else:
    st.subheader("Your Uploaded Material")
    for m in materials:
        st.write(f"**{m['filename']}** — *{m['subject']}* ({m['filetype'].upper()}) — uploaded {m['uploaded_at'][:16].replace('T',' ')}")

st.divider()
st.caption(
    "Built with Python, Streamlit, scikit-learn (TF-IDF retrieval), Pandas, and Plotly. "
    "Works fully offline; optionally connects to an LLM API for richer answers."
)
