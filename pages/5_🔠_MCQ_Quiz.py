import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.ui_utils import material_picker
from modules.mcq_generator import generate_mcqs

st.set_page_config(page_title="MCQ Quiz - AI Study Assistant", page_icon="🔠", layout="wide")
db.init_db()

st.title("🔠 MCQ Quiz Mode")
st.caption("Auto-generated multiple-choice quiz from your material. Your results feed the Dashboard and Study Planner.")

material = material_picker(label="Choose material for the quiz", key_prefix="mcq")
if not material:
    st.stop()

topic = st.text_input("Topic label for this quiz (used for weak-topic tracking)",
                       value=material["subject"])
num_q = st.slider("Number of questions", min_value=3, max_value=15, value=5)

if st.button("🎲 Start New Quiz", type="primary"):
    mcqs = generate_mcqs(material["full_text"], num_questions=num_q, topic=topic)
    if not mcqs:
        st.error("Could not generate MCQs from this document. Try a longer/richer document.")
    else:
        st.session_state["quiz_mcqs"] = mcqs
        st.session_state["quiz_material_id"] = material["id"]
        st.session_state["quiz_subject"] = material["subject"]
        st.session_state["quiz_answers"] = {}
        st.session_state["quiz_submitted"] = False

mcqs = st.session_state.get("quiz_mcqs")

if mcqs:
    st.divider()
    st.subheader(f"Quiz: {len(mcqs)} question(s) — Topic: {st.session_state.get('quiz_subject', topic)}")

    with st.form("quiz_form"):
        for i, q in enumerate(mcqs):
            st.markdown(f"**Q{i + 1}.** {q['question']}")
            selected = st.radio(
                "Choose one:", q["options"], key=f"quiz_q_{i}", index=None, label_visibility="collapsed"
            )
            st.session_state["quiz_answers"][i] = selected
            st.write("")

        submitted = st.form_submit_button("✅ Submit Quiz", type="primary")

    if submitted:
        st.session_state["quiz_submitted"] = True

    if st.session_state.get("quiz_submitted"):
        score = 0
        st.divider()
        st.subheader("Results")
        for i, q in enumerate(mcqs):
            selected = st.session_state["quiz_answers"].get(i)
            is_correct = (selected == q["correct_answer"])
            score += int(is_correct)

            db.record_quiz_attempt(
                subject=st.session_state["quiz_subject"],
                topic=q["topic"],
                question=q["question"],
                options=", ".join(q["options"]),
                correct_answer=q["correct_answer"],
                selected_answer=selected or "No answer",
                is_correct=is_correct,
                material_id=st.session_state["quiz_material_id"],
            )

            if is_correct:
                st.success(f"Q{i + 1}. Correct! ({q['correct_answer']})")
            else:
                st.error(f"Q{i + 1}. Your answer: {selected or 'No answer'} — Correct answer: {q['correct_answer']}")

        accuracy = round(100 * score / len(mcqs), 1)
        st.divider()
        col1, col2 = st.columns(2)
        col1.metric("Score", f"{score} / {len(mcqs)}")
        col2.metric("Accuracy", f"{accuracy}%")

        if accuracy >= 80:
            st.success("💪 Strong performance on this topic!")
        elif accuracy >= 50:
            st.warning("🙂 Decent, but revise this topic a bit more.")
        else:
            st.error("⚠️ This looks like a weak topic — check the Dashboard and Study Planner.")

        st.caption("✅ This attempt has been recorded. See the **📊 Dashboard** page for your weak-topic breakdown.")
