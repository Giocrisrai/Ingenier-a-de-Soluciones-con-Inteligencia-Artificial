# Arquitectura del sistema de agentes (RA2)

Plantilla de entregable para **IL2.4**. Documenta *el* sistema que ya construiste
en IL2.1–IL2.3: no un agente genérico. Copia este archivo a tu repo de proyecto
y rellena las secciones en cursiva.

## 1. Decisión de runtime (ADR corto)

**Contexto:** hay que orquestar un LLM, herramientas, memoria y (si aplica) más de un rol.

**Decisión:** el camino actual del curso es **LangGraph**.

| Runtime | Cuándo | Dónde lo viste |
|---|---|---|
| `create_agent` + checkpointer | Un loop ReAct con tools y `thread_id` | IL2.1 `3-langgraph-agent.ipynb`, IL2.2 memoria |
| `StateGraph` a mano | Rutas, supervisor, HITL, tope de iteraciones | IL2.1 grafo wiki/charla, IL2.3 orquestación |
| Supervisor / `Command(goto=...)` / `Send` | Varios especialistas, handoff, fan-out | IL2.3 `4-langgraph-multiagente.ipynb` |
| CrewAI (`groq/` + roles) | Prompts de sistema incompatibles + proceso | IL2.1 `4-crewai-agent.ipynb` |
| Python puro (DAG, STRIPS, negociación) | El algoritmo, sin pagar tokens | IL2.3 scripts sin API |
| `AgentExecutor` | *Leer* código 2023-2025, no empezarlo | IL2.1 `3-langchain-agent.ipynb` (contraste) |

**Justificación de *este* proyecto:** *una frase: por qué no basta un agente, o por qué sí.*

**Alternativas rechazadas:** *CrewAI / clásico / más nodos — y el costo en tokens que mediste.*

## 2. Vista C4 (contexto)

```mermaid
flowchart LR
  usuario[Usuario] --> presentacion[API o notebook]
  presentacion --> grafo[Grafo LangGraph]
  grafo --> llm[Groq ChatGroq]
  grafo --> tools[Herramientas / MCP]
  grafo --> memoria[Checkpointer thread_id]
  grafo --> traces[LangSmith en RA3]
```

Capas (el mismo corte que `1-architecture_example.py`, con LLM de verdad):

| Capa | En el script de IL2.4 | En el proyecto RA2 |
|---|---|---|
| Presentación | `mostrar_respuesta` | notebook, FastAPI, chat |
| Aplicación | `AgenteOrquestador` | `create_agent` o nodo supervisor |
| Dominio | `calculadora` / `buscador` | tools con contrato (`@tool`, MCP) |
| Infraestructura | `RegistroHerramientas` | Groq, checkpointer, vector store |

El orquestador de `1-architecture_example.py` **es un supervisor sin LLM**:
clasifica intención → elige herramienta → ejecuta. En IL2.3 el supervisor
hace lo mismo, pero la clasificación la escribe `ChatGroq`.

## 3. Contratos que hay que escribir

1. **Estado del grafo:** campos (`messages`, `ruta`, …) y quién los muta.
2. **Memoria:** `InMemorySaver` en clase; `thread_id` por conversación. ¿Qué
   ocurre si llega otro hilo? (IL2.2 ya lo demostró.)
3. **Herramientas:** nombre, args, qué *no* aceptan. MCP = el mismo contrato
   fuera del proceso (IL2.2 `3-herramientas-externas.ipynb`).
4. **Tope de iteraciones / reintentos:** Groq responde `400 tool_use_failed` y
   `429`. El patrón está en `2-best_practices.py`.
5. **Tokens por tarea completa:** un agente vs supervisor vs CrewAI. Si el
   equipo no gana en calidad, no se justifica (IL2.1 `5-criterio-frameworks.md`).

## 4. Pipeline RAG (si el sistema recupera documentos)

Si tu grafo consulta documentos propios o fuentes externas, el RAG es un
componente de la arquitectura y se documenta como tal: qué entra, qué se
decide en cada etapa y qué se mide. Si tu proyecto no recupera nada, escribe
"no aplica" y justifica en una línea.

### 4.1 Diagrama del flujo

