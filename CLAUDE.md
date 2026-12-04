# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an educational repository for "Ingeniería de Soluciones con Inteligencia Artificial" (AI Solutions Engineering) course. The project follows a comprehensive three-phase learning structure covering generative AI fundamentals, intelligent agents development, and production deployment considerations.

## Architecture & Structure

### Learning Experiences (RA)
- **RA1 - Fundamentals of Generative AI and Prompt Engineering**
  - IL1.1: Introduction to LLMs and API connections
  - IL1.2: Prompt engineering techniques (zero-shot, few-shot, chain-of-thought)
  - IL1.3: RAG (Retrieval-Augmented Generation) infrastructure design
  - IL1.4: Evaluation and optimization of LLMs
  
- **RA2 - Development of Intelligent Agents with LLM**
  - IL2.1: Agent architecture and frameworks (LangChain, CrewAI)
  - IL2.2: Memory systems and external tool integration (Model Context Protocol)
  - IL2.3: Planning and orchestration strategies
  - IL2.4: Technical documentation and architecture design
  
- **RA3 - Observability, Security and Ethics in AI Agents**
  - IL3.1: Observability tools and performance metrics
  - IL3.2: Traceability analysis and log processing
  - IL3.3: Security protocols and ethical considerations
  - IL3.4: Scalability and sustainability strategies

### Assessment Structure
- **Formative Evaluations**: Quizzes (8 questions each) on theoretical concepts
- **Partial Evaluations**: Practical projects with presentations/deliverables
- **Final Transversal Evaluation**: Comprehensive project (40% weighting) covering all learning outcomes

### Code Organization
- Each RA contains introductory materials and specific learning modules (IL)
- Jupyter notebooks (.ipynb) contain practical implementations
- Markdown files (.md) provide conceptual guidance and requirements
- Projects are developed in pairs with individual presentations

## Development Environment

