"""Material-filtered ChromaDB retrieval helper."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from research_agent.ingest import DEFAULT_CHROMA_DIR, DEFAULT_COLLECTION, get_chroma_collection


def retrieve(
    query: str,
    material: str,
    k: int = 4,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION,
) -> list[dict[str, Any]]:
    """Return top-k Chroma chunks filtered by material, with text, source_file, and document_date."""
    collection = get_chroma_collection(persist_dir=persist_dir, collection_name=collection_name)
    res = collection.query(
        query_texts=[query],
        n_results=k,
        where={"material": material},
        include=["documents", "metadatas", "distances"],
    )
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]

    hits: list[dict[str, Any]] = []
    for text, meta, dist in zip(docs, metas, dists):
        hits.append(
            {
                "text": text,
                "source_file": meta.get("source_file", ""),
                "document_date": meta.get("document_date", ""),
                "supplier": meta.get("supplier", ""),
                "vendor_id": meta.get("vendor_id", ""),
                "document_type": meta.get("document_type", ""),
                "material": meta.get("material", ""),
                "distance": round(float(dist), 4),
            }
        )
    return hits


if __name__ == "__main__":
    sample = retrieve("current price of 72% flour", material="wheat_flour", k=4)
    for i, item in enumerate(sample, start=1):
        print(f"[{i}] {item['source_file']} ({item['document_date']}, dist={item['distance']})")
        print(item["text"][:220].replace("\n", " "))
        print()
