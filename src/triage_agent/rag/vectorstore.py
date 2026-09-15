"""FAISS-backed vector store.

No server to run: at this corpus size (a few dozen paraphrased postmortems +
runbooks), an in-process exact-search index outperforms the cost/ops of a
dedicated search engine. One flat index + a metadata sidecar per doc_type,
persisted as plain files (`vector_store_dir` locally; the same files live in
S3 for the AWS deployment and get loaded into Lambda memory at cold start).

Metadata filtering (by `category`) isn't native to FAISS, so instead of
fighting its selector API we just rank the whole (tiny) per-doc_type index
and filter in Python -- trivial at this scale, and avoids relying on
FAISS-version-specific filtering support.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from triage_agent.config import Settings, get_settings
from triage_agent.models import Category, RetrievedDoc

DOC_TYPES = ("postmortem", "runbook")


class FaissVectorStore:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._indices: dict[str, faiss.Index] = {}
        self._metadata: dict[str, list[dict[str, Any]]] = {dt: [] for dt in DOC_TYPES}
        self._load_existing()

    def _index_path(self, doc_type: str) -> Path:
        return Path(self._settings.vector_store_dir) / f"{doc_type}.faiss"

    def _metadata_path(self, doc_type: str) -> Path:
        return Path(self._settings.vector_store_dir) / f"{doc_type}.json"

    def _load_existing(self) -> None:
        for doc_type in DOC_TYPES:
            index_path, metadata_path = self._index_path(doc_type), self._metadata_path(doc_type)
            if index_path.exists() and metadata_path.exists():
                self._indices[doc_type] = faiss.read_index(str(index_path))
                self._metadata[doc_type] = json.loads(metadata_path.read_text(encoding="utf-8"))

    def _save(self, doc_type: str) -> None:
        Path(self._settings.vector_store_dir).mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._indices[doc_type], str(self._index_path(doc_type)))
        self._metadata_path(doc_type).write_text(
            json.dumps(self._metadata[doc_type]), encoding="utf-8"
        )

    def rebuild(self, docs: list[dict[str, Any]], *, dimension: int) -> None:
        """Full rebuild from the given docs (each with an `embedding`). Used by the bulk
        corpus ingest, which always re-reads the complete source-of-truth from disk."""
        by_type: dict[str, list[dict[str, Any]]] = {dt: [] for dt in DOC_TYPES}
        for doc in docs:
            by_type[doc["doc_type"]].append(doc)

        for doc_type, items in by_type.items():
            index = faiss.IndexFlatIP(dimension)
            if items:
                vectors = np.array([item["embedding"] for item in items], dtype="float32")
                index.add(vectors)
            self._indices[doc_type] = index
            self._metadata[doc_type] = [
                {k: v for k, v in item.items() if k != "embedding"} for item in items
            ]
            self._save(doc_type)

    def upsert_documents(self, docs: list[dict[str, Any]]) -> None:
        """Append new docs (each with an `embedding`) to the existing index for their doc_type,
        e.g. a single KB-approved runbook -- no need to re-embed or touch existing vectors."""
        by_type: dict[str, list[dict[str, Any]]] = {}
        for doc in docs:
            by_type.setdefault(doc["doc_type"], []).append(doc)

        for doc_type, items in by_type.items():
            index = self._indices.get(doc_type)
            if index is None:
                index = faiss.IndexFlatIP(len(items[0]["embedding"]))
                self._indices[doc_type] = index
            vectors = np.array([item["embedding"] for item in items], dtype="float32")
            index.add(vectors)
            self._metadata[doc_type].extend(
                {k: v for k, v in item.items() if k != "embedding"} for item in items
            )
            self._save(doc_type)

    def similarity_search(
        self,
        query_vector: list[float],
        *,
        k: int = 4,
        doc_type: str,
        category: Category | None = None,
    ) -> list[RetrievedDoc]:
        index = self._indices.get(doc_type)
        metadata = self._metadata.get(doc_type, [])
        if index is None or index.ntotal == 0:
            return []

        # Ranking the whole index (rather than just top-k) is what lets us filter by category
        # afterward without needing FAISS's selector API -- fine at this corpus size.
        search_k = index.ntotal if category else min(k, index.ntotal)
        query = np.array([query_vector], dtype="float32")
        scores, ids = index.search(query, search_k)

        results: list[RetrievedDoc] = []
        for score, idx in zip(scores[0], ids[0], strict=True):
            if idx == -1:
                continue
            meta = metadata[idx]
            if category and meta["category"] != category:
                continue
            results.append(
                RetrievedDoc(
                    doc_id=meta["doc_id"],
                    doc_type=meta["doc_type"],
                    title=meta["title"],
                    text=meta["text"],
                    category=meta["category"],
                    score=float(score),
                )
            )
            if len(results) >= k:
                break
        return results


@lru_cache
def get_vector_store() -> FaissVectorStore:
    return FaissVectorStore()
