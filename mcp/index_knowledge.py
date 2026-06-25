#!/usr/bin/env python3
"""
Indexa sandbox/knowledge/ en ChromaDB usando embeddings locales.
Ejecutar una sola vez (o cuando knowledge/ cambie).

Uso:
    python mcp/index_knowledge.py
    python mcp/index_knowledge.py --knowledge sandbox/knowledge --db mcp/chroma_db
"""

import argparse
import os
import re
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction


def split_by_heading(text: str, source: str) -> list[dict]:
    """Divide un documento Markdown en chunks por heading (##, ###)."""
    chunks = []
    current_heading = "intro"
    current_lines = []

    for line in text.splitlines():
        if re.match(r"^#{2,3} ", line):
            if current_lines:
                content = "\n".join(current_lines).strip()
                if len(content) > 50:
                    chunks.append({"heading": current_heading, "content": content, "source": source})
            current_heading = line.lstrip("#").strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_lines:
        content = "\n".join(current_lines).strip()
        if len(content) > 50:
            chunks.append({"heading": current_heading, "content": content, "source": source})

    return chunks


def index_knowledge(knowledge_dir: str, db_path: str) -> None:
    knowledge_path = Path(knowledge_dir)
    md_files = list(knowledge_path.rglob("*.md"))

    if not md_files:
        print(f"No se encontraron archivos .md en {knowledge_dir}")
        return

    print(f"Indexando {len(md_files)} archivos desde {knowledge_dir}...")

    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=db_path)

    # Recrear colección limpia
    try:
        client.delete_collection("knowledge")
    except Exception:
        pass
    collection = client.create_collection("knowledge", embedding_function=ef)

    all_chunks = []
    for md_file in md_files:
        rel_path = str(md_file.relative_to(knowledge_path.parent))
        text = md_file.read_text(encoding="utf-8")
        chunks = split_by_heading(text, source=rel_path)
        all_chunks.extend(chunks)
        print(f"  {rel_path}: {len(chunks)} chunks")

    ids = [f"chunk-{i}" for i in range(len(all_chunks))]
    documents = [c["content"] for c in all_chunks]
    metadatas = [{"source": c["source"], "heading": c["heading"]} for c in all_chunks]

    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"\nÍndice creado en {db_path} con {len(all_chunks)} chunks totales.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--knowledge", default="sandbox/knowledge")
    parser.add_argument("--db", default="mcp/chroma_db")
    args = parser.parse_args()

    index_knowledge(args.knowledge, args.db)
