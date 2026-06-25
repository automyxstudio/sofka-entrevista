# ADR — Arquitectura del agente react-reviewer

**Fecha:** junio 2026  
**Autor:** Camilo Cardona  
**Estado:** Propuesto

---

## Contexto y diagnóstico

El cliente (sector salud, GitHub Copilot Enterprise) quería agentes especializados
corriendo en un runner persistente porque creía que "el runner efímero hace que el
agente pierda el conocimiento". Este diagnóstico es incorrecto: los LLMs no tienen
estado entre ejecuciones. El problema real era que sin RAG, todo el corpus de
convenciones (~8,000 tokens) se enviaba en cada llamada — costoso e innecesario.

**Decisión de reencuadre:** el conocimiento no vive en el proceso del agente sino en
un índice persistente en disco. El runner puede ser efímero o no — lo que importa es
que el índice ChromaDB sobreviva entre ejecuciones (disco del runner o volumen montado).

---

## Arquitectura decidida

```
PR abierto
    │
    ▼
workflow_dispatch (review.yml)
    │
    ├─► MCP RAG Server (Python, local en runner)
    │     ├── ChromaDB en disco (sandbox/knowledge/ indexado)
    │     └── Embeddings: all-MiniLM-L6-v2 (local, sin API externa)
    │
    ├─► Copilot Agent: react-reviewer (.github/agents/)
    │     ├── Lee diff del PR
    │     ├── Consulta RAG vía search_knowledge()
    │     └── Genera revisión estructurada
    │
    └─► gh pr comment → comentario en el PR
```

---

## Decisiones clave

### D1 — ChromaDB embedded (vs Pinecone, Weaviate, pgvector)

ChromaDB corre sin servidor externo; el índice es un directorio en disco. Datos
sensibles de salud no salen del runner. Pinecone/Weaviate requerirían egress de datos
hacia la nube, lo cual viola el requisito on-prem del cliente.

### D2 — sentence-transformers/all-MiniLM-L6-v2 (vs OpenAI embeddings)

Modelo local de 80 MB. No requiere API key ni llamadas externas para indexar o
consultar. Si se usaran embeddings de OpenAI, el corpus saldría a la nube durante
la indexación y en cada query — contradice el requisito on-prem.

### D3 — Chunking por heading Markdown (vs chunk fijo por tokens)

Cada sección (##, ###) corresponde a una regla o concepto cohesivo. Un chunk fijo
por tokens puede partir una regla a la mitad y degradar la recuperación.

### D4 — AGENTS.md + RAG (vs RAG puro o prompt estático)

Las reglas R1–R8 son cortas (~600 tokens) y siempre relevantes → van en AGENTS.md
(costo fijo, siempre en contexto). El detalle extendido, ejemplos y ADRs (~8,000
tokens) van en RAG (se consultan bajo demanda, ~1,200 tokens por ejecución).

### D5 — Modelo gpt-4o para inferencia

Balance costo/calidad para análisis de código. Alternativa gpt-4o-mini para PRs
pequeños (<5 archivos) si se quiere reducir costo adicional.

---

## Optimización de créditos — junio 2026

### Estimación por ejecución (modelo gpt-4o)

| Concepto | Tokens |
|----------|--------|
| AGENTS.md + system prompt | ~1,200 |
| Diff del PR (3 componentes) | ~800 |
| Chunks RAG recuperados (4 × ~300) | ~1,200 |
| **Total input** | **~3,200** |
| Output (revisión) | ~600 |
| **Total por ejecución** | **~3,800 tokens** |

Costo estimado con gpt-4o (~$0.0025/1K input, ~$0.01/1K output):
**~$0.014 USD por revisión.**

### RAG vs sin RAG

| Escenario | Tokens input | Costo aprox. |
|-----------|-------------|--------------|
| Sin RAG (corpus completo) | ~3,200 + ~8,000 = ~11,200 | ~$0.034 |
| **Con RAG** | **~3,200 + ~1,200 = ~4,400** | **~$0.013** |
| **Ahorro** | | **~62%** |

A medida que el corpus crece (más ADRs, más guías), el ahorro escala. Con un corpus
de 50,000 tokens el ahorro sería ~92% por ejecución.

### Optimizaciones adicionales

- **Prompt caching:** AGENTS.md + system prompt se cachean entre ejecuciones del mismo
  runner → descuento ~50% en tokens de sistema en Copilot Enterprise.
- **Routing por tamaño de PR:** usar gpt-4o-mini para PRs con <5 archivos → ~70% menos
  costo en esos casos con calidad suficiente.
- **Índice incremental:** reconstruir solo los chunks que cambiaron en knowledge/ en
  lugar de reindexar todo el corpus.

---

## Mapeo a Copilot Enterprise (features reales)

| Componente | Feature de Copilot Enterprise |
|-----------|------------------------------|
| `react-reviewer.agent.md` | Custom Agent profile en `.github/agents/` |
| Campo `mcp-servers` en frontmatter | MCP Server integration nativa del agent profile |
| `workflow_dispatch` + input `agent` | GitHub Actions trigger para invocar agentes |
| `runs-on: self-hosted` | Runner group con label en GitHub Enterprise |
| `gh pr comment` | Publicación de resultado como PR review comment |
| `model: gpt-4o` | Model selection por agente (Copilot Enterprise soporta GPT-4o) |

Los agentes en Copilot Enterprise viven en `.github/agents/` del repositorio. El campo
`mcp-servers` del frontmatter es nativo y permite conectar cualquier servidor MCP sin
modificar el código del agente. La facturación es por tokens consumidos por el modelo
declarado en el frontmatter.

---

## Supuestos

1. El runner tiene Python 3.11+, ~500 MB de disco para ChromaDB y acceso a internet
   para descargar `all-MiniLM-L6-v2` la primera vez (luego se cachea localmente).
2. `GITHUB_TOKEN` tiene permisos de escritura en PRs (`pull-requests: write`).
3. El corpus de `knowledge/` cambia con baja frecuencia (el índice no se reconstruye
   en cada ejecución del pipeline).
4. Para la demo se usa Claude Code como CLI agéntico equivalente; en producción se
   usaría Copilot Enterprise CLI con el mismo agent profile.
