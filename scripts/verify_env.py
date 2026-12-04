#!/usr/bin/env python3
"""Comprueba que las dependencias del curso importan correctamente (usar con: uv run python scripts/verify_env.py)."""

from __future__ import annotations

import importlib
import sys
from typing import Iterable


def _try(mod: str, label: str | None = None) -> None:
    name = label or mod
    try:
        importlib.import_module(mod)
    except Exception as e:
        print(f"ERROR  {name}: {e}", file=sys.stderr)
        raise
    print(f"OK     {name}")


def main() -> None:
    # Orden: livianos primero; crewai/streamlit al final (más pesados).
    core: Iterable[tuple[str, str | None]] = [
        ("groq", None),
        ("langchain_groq", "langchain_groq (ChatGroq)"),
        ("langchain", None),
        ("langchain.agents", "langchain.agents (create_agent)"),
        ("langchain_core", None),
        ("langchain_text_splitters", None),
        ("langchain_core.vectorstores", "langchain_core.vectorstores (InMemoryVectorStore)"),
        ("langchain_classic.agents", "langchain_classic.agents"),
        ("langgraph", None),
        ("langgraph.graph", "langgraph.graph (StateGraph)"),
        ("langgraph.checkpoint.memory", "langgraph.checkpoint (InMemorySaver)"),
        ("langsmith", None),
        ("faiss", None),
        ("tiktoken", None),
        ("pandas", None),
        ("numpy", None),
        ("sklearn", None),
        ("matplotlib", None),
        ("plotly", None),
        ("seaborn", None),
        ("requests", None),
        ("httpx", None),
        ("fastapi", "fastapi (API de deploy/ en IL3.5)"),
        ("uvicorn", None),
        ("slowapi", "slowapi (rate limiting en IL3.5)"),
        ("dotenv", None),
        ("pydantic", None),
        ("jupyter", None),
        ("ipykernel", None),
        ("pytest", None),
        ("wikipedia", None),
        ("lxml", None),
        ("IPython", None),
        ("opentelemetry.sdk.trace", "opentelemetry-sdk (trazas GenAI en RA3)"),
        ("opentelemetry.exporter.otlp.proto.http.trace_exporter", "OTLP/HTTP (Phoenix, Langfuse, Jaeger)"),
        ("opentelemetry.semconv._incubating.attributes.gen_ai_attributes", "convenciones semánticas GenAI"),
        ("mcp", "mcp (SDK oficial de Model Context Protocol)"),
        ("langchain_mcp_adapters", "langchain_mcp_adapters (herramientas MCP en LangChain)"),
        ("bm25s", "bm25s (BM25 del RAG híbrido)"),
    ]
    heavy: Iterable[tuple[str, str | None]] = [
        ("streamlit", None),
        ("langchain_huggingface", "langchain_huggingface (embeddings locales)"),
        ("sentence_transformers", None),
        ("crewai", None),
        ("crewai_tools", None),
        # Sin el extra `crewai[litellm]` este import falla y `LLM(model="groq/...")`
        # revienta con ImportError: es el puente entre CrewAI y Groq.
        ("litellm", "litellm (puente CrewAI ↔ Groq)"),
    ]

    print(f"Python {sys.version.split()[0]} — verificando imports…\n")
    for mod, label in core:
        _try(mod, label)
    for mod, label in heavy:
        _try(mod, label)
    print("\nListo: entorno coherente con pyproject.toml / uv.lock.")


if __name__ == "__main__":
    main()
