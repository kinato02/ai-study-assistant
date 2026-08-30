"""
ai/chatbot.py
---------------
Implements Module 2 - "AI Question Answering" from the blueprint:

    Question -> Relevant material (via ai/retrieval.py) -> AI response
    -> Source/page reference

Two answer modes are supported:

1. OFFLINE (default, always available): the most relevant chunks found
   by the TF-IDF Retriever are stitched into a clear extractive answer,
   with the sentence(s) most similar to the question surfaced first,
   plus the source document + page number.

2. LLM MODE (optional): if an OpenAI-compatible API key is provided
   (via the OPENAI_API_KEY environment variable or passed explicitly),
   the same retrieved chunks are used as *context* for a real language
   model call, following the standard RAG pattern. If the API call
   fails for any reason (no internet, invalid key, quota, etc.) the
   module automatically falls back to the offline extractive answer so
   the app never breaks.
"""

import os
from typing import List, Dict, Optional
from modules.text_chunker import split_sentences
from ai.retrieval import Retriever


def _best_sentences(question: str, context_chunks: List[Dict], max_sentences: int = 3) -> List[str]:
    """Within the retrieved chunks, further rank individual sentences against the question."""
    all_sentences = []
    seen = set()
    for chunk in context_chunks:
        for s in split_sentences(chunk["content"]):
            if s not in seen:
                seen.add(s)
                all_sentences.append(s)
    if not all_sentences:
        return []

    sub_retriever = Retriever([{"content": s} for s in all_sentences])
    ranked = sub_retriever.search(question, top_k=max_sentences)
    if ranked:
        return [r["content"] for r in ranked]
    return all_sentences[:max_sentences]


def answer_offline(question: str, context_chunks: List[Dict]) -> Dict:
    """Builds an extractive answer + source citation without needing any external API."""
    if not context_chunks:
        return {
            "answer": "I couldn't find anything about that in your uploaded material. "
                      "Try rephrasing the question or upload the relevant chapter.",
            "sources": [],
        }

    best = _best_sentences(question, context_chunks)
    answer_text = " ".join(best) if best else context_chunks[0]["content"]

    sources = []
    seen = set()
    for c in context_chunks:
        key = (c.get("filename"), c.get("page_number"))
        if key in seen:
            continue
        seen.add(key)
        sources.append({"filename": c.get("filename", "Unknown"), "page_number": c.get("page_number")})

    return {"answer": answer_text, "sources": sources}


def answer_with_llm(question: str, context_chunks: List[Dict], api_key: Optional[str] = None) -> Optional[Dict]:
    """
    Attempts a real LLM-generated answer using the retrieved chunks as context
    (classic RAG). Returns None on any failure so the caller can fall back.
    """
    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=key)
        context_text = "\n\n".join(
            f"[Source: {c.get('filename', 'material')}, page {c.get('page_number', '?')}]\n{c['content']}"
            for c in context_chunks
        )
        prompt = (
            "You are a helpful study assistant. Answer the student's question using ONLY the "
            "context below. If the answer is not contained in the context, say so honestly.\n\n"
            f"CONTEXT:\n{context_text}\n\nQUESTION: {question}\n\nANSWER:"
        )
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=400,
        )
        answer_text = response.choices[0].message.content.strip()
        sources = [{"filename": c.get("filename"), "page_number": c.get("page_number")} for c in context_chunks]
        return {"answer": answer_text, "sources": sources}

    except Exception:
        return None  # silent fallback -- offline mode will handle it


def ask_question(question: str, chunks: List[Dict], top_k: int = 4,
                  use_llm: bool = False, api_key: Optional[str] = None) -> Dict:
    """
    Main entry point used by the Streamlit UI.

    1. Retrieve the top_k most relevant chunks for the question.
    2. If use_llm is True and a key is available, try a real LLM answer.
    3. Otherwise (or on failure), return a clean extractive answer with citations.
    """
    retriever = Retriever(chunks)
    relevant = retriever.search(question, top_k=top_k)

    if use_llm:
        llm_result = answer_with_llm(question, relevant, api_key=api_key)
        if llm_result:
            llm_result["mode"] = "llm"
            return llm_result

    result = answer_offline(question, relevant)
    result["mode"] = "offline"
    return result
