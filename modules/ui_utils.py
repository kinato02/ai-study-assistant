"""
modules/ui_utils.py
----------------------
Small shared helpers used by multiple Streamlit pages, to avoid
duplicating the "pick a subject / pick a material" widgets everywhere.
"""

import streamlit as st
from database import db


def material_picker(label="Choose study material", key_prefix="mat"):
    """
    Renders a subject dropdown + material dropdown in the sidebar-adjacent
    area of a page. Returns the selected material dict, or None if there
    is no material uploaded yet.
    """
    subjects = db.get_subjects()
    if not subjects:
        st.warning("No study material uploaded yet. Go to the **📚 Materials** page first.")
        return None

    subject = st.selectbox("Subject", ["All"] + subjects, key=f"{key_prefix}_subject")
    materials = db.get_materials(subject)
    if not materials:
        st.info("No material found for this subject.")
        return None

    options = {f"{m['filename']} ({m['subject']})": m for m in materials}
    choice = st.selectbox(label, list(options.keys()), key=f"{key_prefix}_material")
    return options[choice]


def get_chunks_for_scope(material=None, subject=None):
    """
    Returns the retrieval chunks either for a single material, an entire
    subject (all its materials), or the whole library, depending on
    which argument is provided.
    """
    if material is not None:
        return db.get_chunks(material["id"])
    all_chunks = db.get_chunks()
    if subject and subject != "All":
        all_chunks = [c for c in all_chunks if c["subject"] == subject]
    return all_chunks