```mermaid
flowchart LR
  subgraph offline[Ingesta, fuera de línea]
    fuentes[Fuentes internas] --> chunking[Chunking + metadatos]
    chunking --> emb[Embeddings]
    emb --> vec[(Índice vectorial)]
    chunking --> bm25[(Índice BM25)]
  end
  subgraph online[Consulta, en línea]
    q[Pregunta] --> ruta{Enrutador de fuentes}
    ruta --> hib[Recuperación híbrida: BM25 + vectores, fusión RRF]
    vec --> hib
    bm25 --> hib
    ruta -.->|solo si hace falta| ext[Fuente externa: API pública]
    ext --> hib
    hib --> rr[Reranking]
    rr --> ctx[Ensamblado de contexto con presupuesto de tokens]
    ctx --> llm[LLM Groq]
    llm --> ver[Citas y verificación]
    ver --> resp[Respuesta]
  end
  hib -.-> traza[(Trazas)]
  rr -.-> traza
  ctx -.-> traza
  llm -.-> traza
  ver -.-> traza
```

En LangGraph, la parte en línea suele ser un nodo `recuperar` (o una tool) que
alimenta al nodo del LLM; la ingesta queda fuera del grafo, como proceso aparte.

### 4.2 Decisiones que el equipo debe llenar

Una fila por decisión: qué elegiste, por qué y con qué evidencia. "Valor por
defecto de la librería" es una respuesta válida solo si lo dices.

| Decisión | Qué documentar | Se practica en |
|---|---|---|
| Tamaño de chunk y solapamiento | `chunk_size`, `chunk_overlap`, divisor usado y por qué (unidad natural del texto: política, párrafo, página). Si cada documento ya es un fragmento, dilo. | `RA1/IL1.3/4-vector-rag.ipynb` (`RecursiveCharacterTextSplitter`), `RA1/IL1.3/2-text-chunking.py`, `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §1 |
| Modelo de embeddings | Nombre, idioma, dimensión, local o por API, costo. Cambiarlo obliga a reindexar. | `RA1/IL1.3/3-embeddings-simple-rag.ipynb`, `RA1/IL1.3/4-vector-rag.ipynb` |
| Índices | Vectorial (`InMemoryVectorStore` o FAISS) y léxico (BM25); normalización de texto (minúsculas, tildes, stopwords). | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §3 |
| `k` por etapa | Cuántos candidatos trae cada índice, cuántos pasan al reranking y cuántos llegan al prompt. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §4-§6 |
| Fusión y pesos | RRF (constante `k`, 60 es el valor clásico) o ponderación. RRF usa posiciones porque los puntajes de BM25 y coseno no son comparables. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §4 |
| Reranker | Cross-encoder o ninguno; a cuántos candidatos se aplica; costo en latencia. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §5 |
| Presupuesto de contexto y política de recorte | Tope de tokens y de fragmentos, cómo se cuentan (`tiktoken` o aproximación), qué se descarta primero y en qué orden se colocan (mejor fragmento al inicio, segundo al final por el efecto *lost in the middle*). | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §8 |
| Fuentes externas y cuándo se consultan | Qué APIs, regla del enrutador (`interna` / `externa` / `ambas`), timeout, respaldo si falla y cómo se avisa. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §2 y §7 |
| Frescura y reindexación | Cada cuánto cambian las fuentes, qué dispara la reindexación (fecha, hash del documento, cambio de modelo de embeddings), cómo se retira un documento. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §1 (`fecha_consulta`), `RA3/IL3.3/4-red-team-rag-y-agentes.ipynb` A.2 (firma al indexar) |
| Qué se registra en trazas | Pregunta, ruta elegida, ids y puntajes de los fragmentos en cada etapa, tokens del contexto, respuesta y citas. Sin datos personales en claro. | `RA3/IL3.1/2-observability-practice.ipynb`, `RA3/IL3.2/2-traceability-practice.ipynb` |
| Métricas de evaluación y umbral | Qué se mide en recuperación (recall@k, MRR, *context precision*, *context recall*) y en generación (*faithfulness*, *answer relevancy*); umbral de cada una y qué hace fallar la CI. Los umbrales los fija el equipo con su propio dataset; no los copies de otro proyecto. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §6, `RA1/IL1.4/3-evaluacion-rag-deepeval.ipynb` §4-§7 |

### 4.3 Riesgos y mitigaciones

| Riesgo | Cómo se manifiesta | Mitigación | Se practica en |
|---|---|---|---|
| Inyección indirecta en documentos | Un documento (foro, página web, archivo subido) trae órdenes que el modelo obedece. Es el riesgo principal de la fuente externa. | Lista de fuentes permitidas y firma HMAC al indexar; tratar el contexto como datos (*spotlighting*); detector de órdenes; verificar la respuesta contra la política. Ninguna defensa basta sola. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §10, `RA3/IL3.3/4-red-team-rag-y-agentes.ipynb` Parte A |
| Fuga de datos personales | Datos personales indexados que salen en una respuesta, en una traza o en un enlace armado por el modelo. | Excluir o anonimizar antes de indexar; no renderizar enlaces ni imágenes que el modelo construya; enmascarar en trazas; revisar el marco normativo aplicable. | `RA3/IL3.3/3-marco-normativo-y-privacidad.md`, `RA3/IL3.3/4-red-team-rag-y-agentes.ipynb` A.3-A.4 |
| Contexto desactualizado | El índice conserva una política vieja y el modelo la cita con seguridad. | Metadato de fecha en cada fragmento, política de reindexación, mostrar la fecha en la cita y medir *context recall* tras cada cambio de corpus. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §1 y §9, `RA1/IL1.4/3-evaluacion-rag-deepeval.ipynb` |
| Contexto excesivo o mal ordenado | Más fragmentos sin mejorar la respuesta; se agota la cuota de tokens. | Presupuesto de tokens y de fragmentos, con el recorte registrado en trazas. | `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §8 |

