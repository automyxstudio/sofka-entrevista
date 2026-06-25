#!/usr/bin/env python3
"""
MCP RAG Server — expone la base de conocimiento de sandbox/knowledge/
como herramienta MCP para el agente react-reviewer.

Uso:
    python mcp/server.py
    python mcp/server.py --db mcp/chroma_db
"""

import argparse
import sys
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from mcp.server.fastmcp import FastMCP

parser = argparse.ArgumentParser()
parser.add_argument("--db", default="mcp/chroma_db")
args, _ = parser.parse_known_args()

db_path = args.db

if not Path(db_path).exists():
    print(
        f"ERROR: Índice ChromaDB no encontrado en '{db_path}'.\n"
        "Ejecuta primero: python mcp/index_knowledge.py",
        file=sys.stderr,
    )
    sys.exit(1)

ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=db_path)
collection = client.get_collection("knowledge", embedding_function=ef)

mcp = FastMCP("knowledge-rag")


@mcp.tool()
def search_knowledge(query: str, n_results: int = 4) -> list[str]:
    """
    Recupera los fragmentos más relevantes de la base de conocimiento
    (convenciones, ADRs, catálogo de componentes, checklist a11y).

    Úsala antes de evaluar cada regla para obtener la versión autoritativa.
    Ejemplo de queries:
      - "estilos inline CSS Modules R4"
      - "useEffect condicional Rules of Hooks R3"
      - "fetch servicios capa de datos R5"
      - "aria-label botón solo icono accesibilidad R6"
    """
    results = collection.query(query_texts=[query], n_results=n_results)
    docs = results["documents"][0]
    metas = results["metadatas"][0]

    formatted = []
    for doc, meta in zip(docs, metas):
        header = f"[{meta['source']} — {meta['heading']}]"
        formatted.append(f"{header}\n{doc}")

    return formatted


if __name__ == "__main__":
    mcp.run()
