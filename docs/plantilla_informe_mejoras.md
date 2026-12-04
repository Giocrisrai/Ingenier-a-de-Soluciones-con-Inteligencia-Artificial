# Plantilla: informe de mejoras con evidencia

Plantilla genérica para cerrar el ciclo **observar → diagnosticar → proponer → medir** sobre un
agente propio (RA3, IL3.1-IL3.4). No es una pauta de evaluación: es una estructura de trabajo.
Cópiala a tu repositorio y reemplaza lo que está entre `<…>`.

Regla de oro: **cada afirmación lleva su evidencia** (una cifra con su fuente, una captura del
dashboard o un `trace_id` que se pueda abrir). "El agente es más rápido" no es evidencia;
"el p95 bajó de 5.861 ms a 2.715 ms en 40 peticiones (tabla 3, `trazas_mejorada.jsonl`)" sí lo es.

Material de apoyo del repositorio:

| Para | Usa |
|---|---|
| Generar trazas estándar (OpenTelemetry GenAI) | `RA3/IL3.1/5-opentelemetry-genai.py` |
| Precisión y consistencia | `RA3/IL3.1/4-metricas-precision-consistencia.ipynb` |
| Analizar logs y encontrar la causa | `RA3/IL3.2/3-analisis-logs-pandas.ipynb` |
| Dashboard y tabla antes/después | `RA3/IL3.1/6-dashboard-streamlit.py` (pestaña "Antes / después") |
| Seguridad y uso responsable | `RA3/IL3.3/` |

---

## 1. Contexto

- **Sistema observado:** <qué hace el agente, para quién, con qué modelo y herramientas>.
- **Diagrama:** <enlace al diagrama de arquitectura; marca dónde se instrumenta>.
- **Pregunta del informe:** <p. ej. "¿por qué el 12 % de las peticiones falla y cuánto cuesta?">.

## 2. Cómo se midió

| Aspecto | Decisión |
|---|---|
| Instrumentación | <OpenTelemetry `gen_ai.*`, LangSmith, Langfuse, Phoenix…> |
| Datos de prueba | <n.º de peticiones, cómo se eligieron, variantes de entrada: paráfrasis, errores de tipeo, ruido> |
| Repeticiones y temperatura | <p. ej. 3 repeticiones a temperatura 0 y 0,8> |
| Métricas | <al menos: precisión, latencia (p50/p95), consistencia, tasa de error, tokens/costo> |
| Cómo se juzga la precisión | <coincidencia exacta, juez LLM con salida estructurada, etiqueta humana; acuerdo juez-humano> |
| Período y entorno | <fecha, modelo exacto, local/nube, si hubo datos simulados> |

**Limitaciones de la medición:** <tamaño de muestra, sesgos del juez, datos simulados, cuota>.

## 3. Línea base

| Métrica | Valor | Umbral aceptable | ¿Cumple? |
|---|---|---|---|
| Precisión (juez) | <…> | <…> | <sí/no> |
| Consistencia entre repeticiones | <…> | <…> | |
| Latencia p50 / p95 | <… ms / … ms> | <p95 < … ms> | |
| Tasa de error | <… %> | << … %> | |
| Tokens por petición / costo por 1.000 | <… / US$ …> | <…> | |

<Captura del dashboard con fecha y filtros visibles.>

## 4. Hallazgos (patrones y anomalías)

Un hallazgo por fila. La evidencia debe permitir a otra persona reproducirlo.

| # | Hallazgo | Evidencia | Impacto | Causa probable |
|---|---|---|---|---|
| H1 | <p. ej. bucle de herramienta en preguntas abiertas> | <`trace_id` …; 15 llamadas a `consultar_politica`> | <errores 7,5 %, 6× tokens> | <respuesta ambigua de la herramienta + sin límite de pasos> |
| H2 | <…> | <…> | <…> | <…> |

## 5. Propuestas

Cada propuesta es una **hipótesis medible**.

| # | Cambio | Ataca | Métrica que debería moverse | Efecto esperado | Costo / riesgo |
|---|---|---|---|---|---|
| P1 | <p. ej. `ToolCallLimitMiddleware(run_limit=3)`> | H1 | herramientas por traza, tasa de error, tokens | <error → ~0 %, tokens −30 %> | <respuestas incompletas> |
| P2 | <…> | | | | |

Considera también: modelo más chico para pasos simples, caché semántica, reintentos con
espera exponencial, reescritura del prompt o de la descripción de la herramienta, límites de
tokens, guardrails. Justifica por qué eliges unas y descartas otras.

## 6. Resultados antes / después

Mismas entradas, mismo período, mismo modelo: solo cambia lo propuesto.

| KPI | Antes | Después | Cambio | ¿Se confirmó la hipótesis? |
|---|---|---|---|---|
| <tasa de error> | <…> | <…> | <…> | <…> |
| <latencia p95> | | | | |
| <precisión> | | | | |

<Tabla exportada desde la pestaña "Antes / después" del dashboard y captura.>

**Efectos secundarios:** <¿empeoró algo? p. ej. bajó el error, pero subió la tasa de respuestas incompletas>.

## 7. Seguridad, privacidad y uso responsable

- <Qué datos personales quedan en trazas y logs, y cómo se minimizan o enmascaran.>
- <Retención: cuánto tiempo se guardan las trazas y quién puede verlas.>
- <Controles activos: guardrails, límites de consumo, supervisión humana en acciones irreversibles.>
- <Normativa aplicable y cómo se cumple (ver `RA3/IL3.3/3-marco-normativo-y-privacidad.md`).>

## 8. Escalabilidad y sostenibilidad

- <Qué pasa con 10× más peticiones: cuota del proveedor, costo mensual estimado, cuellos de botella.>
- <Consumo de recursos y alternativas más eficientes (modelo más chico, caché, lotes).>

## 9. Recomendaciones y próximos pasos

1. <Recomendación priorizada, con la evidencia que la respalda.>
2. <…>

## Anexos

- Archivos de trazas usados (`.jsonl`) y su commit.
- Comandos exactos para reproducir cada tabla.
