"""OpenSearch-backed vector store.

Same engine locally (docker-compose) and in AWS (OpenSearch Service /
Serverless), so there is no behavioral drift between dev and prod -- only the
connection settings change.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from opensearchpy import OpenSearch
from opensearchpy.helpers import bulk

from triage_agent.config import Settings, get_settings
from triage_agent.models import Category, RetrievedDoc


class OpenSearchVectorStore:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        auth = None
        if self._settings.opensearch_user:
            auth = (self._settings.opensearch_user, self._settings.opensearch_password or "")
        self._client = OpenSearch(
            hosts=[{"host": self._settings.opensearch_host, "port": self._settings.opensearch_port}],
            http_auth=auth,
            use_ssl=self._settings.opensearch_use_ssl,
            verify_certs=self._settings.opensearch_verify_certs,
        )
        self._index = self._settings.opensearch_index

    def ensure_index(self, dimension: int) -> None:
        if self._client.indices.exists(index=self._index):
            return
        body = {
            "settings": {"index": {"knn": True}},
            "mappings": {
                "properties": {
                    "doc_id": {"type": "keyword"},
                    "doc_type": {"type": "keyword"},
                    "title": {"type": "text"},
                    "text": {"type": "text"},
                    "category": {"type": "keyword"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": dimension,
                        "method": {"name": "hnsw", "space_type": "cosinesimil", "engine": "nmslib"},
                    },
                }
            },
        }
        self._client.indices.create(index=self._index, body=body)

    def upsert_documents(self, docs: list[dict[str, Any]]) -> None:
        actions = [
            {
                "_index": self._index,
                "_id": doc["doc_id"],
                "_source": doc,
            }
            for doc in docs
        ]
        bulk(self._client, actions)
        self._client.indices.refresh(index=self._index)

    def similarity_search(
        self,
        query_vector: list[float],
        *,
        k: int = 4,
        doc_type: str | None = None,
        category: Category | None = None,
    ) -> list[RetrievedDoc]:
        filters: list[dict[str, Any]] = []
        if doc_type:
            filters.append({"term": {"doc_type": doc_type}})
        if category:
            filters.append({"term": {"category": category}})

        knn_query: dict[str, Any] = {"vector": query_vector, "k": k}
        if filters:
            knn_query["filter"] = {"bool": {"must": filters}}

        body = {"size": k, "query": {"knn": {"embedding": knn_query}}}
        response = self._client.search(index=self._index, body=body)

        results: list[RetrievedDoc] = []
        for hit in response["hits"]["hits"]:
            source = hit["_source"]
            results.append(
                RetrievedDoc(
                    doc_id=source["doc_id"],
                    doc_type=source["doc_type"],
                    title=source["title"],
                    text=source["text"],
                    category=source["category"],
                    score=hit["_score"],
                )
            )
        return results


@lru_cache
def get_vector_store() -> OpenSearchVectorStore:
    return OpenSearchVectorStore()
