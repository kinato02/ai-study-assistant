import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.ui_utils import material_picker
from modules.summarizer import generate_notes

st.set_page_config(page_title="Notes Generator - AI Study Assistant", page_icon="📝", layout="wide")
db.init_db()

st.title("📝 Automatic Notes Generator")
st.caption("Turn a long chapter into Quick Revision, Short Notes, or Detailed Notes.")

material = material_picker(label="Choose material to summarize", key_prefix="notes")
if not material:
    st.stop()

style = st.radio("Notes style", ["Quick Revision", "Short Notes", "Detailed Notes"], horizontal=True)

if st.button("Generate Notes", type="primary"):
    with st.spinner("Analyzing document and extracting key points..."):
        result = generate_notes(material["full_text"], style=style)

    st.session_state["last_notes"] = result

result = st.session_state.get("last_notes")
if result:
    st.divider()
    st.subheader(f"📌 {result['style']} — {material['filename']}")

    if not result["bullet_notes"]:
        st.info("Not enough text was found to generate notes from this document.")
    else:
        for b in result["bullet_notes"]:
            st.markdown(f"- {b}")

        if result["sections"]:
            st.divider()
            st.subheader("Organized by Section")
            for sec, items in result["sections"].items():
                with st.expander(f"📂 {sec}"):
                    for it in items:
                        st.markdown(f"- {it}")

        st.divider()
        st.caption("🔑 Key terms: " + ", ".join(result["keywords"]))

        notes_text = f"{result['style']} — {material['filename']}\n\n" + "\n".join(f"- {b}" for b in result["bullet_notes"])
        if result["sections"]:
            for sec, items in result["sections"].items():
                notes_text += f"\n\n[{sec}]\n" + "\n".join(f"- {it}" for it in items)

        st.download_button(
            "⬇️ Download Notes (.txt)",
            data=notes_text,
            file_name=f"{material['filename'].rsplit('.', 1)[0]}_{result['style'].replace(' ', '_')}.txt",
            mime="text/plain",
        )
