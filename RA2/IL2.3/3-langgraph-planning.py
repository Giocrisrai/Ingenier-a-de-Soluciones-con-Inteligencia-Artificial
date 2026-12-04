"""
IL2.3: Planificación con LangGraph (camino actual)
=================================================
El mismo problema que 1-basic_planning.py y 1-langchain_planning.py,
pero con el runtime vigente: `create_agent` (LangChain 1.x sobre LangGraph).

Compara con:
- 1-basic_planning.py / 1-langchain_planning.py → AgentExecutor + ReAct por prompt
  (modo clásico; sigue siendo útil para leer código viejo)
- Este archivo → grafo de agente con tool calling nativo
"""

from __future__ import annotations

import ast
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelFallbackMiddleware
from langchain_core.tools import tool
from groq import RateLimitError as CuotaGroq
from langchain_groq import ChatGroq
from openai import RateLimitError as CuotaOpenAI

load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    print("❌ GROQ_API_KEY no está configurada. Verifica tu archivo .env")
    raise SystemExit(1)

MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# --- Modelos gratuitos con respaldo -------------------------------------------
# La capa gratuita de Groq tiene cuota POR MODELO (200K tokens/día). Si un modelo
# responde 429 (cuota agotada), LangChain pasa al siguiente de la lista.
# Mistral es opcional: solo entra si definiste MISTRAL_API_KEY (2 peticiones/min).

CUOTA_AGOTADA = (CuotaGroq, CuotaOpenAI)


def modelos_gratuitos(primero=MODELO, reasoning_effort="low", **params):
    """Modelos gratuitos en orden de preferencia: [principal, respaldo1, ...].

    `params` (temperature, max_tokens…) van a todos; `reasoning_effort` solo a Groq,
    porque Mistral no lo acepta. `max_retries=1` en Groq es a propósito: un 429 de
    cuota diaria no se arregla reintentando, hay que cambiar de modelo.
    """
    groq = dict.fromkeys([primero, "openai/gpt-oss-120b", "openai/gpt-oss-20b"])
    modelos = [ChatGroq(model=m, reasoning_effort=reasoning_effort, max_retries=1, **params) for m in groq]
    if os.getenv("MISTRAL_API_KEY"):
        from langchain_openai import ChatOpenAI  # Mistral habla el mismo protocolo que OpenAI

        modelos += [
            ChatOpenAI(model=m, base_url="https://api.mistral.ai/v1",
                       api_key=os.environ["MISTRAL_API_KEY"], max_retries=6, **params)
            for m in ("ministral-14b-latest", "ministral-8b-latest", "ministral-3b-latest")
        ]
    return modelos


def llm_con_respaldo(primero=MODELO, **params):
    """Un chat que, si el modelo principal responde 429, pasa al siguiente gratuito."""
    principal, *respaldos = modelos_gratuitos(primero, **params)
    return principal.with_fallbacks(respaldos, exceptions_to_handle=CUOTA_AGOTADA)


llm, *respaldos = modelos_gratuitos(temperature=0)


@tool
def pasos_cafe(_consulta: str = "") -> str:
    """Devuelve los pasos para preparar café."""
    return (
        "1. Calentar agua\n"
        "2. Añadir café al filtro\n"
        "3. Verter agua caliente\n"
        "4. Servir en una taza"
    )


@tool
def calculadora(expresion: str) -> str:
    """Evalúa una operación matemática simple, por ejemplo '55 + 1020'."""
    try:
        # Demo didáctica: AST + eval sin builtins. En producción usa un parser numérico.
        arbol = ast.parse(expresion, mode="eval")
        resultado = eval(compile(arbol, "<string>", "eval"), {"__builtins__": {}})
        return str(resultado)
    except Exception:
        return "Error en la operación"


agente = create_agent(
    model=llm,
    tools=[pasos_cafe, calculadora],
    # Si el modelo responde 429 (cuota agotada), prueba el siguiente modelo gratuito.
    middleware=[ModelFallbackMiddleware(*respaldos)],
    system_prompt=(
        "Eres un asistente que usa herramientas cuando necesita un procedimiento "
        "o un cálculo. No inventes números: usa la calculadora."
    ),
)


def preguntar(texto: str) -> str:
    salida = agente.invoke({"messages": [{"role": "user", "content": texto}]})
    return salida["messages"][-1].content


def mostrar_grafo(app) -> None:
    """draw_ascii pide grandalf; este listado no añade dependencias."""
    g = app.get_graph()
    print("Nodos:", ", ".join(n.name for n in g.nodes.values()))
    for e in g.edges:
        marca = "  (condicional)" if getattr(e, "conditional", False) else ""
        print(f"  {e.source} → {e.target}{marca}")


if __name__ == "__main__":
    print("✅ Agente LangGraph listo (create_agent)\n")
    print("Grafo del agente:")
    mostrar_grafo(agente)
    print("\n--- Consulta 1 ---")
    print(preguntar("¿Cuáles son los pasos para preparar café?"))
    print("\n--- Consulta 2 ---")
    print(preguntar("¿Cuánto es 55 + 1020?"))
