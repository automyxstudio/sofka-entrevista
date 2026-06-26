#!/usr/bin/env python3
"""
Invoca el agente react-reviewer:
1. Carga el diff del PR
2. Consulta el RAG (ChromaDB) para obtener chunks relevantes
3. Llama a OpenAI con diff + chunks + instrucciones
4. Guarda la revision en el archivo de salida
"""

import argparse
import sys
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from openai import OpenAI

SYSTEM_PROMPT = """Eres react-reviewer, un revisor de codigo especializado en frontend React.
Tu trabajo es revisar el diff de un Pull Request contra las convenciones R1-R8 del cliente
y publicar un comentario estructurado con los incumplimientos encontrados.

Reglas a verificar:
- R1: Un componente por archivo, PascalCase, en .tsx
- R2: TypeScript estricto: prohibido `any`. Props tipadas con interface o type
- R3: Rules of Hooks: nunca dentro de condicionales, loops o funciones anidadas
- R4: Sin estilos inline (style={{}}). Usar CSS Modules o tokens del design system
- R5: Llamadas de red (fetch, axios) solo en src/services/. Nunca en componentes
- R6: Toda <img> con alt; todo boton solo-icono con aria-label
- R7: Sin console.log ni console.debug en codigo de la app
- R8: Todo componente nuevo entrega su test (*.test.tsx)

Formato de salida OBLIGATORIO:
## Revision automatica — react-reviewer

### Resumen
<N incumplimientos encontrados en X archivos> | <o "Sin incumplimientos">

### Incumplimientos

#### `<archivo>`
- **[R#]** `<linea o fragmento>` — <descripcion concisa>

### Archivos sin observaciones
- `<archivo>` — cumple R1-R8 ✅

---
_Revisado con react-reviewer · Base de conocimiento consultada via RAG (MCP)_

IMPORTANTE:
- Solo marca incumplimientos reales. Si el codigo cumple la guia, NO lo marques.
- Una clase CSS llamada "inline" NO es violacion de R4. R4 prohíbe el atributo style={{}}.
- Cita siempre el ID de regla (R#) y el fragmento exacto de codigo.
- Si no hay incumplimientos, dilo explicitamente."""


def get_rag_context(collection, diff_text: str) -> str:
    """Consulta el RAG con queries derivadas del diff para obtener chunks relevantes."""
    queries = [
        "estilos inline CSS Modules R4",
        "useEffect condicional Rules of Hooks R3",
        "fetch servicios capa de datos R5",
        "aria-label boton solo icono accesibilidad R6",
        "console.log prohibido R7",
        "any TypeScript estricto R2",
        "test componente nuevo R8",
    ]

    seen = set()
    chunks = []
    for query in queries:
        results = collection.query(query_texts=[query], n_results=2)
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            key = meta["source"] + meta["heading"]
            if key not in seen:
                seen.add(key)
                chunks.append(f"[{meta['source']} — {meta['heading']}]\n{doc}")

    return "\n\n---\n\n".join(chunks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", default="react-reviewer")
    parser.add_argument("--diff", required=True)
    parser.add_argument("--prompt", default="Revisa el PR contra las convenciones React (R1-R8).")
    parser.add_argument("--db", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    diff_text = Path(args.diff).read_text(encoding="utf-8")

    if not Path(args.db).exists():
        print(f"ERROR: indice ChromaDB no encontrado en '{args.db}'", file=sys.stderr)
        sys.exit(1)

    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=args.db)
    collection = client.get_collection("knowledge", embedding_function=ef)

    print("Consultando RAG...")
    rag_context = get_rag_context(collection, diff_text)
    print(f"RAG: {len(rag_context.split())} palabras recuperadas")

    user_message = f"""Instruccion adicional: {args.prompt}

--- BASE DE CONOCIMIENTO (RAG) ---
{rag_context}

--- DIFF DEL PULL REQUEST ---
{diff_text}
"""

    print("Invocando modelo...")
    openai_client = OpenAI()
    response = openai_client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
    )

    review = response.choices[0].message.content
    Path(args.output).write_text(review, encoding="utf-8")
    print(f"Revision guardada en {args.output}")
    print(f"Tokens usados: input={response.usage.prompt_tokens}, output={response.usage.completion_tokens}")


if __name__ == "__main__":
    main()