### LLM Provider: Groq
The course uses **Groq** (https://console.groq.com/) as its only LLM provider. GitHub Models
was dropped when its free tier ended — there must be **no** references to `GITHUB_TOKEN`,
`GITHUB_BASE_URL`, `OPENAI_BASE_URL`, `models.inference.ai.azure.com` or `gpt-4o` anywhere in the repo.

### Required Environment Variables
- `GROQ_API_KEY`: Groq API key (starts with `gsk_`), from console.groq.com > API Keys
- `GROQ_MODEL`: default chat model — `openai/gpt-oss-120b`
- `GROQ_MODEL_FAST`: cheap/fast model for high-volume loops — `openai/gpt-oss-20b`
- `EMBEDDING_MODEL`: local embeddings — `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` / `LANGSMITH_PROJECT`: observability (RA3)

### Key Dependencies
Based on notebook imports and course materials:
- `langchain-groq` (`ChatGroq`): the default way to call an LLM in this repo
- `groq`: official SDK, used only where a notebook teaches the raw API
- Vector store: `langchain_core.vectorstores.InMemoryVectorStore` (+ raw `faiss` to show the index). Do NOT use `langchain_community` (sunset since May 2026) nor `RetrievalQA` (use an LCEL chain).
- LangSmith experiments: `Client().evaluate(...)`; `langsmith.evaluation.evaluate` is deprecated.
- `langchain-huggingface` + `sentence-transformers`: local embeddings for RAG
- Agent frameworks: LangGraph (`create_agent` / `StateGraph`), LangChain classic (`AgentExecutor` as contrast), CrewAI (LiteLLM — model ids need the `groq/` prefix)
- Observability tools: LangSmith; OpenTelemetry GenAI traces exportable via OTLP to Arize Phoenix or Langfuse (optional)
- Standard Python libraries: `os`, `pandas`, `requests`

### Canonical Code Patterns
```python
# LangChain chat (default)
from langchain_groq import ChatGroq
llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0.2, reasoning_effort="low")

# Raw SDK (only where the notebook teaches the bare API)
from groq import Groq
cliente = Groq()  # reads GROQ_API_KEY from the environment
# Raw SDK calls use max_completion_tokens (max_tokens is deprecated in groq/openai SDKs).
# ChatGroq and CrewAI LLM keep their own `max_tokens` field.

# Embeddings — Groq has NO embeddings endpoint, so these run locally
from langchain_huggingface import HuggingFaceEmbeddings
embeddings = HuggingFaceEmbeddings(
    model_name=os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
    encode_kwargs={"normalize_embeddings": True},
)

# CrewAI (LiteLLM needs the groq/ prefix)
from crewai import LLM
llm = LLM(model=f"groq/{os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')}", temperature=0.2)

# Agente actual (LangChain 1.x sobre LangGraph). create_react_agent de LangGraph está deprecado.
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
agente = create_agent(model=llm, tools=tools, checkpointer=InMemorySaver())
```

Notebooks load credentials in a way that works both in Google Colab (Secrets) and locally (`.env`);
keep that dual pattern when editing them. Free-tier limits (Aug 2026): both gpt-oss models
30 req/min, 8K tokens/min and **200K tokens/day**. Prefer `GROQ_MODEL_FAST` (`openai/gpt-oss-20b`)
for high-volume loops; it is ~2× faster. Add `reasoning_effort="low"` on `ChatGroq` so gpt-oss
puts the answer in `content` instead of only in the reasoning field.

### Free-model fallback (Dec 2026)
Groq's free quota is **per model**, so every file that calls an LLM rotates explicitly between free
models on a `429`: the file's Groq model → the other gpt-oss → `ministral-14b/8b/3b-latest` on Mistral
(OpenAI-compatible, `https://api.mistral.ai/v1`, only if `MISTRAL_API_KEY` is set; 2 req/min).
Each notebook defines it once in its config cell (no local imports, Colab must work):
`modelos_gratuitos()` + `llm_con_respaldo()` (`with_fallbacks`, only `groq.RateLimitError`/`openai.RateLimitError`);
`create_agent(model=principal, middleware=[ModelFallbackMiddleware(*respaldos)])` (its args are the
fallbacks only); raw SDK `completar(**kwargs)`; CrewAI `fallbacks=respaldos_gratuitos(...)` (LiteLLM).
`reasoning_effort` and other Groq-only params never go to Mistral. Files that **measure** a specific model
do not rotate (`scripts/medir_tool_calling.py`, `scripts/verify_groq.py`, `RA3/IL3.1/4-metricas-precision-consistencia.ipynb`).
`tests/test_respaldo_modelos.py` enforces it.

### Notebooks that run without keys (2027-1)
New notebooks define `MODO_SIMULADO = os.getenv("MODO_SIMULADO") == "1" or not os.getenv("GROQ_API_KEY")`.
Without a key they swap `ChatGroq` for a simulated chat model (a `GenericFakeChatModel` subclass whose
`bind_tools` returns `self`, or a small reactive `BaseChatModel`) and HuggingFace embeddings for
"lexical embeddings" (`HashingVectorizer` char n-grams, 384 dims). `tests/notebooks/test_notebooks_simulados.py`
executes every notebook containing `MODO_SIMULADO` (or with metadata `isy0101.ci_sin_clave: true`) with nbclient
in CI. Keep that contract when adding notebooks. Generated files go to `salidas/` next to the notebook (gitignored);
versioned fixtures go to `datos/`.

### Observability, MCP and evaluation (2027-1)
- Traces: OpenTelemetry with GenAI semantic conventions (`opentelemetry.semconv._incubating.attributes.gen_ai_attributes`),
  instrumented through a LangChain `AgentMiddleware` (`wrap_model_call` / `wrap_tool_call`) in
  `RA3/IL3.1/5-opentelemetry-genai.py`. Custom attributes use `app.*`, never `gen_ai.*`. The JSONL span format
  written there is the contract read by `RA3/IL3.2/3-analisis-logs-pandas.ipynb` and `RA3/IL3.1/6-dashboard-streamlit.py`.
- MCP: official SDK `mcp` (1.x while CrewAI pins `mcp<2`), `FastMCP` server over stdio, `langchain-mcp-adapters`.
- Hybrid RAG: `bm25s` + `InMemoryVectorStore` + RRF.
- DeepEval and RAGAS are NOT in `uv.lock` (deepeval pins `click<8.4`, which downgrades huggingface-hub/transformers;
  ragas requires `langchain-community`). Use `uv run --with deepeval==4.3.7 …`; CI runs `tests/ra1/test_rag_deepeval.py` that way.
- Course map and IL numbering equivalence (syllabus vs. folder names): `docs/mapa_curso.md`. Folder names stay.
- Never add institutional course-plan material (evaluations, rubrics, weights) to the repo; `main_files/` is gitignored.

### Tool calling on Groq
Groq retired `llama-3.3-70b-versatile` and `llama-3.1-8b-instant` on 16 Aug 2026.
Replacements: `openai/gpt-oss-120b` (`GROQ_MODEL`) and `openai/gpt-oss-20b`
(`GROQ_MODEL_FAST` / `GROQ_MODEL_TOOLS`). For multi-step tool chains keep `GROQ_MODEL_TOOLS`.

- **Raw SDK tool calling** → `GROQ_MODEL_TOOLS` / `GROQ_MODEL_FAST` (`openai/gpt-oss-20b`).
- **LangGraph / `create_agent`** → `GROQ_MODEL` (`openai/gpt-oss-120b`).
- **LangChain classic (`AgentExecutor`)** → `GROQ_MODEL` (contrast notebooks only).
- **Prompt-based ReAct** (`langchain_classic.agents.create_react_agent`) → `GROQ_MODEL`.

### Development Workflow
- **Recommended:** [uv](https://docs.astral.sh/uv/) (`uv sync`, `uv run …`) with `uv.lock` for reproducible installs across Windows, macOS, and Linux (see root `README.md`).
- **Optional:** Docker Compose (`docker compose up --build`) runs Jupyter Lab with the same uv-based environment inside Linux; the compose file uses a named volume for `.venv` so the container venv is not mixed with a host virtualenv.
- API configuration with authentication keys (`.env` from `.env.example`)
- Progressive implementation from basic API calls to complex agent systems
- Documentation requirements include README.md files for agent implementations

## Common Patterns

### API Integration
- All LLM calls go to Groq, configured through environment variables
- Supports both the direct `groq` SDK and LangChain's `ChatGroq` abstraction
- Temperature and token limits are commonly configured for different use cases

### Agent Development
- Function calling integration with external tools
- Memory systems implementation (short-term and long-term)
- Planning algorithms for multi-stage task execution
- Error handling and recovery mechanisms

### Educational Progression
- Conceptual introduction (markdown) → practical implementation (notebook)
- Individual skill building → collaborative project development
- Progressive complexity from basic prompts to production-ready agents
- Strong emphasis on organizational/business context applications

### Project Deliverables
- Technical documentation with architecture diagrams
- Performance metrics and observability dashboards
- Security and ethical considerations documentation
- Scalability and deployment strategies