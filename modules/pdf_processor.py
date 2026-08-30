"""
modules/pdf_processor.py
-------------------------
Extracts text content from uploaded study material: PDF, DOCX, and TXT.

PDF extraction prefers PyMuPDF (fitz) because it is fast and preserves
page numbers well (needed for "source page" references in the Q&A
module). If PyMuPDF is not installed, it transparently falls back to
pypdf so the app still works with a lighter dependency footprint.
"""

from typing import List, Dict


def extract_pdf(file_path_or_bytes) -> List[Dict]:
    """
    Extract text from a PDF, page by page.

    Returns a list of {"page_number": int, "text": str} dicts.
    Accepts either a filesystem path (str) or raw bytes (e.g. from a
    Streamlit UploadedFile via `.read()`).
    """
    # --- Try PyMuPDF first ---
    try:
        import fitz  # PyMuPDF

        if isinstance(file_path_or_bytes, (bytes, bytearray)):
            doc = fitz.open(stream=file_path_or_bytes, filetype="pdf")
        else:
            doc = fitz.open(file_path_or_bytes)

        pages = []
        for i, page in enumerate(doc, start=1):
            pages.append({"page_number": i, "text": page.get_text("text")})
        doc.close()
        return pages

    except ImportError:
        pass  # fall through to pypdf

    # --- Fallback: pypdf ---
    from pypdf import PdfReader
    import io

    if isinstance(file_path_or_bytes, (bytes, bytearray)):
        reader = PdfReader(io.BytesIO(file_path_or_bytes))
    else:
        reader = PdfReader(file_path_or_bytes)

    pages = []
    for i, page in enumerate(reader.pages, start=1):
        pages.append({"page_number": i, "text": page.extract_text() or ""})
    return pages


def extract_docx(file_path_or_bytes) -> str:
    """Extract plain text from a DOCX file (path or bytes)."""
    import docx
    import io

    if isinstance(file_path_or_bytes, (bytes, bytearray)):
        document = docx.Document(io.BytesIO(file_path_or_bytes))
    else:
        document = docx.Document(file_path_or_bytes)

    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_txt(file_path_or_bytes) -> str:
    """Extract plain text from a TXT file (path or bytes)."""
    if isinstance(file_path_or_bytes, (bytes, bytearray)):
        return file_path_or_bytes.decode("utf-8", errors="ignore")
    with open(file_path_or_bytes, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def process_upload(filename: str, file_bytes: bytes):
    """
    Dispatches to the correct extractor based on file extension.

    Returns:
        full_text (str): the entire document as one string (used for
                          summarization / question generation / MCQs).
        page_chunks (list[dict]): [{"page_number": int, "text": str}, ...]
                                   used to build retrieval chunks with
                                   accurate source-page references.
    """
    ext = filename.lower().rsplit(".", 1)[-1]

    if ext == "pdf":
        pages = extract_pdf(file_bytes)
        full_text = "\n".join(p["text"] for p in pages)
        return full_text, pages

    elif ext == "docx":
        text = extract_docx(file_bytes)
        return text, [{"page_number": 1, "text": text}]

    elif ext == "txt":
        text = extract_txt(file_bytes)
        return text, [{"page_number": 1, "text": text}]

    else:
        raise ValueError(f"Unsupported file type: .{ext}. Please upload PDF, DOCX, or TXT.")
