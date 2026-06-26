# react-reviewer — Agente de revisión de PRs React

Agente de revisión automática de Pull Requests para el frontend React del cliente.
Revisa contra las convenciones R1–R8 y publica el resultado como comentario en el PR.

## Arquitectura rápida

```
PR → workflow_dispatch → self-hosted runner
                              │
                    ┌─────────┴──────────┐
                    │                    │
              MCP RAG Server        Copilot Agent
              (ChromaDB local)    (react-reviewer)
              sentence-transformers      │
                    │                    │
                    └─────────┬──────────┘
                              │
                        gh pr comment
```

## Requisitos del runner

- Python 3.11+
- ~500 MB disco (ChromaDB + modelo de embeddings)
- Label `self-hosted` registrado en el repo

## Setup

```bash
# 1. Instalar dependencias
pip install -r mcp/requirements.txt

# 2. Construir índice RAG (una sola vez)
python mcp/index_knowledge.py

# 3. Registrar el runner (ver docs de GitHub sobre self-hosted runners)
```

## Correr el pipeline

Desde la UI de GitHub Actions → `PR Review — react-reviewer` → Run workflow:

| Input | Descripción | Default |
|-------|-------------|---------|
| `prompt` | Instrucción adicional al agente | "Revisa el PR contra las convenciones React (R1–R8)." |
| `agent` | Nombre del agente | `react-reviewer` |
| `pr_number` | Número del PR a revisar | (requerido) |

## Estructura

```
.github/
├── agents/react-reviewer.agent.md   # perfil del agente
└── workflows/review.yml             # pipeline CI
mcp/
├── server.py                        # MCP RAG server
├── index_knowledge.py               # indexador de knowledge/
├── requirements.txt
└── README.md
sandbox/                             # app React del cliente
AGENTS.md                            # reglas R1–R8 siempre en contexto
ADR.md                               # decisiones de arquitectura y costos
```

## Video demo

[Ver demo en Google Drive](https://drive.google.com/file/d/1SYNwaAdoJ4Uk09ZmZl1YJ4xA2czYPYiR/view?usp=sharing)

## Supuestos

Ver sección de supuestos en `ADR.md`.
