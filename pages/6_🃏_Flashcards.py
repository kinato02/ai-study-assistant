import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.ui_utils import material_picker
from modules.flashcards import generate_flashcards

st.set_page_config(page_title="Flashcards - AI Study Assistant", page_icon="🃏", layout="wide")
db.init_db()

st.title("🃏 Flashcard Revision")
st.caption("Auto-generated flashcards from your material. Click 'Flip' to reveal the answer.")

material = material_picker(label="Choose material", key_prefix="fc")
if not material:
    st.stop()

col1, col2 = st.columns([3, 1])
with col1:
    max_cards = st.slider("Number of flashcards", min_value=5, max_value=25, value=10)
with col2:
    if st.button("🔄 Generate Flashcards", type="primary"):
        cards = generate_flashcards(material["full_text"], max_cards=max_cards)
        if cards:
            db.add_flashcards(material["id"], material["subject"], cards)
        st.session_state["fc_cards"] = cards
        st.session_state["fc_index"] = 0
        st.session_state["fc_flipped"] = False

cards = st.session_state.get("fc_cards")

if cards:
    idx = st.session_state.get("fc_index", 0)
    flipped = st.session_state.get("fc_flipped", False)
    front, back = cards[idx]

    st.divider()
    st.caption(f"Card {idx + 1} of {len(cards)}")

    card_text = back if flipped else front
    st.markdown(
        f"""
        <div style="
            border: 2px solid #4C8BF5;
            border-radius: 16px;
            padding: 60px 30px;
            text-align: center;
            font-size: 22px;
            min-height: 160px;
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: {'#EAF3FF' if not flipped else '#FFF7E6'};
        ">
        {card_text}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if st.button("⬅️ Previous", disabled=(idx == 0)):
            st.session_state["fc_index"] = max(0, idx - 1)
            st.session_state["fc_flipped"] = False
            st.rerun()
    with b2:
        if st.button("🔁 Flip Card"):
            st.session_state["fc_flipped"] = not flipped
            st.rerun()
    with b3:
        if st.button("Next ➡️", disabled=(idx == len(cards) - 1)):
            st.session_state["fc_index"] = min(len(cards) - 1, idx + 1)
            st.session_state["fc_flipped"] = False
            st.rerun()
    with b4:
        st.caption("Front = question, Back = answer")

elif "fc_cards" in st.session_state:
    st.info("No flashcards could be generated from this document. Try a document with clearer definitions.")
else:
    st.info("Click **Generate Flashcards** to get started.")
