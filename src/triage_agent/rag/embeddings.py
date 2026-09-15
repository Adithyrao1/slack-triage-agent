"""Local, provider-swappable embedding generation.

Default is sentence-transformers running on-machine (no per-call API cost, no
extra vendor account). Swapping to a hosted embedding API later only means
adding a branch here keyed off `settings.embedding_provider`.
"""

from __future__ import annotations

from functools import lru_cache

from triage_agent.config import Settings, get_settings


class Embedder:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._model = None  # lazy-loaded: keeps import time fast for code paths that don't embed

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._settings.embedding_model_name)
        return self._model

    @property
    def dimension(self) -> int:
        return self._load().get_sentence_embedding_dimension()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = self._load().encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


@lru_cache
def get_embedder() -> Embedder:
    return Embedder()
