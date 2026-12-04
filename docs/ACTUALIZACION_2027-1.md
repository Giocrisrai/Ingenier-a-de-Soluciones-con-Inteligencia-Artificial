# Actualización 2027-1: inventario de obsolescencia y propuestas

Revisión hecha el **3 de diciembre de 2026** sobre la rama `actualizacion-2027-1`. Cada
versión y cada deprecación de este documento se comprobó contra PyPI, los changelogs, el
código fuente instalado o la documentación oficial. La fuente va en cada fila. Si algo no se
pudo confirmar, se dice.

Estados usados en el documento:

| Estado | Significado |
|---|---|
| **retirado** | Ya no funciona o ya no existe. |
| **deprecado** | Funciona hoy, pero el autor pide dejar de usarlo. |
| **sunset** | El paquete entero dejó de mantenerse. |
| **vigente** | Al día. No requiere acción. |

## 1. Inventario

### 1.1 Librerías y APIs de Python

| Qué | Dónde (antes del cambio) | Estado | Reemplazo | Acción | Fuente |
|---|---|---|---|---|---|
| `langchain-community` (`from langchain_community.vectorstores import FAISS`) | `RA1/IL1.3/4-vector-rag.ipynb` celda 2; `pyproject.toml:22`; `requirements.txt:12`; `scripts/verify_env.py:29` | **sunset** desde el 22 de mayo de 2026. La salida guardada del notebook ya mostraba el `DeprecationWarning`. | `langchain_core.vectorstores.InMemoryVectorStore`, más una celda con `faiss` puro (`IndexFlatIP`) para mostrar el índice por dentro. | **Aplicado** (commits `0139ce1` y `8fbb514`). El paquete salió del lock. | [langchain-community#674](https://github.com/langchain-ai/langchain-community/issues/674) |
| `RetrievalQA.from_chain_type` | `RA1/IL1.3/4-vector-rag.ipynb` celdas 2, 10 y 12 | **deprecado**. En LangChain 1.x vive en `langchain_classic`. | Cadena LCEL `{context, question} \| prompt \| llm \| StrOutputParser()`. | **Aplicado** (`0139ce1`) | [Migración a LangChain v1](https://docs.langchain.com/oss/python/migrate/langchain-v1) |
| `from langsmith.evaluation import evaluate` | `RA1/IL1.4/2-langsmith-evaluation.ipynb` celda 19 | **deprecado** desde langsmith 0.5 ("Use client.evaluate() instead") | `client.evaluate(...)` | **Aplicado** (`a23c9a9`) | [langsmith/evaluation/\_\_init\_\_.py](https://raw.githubusercontent.com/langchain-ai/langsmith-sdk/main/python/langsmith/evaluation/__init__.py) · [Evaluate an LLM app](https://docs.langchain.com/langsmith/evaluate-llm-application) |
| `max_tokens=` en `chat.completions.create` (SDK crudo) | 34 llamadas en 14 archivos: notebooks de IL1.1, IL1.2, IL1.3, IL1.4, IL2.1 e IL3.1–3.4; `RA1/IL1.4/1-evaluation-rag.py`; `deploy/backend/agent.py:69`; `scripts/verify_groq.py` | **deprecado**. El SDK `groq` 1.7.0 dice "Deprecated in favor of `max_completion_tokens`", y el SDK de OpenAI dice lo mismo. | `max_completion_tokens=` | **Aplicado** (`a23c9a9`). Solo se tocaron las llamadas a `*.completions.create(`. `ChatGroq(max_tokens=…)` y `crewai.LLM(max_tokens=…)` se dejaron igual: en esas clases ese es el nombre vigente del campo. | Docstring de `groq/resources/chat/completions.py` (groq 1.7.0, en el `.venv`) · [groq-python](https://github.com/groq/groq-python) |
| `from langchain.prompts import PromptTemplate`, `from langchain.evaluation import load_evaluator` | `RA1/IL1.2/README.md:134-135` | **retirado**. Esos módulos no existen en `langchain` 1.x. | `langchain_core.prompts`; para evaluar, `langsmith.Client` / `openevals` | **Aplicado** (`a23c9a9`) | [Migración a LangChain v1](https://docs.langchain.com/oss/python/migrate/langchain-v1) |
| `st.button(..., use_container_width=True)` | `RA1/IL1.3/2-text-chunking.py:104` | **deprecado**. Streamlit 1.68 avisa que "will be removed in a future release". | `width="stretch"` | **Aplicado** (`a23c9a9`) | Docstring de `streamlit/elements/widgets/button.py` (1.68.0) · [Best practices](https://docs.streamlit.io/develop/concepts/design/best-practices) |
| Pisos de versión antiguos (`groq>=0.11`, `langgraph>=0.3`, `langchain-groq>=0.2`, `langsmith>=0.3`, `streamlit>=1.30`, …) | `pyproject.toml`, `requirements.txt` | Pisos engañosos. Con `pip install -r requirements.txt` se podían resolver versiones sin `create_agent` ni `InMemorySaver`. | Pisos alineados con lo que el código usa (`langgraph>=1`, `langchain-groq>=1`, `langsmith>=0.5`, `groq>=1`, `openai>=2`, `streamlit>=1.60`). `langchain-core` pasa a dependencia directa. | **Aplicado** (`8fbb514`) | PyPI |
| Lock con versiones de mediados de 2026 | `uv.lock` | Desactualizado | `uv lock --upgrade`: groq 0.37.1→1.7.0, langchain 1.4.3→1.5.2, langchain-core 1.6.6→1.9.0, langchain-classic 1.0.8→1.1.0, langgraph 1.2.12→1.2.25, langsmith 0.14.1→0.16.7, crewai 1.15.23→1.15.48, litellm 1.103→1.105.3, streamlit 1.64→1.68, fastapi 0.142→0.165.1, transformers 5.17→5.24.1, torch 2.14→2.15 | **Aplicado** (`8fbb514`) | PyPI (fecha de consulta: 3 dic 2026) |
| `openai` 2.x (la última versión es 3.63.0) | `uv.lock` | **Vigente pero bloqueado**. `crewai` 1.15.48 exige `openai>=2.30,<3`. | Ninguno por ahora. La 3.0 solo cambia el cliente HTTP por defecto (HTTPX2), no `chat.completions`. | Sin acción. El backend de `deploy/` no usa lock y ya instala openai 3.63; se probó en Docker (ver §3). | [CHANGELOG openai-python](https://raw.githubusercontent.com/openai/openai-python/main/CHANGELOG.md) · [crewai 1.15.48 en PyPI](https://pypi.org/pypi/crewai/1.15.48/json) |
| `mcp` 1.30 (la última es 2.3.0, que implementa la especificación 2026-07-28) | `uv.lock` (desde 2027-1 también dependencia directa, por `RA2/IL2.2/5-mcp-real.ipynb`) | **Bloqueado** por `crewai` (`mcp>=1.30,<2`) | `mcp>=2` cuando CrewAI lo permita | Sin acción: CrewAI se queda en el lock (§5). | [mcp en PyPI](https://pypi.org/project/mcp/) · [Versionado MCP](https://modelcontextprotocol.io/specification/versioning) |
| OpenAI Swarm (`git+https://github.com/openai/swarm`) | `RA2/IL2.3/Swarm_101.ipynb` (retirado) | **Reemplazado** según su propio README: "Swarm is now replaced by the OpenAI Agents SDK". No está en PyPI. | `openai-agents` 0.26.2 (handoffs; acepta proveedores compatibles vía `OpenAIChatCompletionsModel`), o el *handoff* de LangGraph que ya está en `4-langgraph-multiagente.ipynb` | **Retirado** en 2027-1 (§5). El *handoff* se enseña con LangGraph. | [openai/swarm](https://github.com/openai/swarm) · [Agents SDK: modelos](https://openai.github.io/openai-agents-python/models/) |
| `langchain_classic` (`AgentExecutor`, `create_openai_tools_agent`, `create_react_agent` por prompt) | `RA2/IL2.1/3-langchain-agent.ipynb`; `RA2/IL2.3/1-basic_planning.py:14`; `1-langchain_planning.py:11`; `2-hierarchical-planning.py:25` | **Vigente como legado**. `langchain-classic` 1.1.0 salió el 23 de noviembre de 2026 y no tiene fecha de fin. Su README recomienda usar `langchain`. | — | Sin acción. El curso ya lo usa solo como contraste, y lo dice. | [langchain-classic en PyPI](https://pypi.org/pypi/langchain-classic/json) |
| `langgraph.prebuilt.create_react_agent` | No se usa. Solo se menciona como deprecado en IL2.1. | **deprecado** (`LangGraphDeprecatedSinceV10`) | `langchain.agents.create_agent` | Ya estaba resuelto | Código de langgraph |
| `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | `RA1/IL1.4/2-langsmith-evaluation.ipynb` celda 6 | **Legado**. El SDK lee primero `LANGSMITH_*`. | `LANGSMITH_*` | Sin acción. Ya se usa `LANGSMITH_*` y lo otro es un puente de compatibilidad explicado en el notebook. | [langsmith/utils.py](https://raw.githubusercontent.com/langchain-ai/langsmith-sdk/main/python/langsmith/utils.py) |
| Enlace a la documentación de OpenTelemetry Python | `RA3/IL3.1/README.md:69` (`/docs/instrumentation/python/`) | La URL redirige con un 301 | `/docs/languages/python/` | **Aplicado** (commit de documentación) | `curl -I` |

### 1.2 Modelos (Groq)

| Qué | Estado | Fuente |
|---|---|---|
| `openai/gpt-oss-120b` y `openai/gpt-oss-20b` (`GROQ_MODEL`, `GROQ_MODEL_FAST`, `GROQ_MODEL_TOOLS`) | **Vigentes**, en producción y sin fecha de retiro | [Groq Models](https://console.groq.com/docs/models) · [Deprecations](https://console.groq.com/docs/deprecations) |
| `llama-3.3-70b-versatile` y `llama-3.1-8b-instant` | **Retirados** el 16 de agosto de 2026. El repositorio ya migró y no quedan referencias en el código. Ojo: la página de modelos todavía los lista como "Enterprise", lo que contradice la de deprecaciones. | Ídem |
| `meta-llama/llama-guard-4-12b` | **Retirado** el 5 de marzo de 2026. El curso no lo usa. El reemplazo de Groq es `openai/gpt-oss-safeguard-20b`, que está en preview. | [Deprecations](https://console.groq.com/docs/deprecations) |
| `mistral-small-latest` (plan B en `GUIA_DEL_ESTUDIANTE.md:133`) | **Sin acceso en la capa gratuita** (verificado el 4-dic-2026: límite de 0 peticiones/min, siempre `429`). | `ministral-8b-latest` (2 peticiones/min, con herramientas). **Aplicado** en la guía, `deploy/.env.example` y el README de IL2.1; se agregó `langchain-openai`, que el plan B usaba y no estaba en el lock. |
| Cuota gratuita de Groq **por modelo** (200K tokens/día cada gpt-oss): una pasada del curso la agota | **Aplicado** (4-dic-2026): rotación explícita en cada notebook y script. LangChain: `modelos_gratuitos()` + `with_fallbacks` (solo ante `429`); `create_agent`: `ModelFallbackMiddleware`; SDK crudo: `completar()`; CrewAI: `fallbacks` de LiteLLM; `deploy/backend`: lista de candidatos. Orden: gpt-oss-120b/20b → `ministral-14b/8b/3b` si hay `MISTRAL_API_KEY` (2 peticiones/min, 40K tokens/min). Sin respaldo a propósito: los archivos que miden un modelo concreto (`scripts/medir_tool_calling.py`, `scripts/verify_groq.py`, `RA3/IL3.1/4-metricas-precision-consistencia.ipynb`, comparaciones de modelos). Explicado como decisión de arquitectura en `RA3/IL3.4/2-scalability-practice.ipynb`; test estático en `tests/test_respaldo_modelos.py`. | `GUIA_DEL_ESTUDIANTE.md` §4.b |
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (embeddings locales) | Vigente en Hugging Face. No se re-descargó en esta revisión. | — |

### 1.3 Infraestructura

| Qué | Dónde | Estado | Reemplazo | Acción | Fuente |
|---|---|---|---|---|---|
| `astral-sh/setup-uv@v7` | `.github/workflows/ci.yml:13`, `deploy-ci.yml:42` | **Desactualizado**: tres versiones mayores atrás. Desde v8.0.0 ya no se publican tags móviles (`@v8`, `@v10`), así que no basta con cambiar el número. | `astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951  # v10.4.2`, fijado por SHA. El runtime es `node24`. | **Aplicado** (commit de infraestructura) | [setup-uv v8.0.0](https://github.com/astral-sh/setup-uv/releases/tag/v8.0.0) · [v10.0.0](https://github.com/astral-sh/setup-uv/releases/tag/v10.0.0) |
| `actions/checkout@v7`, `docker/setup-buildx-action@v4`, `docker/build-push-action@v7`, `github/codeql-action/upload-sarif@v4`, `actions/dependency-review-action@v5` | workflows | **Vigentes** (son las últimas versiones mayores) | — | Sin acción | GitHub Releases API |
| `aquasecurity/trivy-action@ed142fd…  # v0.36.0` | `deploy-ci.yml` | **Vigente** y bien fijado por SHA. Se comprobó que es el commit del tag v0.36.0, publicado después del incidente de cadena de suministro de marzo de 2026 (CVE-2026-33634). | — | Sin acción | [GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) |
| Node 20 en runners de Actions | — | **Retirado** desde septiembre de 2026 | Node 24. Todas las actions del repositorio ya lo usan. | Sin acción | [GitHub changelog](https://github.blog/changelog/2026-09-24-node-20-is-no-longer-available-in-github-actions/) |
| `python:3.11-slim-bookworm` | `Dockerfile:4`, `deploy/backend/Dockerfile:2`, `deploy/frontend/Dockerfile:2` | Python 3.11 tiene fin de vida en oct-2027. Debian 12 *bookworm* salió del soporte de seguridad regular el 12 de julio de 2026 y hoy está en LTS. Además no coincidía con la versión del curso (`.python-version` = 3.13). | `python:3.13-slim-trixie` | **Aplicado** (commit de infraestructura) | [Python versions](https://devguide.python.org/versions/) · [Debian releases](https://wiki.debian.org/DebianReleases) |
| `COPY --from=ghcr.io/astral-sh/uv:latest` | `Dockerfile:6` | No reproducible. La guía de uv pide fijar la versión. | `ghcr.io/astral-sh/uv:0.13.12` | **Aplicado** | [uv en Docker](https://docs.astral.sh/uv/guides/integration/docker/) |
| Python 3.13 del curso (`.python-version`) | raíz | **Vigente**, con fin de vida en oct-2029. 3.14 y 3.15 ya son estables, pero **CrewAI exige `<3.14`**, así que no se puede subir. | — | Sin acción | [crewai en PyPI](https://pypi.org/pypi/crewai/json) |
| `caddy:2-alpine` | `deploy/docker-compose.prod.yml:37` | **Vigente** (2.11.9) | — | Sin acción | [Docker Hub caddy](https://hub.docker.com/_/caddy) |

## 2. Cambios aplicados (rama `actualizacion-2027-1`, sin push)

```
0139ce1 IL1.3: el RAG vectorial deja langchain-community y RetrievalQA
8fbb514 Actualiza dependencias a diciembre de 2026 y quita langchain-community
a23c9a9 Reemplaza parámetros e imports deprecados en los SDKs
f0fbae5 IL2.2: MCP ya no es "estándar emergente"
843bbbc e2e: no falla al guardar el resumen si solo se corrieron scripts
(+ infraestructura: setup-uv por SHA, imágenes 3.13-slim-trixie, uv fijado)
(+ este documento, CLAUDE.md/GEMINI.md con los patrones nuevos y el enlace de OTel)
```

**Hay que re-ejecutar con `GROQ_API_KEY`**: `RA1/IL1.3/4-vector-rag.ipynb`. Sus celdas
cambiadas quedaron sin salida, porque guardar respuestas de la cadena anterior junto al
código nuevo habría sido engañoso. Los demás notebooks solo cambiaron el nombre de un
parámetro, así que sus salidas siguen siendo válidas.

## 3. Verificación (resultados reales, 3 dic 2026)

| Qué | Resultado |
|---|---|
| `uv sync --frozen` + `scripts/verify_env.py` | OK: todos los imports del curso |
| `scripts/validate_repo.py` | OK en las 5 validaciones: nbformat, salidas sin errores ni claves, sin GitHub Models, requirements alineado y `.py` que compilan |
| `pytest tests/` | **83 passed**, igual que la línea base |
| Imports de IA de todos los notebooks y `.py` (43 líneas distintas) ejecutados con `-W always` | Sin `DeprecationWarning` |
| `4-vector-rag.ipynb` con LLM y embeddings falsos (sin red ni claves) | OK: 7 chunks; la cadena LCEL se invoca 2 veces con el contexto recuperado dentro del prompt; el índice FAISS tiene 7 vectores de dimensión 384 |
| SDK `groq` 1.7 y `openai` 2.54 con transporte HTTP simulado | Ambos envían `max_completion_tokens` en el cuerpo de la petición |
| Runner e2e (`scripts/e2e.py`) sobre los 28 `.py` del curso, sin clave | 19/28 OK. Los 9 que fallan son los que necesitan `GROQ_API_KEY` y fallan con el mensaje de "falta clave" (es lo esperado). Las dos apps Streamlit renderizan con `AppTest`. Los notebooks no se ejecutaron porque todos llaman a Groq. |
| Stack de `deploy/` en Docker (prueba de humo idéntica a `deploy-ci.yml`, con puertos 18080/18443 porque el 443 local estaba ocupado) | OK: `/api/health` en modo demo; `/chat` responde; el guardrail bloquea la inyección; el rol `system` en el historial da 422; el backend no está expuesto al host; frontend con HTTP 200. Dentro del contenedor: Python 3.13.18, Debian 13.8, uid 10001, fastapi 0.165.1, openai 3.63.0, streamlit 1.68.0. |
| Imagen Jupyter raíz (`Dockerfile`) | OK: compila con `uv sync --frozen` en Python 3.13.18 y Debian 13.8 (langchain-core 1.9.0, groq 1.7.0), y `verify_env.py` pasa dentro del contenedor |
| `ruff` 0.17.6 (reglas F401/F811/F841/E9) | 49 hallazgos antes y 49 después. Ninguno está en código que se haya tocado: todos son imports sin uso que ya existían en notebooks. |

**No se pudo verificar** (requiere claves): la ejecución real contra Groq de los notebooks
y de los 9 scripts con LLM, la evaluación en LangSmith y el plan B con Mistral.

## 4. Propuestas (vanguardia, sin inflar)

Ordenadas por valor para el curso. Las horas son de preparación del profesor e incluyen
probarlo con clave.

| # | Propuesta | Dónde | Por qué ahora | Esfuerzo |
|---|---|---|---|---|
| P1 | **Aplicado (§6)** en `RA3/IL3.1/4-metricas-precision-consistencia.ipynb` y `RA1/IL1.4/3-evaluacion-rag-deepeval.ipynb`; el experimento de LangSmith sigue con `evaluators=[]`. **LLM-as-judge de verdad.** Hoy el experimento de LangSmith corre con `evaluators=[]` (`RA1/IL1.4/2-langsmith-evaluation.ipynb:933`). Se propone agregar un juez de "correctness" y otro de "groundedness" con `openevals` (0.2.5) o un juez propio con salida estructurada, y mostrar el desacuerdo juez-humano en 5 casos. | IL1.4 | Evaluar agentes con jueces LLM es hoy la práctica estándar, y el notebook ya trae el dataset. | 4–6 h |
| P2 | **Structured outputs.** Usar `ChatGroq(...).with_structured_output(Esquema, method="json_schema", strict=True)`. Groq soporta `strict` en ambos gpt-oss. Sirve para los ejercicios de IL1.2 que hoy parsean JSON a mano (`json.loads` en zero-shot, few-shot y prompt-optimization) y para el juez de P1. | IL1.2 / IL2.1 | Reemplaza el "parsea el JSON y reza". Ojo: la página de Groq se contradice (en una tabla dice "Limited"), así que hay que probarlo con clave antes de clase. | 3–4 h |
| P3 | **Aplicado (§6)** junto a la simulación, con mcp 1.30. **MCP real** en vez de la simulación (`RA2/IL2.2/3-herramientas-externas.ipynb` celdas 32–35). Un servidor `FastMCP` de 20 líneas, un cliente stdio que liste y llame herramientas (sin LLM, con test en pytest) y luego `langchain-mcp-adapters` con `create_agent`. | IL2.2 | MCP es el estándar de facto, y Groq además acepta MCP remoto en su Responses API (beta). **Bloqueo:** CrewAI fija `mcp<2`, así que el entorno del curso solo tiene el SDK 1.x (especificación anterior, que sigue soportada por compatibilidad). Ver §5. | 4–6 h |
| P4 | **Guardrails con modelo** como segunda capa del guardrail por reglas: `meta-llama/llama-prompt-guard-2-86m` para inyección y `openai/gpt-oss-safeguard-20b` para políticas, ambos en Groq (preview). Que el alumno mida falsos positivos y negativos contra los tests de evasión que ya existen (`tests/deploy/test_guardrails_evasion.py`). | IL3.3 / IL3.5 | Cierra el hueco que `mapa-owasp-2026.md` declara para LLM01 ("una instrucción dentro de un documento no se mira"). Al estar en preview, conviene dejarlo como opcional. | 4–6 h |
| P5 | **Aplicado (§6)** sobre un agente `create_agent` (no sobre `deploy/backend`). **OpenTelemetry GenAI.** Instrumentar `deploy/backend` con spans `gen_ai.*` (modelo, tokens de entrada y salida, latencia) exportados a consola o Jaeger con `docker compose`. Hoy RA3 solo nombra OpenTelemetry. | IL3.1 / IL3.2 | Es el vocabulario común de LangSmith, Langfuse y Phoenix. Hay que advertir que las convenciones siguen en estado *Development* y que desde la v1.42 viven en un repositorio aparte ([semconv GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/)). | 6–8 h |
| P6 | **Aplicado: se retiró el notebook.** **Swarm_101 → OpenAI Agents SDK** (`openai-agents` con `OpenAIChatCompletionsModel` apuntando a Groq y `set_tracing_disabled(True)`), o bien retirar el notebook y quedarse con el *handoff* de LangGraph. | IL2.3 | Swarm está oficialmente reemplazado. El Agents SDK sigue en 0.x y no documenta Groq, así que habría que probarlo. Retirarlo cuesta 1 h. | 1 h (retirar) / 4–6 h (migrar) |
| P7 | **Humano en el bucle**: `interrupt()` de LangGraph o el middleware de aprobación de `create_agent` antes de una tool irreversible. | IL2.2 / IL3.3 | Es el control que `mapa-owasp-2026.md` deja "en la defensa" para LLM03 (Excessive Agency) y ASI02. | 3–4 h |
| P8 | **Mapa de protocolos**: A2A (v1.0 estable, Linux Foundation) frente a MCP, y `AGENTS.md`. Solo conceptual. | `RA2/IL2.3/4-tendencias-multiagente.md` | Hoy A2A solo aparece de pasada en IL3.4. | 1–2 h |
| P9 | **Aplicado (§6)** con fuentes verificadas el 3-dic-2026. **Marco regulatorio y gobernanza** (EU AI Act, NIST AI RMF / ISO 42001, discusión legislativa en Chile). | IL3.3 | Hoy no hay ninguna mención en el repositorio. **No verifiqué el estado vigente de cada marco en esta revisión**: hay que contrastarlo antes de escribir. | 2–3 h |

No se proponen (por ahora): migrar a la Responses API de Groq (sigue en beta y sin estado),
subir a Python 3.14 (lo bloquea CrewAI) ni sumar más frameworks.

## 5. Decisiones que solo puede tomar el profesor

1. **CrewAI se queda en el lock principal (decidido el 4-dic-2026).** CrewAI fija `openai<3`,
   `mcp<2` y Python `<3.14`. Pasarlo a un grupo opcional no libera nada: uv resuelve todos los
   grupos juntos en un solo `uv.lock`, así que las cotas seguirían igual. Para liberarlas habría
   que declarar el grupo en conflicto (`[tool.uv] conflicts`), y el curso quedaría con dos
   entornos. Eso no compensa: CrewAI se enseña en IL2.1 y se compara en el ADR de IL2.4.
   Se revisa cuando CrewAI acepte `mcp>=2`.
2. **Swarm_101 se retiró (decidido el 4-dic-2026).** OpenAI archivó la librería, que no está
   en PyPI. El *handoff* se enseña en `4-langgraph-multiagente.ipynb`, y el Agents SDK sigue en
   0.x y sin soporte documentado para Groq. El notebook queda en el historial de git.
3. **Re-ejecutar con clave** `4-vector-rag.ipynb` y, si queda cuota, un recorrido e2e
   (`uv run python scripts/e2e.py RA1 RA2/IL2.1`) para confirmar que Groq acepta
   `max_completion_tokens` en todos los notebooks. Groq lo documenta, pero aquí no se
   llamó a la API real.
4. ¿Cuáles de las propuestas P1–P9 entran en 2027-1? Mi orden sugerido es P1+P2 (comparten
   código), luego P3 y después P4.

## 6. Alineación con el programa de la asignatura (material nuevo 2027-1)

Segunda pasada del 3 de diciembre de 2026: se cruzó el repositorio con el programa de la
asignatura (12 indicadores de logro) y se agregó material **propio** donde la cobertura era
parcial. El mapa EA ↔ IL ↔ notebook ↔ semana y la equivalencia de numeración están en
[`mapa_curso.md`](mapa_curso.md).

### 6.1 Retirado

`main_files/Evaluaciones.md`, `main_files/Experiencias_aprendizaje.md` y `main_files/GUION_PMD.md`
eran copias de material institucional de planificación. Salieron de la rama y `main_files/` quedó
en `.gitignore`. **Siguen en la historia de git y en los forks existentes**: limpiar la historia
(`git filter-repo`) es una decisión aparte.

### 6.2 Agregado

| Archivo | IL (programa) | Qué aporta |
|---|---|---|
| `RA1/IL1.3/5-rag-hibrido-externo.ipynb` | IL1.2, IL1.3 | Fuente interna + API de Wikipedia (fixture offline), BM25 + vectores + RRF + rerank, recall@k/MRR, enrutamiento con salida estructurada, control de contexto y citas |
| `RA1/IL1.4/3-evaluacion-rag-deepeval.ipynb` | IL1.4 | Context precision/recall, faithfulness, answer relevancy (definiciones de RAGAS), juez LLM y DeepEval |
| `RA2/IL2.2/4-memoria-largo-plazo.ipynb` | IL2.2 | `InMemoryStore` con índice semántico, memoria entre `thread_id`, aislamiento por usuario, borrado |
| `RA2/IL2.2/5-mcp-real.ipynb` + `mcp_servidor_inventario.py` | IL2.1, IL2.2 | Servidor `FastMCP`, cliente oficial y agente con `langchain-mcp-adapters` |
| `RA3/IL3.1/4-metricas-precision-consistencia.ipynb` | IL3.1 | Precisión y consistencia con variabilidad de datos, temperatura, juez estructurado vs humano |
| `RA3/IL3.1/5-opentelemetry-genai.py` (+ `docker-compose.phoenix.yml`) | IL3.1, IL3.2 | Trazas `gen_ai.*` por middleware; JSONL, consola y OTLP (Phoenix/Langfuse); fallas inyectadas; variantes base/mejorada |
| `RA3/IL3.1/6-dashboard-streamlit.py` | IL3.1, IL3.4 | Dashboard de monitoreo con antes/después |
| `RA3/IL3.2/3-analisis-logs-pandas.ipynb` | IL3.2 | Árbol de spans, métricas por paso, tiempo propio, causa de fallas |
| `RA3/IL3.3/3-marco-normativo-y-privacidad.md` | IL3.3 | AI Act + Digital Omnibus, NIST AI RMF / AI 600-1, ISO/IEC 42001, Ley 21.719 (vigencia postergada al 15-oct-2027 por la Ley 21.855), proyecto de ley de IA |
| `RA3/IL3.3/4-red-team-rag-y-agentes.ipynb` | IL3.3 | Envenenamiento de RAG e inyección indirecta con mitigaciones medidas; DoS por bucle de agente con límites |
| `docs/plantilla_informe_mejoras.md` | IL3.4 | Plantilla genérica del informe de mejoras con evidencia |
| `tests/notebooks/`, `tests/ra1/`, `tests/ra2/`, `tests/ra3/test_trazas_otel_y_dashboard.py` | — | La CI ejecuta los notebooks nuevos en modo simulado y prueba el servidor MCP, el JSONL y el dashboard |

Todo el material nuevo **corre sin `GROQ_API_KEY`** (LLM simulado y embeddings léxicos, avisado
en cada salida) y con clave usa Groq. Los casos son de empresas ficticias.

### 6.3 Dependencias

| Paquete | Versión (PyPI, 3-dic-2026) | Decisión |
|---|---|---|
| `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http` | 1.45.3 | Directas (ya estaban en el lock por CrewAI) |
| `opentelemetry-semantic-conventions` | 0.66b3 | Directa; los atributos GenAI viven en `_incubating` (estado *Development*) |
| `mcp` | 1.30.0 (última 2.3.0) | Directa; queda en 1.x por el tope `mcp<2` de CrewAI |
| `langchain-mcp-adapters` | 0.3.2 | Directa (pide `mcp<2`) |
| `bm25s` | 0.3.17 | Directa (`rank-bm25` no publica desde 2022) |
| `deepeval` | 4.3.7 | **Fuera del lock**: fija `click<8.4`, que obliga a bajar huggingface-hub 1.33→1.16 y transformers 5.24→5.17. Se usa con `uv run --with deepeval==4.3.7`; la CI lo hace así para `tests/ra1/test_rag_deepeval.py` |
| `ragas` | 0.4.4 | **No se usa**: exige `langchain-community` (sunset) y `langchain-openai`. Sus métricas se implementan a mano en IL1.4 |
| `arize-phoenix`, `langfuse` | 22.1.0 / 5.3.0 | No se instalan: se les envía OTLP desde el exportador estándar. Phoenix corre en Docker (`arizephoenix/phoenix:version-22.1.0`) |

### 6.4 Verificación (3 dic 2026)

| Qué | Resultado |
|---|---|
| `uv sync --frozen` + `scripts/verify_env.py` | OK, con los imports nuevos |
| `scripts/validate_repo.py` | OK en las 5 validaciones |
| `pytest tests/` | **100 passed, 1 skipped** (antes 83). El *skip* es DeepEval sin instalar. Incluye 7 notebooks ejecutados en modo simulado |
| `uv run --with deepeval==4.3.7 pytest tests/ra1/test_rag_deepeval.py` | 4 passed |
| Exportador OTLP de `5-opentelemetry-genai.py` contra un receptor HTTP local | `POST /v1/traces` (protobuf) recibido |
| `ruff` (F401/F811/F841/E9) | 0 hallazgos en archivos nuevos; los 49 previos no cambian |

**No se verificó** (requiere clave o Docker): la ejecución contra Groq de los notebooks nuevos
(jueces con `strict=True`, GEval/Faithfulness de DeepEval, enrutador del RAG híbrido), el
cross-encoder y la API de Wikipedia en vivo, y Phoenix/Langfuse reales. Conviene un
`uv run python scripts/e2e.py` sobre estas carpetas antes de clase.

### 6.5 Pendiente

- ~~IL1.3 (arquitectura RAG)~~ hecho: sección 4 "Pipeline RAG" en `RA2/IL2.4/0-arquitectura-ra2.md`.
- Propuestas de la revisión sin hacer: plan-and-execute con replanificación y `interrupt()` (P7),
  structured outputs en los notebooks de IL1.2 (P2), guardrails con modelo (P4), otro framework
  (Pydantic AI / smolagents), Grafana + Prometheus.
- Las decisiones de §5 sobre CrewAI y Swarm_101 están tomadas. La rama se integró a `main` el 4-dic-2026.
