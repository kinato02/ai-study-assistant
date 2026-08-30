"""
modules/flashcards.py
------------------------
Implements Module 7 - "Flashcard Generator".

Looks for definition-style and fact-style sentences and turns them
into front/back flashcard pairs:
  - "X is defined as Y"   -> Front: "What is X?"      Back: "Y"
  - "X is a Y that ..."   -> Front: "What is X?"      Back: full sentence
  - Fallback: any information-dense sentence -> Front: "Explain: <keyword>"
                                                  Back: sentence
"""

import re
from typing import List, Tuple
from modules.text_chunker import split_sentences, top_keywords

DEFINITION_PATTERNS = [
    re.compile(r"^(?P<term>[A-Z][\w\s\-]{2,40}?)\s+is defined as\s+(?P<def>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<term>[A-Z][\w\s\-]{2,40}?)\s+refers to\s+(?P<def>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<term>[A-Z][\w\s\-]{2,40}?)\s+is a\s+(?P<def>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<term>[A-Z][\w\s\-]{2,40}?)\s+is an\s+(?P<def>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<term>[A-Z][\w\s\-]{2,40}?)\s+means\s+(?P<def>.+)$", re.IGNORECASE),
]


def generate_flashcards(text: str, max_cards: int = 15) -> List[Tuple[str, str]]:
    """Returns a list of (front, back) tuples."""
    sentences = split_sentences(text)
    cards = []
    used_terms = set()

    for s in sentences:
        for pattern in DEFINITION_PATTERNS:
            m = pattern.match(s.strip())
            if m:
                term = m.group("term").strip()
                term = re.sub(r"^(a|an|the)\s+", "", term, flags=re.IGNORECASE)
                definition = m.group("def").strip().rstrip(".")
                if term.lower() in used_terms or len(term) > 45:
                    continue
                used_terms.add(term.lower())
                cards.append((f"What is {term}?", definition[0].upper() + definition[1:] + "."))
                break

    # Fallback fill using keyword-dense sentences not already captured
    if len(cards) < max_cards:
        keywords = top_keywords(text, n=25)
        for kw in keywords:
            if len(cards) >= max_cards:
                break
            if kw in used_terms:
                continue
            match_sentence = next((s for s in sentences if kw in s.lower()), None)
            if match_sentence:
                used_terms.add(kw)
                cards.append((f"Explain: {kw.capitalize()}", match_sentence))

    return cards[:max_cards]
