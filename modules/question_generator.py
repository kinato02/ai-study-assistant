"""
modules/question_generator.py
--------------------------------
Implements Module 4 - "AI Question Generator".

Given a subject's material, generates exam-style questions at
Easy / Medium / Hard difficulty by applying templated transformations
to key sentences (definition sentences -> "What is..." questions,
comparison/listing sentences -> "Explain / Differentiate" questions,
cause-effect sentences -> "Why does..." questions, etc.).

This is a fully offline, rule-based generator -- no external API is
required, though it can be swapped for an LLM-backed generator later
using the same function signature.
"""

import random
import re
from typing import List, Dict
from modules.text_chunker import split_sentences, top_keywords

DEFINITION_TRIGGERS = ["is defined as", "refers to", "is known as", "is called", " means "]
CAUSE_TRIGGERS = ["because", "due to", "occurs when", "results in", "leads to"]
LIST_TRIGGERS = ["types of", "kinds of", "such as", "includes", "categories"]
COMPARE_TRIGGERS = ["whereas", "while", "unlike", "compared to", "on the other hand"]


def _extract_subject_phrase(sentence: str) -> str:
    """Very small heuristic to pull a plausible topic phrase out of a sentence."""
    sentence = sentence.strip().rstrip(".")
    sentence = re.sub(r"^(there\s+(are|is)|these|those)\s+", "", sentence, flags=re.IGNORECASE)
    # take text before the first verb-like trigger word, capped in length
    cut = re.split(r"\bis\b|\bare\b|\bwas\b|\bwere\b", sentence, maxsplit=1)[0]
    phrase = cut.strip()
    words = phrase.split()
    if len(words) > 8:
        phrase = " ".join(words[-6:])
    if not phrase or phrase.lower() in {"it", "this", "that", "several"}:
        # fall back to the tail of the sentence, which usually names the topic
        phrase = " ".join(sentence.split()[-5:])
    return phrase if phrase else sentence[:40]


def generate_questions(text: str, difficulty: str = "Medium", num_questions: int = 10) -> List[Dict]:
    """
    Returns a list of {"question": str, "difficulty": str, "source_sentence": str}.
    """
    sentences = split_sentences(text)
    if not sentences:
        return []

    keywords = top_keywords(text, n=20)
    generated = []

    for s in sentences:
        s_lower = s.lower()

        if any(t in s_lower for t in DEFINITION_TRIGGERS):
            topic = _extract_subject_phrase(s)
            generated.append({
                "question": f"What is {topic}? Explain briefly.",
                "difficulty": "Easy",
                "source_sentence": s,
            })

        elif any(t in s_lower for t in CAUSE_TRIGGERS):
            generated.append({
                "question": f"Why does the following occur: \"{s.split(',')[0]}\"? Explain the cause.",
                "difficulty": "Medium",
                "source_sentence": s,
            })

        elif any(t in s_lower for t in LIST_TRIGGERS):
            topic = _extract_subject_phrase(s)
            generated.append({
                "question": f"List and briefly describe the different types/categories related to {topic}.",
                "difficulty": "Medium",
                "source_sentence": s,
            })

        elif any(t in s_lower for t in COMPARE_TRIGGERS):
            generated.append({
                "question": f"Differentiate between the concepts discussed here: \"{s}\"",
                "difficulty": "Hard",
                "source_sentence": s,
            })

    # Fallback: for any remaining slots, build generic "explain / analyze" questions
    # from the highest-keyword-density sentences not already used.
    used_sentences = {g["source_sentence"] for g in generated}
    remaining = [s for s in sentences if s not in used_sentences]
    random.shuffle(remaining)
    for s in remaining:
        if len(generated) >= num_questions * 3:  # cap candidate pool
            break
        matched_kw = [k for k in keywords if k in s.lower()]
        if matched_kw:
            generated.append({
                "question": f"Explain the concept of '{matched_kw[0]}' with reference to: \"{s}\"",
                "difficulty": "Hard",
                "source_sentence": s,
            })

    # Filter by requested difficulty, then top up from other difficulties if short
    if difficulty != "Mixed":
        primary = [g for g in generated if g["difficulty"] == difficulty]
        others = [g for g in generated if g["difficulty"] != difficulty]
    else:
        primary = generated
        others = []

    random.shuffle(primary)
    random.shuffle(others)
    final = (primary + others)[:num_questions]

    # De-duplicate identical questions
    seen = set()
    unique_final = []
    for q in final:
        if q["question"] not in seen:
            seen.add(q["question"])
            unique_final.append(q)

    return unique_final
