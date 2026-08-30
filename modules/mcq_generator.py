"""
modules/mcq_generator.py
---------------------------
Implements Module 5 - "Automatic MCQ Generator".

Strategy (fully offline, no external API required):
  1. Pick "information-dense" sentences (sentences containing one of the
     document's top keywords).
  2. Blank out that keyword to form the question stem.
  3. Generate 3 distractors by sampling other top keywords from the
     SAME document (so distractors are always plausible/topical rather
     than random unrelated words).
  4. Shuffle the 4 options and record which one is correct.

Each MCQ is returned as a dict ready to be stored in the database and
rendered by the Streamlit quiz UI.
"""

import random
import re
from typing import List, Dict
from modules.text_chunker import split_sentences, top_keywords


def _make_stem(sentence: str, keyword: str) -> str:
    """Replace the keyword (case-insensitively, whole word) with a blank."""
    pattern = re.compile(rf"\b{re.escape(keyword)}\b", flags=re.IGNORECASE)
    stem, n = pattern.subn("_____", sentence, count=1)
    return stem if n > 0 else sentence


def generate_mcqs(text: str, num_questions: int = 10, topic: str = "General") -> List[Dict]:
    """
    Returns a list of dicts:
      {
        "question": str,           # sentence with the key term blanked out
        "options": [str, str, str, str],
        "correct_answer": str,
        "topic": str,
      }
    """
    sentences = split_sentences(text)
    keywords = top_keywords(text, n=30)
    if not sentences or len(keywords) < 4:
        return []

    keyword_set_lower = {k.lower() for k in keywords}
    candidates = []

    for s in sentences:
        s_lower = s.lower()
        matched = [k for k in keywords if re.search(rf"\b{re.escape(k)}\b", s_lower)]
        if matched:
            # Prefer the keyword that appears earliest / most central to the sentence
            candidates.append((s, matched[0]))

    random.shuffle(candidates)
    mcqs = []
    used_stems = set()

    for sentence, keyword in candidates:
        if len(mcqs) >= num_questions:
            break

        stem = _make_stem(sentence, keyword)
        if stem == sentence or stem in used_stems:
            continue  # blanking failed or duplicate question
        used_stems.add(stem)

        # Build distractors: other keywords, excluding the correct answer,
        # roughly similar in word length for plausibility.
        distractor_pool = [k for k in keywords if k.lower() != keyword.lower()]
        random.shuffle(distractor_pool)
        distractors = distractor_pool[:3]
        if len(distractors) < 3:
            continue

        options = distractors + [keyword]
        random.shuffle(options)

        mcqs.append({
            "question": stem,
            "options": [opt.capitalize() for opt in options],
            "correct_answer": keyword.capitalize(),
            "topic": topic,
        })

    return mcqs
