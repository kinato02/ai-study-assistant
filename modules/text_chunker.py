"""
modules/text_chunker.py
-------------------------
Splits extracted document text into small, overlapping chunks that are
used for:
  1. Semantic retrieval (AI Question Answering) - ai/retrieval.py
  2. Notes generation, question generation, MCQs, flashcards

Also provides basic sentence splitting used across several modules.
"""

import re
from typing import List, Dict

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")
WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-']+")


def split_sentences(text: str) -> List[str]:
    """Naive but effective sentence splitter (no NLTK download required).

    Splits into paragraphs on blank lines first (so a heading/title on
    its own line doesn't get fused onto the start of the next
    sentence), then re-joins single line-wraps *within* a paragraph
    (common in PDF/DOCX-extracted text where a long sentence is broken
    across several lines) before splitting into sentences.

    A light heuristic also detects a short, unpunctuated heading that
    sits as the very first line of a paragraph (e.g. a PDF title
    directly above its first sentence, with no blank line between
    them) and forces a sentence boundary there instead of fusing it
    onto the following sentence.
    """
    paragraphs = re.split(r"\n\s*\n", text)
    sentences = []
    for para in paragraphs:
        lines = [l.strip() for l in para.split("\n") if l.strip()]
        if len(lines) > 1:
            first_line = lines[0]
            if len(first_line.split()) <= 8 and first_line[-1:] not in ".!?:":
                lines[0] = first_line + "."  # force a boundary after the heading
        joined = re.sub(r"\s+", " ", " ".join(lines)).strip()
        if not joined:
            continue
        sentences.extend(SENTENCE_SPLIT_RE.split(joined))
    # Filter out very short/noisy fragments (page numbers, headers, etc.)
    return [s.strip() for s in sentences if len(s.strip()) > 15]


def chunk_pages(page_texts: List[Dict], max_words: int = 120, overlap: int = 20) -> List[Dict]:
    """
    Turn page-level text into overlapping chunks while preserving the
    originating page number for citation purposes.

    Chunks are built by accumulating whole sentences (never cutting a
    sentence in half) until the word budget (`max_words`) is reached,
    with a small sentence-level overlap between consecutive chunks so
    context isn't lost at chunk boundaries. This keeps every chunk
    grammatically clean, which matters a lot for extractive Q&A and
    explanations later in the pipeline.

    page_texts: [{"page_number": int, "text": str}, ...]
    Returns: [{"page_number": int, "content": str}, ...]
    """
    chunks = []
    for page in page_texts:
        sentences = split_sentences(page["text"])
        if not sentences:
            continue

        current, current_words = [], 0
        i = 0
        while i < len(sentences):
            sentence = sentences[i]
            sentence_len = len(sentence.split())

            if current_words + sentence_len > max_words and current:
                chunks.append({"page_number": page["page_number"], "content": " ".join(current)})
                # keep the last sentence (or two) for overlap/context continuity
                overlap_sentences = []
                overlap_words = 0
                for s in reversed(current):
                    overlap_words += len(s.split())
                    overlap_sentences.insert(0, s)
                    if overlap_words >= overlap:
                        break
                current, current_words = list(overlap_sentences), overlap_words

            current.append(sentence)
            current_words += sentence_len
            i += 1

        if current:
            chunks.append({"page_number": page["page_number"], "content": " ".join(current)})

    return chunks


def top_keywords(text: str, n: int = 15) -> List[str]:
    """
    Extract the top-N most frequent meaningful keywords from a text,
    used for distractor generation (MCQs) and flashcard topic tagging.
    """
    STOPWORDS = {
        "the", "and", "for", "are", "but", "not", "you", "with", "this", "that",
        "have", "from", "will", "can", "each", "which", "their", "there", "when",
        "into", "also", "such", "than", "then", "these", "those", "its", "was",
        "were", "been", "being", "does", "did", "has", "had", "may", "might",
        "must", "shall", "should", "would", "could", "about", "over", "under",
        "between", "within", "while", "where", "what", "who", "whom", "how",
        "all", "any", "some", "more", "most", "other", "into", "only", "own",
        "same", "used", "using", "use",
    }
    words = [w.lower() for w in WORD_RE.findall(text) if len(w) > 3]
    freq = {}
    for w in words:
        if w in STOPWORDS:
            continue
        freq[w] = freq.get(w, 0) + 1
    ranked = sorted(freq.items(), key=lambda x: -x[1])
    return [w for w, _ in ranked[:n]]
