#!/usr/bin/env python3
"""Mide la fiabilidad del tool calling de un proveedor y sus modelos, con las herramientas del curso.

Reemplaza las cifras sueltas de RA2/IL2.1/README.md ("Qué modelo usar según el tipo de agente" y
"El mismo test, en otro proveedor") por una medición reproducible. Tres pruebas:

  A) SDK crudo: esquema JSON escrito a mano y prompt en español (RA2/IL2.1/2-agent-function-calling).
     Acierto = la primera respuesta trae la tool_call `get_wikipedia_summary` con argumentos válidos.
     Una llamada a la API por intento.
  B) Agente de herramientas de LangChain: `create_openai_tools_agent` + `AgentExecutor`
     (RA2/IL2.1/3-langchain-agent). Acierto = usa la herramienta y termina con una respuesta final
     que habla de Marie Curie. Normalmente 2 llamadas por intento.
  C) Cadena multi-paso: clima -> tomar_nota (RA2/IL2.2/3-herramientas-externas, "Ejemplo 3").
     Acierto = ambas llamadas correctas, la nota usa el resultado del clima, y hay respuesta final.
     Normalmente 3 llamadas por intento.

Uso:
  uv run python scripts/medir_tool_calling.py --proveedor groq
  uv run python scripts/medir_tool_calling.py --proveedor mistral --modelos ministral-8b-latest
  uv run python scripts/medir_tool_calling.py --simular            # sin red, para probar la lógica

Las claves se leen de GROQ_API_KEY / MISTRAL_API_KEY (o del .env de la raíz). Nunca se imprimen.
Todas las llamadas pasan por un transporte httpx propio que espacia las peticiones (--pausa),
reintenta los 429 esperando y cuenta llamadas, errores 400 y tokens. Los SDK van con
max_retries=0 para que ningún reintento quede oculto.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Callable
from urllib.parse import quote

import httpx

RAIZ = Path(__file__).resolve().parent.parent

PROVEEDORES = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "variable_clave": "GROQ_API_KEY",
        "modelos": "openai/gpt-oss-20b,openai/gpt-oss-120b",
        # Capa gratuita: 30 peticiones/min y 8K tokens/min por modelo. 3 s deja margen al de tokens.
        "pausa": 3.0,
    },
    "mistral": {
        "base_url": "https://api.mistral.ai/v1",
        "variable_clave": "MISTRAL_API_KEY",
        # mistral-small-latest ya no tiene acceso gratuito (ver docs/ACTUALIZACION_2027-1.md).
        "modelos": "ministral-8b-latest",
        # Capa gratuita: 2 peticiones/min.
        "pausa": 31.0,
    },
}
MODELOS_SIMULADOS = "sim/perfecto,sim/irregular"
INTENTOS_POR_DEFECTO = {"A": 10, "B": 6, "C": 4}
LLAMADAS_TIPICAS = {"A": 1, "B": 2, "C": 3}  # por intento, si todo va bien
PAQUETES = ["openai", "httpx", "langchain-openai", "langchain-classic", "langchain-core"]


# =====================================================================================
# Prueba A: copiada de RA2/IL2.1/2-agent-function-calling.ipynb (celdas 5, 8 y 10)
# =====================================================================================

# Esquema escrito a mano, idéntico a `tools_definition` del notebook (celda 5).
TOOLS_DEFINITION_A = [
    {
        "type": "function",
        "function": {
            "name": "get_wikipedia_summary",
            "description": "Obtiene un resumen conciso de un artículo de Wikipedia para un tema o persona específica.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "El tema o nombre a buscar en Wikipedia. Por ejemplo, 'Albert Einstein'."
                    }
                },
                "required": ["query"]
            }
        }
    }
]
# La consulta de la celda 10 (la misma que usa 3-langchain-agent, celda 11).
CONSULTA_WIKIPEDIA = "¿Quién fue Marie Curie y cuáles fueron sus logros más importantes?"


def prueba_a(cliente, modelo: str, extra: dict) -> tuple[bool, str]:
    """Primera llamada de `run_agent_with_function_calling` (celda 8): sin mensaje de sistema,
    tools=tools_definition y tool_choice="auto". No se ejecuta Wikipedia: lo que se mide es
    si el modelo emite la llamada bien formada."""
    respuesta = cliente.chat.completions.create(
        model=modelo,
        messages=[{"role": "user", "content": CONSULTA_WIKIPEDIA}],
        tools=TOOLS_DEFINITION_A,
        tool_choice="auto",
        **extra,
    )
    mensaje = respuesta.choices[0].message
    if not mensaje.tool_calls:
        return False, "respondió sin llamar a la herramienta"
    for llamada in mensaje.tool_calls:
        if llamada.function.name != "get_wikipedia_summary":
            continue
        try:
            argumentos = json.loads(llamada.function.arguments or "")
        except json.JSONDecodeError:
            return False, f"argumentos no son JSON: {llamada.function.arguments!r:.80}"
        query = argumentos.get("query") if isinstance(argumentos, dict) else None
        if isinstance(query, str) and query.strip():
            return True, f"query={query!r}"
        return False, f"argumentos inválidos: {argumentos!r:.80}"
    return False, f"llamó a otra herramienta: {mensaje.tool_calls[0].function.name!r}"


# =====================================================================================
# Prueba B: copiada de RA2/IL2.1/3-langchain-agent.ipynb (celdas 3, 5, 7, 9 y 11)
# =====================================================================================

WIKIPEDIA_API_URL = "https://es.wikipedia.org/w/api.php"
WIKIPEDIA_SUMMARY_URL = "https://es.wikipedia.org/api/rest_v1/page/summary"
WIKIPEDIA_HEADERS = {
    "User-Agent": "Curso-IA-DUOC/1.0 (notebook educativo; contacto: estudiante@example.com)"
}
# Por defecto la herramienta devuelve este texto fijo en vez de consultar Wikipedia: lo que se
# mide es el formato de la llamada, y así una caída o un cambio de Wikipedia no altera la cifra.
# Con --wikipedia-real se usa la implementación del notebook tal cual.
RESUMEN_FIJO = (
    "Marie Salomea Skłodowska-Curie fue una física y química de origen polaco nacionalizada "
    "francesa. Pionera en el campo de la radiactividad, fue la primera persona en recibir dos "
    "premios Nobel en distintas especialidades científicas: Física y Química."
)


def _wikipedia_get_json(url, params=None):
    """Solicita JSON a Wikipedia y devuelve un error legible si la respuesta no es válida."""
    import requests

    try:
        response = requests.get(url, params=params, headers=WIKIPEDIA_HEADERS, timeout=10)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.JSONDecodeError:
        return None, "Wikipedia devolvió una respuesta vacía o no válida en JSON."
    except requests.exceptions.RequestException as e:
        return None, f"No se pudo consultar Wikipedia: {e}"


def _limitar_oraciones(texto, max_oraciones=2):
    oraciones = re.split(r"(?<=[.!?])\s+", texto.strip())
    return " ".join(oraciones[:max_oraciones])


def _resumen_wikipedia_real(query: str) -> str:
    """Cuerpo de `get_wikipedia_summary` del notebook (celda 5), sin cambios."""
    if not query or not query.strip():
        return "No se recibió un término de búsqueda para Wikipedia."
    search_data, error = _wikipedia_get_json(
        WIKIPEDIA_API_URL,
        params={"action": "query", "list": "search", "srsearch": query, "srlimit": 1,
                "format": "json", "utf8": 1},
    )
    if error:
        return error
    results = search_data.get("query", {}).get("search", [])
    if not results:
        return f"No se encontró ninguna página para '{query}'."
    title = results[0]["title"]
    summary_data, error = _wikipedia_get_json(f"{WIKIPEDIA_SUMMARY_URL}/{quote(title)}")
    if error:
        return error
    extract = summary_data.get("extract")
    if not extract:
        return f"Wikipedia no entregó un resumen disponible para '{title}'."
    return _limitar_oraciones(extract, max_oraciones=2)


def crear_agente_b(llm, wikipedia_real: bool):
    """Arma el AgentExecutor del notebook. El prompt ya estaba definido localmente en el notebook
    (antes era `hub.pull("hwchase17/openai-tools-agent")`), así que no hace falta red ni LangSmith."""
    from langchain_classic.agents import AgentExecutor, create_openai_tools_agent, tool
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

    @tool
    def get_wikipedia_summary(query: str) -> str:
        """Busca en Wikipedia un tema y devuelve un resumen de 2 frases. Es ideal para obtener información sobre personas, lugares o conceptos históricos y científicos."""
        return _resumen_wikipedia_real(query) if wikipedia_real else RESUMEN_FIJO

    tools = [get_wikipedia_summary]
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant"),
        MessagesPlaceholder("chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])
    agent = create_openai_tools_agent(llm, tools, prompt)
    # El notebook usa max_iterations por defecto (15); aquí 5 para acotar la cuota si el modelo
    # entra en bucle. Un intento que no termina en 5 pasos cuenta como fallo de todos modos.
    return AgentExecutor(agent=agent, tools=tools, max_iterations=5, return_intermediate_steps=True)


def prueba_b(agente) -> tuple[bool, str]:
    resultado = agente.invoke({"input": CONSULTA_WIKIPEDIA, "chat_history": []})
    pasos = resultado.get("intermediate_steps", [])
    usadas = [accion for accion, _ in pasos if accion.tool == "get_wikipedia_summary"]
    salida = resultado.get("output") or ""
    if not usadas:
        return False, "no usó la herramienta"
    entrada = usadas[0].tool_input
    query = entrada.get("query") if isinstance(entrada, dict) else entrada
    if not (isinstance(query, str) and query.strip()):
        return False, f"argumentos inválidos: {entrada!r:.80}"
    if "Agent stopped" in salida:
        return False, "no terminó en 5 iteraciones"
    if "curie" not in salida.lower():
        return False, f"respuesta final sin Marie Curie: {salida!r:.80}"
    return True, f"{len(pasos)} paso(s), query={query!r}"


# =====================================================================================
# Prueba C: copiada de RA2/IL2.2/3-herramientas-externas.ipynb (celdas 7, 9, 11 y 14)
# =====================================================================================

# `herramientas` de la celda 7, sin cambios.
HERRAMIENTAS_C = [
    {
        "type": "function",
        "function": {
            "name": "calculadora",
            "description": "Realiza operaciones matematicas basicas. Soporta suma, resta, multiplicacion, division y potencia.",
            "parameters": {
                "type": "object",
                "properties": {
                    "operacion": {
                        "type": "string",
                        "enum": ["suma", "resta", "multiplicacion", "division", "potencia"],
                        "description": "La operacion matematica a realizar"
                    },
                    "a": {"type": "number", "description": "Primer operando"},
                    "b": {"type": "number", "description": "Segundo operando"}
                },
                "required": ["operacion", "a", "b"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "clima",
            "description": "Simula la consulta del clima actual para una ciudad dada. Retorna temperatura, condicion y humedad.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ciudad": {"type": "string", "description": "Nombre de la ciudad para consultar el clima"}
                },
                "required": ["ciudad"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "tomar_nota",
            "description": "Guarda una nota con un titulo y contenido. Util para recordar informacion importante.",
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {"type": "string", "description": "Titulo breve de la nota"},
                    "contenido": {"type": "string", "description": "Contenido detallado de la nota"}
                },
                "required": ["titulo", "contenido"]
            }
        }
    }
]
# Mensaje de sistema de `ejecutar_agente` (celda 11) y consulta del "Ejemplo 3" (celda 14).
SISTEMA_C = (
    "Eres un asistente util que puede usar herramientas para ayudar al usuario. "
    "Cuando necesites realizar calculos, consultar el clima o tomar notas, "
    "usa las herramientas disponibles. Responde siempre en espanol."
)
CONSULTA_C = "Consulta el clima en Concepcion y toma nota del resultado con el titulo 'Clima Concepcion'"


def _funciones_c() -> dict[str, Callable[..., str]]:
    """Funciones de la celda 9. Única diferencia: `clima` usa un generador con semilla fija
    para que todos los intentos vean el mismo dato (el notebook usa `random` global)."""
    rng = random.Random(0)
    notas: list[dict] = []

    def ejecutar_calculadora(operacion: str, a: float, b: float) -> str:
        operaciones = {
            "suma": lambda x, y: x + y,
            "resta": lambda x, y: x - y,
            "multiplicacion": lambda x, y: x * y,
            "division": lambda x, y: x / y if y != 0 else "Error: division por cero",
            "potencia": lambda x, y: x ** y,
        }
        if operacion not in operaciones:
            return json.dumps({"error": f"Operacion '{operacion}' no soportada"})
        return json.dumps({"operacion": operacion, "a": a, "b": b, "resultado": operaciones[operacion](a, b)})

    def ejecutar_clima(ciudad: str) -> str:
        condiciones = ["Soleado", "Nublado", "Lluvioso", "Parcialmente nublado", "Despejado"]
        return json.dumps({
            "ciudad": ciudad,
            "temperatura_celsius": round(rng.uniform(5, 35), 1),
            "condicion": rng.choice(condiciones),
            "humedad_porcentaje": rng.randint(30, 90),
            "viento_kmh": round(rng.uniform(0, 50), 1),
        })

    def ejecutar_tomar_nota(titulo: str, contenido: str) -> str:
        nota = {"id": len(notas) + 1, "titulo": titulo, "contenido": contenido,
                "fecha": datetime.now().isoformat()}
        notas.append(nota)
        return json.dumps({"mensaje": f"Nota '{titulo}' guardada exitosamente", "id": nota["id"]})

    return {"calculadora": ejecutar_calculadora, "clima": ejecutar_clima, "tomar_nota": ejecutar_tomar_nota}


def _sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _mensaje_asistente(mensaje, proveedor: str) -> dict:
    """El notebook reenvía el objeto del SDK `groq`, que se serializa con lo que mandó el servidor.
    Aquí se arma el dict a mano: Mistral rechaza campos desconocidos, y en Groq se conserva
    `reasoning` (gpt-oss) para que el historial sea el mismo que en el notebook."""
    datos = {"role": "assistant", "content": mensaje.content,
             "tool_calls": [llamada.model_dump(exclude_none=True) for llamada in mensaje.tool_calls]}
    razonamiento = getattr(mensaje, "reasoning", None)
    if proveedor == "groq" and razonamiento:
        datos["reasoning"] = razonamiento
    return datos


def prueba_c(cliente, modelo: str, extra: dict, proveedor: str) -> tuple[bool, str]:
    """Bucle de `ejecutar_agente` (celda 11) SIN sus reintentos ante `tool_use_failed`: un 400
    cuenta como fallo, porque es justo lo que se mide."""
    funciones = _funciones_c()
    mensajes: list = [{"role": "system", "content": SISTEMA_C}, {"role": "user", "content": CONSULTA_C}]
    traza: list[tuple[int, str, dict]] = []  # (iteración, herramienta, argumentos)
    resultado_clima = None
    iteracion_clima = None
    for iteracion in range(1, 6):  # max_iteraciones = 5, como el notebook
        respuesta = cliente.chat.completions.create(
            model=modelo, messages=mensajes, tools=HERRAMIENTAS_C, tool_choice="auto", **extra
        )
        mensaje = respuesta.choices[0].message
        if not mensaje.tool_calls:
            return _evaluar_c(traza, resultado_clima, iteracion_clima, mensaje.content or "")
        mensajes.append(_mensaje_asistente(mensaje, proveedor))
        for llamada in mensaje.tool_calls:
            nombre = llamada.function.name
            try:
                argumentos = json.loads(llamada.function.arguments or "{}")
            except json.JSONDecodeError:
                return False, f"{nombre}: argumentos no son JSON"
            if not isinstance(argumentos, dict):
                argumentos = {}
            argumentos = {k: v for k, v in argumentos.items() if k}  # saneo de la celda 11
            traza.append((iteracion, nombre, argumentos))
            if nombre not in funciones:
                resultado = json.dumps({"error": f"Funcion '{nombre}' no encontrada"})
            else:
                try:
                    resultado = funciones[nombre](**argumentos)
                except TypeError as e:  # en el notebook esto rompe la celda
                    return False, f"{nombre}: argumentos que no calzan con la función ({e})"
            if nombre == "clima" and resultado_clima is None:
                resultado_clima, iteracion_clima = json.loads(resultado), iteracion
            mensajes.append({"role": "tool", "tool_call_id": llamada.id, "content": resultado})
    return False, "se alcanzó el límite de 5 iteraciones"


def _evaluar_c(traza, clima, iteracion_clima, final: str) -> tuple[bool, str]:
    resumen = " -> ".join(nombre for _, nombre, _ in traza) or "ninguna"
    climas = [a for _, n, a in traza if n == "clima" and "concepci" in _sin_tildes(str(a.get("ciudad", "")))]
    if not climas:
        return False, f"no consultó el clima de Concepcion (llamadas: {resumen})"
    notas = [(i, a) for i, n, a in traza if n == "tomar_nota"]
    if not notas:
        return False, f"no tomó la nota (llamadas: {resumen})"
    iteracion_nota, nota = notas[0]
    if iteracion_nota <= iteracion_clima:
        return False, "tomó la nota en el mismo paso que el clima, sin conocer el resultado"
    if "clima concepci" not in _sin_tildes(str(nota.get("titulo", ""))):
        return False, f"título de nota inesperado: {nota.get('titulo')!r}"
    contenido = _sin_tildes(str(nota.get("contenido", "")))
    temperatura = str(clima["temperatura_celsius"])
    datos = [temperatura, temperatura.replace(".", ","), _sin_tildes(clima["condicion"])]
    if not any(d in contenido for d in datos):
        return False, "la nota no recoge el resultado del clima"
    if not final.strip():
        return False, "sin respuesta final"
    return True, f"llamadas: {resumen}"


# =====================================================================================
# Transporte medido: ritmo entre peticiones, reintento ante 429 y contadores
# =====================================================================================

@dataclass
class Contador:
    llamadas: int = 0          # peticiones HTTP enviadas (incluye reintentos)
    errores_400: int = 0
    tool_use_failed: int = 0   # subconjunto de los 400
    reintentos_429: int = 0    # 429 que se esperaron y reintentaron
    tokens: int = 0


class Ritmo:
    """Espacia las peticiones: compartido por todos los modelos, porque el límite de Mistral es
    por cuenta. El de Groq es por modelo, pero espaciar de más solo cuesta tiempo."""

    def __init__(self, pausa: float, dormir: Callable[[float], None] = time.sleep):
        self.pausa, self.dormir, self._ultima = pausa, dormir, None

    def esperar_turno(self) -> None:
        if self._ultima is not None:
            falta = self.pausa - (time.monotonic() - self._ultima)
            if falta > 0:
                self.dormir(falta)
        self._ultima = time.monotonic()


class TransporteMedido(httpx.BaseTransport):
    def __init__(self, interno: httpx.BaseTransport, ritmo: Ritmo, contador: Contador,
                 max_reintentos_429: int = 5, espera_max: float = 120.0):
        self.interno, self.ritmo, self.contador = interno, ritmo, contador
        self.max_reintentos_429, self.espera_max = max_reintentos_429, espera_max

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        for reintento in range(self.max_reintentos_429 + 1):
            self.ritmo.esperar_turno()
            self.contador.llamadas += 1
            respuesta = self.interno.handle_request(request)
            respuesta.read()
            if respuesta.status_code != 429:
                break
            espera = _segundos_retry_after(respuesta, reintento)
            if reintento == self.max_reintentos_429 or espera > self.espera_max:
                # Se devuelve el 429 tal cual: el SDK lanza RateLimitError y medir() detiene el modelo.
                # (Una excepción propia aquí la envolvería el SDK como APIConnectionError.)
                break
            self.contador.reintentos_429 += 1
            respuesta.close()
            self.ritmo.dormir(espera)
        if respuesta.status_code == 400:
            self.contador.errores_400 += 1
        if respuesta.status_code != 200 or b"tool_use_failed" in respuesta.content:
            # En streaming (prueba B) el error puede llegar dentro de un 200, como evento SSE.
            self.contador.tool_use_failed += b"tool_use_failed" in respuesta.content
        else:
            self.contador.tokens += _tokens(respuesta)
        return respuesta

    def close(self) -> None:
        self.interno.close()


def _tokens(respuesta: httpx.Response) -> int:
    """total_tokens de una respuesta normal o de un stream SSE. LangChain usa streaming en el
    AgentExecutor; Groq manda el uso en `x_groq.usage` del último trozo, Mistral en `usage`."""
    if "text/event-stream" not in respuesta.headers.get("content-type", ""):
        try:
            return int((respuesta.json().get("usage") or {}).get("total_tokens") or 0)
        except (ValueError, AttributeError):
            return 0
    total = 0
    for linea in respuesta.text.splitlines():
        if not linea.startswith("data:") or linea.strip() == "data: [DONE]":
            continue
        try:
            trozo = json.loads(linea[5:])
        except ValueError:
            continue
        uso = trozo.get("usage") or (trozo.get("x_groq") or {}).get("usage") or {}
        total = int(uso.get("total_tokens") or total)
    return total


def _segundos_retry_after(respuesta: httpx.Response, reintento: int) -> float:
    try:
        return float(respuesta.headers["retry-after"])
    except (KeyError, ValueError):
        return min(60.0, 5.0 * 2 ** reintento)


# =====================================================================================
# Proveedor simulado (--simular): responde como la API tipo OpenAI, sin red, determinista
# =====================================================================================

class TransporteSimulado(httpx.BaseTransport):
    """Modelo `*perfecto*`: siempre llama bien. Modelo `*irregular*`: la 1.ª petición da 429
    (Retry-After 0) y cada 4.ª da 400 tool_use_failed. Modelo `*agotado*`: siempre 429 con
    Retry-After de una hora (cuota diaria agotada). Elige qué hacer leyendo los mensajes."""

    def __init__(self):
        self.peticiones: dict[str, int] = {}

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        cuerpo = json.loads(request.content)
        modelo = cuerpo["model"]
        n = self.peticiones[modelo] = self.peticiones.get(modelo, 0) + 1
        if "agotado" in modelo:
            return httpx.Response(429, headers={"retry-after": "3600"},
                                  json={"error": {"message": "Rate limit reached (simulado)",
                                                  "code": "rate_limit_exceeded"}})
        if "irregular" in modelo:
            if n == 1:
                return httpx.Response(429, headers={"retry-after": "0"},
                                      json={"error": {"message": "Rate limit reached (simulado)"}})
            if n % 4 == 0:
                return httpx.Response(400, json={"error": {
                    "message": "Failed to call a function. Please adjust your prompt.",
                    "type": "invalid_request_error", "code": "tool_use_failed"}})
        datos = self._responder(modelo, cuerpo)
        if not cuerpo.get("stream"):
            return httpx.Response(200, json=datos)
        # ChatOpenAI dentro del AgentExecutor pide streaming: se responde en trozos SSE.
        mensaje = datos["choices"][0]["message"]
        delta = {"role": "assistant", "content": mensaje["content"] or ""}
        if mensaje.get("tool_calls"):
            delta["tool_calls"] = [{"index": i, **tc} for i, tc in enumerate(mensaje["tool_calls"])]
        base = {"id": "sim", "object": "chat.completion.chunk", "created": 0, "model": modelo}
        trozos = [
            {**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
            {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": datos["choices"][0]["finish_reason"]}],
             "x_groq": {"usage": datos["usage"]}},
        ]
        sse = "".join(f"data: {json.dumps(t)}\n\n" for t in trozos) + "data: [DONE]\n\n"
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=sse.encode())

    @staticmethod
    def _responder(modelo: str, cuerpo: dict) -> dict:
        nombres = [t["function"]["name"] for t in cuerpo.get("tools", [])]
        mensajes = cuerpo["messages"]
        previas = [tc["function"]["name"] for m in mensajes if m.get("role") == "assistant"
                   for tc in (m.get("tool_calls") or [])]
        resultados = [m["content"] for m in mensajes if m.get("role") == "tool"]
        llamada = None
        if "get_wikipedia_summary" in nombres and not previas:
            llamada = ("get_wikipedia_summary", {"query": "Marie Curie"})
        elif "clima" in nombres and "clima" not in previas:
            llamada = ("clima", {"ciudad": "Concepcion"})
        elif "tomar_nota" in nombres and "tomar_nota" not in previas:
            clima = json.loads(resultados[-1])
            contenido = f"Concepcion: {clima['temperatura_celsius']} °C, {clima['condicion']}"
            llamada = ("tomar_nota", {"titulo": "Clima Concepcion", "contenido": contenido})
        if llamada:
            mensaje = {"role": "assistant", "content": None, "tool_calls": [{
                "id": f"call_{len(previas)}", "type": "function",
                "function": {"name": llamada[0], "arguments": json.dumps(llamada[1])}}]}
        else:
            mensaje = {"role": "assistant", "content": "Listo. " + " | ".join(map(str, resultados))}
        return {
            "id": "sim", "object": "chat.completion", "created": 0, "model": modelo,
            "choices": [{"index": 0, "message": mensaje,
                         "finish_reason": "tool_calls" if llamada else "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
        }


# =====================================================================================
# Orquestación
# =====================================================================================

@dataclass
class Resultado:
    modelo: str
    prueba: str
    intentos: int
    ejecutados: int = 0
    aciertos: int = 0
    otros_errores: int = 0
    cuota_agotada: bool = False
    contador: Contador = field(default_factory=Contador)
    detalles: list[str] = field(default_factory=list)


NOMBRES_PRUEBA = {
    "A": "SDK crudo, esquema a mano, prompt en español",
    "B": "LangChain create_openai_tools_agent + AgentExecutor",
    "C": "Cadena multi-paso clima -> tomar_nota",
}


def _clave(proveedor: str) -> str:
    import os

    from dotenv import load_dotenv

    if (RAIZ / ".env").exists():
        load_dotenv(RAIZ / ".env")
    variable = PROVEEDORES[proveedor]["variable_clave"]
    clave = os.getenv(variable, "").strip()
    if not clave:
        sys.exit(f"Falta {variable} (variable de entorno o .env en la raíz del repo).")
    return clave


def medir(args, dormir: Callable[[float], None] = time.sleep, salida=sys.stderr) -> dict:
    import openai

    config = PROVEEDORES[args.proveedor]
    clave = "simulada" if args.simular else _clave(args.proveedor)
    ritmo = Ritmo(args.pausa, dormir)
    simulado = TransporteSimulado() if args.simular else None
    # Groq: los notebooks de LangChain pasan reasoning_effort="low" (ver CLAUDE.md). El SDK crudo no.
    extra_lc = {"reasoning_effort": "low"} if args.proveedor == "groq" else {}

    resultados: list[Resultado] = []
    for modelo in args.modelos:
        agotado = False
        for prueba in args.pruebas:
            intentos = args.intentos or INTENTOS_POR_DEFECTO[prueba]
            res = Resultado(modelo, prueba, intentos)
            resultados.append(res)
            if agotado:
                res.cuota_agotada = True
                continue
            interno = simulado if simulado else httpx.HTTPTransport()
            transporte = TransporteMedido(interno, ritmo, res.contador, espera_max=args.espera_max_429)
            http = httpx.Client(transport=transporte, timeout=args.timeout)
            if prueba == "B":
                from langchain_openai import ChatOpenAI

                llm = ChatOpenAI(model=modelo, base_url=config["base_url"], api_key=clave, temperature=0,
                                 timeout=args.timeout, max_retries=0, http_client=http, **extra_lc)
                agente = crear_agente_b(llm, args.wikipedia_real)
                ejecutar = lambda: prueba_b(agente)  # noqa: E731
            else:
                cliente = openai.OpenAI(base_url=config["base_url"], api_key=clave, timeout=args.timeout,
                                        max_retries=0, http_client=http)
                if prueba == "A":
                    ejecutar = lambda: prueba_a(cliente, modelo, {})  # noqa: E731
                else:
                    ejecutar = lambda: prueba_c(cliente, modelo, {}, args.proveedor)  # noqa: E731

            for i in range(1, intentos + 1):
                try:
                    ok, detalle = ejecutar()
                except openai.RateLimitError as e:
                    ok, agotado = False, True
                    detalle = f"cuota agotada: 429 tras {res.contador.reintentos_429} reintento(s) ({_resumen_error(e)})"
                except openai.APIStatusError as e:
                    ok, detalle = False, f"HTTP {e.status_code}: {_resumen_error(e)}"
                    if e.status_code != 400:
                        res.otros_errores += 1
                except (openai.APIConnectionError, httpx.HTTPError) as e:
                    ok, detalle = False, f"conexión/timeout: {type(e).__name__}"
                    res.otros_errores += 1
                except openai.APIError as e:  # p. ej. un error dentro del stream SSE
                    ok, detalle = False, f"{type(e).__name__}: {str(e)[:80]}"
                    if "tool_use_failed" not in str(e):
                        res.otros_errores += 1
                if agotado:
                    res.cuota_agotada = True
                    res.detalles.append(detalle)
                    print(f"[{modelo} {prueba} {i}/{intentos}] {detalle} -> se detiene este modelo", file=salida)
                    break
                res.ejecutados += 1
                res.aciertos += ok
                res.detalles.append(("OK  " if ok else "FALLA ") + detalle)
                print(f"[{modelo} {prueba} {i}/{intentos}] {'OK' if ok else 'FALLA'} {detalle}", file=salida)
            http.close()

    return {
        "fecha": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "proveedor": "simulado" if args.simular else args.proveedor,
        "base_url": None if args.simular else config["base_url"],
        "pausa_s": args.pausa,
        "wikipedia_real": args.wikipedia_real,
        "versiones": _versiones(),
        "resultados": [
            {**{k: v for k, v in asdict(r).items() if k != "contador"}, **asdict(r.contador)}
            for r in resultados
        ],
    }


def _resumen_error(e) -> str:
    try:
        error = e.body.get("error", e.body) if isinstance(e.body, dict) else {}
        return str(error.get("code") or error.get("type") or "")[:60] or type(e).__name__
    except AttributeError:
        return type(e).__name__


def _versiones() -> dict[str, str]:
    versiones = {"python": sys.version.split()[0]}
    for paquete in PAQUETES:
        try:
            versiones[paquete] = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            versiones[paquete] = "no instalado"
    return versiones


def a_markdown(informe: dict) -> str:
    lineas = [
        f"Medición de tool calling · proveedor **{informe['proveedor']}** · {informe['fecha']}",
        "",
        "| Modelo | Prueba | Aciertos | 400 (tool_use_failed) | 429 reintentados | Otros errores | Llamadas | Tokens |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in informe["resultados"]:
        aciertos = f"{r['aciertos']}/{r['ejecutados']}"
        if r["ejecutados"] < r["intentos"]:
            aciertos += f" (de {r['intentos']}; cuota agotada)" if r["cuota_agotada"] else f" (de {r['intentos']})"
        lineas.append(
            f"| `{r['modelo']}` | {r['prueba']}: {NOMBRES_PRUEBA[r['prueba']]} | {aciertos} "
            f"| {r['errores_400']} ({r['tool_use_failed']}) | {r['reintentos_429']} | {r['otros_errores']} "
            f"| {r['llamadas']} | {r['tokens']} |"
        )
    versiones = " · ".join(f"{k} {v}" for k, v in informe["versiones"].items())
    lineas += ["", f"Pausa entre llamadas: {informe['pausa_s']} s · {versiones}"]
    return "\n".join(lineas)


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--proveedor", choices=sorted(PROVEEDORES), default="groq")
    p.add_argument("--modelos", help="separados por coma (por defecto, los del proveedor)")
    p.add_argument("--pruebas", default="A,B,C", help="subconjunto de A,B,C (por defecto, las tres)")
    p.add_argument("--intentos", type=int, help="intentos por prueba (por defecto A=10, B=6, C=4)")
    p.add_argument("--pausa", type=float, help="segundos mínimos entre peticiones (groq 3, mistral 31)")
    p.add_argument("--timeout", type=float, default=60.0, help="timeout por petición, en segundos")
    p.add_argument("--espera-max-429", type=float, default=120.0,
                   help="si un 429 pide esperar más que esto, se da la cuota por agotada")
    p.add_argument("--wikipedia-real", action="store_true",
                   help="prueba B: consultar Wikipedia de verdad en vez del resumen fijo")
    p.add_argument("--json", type=Path, help="guarda también el informe completo en JSON")
    p.add_argument("--simular", action="store_true", help="proveedor falso determinista, sin red ni claves")
    return p


def main(argv: list[str] | None = None, dormir: Callable[[float], None] = time.sleep) -> int:
    args = construir_parser().parse_args(argv)
    por_defecto = MODELOS_SIMULADOS if args.simular else PROVEEDORES[args.proveedor]["modelos"]
    args.modelos = [m.strip() for m in (args.modelos or por_defecto).split(",") if m.strip()]
    args.pruebas = [x.strip().upper() for x in args.pruebas.split(",") if x.strip()]
    if invalidas := [x for x in args.pruebas if x not in NOMBRES_PRUEBA]:
        sys.exit(f"Pruebas desconocidas: {invalidas}. Usa A, B y/o C.")
    if args.pausa is None:
        args.pausa = 0.0 if args.simular else PROVEEDORES[args.proveedor]["pausa"]

    previstas = sum(LLAMADAS_TIPICAS[x] * (args.intentos or INTENTOS_POR_DEFECTO[x]) for x in args.pruebas)
    total = previstas * len(args.modelos)
    print(f"Llamadas previstas: ~{total} ({previstas} por modelo, sin contar reintentos); "
          f"duración mínima por la pausa: ~{total * args.pausa / 60:.0f} min.", file=sys.stderr)

    informe = medir(args, dormir=dormir)
    print(a_markdown(informe))
    if args.json:
        args.json.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nInforme JSON: {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
