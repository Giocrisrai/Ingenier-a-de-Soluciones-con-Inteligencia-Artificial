# IL3.1: Herramientas de Observabilidad y Métricas

En este módulo aprenderás a agregar logs, métricas y monitoreo a tus agentes de IA para comprender su funcionamiento, diagnosticar problemas y medir desempeño en producción.

**Puente desde RA2:** lo que observas es un **grafo** (`create_agent` / `StateGraph`), no un `AgentExecutor`. El `thread_id` de IL2.2 es el identificador de la conversación y de la traza. LangSmith (IL1.4) se retoma aquí sobre ese mismo grafo. El ADR de qué runtime elegiste está en `RA2/IL2.4/0-arquitectura-ra2.md`.

## Objetivos de Aprendizaje

- Implementar logging estructurado en agentes de IA
- Medir tiempos de respuesta y latencia de llamadas a modelos
- Registrar eventos clave (errores, decisiones, llamadas a herramientas)
- Visualizar métricas básicas de rendimiento

## Archivos del Módulo

| Archivo | Descripción |
|---------|-------------|
| `1-observability_tools.py` | Script principal con ejemplos de logging, medición de tiempo y registro de eventos en un agente |
| `2-observability-practice.ipynb` | Notebook práctico para implementar observabilidad en un agente conversacional (SDK crudo: ves tokens de UNA llamada) |
| `3-observar-grafo.py` | Opcional (1–2 llamadas Groq): las mismas métricas sobre `create_agent` + `thread_id` |
| `4-metricas-precision-consistencia.ipynb` | Precisión (coincidencia normalizada y LLM juez con salida estructurada), consistencia entre repeticiones y temperaturas, caída por tipo de variante (paráfrasis, *typos*, ruido, inglés), juez vs. humano (kappa de Cohen) y métricas operativas. Exporta `salidas/metricas_evaluacion.csv`. Datos en `datos/casos_variabilidad.json` |
| `5-opentelemetry-genai.py` | Trazas **estándar** del agente de RA2 con OpenTelemetry y las convenciones `gen_ai.*` (un span por llamada al LLM y por herramienta, vía *middleware*). Escenarios con fallas inyectadas y dos variantes (`base` / `mejorada`). Exporta a JSONL y, opcionalmente, por OTLP a Phoenix o Langfuse |
| `6-dashboard-streamlit.py` | Dashboard de monitoreo: KPIs, latencia y errores por paso, anomalías, árbol de una traza, antes/después y precisión/consistencia |
| `docker-compose.phoenix.yml` | Opcional: Arize Phoenix local para ver las mismas trazas en una herramienta de observabilidad |
| `datos/trazas_base.jsonl`, `datos/trazas_mejorada.jsonl` | Trazas de ejemplo (40 peticiones por variante) generadas en modo **simulado**: el dashboard funciona sin generar nada |
| `presentacion.md` | Diapositivas de apoyo con conceptos teóricos |

## Requisitos Previos

| Archivo | ¿Necesita API key? | Notas |
|---|---|---|
| `1-observability_tools.py` | No | Es una **simulación pura**: no llama a ningún modelo. Se puede ejecutar sin cuota. |
| `2-observability-practice.ipynb` | Sí (`GROQ_API_KEY`) | Hace **13 llamadas reales** a `openai/gpt-oss-20b`, más las del ejercicio final. |
| `3-observar-grafo.py` | Sí (`GROQ_API_KEY`) | **1–2 llamadas** a `GROQ_MODEL_FAST`. Opcional; cierra el puente con RA2. |
| `4-metricas-precision-consistencia.ipynb` | No (modo simulado) | Sin clave usa un LLM y un juez **simulados** (números fabricados, código real). Con clave: hasta 90 respuestas con `GROQ_MODEL_FAST` + juez; recorta con `MAX_CASOS_CON_CLAVE`. |
| `5-opentelemetry-genai.py` | No (modo simulado) | Sin clave (o con `--simulado`) usa un LLM simulado. Con clave, 20 corridas gastan del orden de 30-60 mil tokens de `GROQ_MODEL_FAST`. |
| `6-dashboard-streamlit.py` | No | Solo lee archivos. |

