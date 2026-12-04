# Mapa del curso: experiencias, indicadores, material y semanas

Este mapa cruza cada **experiencia de aprendizaje (EA)** con los **indicadores de logro (IL)**
del programa de la asignatura, el material de este repositorio y la semana en que se trabaja.
Sirve para encontrar rápido "qué abro esta semana" y para citar el código correcto en clase.

No contiene enunciados, pautas ni ponderaciones de evaluaciones: esas viven en el AVA.

## 1. Ojo con la numeración: IL del programa ≠ carpeta del repositorio

En **RA1** el programa y el repositorio numeran distinto. El repositorio ordena las
carpetas por tema (API → prompting → RAG → evaluación); el programa ordena los indicadores
por competencia (prompts → RAG → arquitectura → justificación).

**Las carpetas no se renombran**: hay enlaces a Colab, forks de estudiantes y material de
clase que apuntan a esas rutas. Usa esta tabla de equivalencias:

| IL del programa (RA1) | Qué evalúa | Carpeta del repositorio |
|---|---|---|
| IL1.1 | Formular prompts ajustados al requerimiento del caso | `RA1/IL1.2/` (prompting) · apoyo en `RA1/IL1.1/` (API, streaming, memoria) |
| IL1.2 | Flujos RAG que combinan fuentes internas y externas | `RA1/IL1.3/` (RAG) |
| IL1.3 | Arquitecturas LLM + recuperación + control de contexto | `RA1/IL1.3/` · `RA1/IL1.4/` · plantilla C4/ADR de `RA2/IL2.4/0-arquitectura-ra2.md` |
| IL1.4 | Justificar decisiones de diseño (requerimientos, trazabilidad de datos, límites del modelo) | `RA1/IL1.4/` (evaluación) |

En **RA2 y RA3** la numeración coincide: IL2.1 = `RA2/IL2.1/`, …, IL3.4 = `RA3/IL3.4/`.
`RA3/IL3.5/` (ciberseguridad y despliegue en AWS) es material **extra** del repositorio: no
tiene indicador propio en el programa y se usa como base para el proyecto final.

Cuando cites un código en clase, di de cuál hablas: "IL1.2 del programa (RAG), carpeta
`RA1/IL1.3`".

## 2. Mapa por semana

| Sem. | EA | Actividad | IL (programa) | Material del repositorio |
|---|---|---|---|---|
| 1-2 | EA1 | Fundamentos de LLM y conexión por API | IL1.1 | `RA1/IL1.1/1-groq_model_api.ipynb`, `2-langchain_model_api.ipynb`, `3-langchain_streaming.ipynb`, `4-langchain_memory.ipynb`, `practica_1.ipynb` |
| 3 | EA1 | Técnicas de prompt engineering | IL1.1 | `RA1/IL1.2/1-zero-shot-prompting.ipynb` … `5-prompt-optimization.ipynb`, `prompting.md` |
| 4-5 | EA1 | RAG, evaluación y optimización | IL1.2, IL1.3, IL1.4 | `RA1/IL1.3/1-basic-rag.ipynb` … `4-vector-rag.ipynb`; `RA1/IL1.4/1-evaluation-metrics.ipynb`, `2-langsmith-evaluation.ipynb` |
| 6 | EA1 | Evaluación parcial 1 | IL1.1-IL1.4 | — |
| 7-8 | EA2 | Arquitectura y frameworks de agentes | IL2.1 | `RA2/IL2.1/1-agent-fundamentals.ipynb` … `4-crewai-agent.ipynb`, `5-criterio-frameworks.md` |
| 9 | EA2 | Memoria e integración de herramientas | IL2.2 | `RA2/IL2.2/1-memory-agent.ipynb`, `2-memory-agent-advanced.ipynb`, `3-herramientas-externas.ipynb` |
| 10-11 | EA2 | Planificación y orquestación; documentación | IL2.3, IL2.4 | `RA2/IL2.3/` (empezar por `0-guia-pedagogica.md` y `4-langgraph-multiagente.ipynb`), `RA2/IL2.4/0-arquitectura-ra2.md` |
| 12 | EA2 | Evaluación parcial 2 | IL2.1-IL2.4 | — |
| 13-14 | EA3 | Observabilidad y métricas de rendimiento | IL3.1 | `RA3/0-puente-ra2.md`, `RA3/IL3.1/1-observability_tools.py`, `2-observability-practice.ipynb`, `3-observar-grafo.py` |
| 15 | EA3 | Trazabilidad y procesamiento de logs | IL3.2 | `RA3/IL3.2/1-traceability_analysis.py`, `2-traceability-practice.ipynb` |
| 16 | EA3 | Seguridad, ética y escalabilidad | IL3.3, IL3.4 | `RA3/IL3.3/`, `RA3/IL3.4/`, `RA3/IL3.5/` (extra) |
| 17 | EA3 | Evaluación parcial 3 | IL3.1-IL3.4 | — |
| 18 | Cierre | Evaluación final transversal | todos | `deploy/` como referencia de solución completa |

## 3. Rutas antiguas que aún circulan

Parte del material de clase heredado cita rutas del repositorio original (anterior al cambio a
Groq). Equivalencias:

| Ruta o nombre antiguo | Dónde está hoy |
|---|---|
| `1-github_model_api.ipynb`, variable `GITHUB_*` | `RA1/IL1.1/1-groq_model_api.ipynb`, variable `GROQ_API_KEY` |
| `RA1/IL1.1/3-chain-of-thought.ipynb`, `RA1/IL1.1/4-advanced-techniques.ipynb` | `RA1/IL1.2/3-chain-of-thought.ipynb`, `RA1/IL1.2/4-advanced-techniques.ipynb` |
| `RA1/IL1.1/4-vector-rag.ipynb`, `3-embeddings-simplerag.ipynb` | `RA1/IL1.3/4-vector-rag.ipynb`, `RA1/IL1.3/3-embeddings-simple-rag.ipynb` |
| `RA2/IL2.3/2-crewai-multiagent-orchestration.ipynb` | `RA2/IL2.3/2-crewai_orchestration.py` y `RA2/IL2.1/4-crewai-agent.ipynb` |
| `ConversationBufferMemory`, `ConversationChain` | No existen en LangChain 1.x: `InMemorySaver` + `thread_id` en `RA2/IL2.2/1-memory-agent.ipynb` |
