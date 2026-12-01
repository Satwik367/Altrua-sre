"""Runbook retriever using TF-IDF for lightweight semantic search.

Uses scikit-learn's TfidfVectorizer for CPU-friendly relevance matching
without requiring heavy embedding models or external services.
"""

import logging
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.rag.chunker import Chunk, chunk_markdown
from app.rag.loader import load_runbooks

logger = logging.getLogger(__name__)


class RunbookRetriever:
    """Retrieves relevant runbook context for incident analysis.

    Uses TF-IDF vectorization and cosine similarity to find the most
    relevant runbook chunks for a given query. Lightweight and offline.
    """

    # Minimum similarity score to consider a result relevant
    RELEVANCE_THRESHOLD = 0.05

    def __init__(self, runbooks_dir: str = "runbooks") -> None:
        self.runbooks_dir = runbooks_dir
        self.chunks: list[Chunk] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self._index_runbooks()

    def _index_runbooks(self) -> None:
        """Load, chunk, and index all runbooks."""
        documents = load_runbooks(self.runbooks_dir)

        if not documents:
            logger.warning("No runbooks loaded — RAG context will be empty")
            return

        # Chunk all documents
        for doc in documents:
            doc_chunks = chunk_markdown(doc.filename, doc.content)
            self.chunks.extend(doc_chunks)

        if not self.chunks:
            logger.warning("No chunks generated from runbooks")
            return

        # Build TF-IDF index
        texts = [
            f"{chunk.source_file} {chunk.section_title} {chunk.content}"
            for chunk in self.chunks
        ]
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=5000,
            ngram_range=(1, 2),
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)

        logger.info(
            f"Indexed {len(self.chunks)} chunks from {len(documents)} runbooks",
            extra={"component": "rag_retriever"},
        )

    def get_relevant_context(self, query: str, top_k: int = 2) -> list[str]:
        """Retrieve the most relevant runbook chunks for a query.

        Args:
            query: Search query (typically alert name + service + logs).
            top_k: Maximum number of chunks to return.

        Returns:
            List of formatted context strings with source attribution.
            Empty list if no relevant content is found.
        """
        if not self.chunks or self.vectorizer is None or self.tfidf_matrix is None:
            return []

        try:
            query_vec = self.vectorizer.transform([query])
            similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

            # Filter by relevance threshold
            max_sim = float(similarities.max())
            if max_sim < self.RELEVANCE_THRESHOLD:
                logger.info(
                    f"No relevant runbook found (max similarity: {max_sim:.3f})",
                    extra={"component": "rag_retriever"},
                )
                return []

            # Get top-k indices sorted by similarity
            top_indices = similarities.argsort()[-top_k:][::-1]

            results: list[str] = []
            for idx in top_indices:
                sim = float(similarities[idx])
                if sim < self.RELEVANCE_THRESHOLD:
                    continue

                chunk = self.chunks[idx]
                formatted = (
                    f"[Source: {chunk.source_file} | Section: {chunk.section_title}]\n"
                    f"{chunk.content}"
                )
                results.append(formatted)

                logger.debug(
                    f"Retrieved chunk: {chunk.source_file}/{chunk.section_title} "
                    f"(similarity: {sim:.3f})",
                    extra={"component": "rag_retriever"},
                )

            return results

        except Exception as e:
            logger.error(f"RAG retrieval error: {e}", extra={"component": "rag_retriever"})
            return []
