import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.ui_utils import get_chunks_for_scope
from ai.explain import explain_concept

st.set_page_config(page_title="Explain Modes - AI Study Assistant", page_icon="🧠", layout="wide")
db.init_db()

st.title("🧠 Explain Like I'm a Beginner")
st.caption("Get any concept from your material explained at exactly the level you need.")

subjects = db.get_subjects()
if not subjects:
    st.warning("No study material uploaded yet. Go to the **📚 Materials** page first.")
    st.stop()

subject = st.selectbox("Subject scope", ["All"] + subjects)
topic = st.text_input("Concept / topic to explain", placeholder="e.g. Deadlock, Virtual Memory, Normalization")
level = st.select_slider(
    "Explanation level",
    options=["Beginner", "School Student", "College Student", "Interview Level", "Exam Answer"],
    value="College Student",
)

if st.button("Explain", type="primary") and topic.strip():
    chunks = get_chunks_for_scope(subject=subject)
    with st.spinner("Finding the best explanation..."):
        result = explain_concept(topic, chunks, level=level)

    st.divider()
    st.subheader(f"{level} Explanation: {topic}")
    st.markdown(result["explanation"])
