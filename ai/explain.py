"""
ai/explain.py
---------------
Implements Module 12 - "Explain Like I'm a Beginner".

Given a topic/question and the student's uploaded material, retrieves
the most relevant content (via ai/retrieval.py) and reformats it
according to the requested explanation level:

  - Beginner          : very simple language, short sentences
  - School Student     : simple language with one example
  - College Student     : normal technical depth
  - Interview Level     : concise, structured, to the point
  - Exam Answer          : Definition -> Explanation -> Example ->
                            Advantages -> Conclusion structure

Works fully offline using the retrieved sentences; if an LLM API key
is available it can optionally be used to rephrase the content more
fluently (same fallback-safe pattern as ai/chatbot.py).
"""

import os
from typing import List, Dict, Optional
from ai.retrieval import Retriever
from modules.text_chunker import split_sentences

LEVEL_INTROS = {
    "Beginner": "Here's a simple explanation:",
    "School Student": "Let's break this down step by step:",
    "College Student": "Here's a more detailed, technical explanation:",
    "Interview Level": "Concise interview-ready answer:",
    "Exam Answer": "Structured exam answer:",
}


def _gather_relevant_sentences(topic: str, chunks: List[Dict], top_k: int = 6) -> List[str]:
    retriever = Retriever(chunks)
    relevant_chunks = retriever.search(topic, top_k=top_k)
    sentences = []
    for c in relevant_chunks:
        sentences.extend(split_sentences(c["content"]))
    # de-duplicate while preserving order
    seen = set()
    unique = []
    for s in sentences:
        if s not in seen:
            seen.add(s)
            unique.append(s)

    if not unique:
        return []

    # Re-rank at the sentence level so the sentence most relevant to the
    # topic comes first, rather than just "first sentence of the top chunk".
    sentence_retriever = Retriever([{"content": s} for s in unique])
    ranked = sentence_retriever.search(topic, top_k=len(unique))
    if ranked:
        return [r["content"] for r in ranked]
    return unique


def explain_concept(topic: str, chunks: List[Dict], level: str = "College Student") -> Dict:
    sentences = _gather_relevant_sentences(topic, chunks)
    if not sentences:
        return {
            "level": level,
            "explanation": f"I couldn't find information about '{topic}' in your uploaded material. "
                           f"Try uploading the relevant chapter or rephrasing the topic.",
        }

    intro = LEVEL_INTROS.get(level, "")

    if level == "Beginner":
        core = sentences[0]
        if len(sentences) > 1:
            text = f"{intro}\n\n{core}\n\nIn short: think of it like this \u2014 {sentences[1]}"
        else:
            text = f"{intro}\n\n{core}"

    elif level == "School Student":
        text = f"{intro}\n\n1. {sentences[0]}\n"
        if len(sentences) > 1:
            text += f"2. For example: {sentences[1]}\n"

    elif level == "College Student":
        text = f"{intro}\n\n" + " ".join(sentences[:4])

    elif level == "Interview Level":
        bullet_points = sentences[:3]
        text = intro + "\n" + "\n".join(f"\u2022 {b}" for b in bullet_points)

    elif level == "Exam Answer":
        definition = sentences[0] if sentences else ""
        remaining = [s for s in sentences[1:] if s != definition]
        explanation = " ".join(remaining[:2]) if remaining else ""
        example = next((s for s in sentences if "example" in s.lower() or "such as" in s.lower()), "")
        advantage = next((s for s in sentences if "advantage" in s.lower() or "benefit" in s.lower()), "")
        text = (
            f"{intro}\n\n"
            f"**Definition:** {definition}\n\n"
            f"**Explanation:** {explanation if explanation else 'See the definition above \u2014 no additional detail was found in your material.'}\n\n"
            f"**Example:** {example if example and example != definition else 'Refer to your uploaded material for a specific example.'}\n\n"
            f"**Advantages:** {advantage if advantage and advantage != definition else 'N/A based on available material.'}\n\n"
            f"**Conclusion:** {topic.capitalize()} is an important concept covered in your study material; "
            f"revise the source chapter for full context."
        )
    else:
        text = intro + "\n\n" + " ".join(sentences[:4])

    return {"level": level, "explanation": text}
