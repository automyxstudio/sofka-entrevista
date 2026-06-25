# AGENTS.md — Reglas estables del agente react-reviewer

Este archivo contiene las reglas R1–R8 en formato compacto. Siempre están en el
contexto del agente sin necesidad de consultarlas al RAG — el RAG se usa para el
detalle extendido, los ejemplos y los ADRs de respaldo.

## Convenciones React — checklist obligatorio

| ID | Regla | Verifica |
|----|-------|---------|
| R1 | Un componente por archivo, PascalCase, en `.tsx` | Múltiples exports de componentes en un archivo |
| R2 | TypeScript estricto: prohibido `any` en tipos y props | `any` en `useState<any>`, parámetros, retornos |
| R3 | Rules of Hooks: hooks solo en nivel superior del componente | `useEffect`/`useState` dentro de `if`, `for`, funciones anidadas |
| R4 | Sin estilos inline (`style={{}}`). Usar CSS Modules | Atributo `style={{...}}` en JSX |
| R5 | Llamadas de red solo en `src/services/` | `fetch`/`axios` directo en componente o `useEffect` del componente |
| R6 | `<img>` con `alt`; botón solo-ícono con `aria-label` | `<img>` sin alt, `<button>` con solo ícono sin aria-label |
| R7 | Sin `console.log` ni `console.debug` | Cualquier `console.*` en archivos `.tsx`/`.ts` de la app |
| R8 | Todo componente nuevo entrega su `*.test.tsx` | Archivo `.tsx` nuevo sin su test correspondiente |

## Por qué esto resuelve el "problema de memoria" del cliente

El cliente describía que "el agente tiene que volver a leer todo cada vez" y atribuía
el problema a los runners efímeros de GitHub. El diagnóstico es incorrecto: los LLMs
no tienen estado entre ejecuciones independientemente del runner — no "aprenden" entre
llamadas.

El problema real era otro: **sin RAG, toda la base de conocimiento se metía entera en
el prompt en cada llamada** (~8,000 tokens), lo cual es costoso e ineficiente.

Esta arquitectura lo resuelve en dos capas:

1. **AGENTS.md (este archivo):** las reglas cortas R1–R8 están siempre en contexto
   con costo fijo y mínimo. No requieren recuperación.

2. **RAG vía MCP:** el detalle extendido (razonamiento detrás de cada regla, ejemplos,
   ADRs de respaldo) vive indexado en ChromaDB en el runner. El agente recupera solo
   los chunks relevantes para el archivo que está evaluando — típicamente 3–5 chunks
   (~1,200 tokens) en lugar de los ~8,000 del corpus completo.

El índice ChromaDB persiste en disco entre ejecuciones. El runner puede ser efímero o
persistente — no importa, porque el conocimiento está en el índice, no en la memoria
del proceso del agente.
