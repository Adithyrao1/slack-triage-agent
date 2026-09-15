"""Load the knowledge base (paraphrased postmortems + runbooks) into OpenSearch.

Expects markdown files under data/knowledge_base/{postmortems,runbooks}/ with
YAML frontmatter (doc_id, title, category) followed by the body text. Run as:

    uv run python -m triage_agent.rag.ingest
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from triage_agent.rag.embeddings import get_embedder
from triage_agent.rag.vectorstore import get_vector_store

KB_ROOT = Path("data/knowledge_base")


def _parse_doc(path: Path, doc_type: str) -> dict:
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise ValueError(f"{path} is missing YAML frontmatter")
    _, frontmatter, body = raw.split("---", 2)
    meta = yaml.safe_load(frontmatter)
    return {
        "doc_id": meta["doc_id"],
        "doc_type": doc_type,
        "title": meta["title"],
        "category": meta["category"],
        "text": body.strip(),
    }


def load_corpus() -> list[dict]:
    docs: list[dict] = []
    for doc_type, subdir in (("postmortem", "postmortems"), ("runbook", "runbooks")):
        folder = KB_ROOT / subdir
        for path in sorted(folder.glob("*.md")):
            docs.append(_parse_doc(path, doc_type))
    return docs


def main() -> None:
    docs = load_corpus()
    if not docs:
        print(f"No documents found under {KB_ROOT}/. Populate the knowledge base first.", file=sys.stderr)
        sys.exit(1)

    embedder = get_embedder()
    store = get_vector_store()
    store.ensure_index(dimension=embedder.dimension)

    vectors = embedder.embed_texts([d["text"] for d in docs])
    for doc, vector in zip(docs, vectors, strict=True):
        doc["embedding"] = vector

    store.upsert_documents(docs)
    print(f"Ingested {len(docs)} documents into index '{store._settings.opensearch_index}'.")


if __name__ == "__main__":
    main()
