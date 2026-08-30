"""
ai/retrieval.py
-----------------
Lightweight "semantic search" layer for the RAG (Retrieval-Augmented
Generation) pipeline described in the project blueprint:

    Document -> Text Extraction -> Chunking -> Embeddings ->
    Vector Database -> Semantic Search -> Relevant Context -> LLM -> Answer

Rather than requiring an internet connection to download a sentence-
transformer embedding model (not always available in a classroom /
offline setting), this module uses a TF-IDF vector space model with
cosine similarity via scikit-learn. This is a well-established,
100% local "embedding" technique that needs no API key or GPU and
plugs into exactly the same architecture -- it can be swapped for
real neural embeddings later without changing any other module.
"""

from typing import List, Dict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class Retriever:
    """Builds a TF-IDF index over a set of chunks and answers similarity queries."""

    def __init__(self, chunks: List[Dict]):
        """
        chunks: list of dicts, each must contain at least a "content" key.
                Additional keys (page_number, filename, subject, material_id)
                are preserved and returned with search results.
        """
        self.chunks = chunks
        self._vectorizer = None
        self._matrix = None
        self._build_index()

    def _build_index(self):
        if not self.chunks:
            return
        texts = [c["content"] for c in self.chunks]
        self._vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), max_features=5000
        )
        self._matrix = self._vectorizer.fit_transform(texts)

    def search(self, query: str, top_k: int = 3) -> List[Dict]:
        """Return the top_k most relevant chunks for the query, each with a similarity score."""
        if not self.chunks or self._vectorizer is None:
            return []
        query_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(query_vec, self._matrix).flatten()
        ranked_idx = sims.argsort()[::-1][:top_k]
        results = []
        for idx in ranked_idx:
            if sims[idx] <= 0:
                continue
            item = dict(self.chunks[idx])
            item["score"] = float(sims[idx])
            results.append(item)
        return results
