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
| 4-5 | EA1 | RAG, evaluación y optimización | IL1.2, IL1.3, IL1.4 | `RA1/IL1.3/1-basic-rag.ipynb` … `4-vector-rag.ipynb`, **`5-rag-hibrido-externo.ipynb`** (fuente interna + externa, BM25 + vectores + rerank); `RA1/IL1.4/1-evaluation-metrics.ipynb`, `2-langsmith-evaluation.ipynb`, **`3-evaluacion-rag-deepeval.ipynb`** |
| 6 | EA1 | Evaluación parcial 1 | IL1.1-IL1.4 | — |
| 7-8 | EA2 | Arquitectura y frameworks de agentes | IL2.1 | `RA2/IL2.1/1-agent-fundamentals.ipynb` … `4-crewai-agent.ipynb`, `5-criterio-frameworks.md` |
| 9 | EA2 | Memoria e integración de herramientas | IL2.2 | `RA2/IL2.2/1-memory-agent.ipynb`, `2-memory-agent-advanced.ipynb`, `3-herramientas-externas.ipynb`, **`4-memoria-largo-plazo.ipynb`**, **`5-mcp-real.ipynb`** + `mcp_servidor_inventario.py` |
| 10-11 | EA2 | Planificación y orquestación; documentación | IL2.3, IL2.4 | `RA2/IL2.3/` (empezar por `0-guia-pedagogica.md` y `4-langgraph-multiagente.ipynb`), `RA2/IL2.4/0-arquitectura-ra2.md` |
| 12 | EA2 | Evaluación parcial 2 | IL2.1-IL2.4 | — |
| 13-14 | EA3 | Observabilidad y métricas de rendimiento | IL3.1 | `RA3/0-puente-ra2.md`, `RA3/IL3.1/1-observability_tools.py`, `2-observability-practice.ipynb`, `3-observar-grafo.py`, **`4-metricas-precision-consistencia.ipynb`**, **`5-opentelemetry-genai.py`**, **`6-dashboard-streamlit.py`** |
| 15 | EA3 | Trazabilidad y procesamiento de logs | IL3.2 | `RA3/IL3.2/1-traceability_analysis.py`, `2-traceability-practice.ipynb`, **`3-analisis-logs-pandas.ipynb`** |
| 16 | EA3 | Seguridad, ética y escalabilidad | IL3.3, IL3.4 | `RA3/IL3.3/` (incluye **`3-marco-normativo-y-privacidad.md`** y **`4-red-team-rag-y-agentes.ipynb`**), `RA3/IL3.4/`, [`docs/plantilla_informe_mejoras.md`](plantilla_informe_mejoras.md), `RA3/IL3.5/` (extra) |
| 17 | EA3 | Evaluación parcial 3 | IL3.1-IL3.4 | — |
| 18 | Cierre | Evaluación final transversal | todos | `deploy/` como referencia de solución completa |

En **negrita**, el material agregado para 2027-1. Todo lo nuevo corre sin `GROQ_API_KEY`
en modo simulado (así lo prueba la CI); con clave usa Groq de verdad.

## 3. Cobertura de los indicadores

| IL (programa) | Cobertura | Lo que la completa en 2027-1 |
|---|---|---|
| IL1.1 prompts | completa | — (salida estructurada con Pydantic aparece en los jueces de IL1.4/IL3.1 y en el enrutador de IL1.3) |
| IL1.2 RAG interno + externo | completa | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` |
| IL1.3 arquitectura y control de contexto | completa | control de contexto en `5-rag-hibrido-externo.ipynb`; sección 4 "Pipeline RAG" de `RA2/IL2.4/0-arquitectura-ra2.md` (diagrama, decisiones, riesgos, ADR) |
| IL1.4 justificación y limitaciones | completa | `RA1/IL1.4/3-evaluacion-rag-deepeval.ipynb` (métricas RAG, juez LLM, umbrales) |
| IL2.1 agentes con herramientas | completa | — |
| IL2.2 memoria y recuperación | completa | `RA2/IL2.2/4-memoria-largo-plazo.ipynb`, `5-mcp-real.ipynb` |
| IL2.3 planificación | completa | — |
| IL2.4 documentación | completa | — |
| IL3.1 métricas (precisión, latencia, consistencia) | completa | `4-metricas-precision-consistencia.ipynb`, `5-opentelemetry-genai.py`, `6-dashboard-streamlit.py` |
| IL3.2 análisis de logs y trazas | completa | `RA3/IL3.2/3-analisis-logs-pandas.ipynb` |
| IL3.3 seguridad, ética, normativa, privacidad | completa | `RA3/IL3.3/3-marco-normativo-y-privacidad.md`, `4-red-team-rag-y-agentes.ipynb` |
| IL3.4 mejoras con evidencia | completa | variantes base/mejorada + pestaña "Antes / después" del dashboard + `docs/plantilla_informe_mejoras.md` |

## 4. Rutas antiguas que aún circulan

Parte del material de clase heredado cita rutas del repositorio original (anterior al cambio a
Groq). Equivalencias:

| Ruta o nombre antiguo | Dónde está hoy |
|---|---|
| `1-github_model_api.ipynb`, variable `GITHUB_*` | `RA1/IL1.1/1-groq_model_api.ipynb`, variable `GROQ_API_KEY` |
| `RA1/IL1.1/3-chain-of-thought.ipynb`, `RA1/IL1.1/4-advanced-techniques.ipynb` | `RA1/IL1.2/3-chain-of-thought.ipynb`, `RA1/IL1.2/4-advanced-techniques.ipynb` |
| `RA1/IL1.1/4-vector-rag.ipynb`, `3-embeddings-simplerag.ipynb` | `RA1/IL1.3/4-vector-rag.ipynb`, `RA1/IL1.3/3-embeddings-simple-rag.ipynb` |
| `RA2/IL2.3/2-crewai-multiagent-orchestration.ipynb` | `RA2/IL2.3/2-crewai_orchestration.py` y `RA2/IL2.1/4-crewai-agent.ipynb` |
| `ConversationBufferMemory`, `ConversationChain` | No existen en LangChain 1.x: `InMemorySaver` + `thread_id` en `RA2/IL2.2/1-memory-agent.ipynb` |