- Dependencias: `uv sync` en la raíz del repo (usa `groq`, `pandas` y `matplotlib`).
- La credencial se carga igual en Colab (*Secrets*) que en local (archivo `.env`).
- Si aparece un error **`429`**, se alcanzó un límite de la capa gratuita: lee el mensaje
  para saber si es por minuto (espera) o por día (cambia de modelo o continúa mañana).
  Tabla de límites vigentes en [`RA1/IL1.1/README.md`](../../RA1/IL1.1/README.md).

## Conceptos Clave

Tres señales, en este orden. El relato completo de la unidad está en
[`../0-puente-ra2.md`](../0-puente-ra2.md).

- **Log**: una línea con hora. En el script: `Entrada`, `Salida`, `Error simulado`.
- **Métrica de la llamada**: el JSON de `RecolectorMetricas.resumen()` — latencia
  (promedio, máximo, mínimo), tokens y tasa de error. El notebook arma el mismo
  tablero con matplotlib. `/metrics` de la API es **otro** tablero
  (`total_requests`, `bloqueados`, `errores`) y se usa en IL3.5.
- **Traza**: una petición abierta en etapas. Se anuncia aquí y se construye en IL3.2.
- **LangSmith**: la misma traza del grafo, en la nube, si hay key. Opcional.
- **OpenTelemetry GenAI** (`5-opentelemetry-genai.py`): el formato estándar de esas
  trazas. Span raíz `invoke_agent`, hijos `chat <modelo>` y `execute_tool <herramienta>`,
  atributos `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.tool.name`…
  Lo propio de la aplicación va en `app.*`. Las convenciones GenAI siguen en estado
  *Development*: los nombres pueden cambiar entre versiones.
- **Precisión y consistencia** (`4-…ipynb`): la calidad también es una métrica de
  observabilidad. Se mide con variabilidad de datos (paráfrasis, errores de tipeo,
  ruido) y repeticiones, no con una sola pregunta.

### Ver las trazas en Phoenix o Langfuse (opcional)

El exportador OTLP se activa solo si defines la variable `OTEL_EXPORTER_OTLP_ENDPOINT`:

```bash
# Arize Phoenix local (UI en http://localhost:6006)
docker compose -f RA3/IL3.1/docker-compose.phoenix.yml up -d
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:6006 uv run python RA3/IL3.1/5-opentelemetry-genai.py

# Langfuse (cloud o self-hosted): endpoint OTLP + Basic auth con tus claves del proyecto
export OTEL_EXPORTER_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel"
export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic $(printf '%s' "$LANGFUSE_PUBLIC_KEY:$LANGFUSE_SECRET_KEY" | base64)"
uv run python RA3/IL3.1/5-opentelemetry-genai.py
```

Nada de esto hace falta para la clase: el JSONL y el dashboard funcionan sin cuentas.

## Cómo Empezar

```bash
# Ejecutar el script principal (no gasta cuota)
uv run python RA3/IL3.1/1-observability_tools.py

# La misma aritmética de métricas, fija, sin el azar del demo
uv run pytest tests/ra3/test_observabilidad.py -q

# Abrir el notebook práctico
uv run jupyter lab RA3/IL3.1/2-observability-practice.ipynb

# Opcional: observar el grafo de RA2 (create_agent + thread_id)
uv run python RA3/IL3.1/3-observar-grafo.py

# Trazas OpenTelemetry GenAI (simuladas si no hay clave) y dashboard
uv run python RA3/IL3.1/5-opentelemetry-genai.py --corridas 40 --variante base
uv run python RA3/IL3.1/5-opentelemetry-genai.py --corridas 40 --variante mejorada --salida RA3/IL3.1/salidas/mejorada.jsonl
uv run streamlit run RA3/IL3.1/6-dashboard-streamlit.py
```

Para cerrar el ciclo observar → proponer → medir, usa
[`docs/plantilla_informe_mejoras.md`](../../docs/plantilla_informe_mejoras.md).

## Recursos

- [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/)
- [Convenciones semánticas GenAI de OpenTelemetry](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- [Arize Phoenix](https://arize.com/docs/phoenix) · [Langfuse y OpenTelemetry](https://langfuse.com/integrations/native/opentelemetry)
- [LangSmith Tracing](https://docs.smith.langchain.com/tracing)
- [Python Logging Cookbook](https://docs.python.org/3/howto/logging-cookbook.html)
