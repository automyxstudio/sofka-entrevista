# MCP RAG Server — knowledge-rag

Expone `sandbox/knowledge/` como herramienta MCP para el agente `react-reviewer`.
El índice vive en disco en el runner — sin salir a la nube.

## Stack

| Componente | Elección | Por qué |
|-----------|----------|---------|
| Vector store | ChromaDB (embedded) | Corre 100% local, sin servidor externo, el índice es un directorio en disco |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers) | Modelo local, sin API externa — dato sensible de salud no sale del runner |
| MCP framework | `mcp[fastmcp]` | SDK oficial, expone tools con decorador `@mcp.tool()` |

## Setup inicial (una sola vez)

```bash
pip install -r mcp/requirements.txt
python mcp/index_knowledge.py
```

El índice se genera en `mcp/chroma_db/`. Las ejecuciones posteriores del pipeline
detectan que ya existe y lo reusan sin reconstruir.

## Levantar el servidor manualmente

```bash
python mcp/server.py --db mcp/chroma_db
```

## Herramienta expuesta

### `search_knowledge(query, n_results=4)`

Recupera los fragmentos más relevantes del knowledge base por similitud semántica.

**Parámetros:**
- `query` — texto de búsqueda (en español o inglés)
- `n_results` — cantidad de chunks a retornar (default: 4)

**Retorna:** lista de strings, cada uno con su fuente y encabezado.

**Ejemplo de invocación por el agente:**
```
search_knowledge("estilos inline CSS Modules R4")
→ [
    "[sandbox/knowledge/conventions/frontend-guidelines.md — R4 — Sin estilos inline]\n...",
    "[sandbox/knowledge/adr/ADR-002-estilado-css-modules.md — ...]\n..."
  ]
```

## Chunking

Los documentos se dividen por heading (`##`, `###`). Cada chunk preserva el
contexto semántico de una sola regla o sección — evita mezclar contexto de reglas
distintas en un mismo fragmento.

## Corpus indexado

```
sandbox/knowledge/
├── a11y/checklist-accesibilidad.md
├── adr/ADR-001-gestion-estado.md
├── adr/ADR-002-estilado-css-modules.md
├── adr/ADR-003-capa-de-datos-services.md
├── adr/ADR-004-accesibilidad-baseline.md
├── adr/ADR-005-estrategia-de-tests.md
├── components/catalogo-componentes.md
└── conventions/frontend-guidelines.md
```
