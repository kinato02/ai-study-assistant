import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from database import db
from modules.pdf_processor import process_upload
from modules.text_chunker import chunk_pages

st.set_page_config(page_title="Materials - AI Study Assistant", page_icon="📚", layout="wide")
db.init_db()

st.title("📚 Study Material Upload")
st.caption("Upload PDF, DOCX, or TXT files. Text is extracted and indexed for every other module.")

with st.form("upload_form", clear_on_submit=True):
    uploaded_file = st.file_uploader("Choose a file", type=["pdf", "docx", "txt"])
    subject = st.text_input("Subject (e.g. Operating System, DBMS, Python)", value="")
    submitted = st.form_submit_button("Upload & Process")

    if submitted:
        if not uploaded_file:
            st.error("Please choose a file first.")
        elif not subject.strip():
            st.error("Please enter a subject name.")
        else:
            with st.spinner("Extracting text and building search index..."):
                try:
                    file_bytes = uploaded_file.read()
                    full_text, page_chunks = process_upload(uploaded_file.name, file_bytes)

                    if not full_text.strip():
                        st.error(
                            "No text could be extracted from this file. "
                            "If it's a scanned/image-based PDF, OCR is not supported in this version."
                        )
                    else:
                        ext = uploaded_file.name.lower().rsplit(".", 1)[-1]
                        material_id = db.add_material(uploaded_file.name, subject.strip(), ext, full_text)

                        retrieval_chunks = chunk_pages(page_chunks, max_words=120, overlap=20)
                        db.add_chunks(material_id, retrieval_chunks)

                        st.success(
                            f"✅ '{uploaded_file.name}' uploaded and processed! "
                            f"Extracted {len(full_text.split())} words across "
                            f"{len(page_chunks)} page(s), indexed into {len(retrieval_chunks)} searchable chunks."
                        )
                except Exception as e:
                    st.error(f"Something went wrong while processing this file: {e}")

st.divider()
st.subheader("Your Library")

materials = db.get_materials()
if not materials:
    st.info("No material uploaded yet.")
else:
    for m in materials:
        with st.expander(f"📄 {m['filename']}  —  {m['subject']}  ({m['filetype'].upper()})"):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.write(f"**Uploaded:** {m['uploaded_at'][:16].replace('T', ' ')}")
                st.write(f"**Word count:** {len(m['full_text'].split())}")
                preview = m["full_text"][:500].strip()
                st.text_area("Preview", preview + ("..." if len(m["full_text"]) > 500 else ""),
                             height=120, key=f"preview_{m['id']}", disabled=True)
            with col2:
                if st.button("🗑️ Delete", key=f"delete_{m['id']}"):
                    db.delete_material(m["id"])
                    st.rerun()
