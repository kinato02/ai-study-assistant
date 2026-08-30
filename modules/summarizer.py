"""
modules/summarizer.py
------------------------
Implements Module 3 - "Automatic Notes Generator".

Uses an extractive, TF-IDF + sentence-centrality ranking approach
(similar in spirit to TextRank) that runs entirely offline: every
sentence in the document is scored by how similar it is to the
document as a whole, and the highest-scoring sentences are kept,
in their original order, to form the notes.

Three note styles are supported, matching the blueprint:
  - "Quick Revision" : ~8-10% of sentences (headline-only notes)
  - "Short Notes"     : ~20% of sentences
  - "Detailed Notes"  : ~40% of sentences, grouped into sections
"""

from typing import List, Dict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from modules.text_chunker import split_sentences, top_keywords

STYLE_RATIOS = {
    "Quick Revision": 0.10,
    "Short Notes": 0.20,
    "Detailed Notes": 0.40,
}

SECTION_KEYWORDS = {
    "Definitions": ["is defined as", "refers to", "is known as", "is called", "means"],
    "Types / Categories": ["types of", "categories", "classified", "kinds of", "types are"],
    "Advantages": ["advantage", "benefit", "helps", "useful", "improves"],
    "Disadvantages / Limitations": ["disadvantage", "limitation", "drawback", "problem with"],
    "Examples": ["for example", "such as", "e.g.", "instance"],
}


def _rank_sentences(sentences: List[str]) -> List[int]:
    """Returns sentence indices ordered from most to least important."""
    if len(sentences) <= 1:
        return list(range(len(sentences)))

    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(sentences)
    # Sentence importance = similarity to the overall document centroid
    centroid = matrix.mean(axis=0)
    centroid = np.asarray(centroid).flatten()
    scores = matrix @ centroid
    scores = np.asarray(scores).flatten()
    return list(np.argsort(scores)[::-1])


def generate_notes(text: str, style: str = "Short Notes") -> Dict:
    """
    Returns a dict:
      {
        "style": str,
        "bullet_notes": [str, ...]           # ordered, deduplicated key sentences
        "sections": {section_name: [str, ...]}  # only for Detailed Notes
        "keywords": [str, ...]
      }
    """
    sentences = split_sentences(text)
    if not sentences:
        return {"style": style, "bullet_notes": [], "sections": {}, "keywords": []}

    ratio = STYLE_RATIOS.get(style, 0.20)
    keep_n = max(3, int(len(sentences) * ratio))
    keep_n = min(keep_n, len(sentences))

    ranked_idx = _rank_sentences(sentences)
    top_idx = sorted(ranked_idx[:keep_n])  # restore original reading order
    bullet_notes = [sentences[i] for i in top_idx]

    keywords = top_keywords(text, n=12)

    sections = {}
    if style == "Detailed Notes":
        for sec_name, triggers in SECTION_KEYWORDS.items():
            matched = [
                s for s in sentences
                if any(trigger in s.lower() for trigger in triggers)
            ]
            if matched:
                sections[sec_name] = matched[:6]

    return {
        "style": style,
        "bullet_notes": bullet_notes,
        "sections": sections,
        "keywords": keywords,
    }