### 4.4 ADR de ejemplo: RAG híbrido frente a solo vectores

**Contexto:** el asistente responde sobre políticas internas con siglas y
códigos (`RPO`, `POL-03`, `CSIRT`) y con preguntas parafraseadas ("clave" por
*contraseña*). Se compararon tres recuperadores sobre las mismas preguntas
con respuesta esperada conocida.

**Decisión:** BM25 + búsqueda vectorial, fusionados con RRF y con un
reranking de los mejores candidatos, en lugar de solo vectores.

**Consecuencias:**

- Las siglas y códigos exactos los cubre BM25, donde un embedding puede
  diluirlos; las paráfrasis las cubre el índice vectorial.
- Hay dos índices que mantener y reindexar, y una etapa más de latencia
  (el reranking).
- La decisión se sostiene con la tabla de recall@k y MRR del equipo, no con
  una cifra ajena. El notebook de referencia usa 8 preguntas: sirve para ver
  tendencias, no para concluir con rigor estadístico. Si tu corpus no tiene
  siglas ni códigos, solo vectores puede bastar y el ADR cambia.
- Reabrir el ADR si cambia el corpus, el modelo de embeddings o los
  resultados de la evaluación.

Práctica: `RA1/IL1.3/5-rag-hibrido-externo.ipynb` §3-§6 produce la
comparación; copia tu propia tabla en este ADR.

## 5. Checklist del entregable

- [ ] Diagrama del grafo (nodos y aristas; `mostrar_grafo` basta, no hace falta `grandalf`)
- [ ] ADR de runtime (tabla de arriba, rellenada)
- [ ] Lista de tools con ejemplos de entrada válida e inválida
- [ ] Cómo se identifica un hilo (`thread_id`) y cómo se olvida
- [ ] Medición: llamadas LLM, tokens, segundos, en *una* consulta representativa
- [ ] README de setup: `GROQ_API_KEY`, `GROQ_MODEL`, `uv sync`
- [ ] Qué observa RA3: la misma traza LangSmith de este grafo
- [ ] Si hay RAG: sección 4 completa (diagrama, tabla de decisiones, riesgos, ADR) y evaluación con umbral

## 6. Qué *no* documentar como si fuera el default

- `create_react_agent` de LangGraph (deprecado → `langchain.agents.create_agent`)
- `AgentExecutor` como arquitectura de proyecto nuevo
- Swarm de OpenAI como runtime vigente (el patrón handoff vive en LangGraph)
- Un “equipo de 5 agentes” sin medición de tokens
