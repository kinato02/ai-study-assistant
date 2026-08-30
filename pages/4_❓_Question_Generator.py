import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.ui_utils import material_picker
from modules.question_generator import generate_questions

st.set_page_config(page_title="Question Generator - AI Study Assistant", page_icon="❓", layout="wide")
db.init_db()

st.title("❓ AI Question Generator")
st.caption("Generate exam-style questions by difficulty from your uploaded material.")

material = material_picker(label="Choose material", key_prefix="qgen")
if not material:
    st.stop()

col1, col2 = st.columns(2)
with col1:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard", "Mixed"], index=3)
with col2:
    num_questions = st.slider("Number of questions", min_value=3, max_value=20, value=10)

if st.button("Generate Questions", type="primary"):
    with st.spinner("Generating exam-style questions..."):
        questions = generate_questions(material["full_text"], difficulty=difficulty, num_questions=num_questions)
    st.session_state["last_questions"] = questions

questions = st.session_state.get("last_questions")
if questions is not None:
    st.divider()
    if not questions:
        st.info("Not enough content in this document to generate questions. Try a longer document.")
    else:
        st.subheader(f"Generated {len(questions)} question(s)")
        for i, q in enumerate(questions, start=1):
            st.markdown(f"**Q{i}. [{q['difficulty']}]** {q['question']}")

        text_output = "\n\n".join(f"Q{i}. [{q['difficulty']}] {q['question']}" for i, q in enumerate(questions, start=1))
        st.download_button(
            "⬇️ Download Questions (.txt)",
            data=text_output,
            file_name=f"{material['filename'].rsplit('.', 1)[0]}_questions.txt",
            mime="text/plain",
        )
