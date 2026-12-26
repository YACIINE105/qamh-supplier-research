"""Ingest supplier markdown documents into a persistent ChromaDB collection."""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils import embedding_functions
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOCS_DIR = PROJECT_ROOT / "data" / "supplier_docs"
DEFAULT_CHROMA_DIR = PROJECT_ROOT / "chroma_db"
DEFAULT_COLLECTION = "qamh_suppliers"

_HEADER_MAP = {
    "Supplier": "supplier",
    "Qamh vendor ID": "vendor_id",
    "Material": "material",
    "Document type": "document_type",
    "Document date": "document_date",
}


def parse_doc_metadata(text: str, filename: str) -> dict[str, str]:
    """Read the 6 required metadata fields from the top markdown table."""
    meta: dict[str, str] = {
        "source_file": filename,
        "supplier": "",
        "vendor_id": "",
        "material": "",
        "document_type": "",
        "document_date": "",
    }
    for line in text.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", line.strip())
        if not m:
            continue
        key, val = m.group(1).strip(), m.group(2).strip()
        if key in _HEADER_MAP:
            meta[_HEADER_MAP[key]] = val
    return meta


def chunk_document(
    text: str,
    meta: dict[str, str],
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> list[dict[str, Any]]:
    """Split a supplier markdown document by headings first, then character length."""
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "section_h1"), ("##", "section_h2")],
        strip_headers=False,
    )
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    sections = header_splitter.split_text(text)
    chunks: list[dict[str, Any]] = []
    idx = 0
    for sec in sections:
        sub_chunks = char_splitter.split_text(sec.page_content)
        for piece in sub_chunks:
            cleaned = piece.strip()
            if not cleaned:
                continue
            prefix = (
                f"[Source: {meta['source_file']} | Supplier: {meta['supplier']} ({meta['vendor_id']}) "
                f"| Material: {meta['material']} | Type: {meta['document_type']} | Date: {meta['document_date']}]\n"
            )
            full_text = cleaned if meta["source_file"] in cleaned else prefix + cleaned
            raw_id = f"{meta['source_file']}::{idx}"
            chunk_id = hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:24]
            chunks.append(
                {
                    "id": chunk_id,
                    "text": full_text,
                    "metadata": dict(meta),
                }
            )
            idx += 1
    return chunks


def get_chroma_collection(
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION,
    recreate: bool = False,
):
    """Return the persistent Chroma collection with Chroma's built-in local embeddings."""
    persist_dir = Path(persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = embedding_functions.DefaultEmbeddingFunction()
    if recreate:
        try:
            client.delete_collection(name=collection_name)
        except Exception:
            pass
    return client.get_or_create_collection(name=collection_name, embedding_function=ef)


def ingest_documents(
    docs_dir: Path = DEFAULT_DOCS_DIR,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
    recreate: bool = False,
) -> dict[str, int]:
    """Load all 25 starter docs, chunk them with 6 metadata fields, and upsert cleanly."""
    docs_dir = Path(docs_dir)
    files = sorted(docs_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No markdown files found in {docs_dir}")

    collection = get_chroma_collection(
        persist_dir=persist_dir,
        collection_name=collection_name,
        recreate=recreate,
    )

    all_ids: list[str] = []
    all_texts: list[str] = []
    all_metas: list[dict[str, str]] = []

    for path in files:
        raw = path.read_text(encoding="utf-8")
        meta = parse_doc_metadata(raw, path.name)
        for ch in chunk_document(raw, meta, chunk_size=chunk_size, chunk_overlap=chunk_overlap):
            all_ids.append(ch["id"])
            all_texts.append(ch["text"])
            all_metas.append(ch["metadata"])

    collection.upsert(ids=all_ids, documents=all_texts, metadatas=all_metas)
    return {
        "files": len(files),
        "chunks_upserted": len(all_ids),
        "collection_count": collection.count(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Qamh supplier docs into Chroma.")
    parser.add_argument("--docs-dir", type=Path, default=DEFAULT_DOCS_DIR)
    parser.add_argument("--persist-dir", type=Path, default=DEFAULT_CHROMA_DIR)
    parser.add_argument("--chunk-size", type=int, default=600)
    parser.add_argument("--chunk-overlap", type=int, default=100)
    parser.add_argument("--recreate", action="store_true")
    args = parser.parse_args()

    stats = ingest_documents(
        docs_dir=args.docs_dir,
        persist_dir=args.persist_dir,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        recreate=args.recreate,
    )
    print(
        f"Ingested {stats['files']} files -> {stats['chunks_upserted']} chunks "
        f"(collection count: {stats['collection_count']})"
    )


if __name__ == "__main__":
    main()
