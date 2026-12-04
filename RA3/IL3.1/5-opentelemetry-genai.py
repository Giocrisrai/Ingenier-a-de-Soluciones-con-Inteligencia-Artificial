"""
IL3.1 / IL3.2: Trazas estándar de un agente con OpenTelemetry (convenciones GenAI)
==================================================================================
Hasta ahora RA3 midió con un recolector propio. Aquí el MISMO tipo de agente
(`create_agent` de RA2) se instrumenta con OpenTelemetry, el estándar que leen
LangSmith, Langfuse, Arize Phoenix, Jaeger o Grafana Tempo. Los atributos siguen
las convenciones semánticas GenAI (`gen_ai.*`):

    invoke_agent soporte                 <- span raíz: una petición del usuario
    ├── chat openai/gpt-oss-20b          <- cada llamada al LLM (tokens, modelo, finish_reason)
    ├── execute_tool buscar_pedido       <- cada herramienta (nombre, id de la llamada, error)
    └── chat openai/gpt-oss-20b

Las convenciones GenAI siguen en estado "Development": los nombres pueden cambiar.
Referencia: https://opentelemetry.io/docs/specs/semconv/gen-ai/

Cómo se instrumenta: un *middleware* de LangChain 1.x (`wrap_model_call`,
`wrap_tool_call`) abre un span alrededor de cada llamada. No hace falta tocar las
herramientas ni el modelo.

Exportadores:
  - JSONL (siempre): un span por línea en `--salida`. Lo leen el notebook de análisis
    de logs (RA3/IL3.2/3-analisis-logs-pandas.ipynb) y el dashboard
    (RA3/IL3.1/6-dashboard-streamlit.py).
  - Consola (`--consola`): el ConsoleSpanExporter de OpenTelemetry.
  - OTLP/HTTP (opcional): si defines OTEL_EXPORTER_OTLP_ENDPOINT, los spans viajan
    también a Phoenix, Langfuse o Jaeger. Ver RA3/IL3.1/README.md.

Escenarios con fallas inyectadas (para que haya algo que encontrar en los logs):
  normal, herramienta_lenta, herramienta_falla (error transitorio), bucle (el agente
  repite la herramienta) y sin_resultados (RAG vacío).

Variantes (para el informe de mejoras con evidencia, antes/después):
  base      sin protecciones
  mejorada  reintento de herramientas + límite de llamadas a herramientas y al modelo

Uso:
  uv run python RA3/IL3.1/5-opentelemetry-genai.py                  # simulado si no hay GROQ_API_KEY
  uv run python RA3/IL3.1/5-opentelemetry-genai.py --corridas 40 --variante mejorada
  uv run python RA3/IL3.1/5-opentelemetry-genai.py --consola --corridas 2
  OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:6006 uv run python RA3/IL3.1/5-opentelemetry-genai.py

Con GROQ_API_KEY usa Groq de verdad (GROQ_MODEL_FAST): 20 corridas gastan del orden
de 30-60 mil tokens. Para no gastar cuota: --simulado.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ModelFallbackMiddleware,
    ToolCallLimitMiddleware,
    ToolRetryMiddleware,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from opentelemetry.semconv._incubating.attributes import gen_ai_attributes as GA
from opentelemetry.trace import SpanKind, Status, StatusCode

AQUI = Path(__file__).resolve().parent
SALIDA_POR_DEFECTO = AQUI / "salidas" / "trazas.jsonl"
NOMBRE_AGENTE = "soporte"
PROVEEDOR = "groq"

ESCENARIOS = {
    # escenario: (peso en la mezcla, pregunta del usuario)
    "normal": (0.50, "¿En qué estado está mi pedido A-1001?"),
    "herramienta_lenta": (0.15, "¿Cuándo llega el pedido A-2002?"),
    "herramienta_falla": (0.15, "Revisa el pedido A-3003, por favor."),
    "bucle": (0.10, "Explícame todas las condiciones de devolución, una por una."),
    "sin_resultados": (0.10, "¿Cuál es la política para llevar mascotas a la tienda?"),
}


# ---------------------------------------------------------------------------
# 1. Exportador JSONL: un span = una línea. Es el "log" que se analiza después.
# ---------------------------------------------------------------------------

def _iso(nanos: int) -> str:
    return datetime.fromtimestamp(nanos / 1e9, tz=timezone.utc).isoformat()


def span_a_registro(span: ReadableSpan) -> dict[str, Any]:
    """Convierte un span terminado en un dict plano y estable (el contrato del JSONL)."""
    ctx = span.get_span_context()
    atributos = dict(span.attributes or {})
    # Los atributos de tipo secuencia llegan como tuplas: a lista para JSON.
    atributos = {k: list(v) if isinstance(v, tuple) else v for k, v in atributos.items()}
    error = None
    if span.status.status_code == StatusCode.ERROR:
        error = span.status.description or atributos.get("error.type") or "error"
    return {
        "trace_id": format(ctx.trace_id, "032x"),
        "span_id": format(ctx.span_id, "016x"),
        "parent_span_id": format(span.parent.span_id, "016x") if span.parent else None,
        "nombre": span.name,
        "operacion": atributos.get(GA.GEN_AI_OPERATION_NAME),
        "inicio": _iso(span.start_time),
        "fin": _iso(span.end_time),
        "duracion_ms": round((span.end_time - span.start_time) / 1e6, 3),
        "estado": span.status.status_code.name,
        "error": error,
        "atributos": atributos,
    }


class ExportadorJSONL(SpanExporter):
    """Escribe cada span terminado como una línea JSON (formato de log estructurado)."""

    def __init__(self, ruta: Path, sobrescribir: bool = True):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        if sobrescribir:
            self.ruta.write_text("", encoding="utf-8")

    def export(self, spans) -> SpanExportResult:
        with self.ruta.open("a", encoding="utf-8") as f:
            for span in spans:
                f.write(json.dumps(span_a_registro(span), ensure_ascii=False) + "\n")
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        pass


def configurar_tracer(salida: Path, consola: bool = False) -> TracerProvider:
    """Crea un TracerProvider propio (no el global) con los exportadores pedidos."""
    proveedor = TracerProvider(
        resource=Resource.create({"service.name": "isy0101-agente-soporte", "service.version": "2027.1"})
    )
    # SimpleSpanProcessor exporta al cerrar cada span: simple y determinista para clase.
    # En producción se usa BatchSpanProcessor (agrupa y no bloquea la petición).
    proveedor.add_span_processor(SimpleSpanProcessor(ExportadorJSONL(salida)))
    if consola:
        proveedor.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        # Lee endpoint y cabeceras (p. ej. Authorization de Langfuse) de las variables OTEL_*.
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        proveedor.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        print("Exportando también por OTLP a", os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
              or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"))
    return proveedor


# ---------------------------------------------------------------------------
# 2. Middleware de trazas: un span por llamada al modelo y por herramienta.
# ---------------------------------------------------------------------------

def nombre_modelo(modelo: Any) -> str:
    return getattr(modelo, "model_name", None) or getattr(modelo, "model", None) or type(modelo).__name__


def proveedor_de(modelo: Any) -> str:
    """gen_ai.provider.name: con respaldo, una misma petición puede pasar por dos proveedores."""
    return "mistral_ai" if "mistral" in str(getattr(modelo, "openai_api_base", "") or "") else PROVEEDOR


class MiddlewareOTel(AgentMiddleware):
    """Abre spans `chat <modelo>` y `execute_tool <herramienta>` con atributos gen_ai.*."""

    def __init__(self, tracer: trace.Tracer):
        super().__init__()
        self.tracer = tracer

    def wrap_model_call(self, request, handler):
        modelo = nombre_modelo(request.model)
        with self.tracer.start_as_current_span(f"chat {modelo}", kind=SpanKind.CLIENT) as span:
            span.set_attribute(GA.GEN_AI_OPERATION_NAME, "chat")
            span.set_attribute(GA.GEN_AI_PROVIDER_NAME, proveedor_de(request.model))
            span.set_attribute(GA.GEN_AI_REQUEST_MODEL, modelo)
            temperatura = getattr(request.model, "temperature", None)
            if temperatura is not None:
                span.set_attribute(GA.GEN_AI_REQUEST_TEMPERATURE, float(temperatura))
            try:
                respuesta = handler(request)
            except Exception as e:
                span.record_exception(e)
                span.set_attribute("error.type", type(e).__name__)
                span.set_status(Status(StatusCode.ERROR, f"{type(e).__name__}: {e}"))
                raise
            mensajes = getattr(respuesta, "result", None) or [respuesta]
            ultimo = mensajes[-1]
            uso = getattr(ultimo, "usage_metadata", None) or {}
            span.set_attribute(GA.GEN_AI_USAGE_INPUT_TOKENS, int(uso.get("input_tokens", 0)))
            span.set_attribute(GA.GEN_AI_USAGE_OUTPUT_TOKENS, int(uso.get("output_tokens", 0)))
            meta = getattr(ultimo, "response_metadata", None) or {}
            span.set_attribute(GA.GEN_AI_RESPONSE_MODEL, meta.get("model_name", modelo))
            fin = "tool_calls" if getattr(ultimo, "tool_calls", None) else meta.get("finish_reason", "stop")
            span.set_attribute(GA.GEN_AI_RESPONSE_FINISH_REASONS, [fin])
            return respuesta

    def wrap_tool_call(self, request, handler):
        llamada = request.tool_call
        nombre = llamada["name"]
        with self.tracer.start_as_current_span(f"execute_tool {nombre}", kind=SpanKind.INTERNAL) as span:
            span.set_attribute(GA.GEN_AI_OPERATION_NAME, "execute_tool")
            span.set_attribute(GA.GEN_AI_TOOL_NAME, nombre)
            span.set_attribute(GA.GEN_AI_TOOL_TYPE, "function")
            span.set_attribute(GA.GEN_AI_TOOL_CALL_ID, llamada.get("id") or "")
            try:
                resultado = handler(request)
            except Exception as e:
                # Se marca y se vuelve a lanzar: así un ToolRetryMiddleware externo puede reintentar
                # y cada intento queda como un span propio.
                span.record_exception(e)
                span.set_attribute("error.type", type(e).__name__)
                span.set_status(Status(StatusCode.ERROR, f"{type(e).__name__}: {e}"))
                raise
            if isinstance(resultado, ToolMessage) and resultado.status == "error":
                span.set_attribute("error.type", "ToolError")
                span.set_status(Status(StatusCode.ERROR, str(resultado.content)[:200]))
            return resultado


# ---------------------------------------------------------------------------
# 3. El agente de soporte (empresa ficticia "Andes Retail") con fallas inyectadas.
# ---------------------------------------------------------------------------

class Fallas:
    """Estado compartido por las herramientas para inyectar fallas según el escenario."""

    escenario = "normal"
    escala_tiempo = 1.0
    intentos_buscar = 0
    rng = random.Random(0)

    @classmethod
    def dormir(cls, segundos: float) -> None:
        time.sleep(segundos * cls.escala_tiempo)


PEDIDOS = {
    "A-1001": "En reparto, llega hoy antes de las 20:00.",
    "A-2002": "Despachado desde Santiago, llega en 2 días hábiles.",
    "A-3003": "Entregado el lunes; firmó la conserjería.",
}
POLITICAS = {
    "devoluciones": "30 días desde la compra, con boleta y producto sin uso.",
    "garantia": "6 meses legales; 12 meses en electrónica de marca propia.",
    "despacho": "Gratis sobre $40.000 en la Región Metropolitana.",
}


@tool
def buscar_pedido(codigo: str) -> str:
    """Busca el estado de un pedido por su código (formato A-0000)."""
    Fallas.dormir(Fallas.rng.uniform(0.04, 0.12))
    if Fallas.escenario == "herramienta_lenta":
        Fallas.dormir(Fallas.rng.uniform(1.5, 2.5))
    if Fallas.escenario == "herramienta_falla":
        Fallas.intentos_buscar += 1
        if Fallas.intentos_buscar == 1:  # error transitorio: el primer intento falla
            raise ConnectionError("servicio de pedidos no disponible (HTTP 503)")
    return PEDIDOS.get(codigo.strip().upper(), f"No existe el pedido {codigo}.")


@tool
def consultar_politica(tema: str) -> str:
    """Busca en las políticas de la empresa (devoluciones, garantía, despacho)."""
    Fallas.dormir(Fallas.rng.uniform(0.05, 0.15))
    if Fallas.escenario == "bucle":
        # Respuesta ambigua que invita a volver a consultar: así nacen los bucles reales.
        return "Resultado parcial. Hay más condiciones: vuelve a consultar con un tema más específico."
    for clave, texto in POLITICAS.items():
        if clave in tema.lower():
            return texto
    return "Sin resultados para ese tema."


HERRAMIENTAS = [buscar_pedido, consultar_politica]


class LLMSimuladoSoporte(BaseChatModel):
    """LLM simulado *reactivo*: decide según el último mensaje, como haría un agente real.

    Produce `usage_metadata` y latencias plausibles para que las trazas tengan números.
    """

    model_name: str = "simulado/gpt-oss-20b"
    temperature: float = 0.2
    escenario: str = "normal"
    semilla: int = 0

    @property
    def _llm_type(self) -> str:
        return "simulado-soporte"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs) -> ChatResult:
        rng = random.Random(f"{self.semilla}-{len(messages)}")
        Fallas.dormir(rng.uniform(0.15, 0.45))
        entrada = sum(len(str(m.content)) for m in messages) // 4 + 180  # ~4 caracteres por token
        ultimo = messages[-1]
        if isinstance(ultimo, HumanMessage):
            texto = str(ultimo.content)
            if "pedido" in texto:
                codigo = next((p for p in texto.replace("?", " ").replace(",", " ").split() if p.startswith("A-")), "A-0")
                llamada = {"name": "buscar_pedido", "args": {"codigo": codigo}}
            elif "mascotas" in texto:
                llamada = {"name": "consultar_politica", "args": {"tema": "mascotas"}}
            else:
                llamada = {"name": "consultar_politica", "args": {"tema": "devoluciones"}}
            mensaje = AIMessage(content="", tool_calls=[{**llamada, "id": f"call_{uuid.uuid4().hex[:8]}"}])
        elif isinstance(ultimo, ToolMessage) and "vuelve a consultar" in str(ultimo.content):
            mensaje = AIMessage(content="", tool_calls=[{
                "name": "consultar_politica", "args": {"tema": "devoluciones detalle"},
                "id": f"call_{uuid.uuid4().hex[:8]}"}])
        elif isinstance(ultimo, ToolMessage) and ultimo.status == "error":
            mensaje = AIMessage(content="No pude consultar el sistema en este momento. Intenta más tarde.")
        else:
            mensaje = AIMessage(content=f"Según el sistema: {ultimo.content}")
        salida = rng.randint(15, 60) + (25 if mensaje.content else 0)
        mensaje.usage_metadata = {"input_tokens": entrada, "output_tokens": salida, "total_tokens": entrada + salida}
        mensaje.response_metadata = {"model_name": self.model_name,
                                     "finish_reason": "tool_calls" if mensaje.tool_calls else "stop"}
        return ChatResult(generations=[ChatGeneration(message=mensaje)])


def modelos_gratuitos(primero: str, **params) -> list[BaseChatModel]:
    """Modelos gratuitos en orden de preferencia: [principal, respaldo1, ...].

    La capa gratuita de Groq tiene cuota POR MODELO (200K tokens/día); si uno responde 429,
    ModelFallbackMiddleware prueba el siguiente. Mistral solo entra si hay MISTRAL_API_KEY
    (2 peticiones/min). `reasoning_effort` va solo a Groq: Mistral no lo acepta.
    `max_retries=0` en Groq: aquí queremos ver cada fallo como un span, no esconderlo en reintentos.
    """
    from langchain_groq import ChatGroq

    groq = dict.fromkeys([primero, "openai/gpt-oss-120b", "openai/gpt-oss-20b"])
    modelos: list[BaseChatModel] = [
        ChatGroq(model=m, reasoning_effort="low", max_retries=0, **params) for m in groq
    ]
    if os.getenv("MISTRAL_API_KEY"):
        from langchain_openai import ChatOpenAI  # Mistral habla el mismo protocolo que OpenAI

        modelos += [
            ChatOpenAI(model=m, base_url="https://api.mistral.ai/v1",
                       api_key=os.environ["MISTRAL_API_KEY"], max_retries=6, **params)
            for m in ("ministral-14b-latest", "ministral-8b-latest", "ministral-3b-latest")
        ]
    return modelos


def crear_llm(simulado: bool, escenario: str, semilla: int) -> list[BaseChatModel]:
    """Devuelve [principal, *respaldos]; el simulado no tiene respaldos."""
    if simulado:
        return [LLMSimuladoSoporte(escenario=escenario, semilla=semilla)]
    return modelos_gratuitos(os.getenv("GROQ_MODEL_FAST", "openai/gpt-oss-20b"), temperature=0.2)


def crear_agente(modelos: list[BaseChatModel], tracer: trace.Tracer, variante: str):
    llm, *respaldos = modelos
    middleware: list[AgentMiddleware] = []
    if respaldos:
        # El respaldo va primero (más externo): el middleware de trazas, más interno,
        # registra cada intento con su modelo, también el 429 que provocó el cambio.
        middleware.append(ModelFallbackMiddleware(*respaldos))
    if variante == "mejorada":
        middleware += [
            # Reintenta errores transitorios de herramientas (cada intento es un span).
            ToolRetryMiddleware(max_retries=2, initial_delay=0.05, backoff_factor=1.0, jitter=False),
            # Corta los bucles: como máximo 3 herramientas y 4 llamadas al modelo por petición.
            ToolCallLimitMiddleware(run_limit=3, exit_behavior="end"),
            ModelCallLimitMiddleware(run_limit=4, exit_behavior="end"),
        ]
    # El middleware de trazas va al final = más interno: ve cada intento individual.
    middleware.append(MiddlewareOTel(tracer))
    return create_agent(
        model=llm,
        tools=HERRAMIENTAS,
        middleware=middleware,
        system_prompt="Eres el asistente de soporte de Andes Retail. Usa las herramientas y responde breve.",
    )


# ---------------------------------------------------------------------------
# 4. Corridas: cada petición es una traza con su span raíz invoke_agent.
# ---------------------------------------------------------------------------

def ejecutar_corridas(corridas: int, variante: str, simulado: bool, salida: Path,
                      consola: bool = False, semilla: int = 7, escala_tiempo: float = 1.0) -> dict[str, int]:
    proveedor = configurar_tracer(salida, consola)
    tracer = proveedor.get_tracer("isy0101.ra3.il31")
    rng = random.Random(semilla)
    Fallas.escala_tiempo = escala_tiempo
    Fallas.rng = random.Random(semilla + 1)
    nombres = list(ESCENARIOS)
    pesos = [ESCENARIOS[n][0] for n in nombres]
    conteo = {"ok": 0, "error": 0}

    for i in range(corridas):
        escenario = rng.choices(nombres, weights=pesos)[0]
        Fallas.escenario, Fallas.intentos_buscar = escenario, 0
        agente = crear_agente(crear_llm(simulado, escenario, semilla * 1000 + i), tracer, variante)
        conversacion = f"conv-{semilla}-{i:03d}"
        with tracer.start_as_current_span(f"invoke_agent {NOMBRE_AGENTE}", kind=SpanKind.INTERNAL) as raiz:
            raiz.set_attribute(GA.GEN_AI_OPERATION_NAME, "invoke_agent")
            raiz.set_attribute(GA.GEN_AI_PROVIDER_NAME, PROVEEDOR)
            raiz.set_attribute(GA.GEN_AI_AGENT_NAME, NOMBRE_AGENTE)
            raiz.set_attribute(GA.GEN_AI_CONVERSATION_ID, conversacion)
            # Atributos propios: van en un espacio de nombres propio (app.*), nunca en gen_ai.*.
            raiz.set_attribute("app.escenario", escenario)
            raiz.set_attribute("app.variante", variante)
            raiz.set_attribute("app.simulado", simulado)
            try:
                resultado = agente.invoke(
                    {"messages": [{"role": "user", "content": ESCENARIOS[escenario][1]}]},
                    # Red de seguridad SIEMPRE, también en la variante base: nunca un bucle sin fin contra la API.
                    config={"recursion_limit": 30},
                )
                respuesta = str(resultado["messages"][-1].content)
                raiz.set_attribute("app.pasos", len(resultado["messages"]))
                raiz.set_attribute("app.respuesta_vacia", not respuesta.strip())
                conteo["ok"] += 1
            except Exception as e:
                raiz.record_exception(e)
                raiz.set_attribute("error.type", type(e).__name__)
                raiz.set_status(Status(StatusCode.ERROR, f"{type(e).__name__}: {str(e)[:150]}"))
                conteo["error"] += 1
    proveedor.shutdown()
    return conteo


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Trazas OpenTelemetry GenAI de un agente (IL3.1/IL3.2)")
    parser.add_argument("--corridas", type=int, default=20)
    parser.add_argument("--variante", choices=["base", "mejorada"], default="base")
    parser.add_argument("--salida", type=Path, default=SALIDA_POR_DEFECTO)
    parser.add_argument("--consola", action="store_true", help="imprime también cada span en consola")
    parser.add_argument("--simulado", action="store_true", help="no llama a Groq aunque haya clave")
    parser.add_argument("--semilla", type=int, default=7)
    parser.add_argument("--escala-tiempo", type=float, default=1.0,
                        help="multiplica las latencias simuladas (0.05 = rápido, para tests)")
    args = parser.parse_args()

    simulado = args.simulado or os.getenv("MODO_SIMULADO") == "1" or not os.getenv("GROQ_API_KEY")
    print(f"Modo: {'simulado' if simulado else 'Groq ' + os.getenv('GROQ_MODEL_FAST', 'openai/gpt-oss-20b')}"
          f" · variante {args.variante} · {args.corridas} corridas")
    conteo = ejecutar_corridas(args.corridas, args.variante, simulado, args.salida,
                               consola=args.consola, semilla=args.semilla, escala_tiempo=args.escala_tiempo)
    lineas = args.salida.read_text(encoding="utf-8").count("\n")
    print(f"Peticiones OK: {conteo['ok']} · con error: {conteo['error']}")
    print(f"{lineas} spans escritos en {args.salida}")
    print("Siguiente paso: uv run streamlit run RA3/IL3.1/6-dashboard-streamlit.py")


if __name__ == "__main__":
    main()
