"""
IL3.1 / IL3.2 / IL3.4: Dashboard de monitoreo del agente (Streamlit)
=====================================================================
Lee las trazas OpenTelemetry en JSONL que escribe `5-opentelemetry-genai.py`
(un span por línea) y, si existe, el CSV de precisión y consistencia que exporta
`4-metricas-precision-consistencia.ipynb`. Muestra:

  - KPIs: peticiones, tasa de error, latencia p50/p95, tokens y costo estimado.
  - Por paso: latencia y errores de cada llamada al LLM y de cada herramienta.
  - Anomalías: bucles (demasiadas herramientas en una traza), trazas lentas y errores.
  - Una traza como árbol (trace_id → spans hijos), para ir del KPI a la evidencia.
  - Antes/después entre dos variantes (base vs mejorada): la evidencia del informe de mejoras.
  - Precisión y consistencia bajo variabilidad de datos.

Ejecutar:
  uv run streamlit run RA3/IL3.1/6-dashboard-streamlit.py

Sin generar nada ya funciona: usa las trazas de ejemplo de `RA3/IL3.1/datos/`.
Para usar tus propias trazas: corre `5-opentelemetry-genai.py` (escribe en
`RA3/IL3.1/salidas/`) o sube un .jsonl desde la barra lateral.

Las funciones de cálculo (sin Streamlit) se prueban en tests/ra3/test_dashboard.py.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Iterable

import pandas as pd

AQUI = Path(__file__).resolve().parent
CARPETAS_TRAZAS = [AQUI / "datos", AQUI / "salidas"]
CSV_EVALUACION = AQUI / "salidas" / "metricas_evaluacion.csv"

# Precios REFERENCIALES por 1M de tokens (USD) en Groq. Mismos valores que
# 2-observability-practice.ipynb. Fuente vigente: https://console.groq.com/docs/models (verificado 4-dic-2026)
PRECIOS = {
    "gpt-oss-20b": {"entrada": 0.17, "salida": 0.36},
    "gpt-oss-120b": {"entrada": 0.33, "salida": 0.71},
}

# Umbrales de alerta (ajústalos a tu caso; deben salir de un acuerdo de servicio).
UMBRAL_P95_MS = 3000
UMBRAL_ERROR_PCT = 5.0
UMBRAL_HERRAMIENTAS_BUCLE = 4

# Paleta categórica en orden fijo (azul, naranja, aqua, amarillo, magenta, verde).
PALETA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]


# ---------------------------------------------------------------------------
# Cálculos (puros, sin Streamlit)
# ---------------------------------------------------------------------------

def leer_jsonl(fuente: Path | str | io.IOBase) -> list[dict]:
    """Lee un JSONL de spans desde una ruta o un archivo subido. Ignora líneas vacías."""
    if isinstance(fuente, (str, Path)):
        texto = Path(fuente).read_text(encoding="utf-8")
    else:
        texto = fuente.read().decode("utf-8") if hasattr(fuente, "read") else str(fuente)
    return [json.loads(linea) for linea in texto.splitlines() if linea.strip()]


def precio_modelo(modelo: str | None) -> dict[str, float]:
    clave = (modelo or "").split("/")[-1]
    return PRECIOS.get(clave, PRECIOS["gpt-oss-20b"])


def cargar_spans(registros: Iterable[dict]) -> pd.DataFrame:
    """Aplana los spans y propaga a todos los spans el escenario y la variante de su raíz."""
    filas = []
    for r in registros:
        a = r.get("atributos", {}) or {}
        modelo = a.get("gen_ai.request.model")
        t_in = int(a.get("gen_ai.usage.input_tokens", 0) or 0)
        t_out = int(a.get("gen_ai.usage.output_tokens", 0) or 0)
        precio = precio_modelo(modelo)
        filas.append({
            "trace_id": r["trace_id"],
            "span_id": r["span_id"],
            "parent_span_id": r.get("parent_span_id"),
            "nombre": r["nombre"],
            "operacion": r.get("operacion") or a.get("gen_ai.operation.name"),
            "inicio": pd.to_datetime(r["inicio"]),
            "duracion_ms": float(r["duracion_ms"]),
            "es_error": r.get("estado") == "ERROR",
            "error": r.get("error"),
            "modelo": modelo,
            "herramienta": a.get("gen_ai.tool.name"),
            "tokens_entrada": t_in,
            "tokens_salida": t_out,
            "costo_usd": (t_in * precio["entrada"] + t_out * precio["salida"]) / 1e6 if modelo else 0.0,
            "escenario": a.get("app.escenario"),
            "variante": a.get("app.variante"),
        })
    df = pd.DataFrame(filas)
    if df.empty:
        return df
    raices = df[df["parent_span_id"].isna()].set_index("trace_id")
    for col in ("escenario", "variante"):
        df[col] = df["trace_id"].map(raices[col]).fillna("sin dato")
    return df


def resumen_trazas(spans: pd.DataFrame) -> pd.DataFrame:
    """Una fila por traza (petición): duración de la raíz, conteos, tokens, costo y error."""
    if spans.empty:
        return pd.DataFrame()
    raices = spans[spans["parent_span_id"].isna()].set_index("trace_id")
    agregados = spans.groupby("trace_id").agg(
        llamadas_llm=("operacion", lambda s: int((s == "chat").sum())),
        herramientas=("operacion", lambda s: int((s == "execute_tool").sum())),
        spans_con_error=("es_error", "sum"),
        tokens_entrada=("tokens_entrada", "sum"),
        tokens_salida=("tokens_salida", "sum"),
        costo_usd=("costo_usd", "sum"),
    )
    trazas = raices[["inicio", "duracion_ms", "escenario", "variante", "es_error", "error"]].join(agregados)
    trazas["tokens"] = trazas["tokens_entrada"] + trazas["tokens_salida"]
    return trazas.reset_index().sort_values("inicio")


def kpis(trazas: pd.DataFrame) -> dict[str, float]:
    """KPIs del tablero. Con cero trazas devuelve ceros (no divide por cero)."""
    n = len(trazas)
    if n == 0:
        return {"peticiones": 0, "tasa_error_pct": 0.0, "latencia_p50_ms": 0.0, "latencia_p95_ms": 0.0,
                "tokens_promedio": 0.0, "costo_total_usd": 0.0, "costo_por_1000_usd": 0.0}
    costo = float(trazas["costo_usd"].sum())
    return {
        "peticiones": n,
        "tasa_error_pct": round(100 * float(trazas["es_error"].mean()), 2),
        "latencia_p50_ms": round(float(trazas["duracion_ms"].quantile(0.50)), 1),
        "latencia_p95_ms": round(float(trazas["duracion_ms"].quantile(0.95)), 1),
        "tokens_promedio": round(float(trazas["tokens"].mean()), 1),
        "costo_total_usd": round(costo, 6),
        "costo_por_1000_usd": round(1000 * costo / n, 4),
    }


def por_paso(spans: pd.DataFrame) -> pd.DataFrame:
    """Latencia y errores por tipo de paso (excluye la raíz)."""
    hijos = spans[spans["parent_span_id"].notna()]
    if hijos.empty:
        return pd.DataFrame()
    tabla = hijos.groupby("nombre").agg(
        llamadas=("span_id", "count"),
        p50_ms=("duracion_ms", lambda s: s.quantile(0.5)),
        p95_ms=("duracion_ms", lambda s: s.quantile(0.95)),
        errores=("es_error", "sum"),
        tokens=("tokens_entrada", "sum"),
    )
    tabla["tasa_error_pct"] = 100 * tabla["errores"] / tabla["llamadas"]
    return tabla.round(1).sort_values("p95_ms", ascending=False).reset_index()


def detectar_anomalias(trazas: pd.DataFrame) -> pd.DataFrame:
    """Marca trazas con bucle, lentitud (sobre el p95 del umbral) o error, con el motivo."""
    if trazas.empty:
        return pd.DataFrame(columns=["trace_id", "motivo"])
    motivos = []
    for _, t in trazas.iterrows():
        if t["herramientas"] >= UMBRAL_HERRAMIENTAS_BUCLE:
            motivos.append((t["trace_id"], f"posible bucle: {t['herramientas']} herramientas"))
        if t["duracion_ms"] > UMBRAL_P95_MS:
            motivos.append((t["trace_id"], f"lenta: {t['duracion_ms']:.0f} ms"))
        if t["es_error"]:
            motivos.append((t["trace_id"], f"error: {str(t['error'])[:80]}"))
    tabla = pd.DataFrame(motivos, columns=["trace_id", "motivo"])
    return tabla.merge(trazas[["trace_id", "escenario", "variante"]], on="trace_id", how="left")


def comparar(antes: pd.DataFrame, despues: pd.DataFrame) -> pd.DataFrame:
    """Tabla antes/después de los KPIs, con la diferencia absoluta y relativa."""
    k_a, k_d = kpis(antes), kpis(despues)
    filas = []
    for clave in k_a:
        a, d = k_a[clave], k_d[clave]
        relativo = (d - a) / a * 100 if a else float("nan")
        filas.append({"kpi": clave, "antes": a, "despues": d, "diferencia": round(d - a, 4),
                      "cambio_pct": round(relativo, 1)})
    return pd.DataFrame(filas)


def arbol_traza(spans: pd.DataFrame, trace_id: str) -> str:
    """Dibuja la traza como árbol de texto usando parent_span_id."""
    traza = spans[spans["trace_id"] == trace_id].sort_values("inicio")
    hijos: dict[str | None, list] = {}
    for _, s in traza.iterrows():
        padre = s["parent_span_id"] if pd.notna(s["parent_span_id"]) else None
        hijos.setdefault(padre, []).append(s)
    lineas: list[str] = []

    def pintar(padre, nivel):
        for s in hijos.get(padre, []):
            marca = "  [ERROR] " + str(s["error"])[:60] if s["es_error"] else ""
            tokens = f"  tokens={s['tokens_entrada']}+{s['tokens_salida']}" if s["operacion"] == "chat" else ""
            lineas.append(f"{'    ' * nivel}{'└── ' if nivel else ''}{s['nombre']}  {s['duracion_ms']:.0f} ms{tokens}{marca}")
            pintar(s["span_id"], nivel + 1)

    pintar(None, 0)
    return "\n".join(lineas)


def normalizar(texto: str) -> str:
    return " ".join(str(texto).lower().split())


def resumen_evaluacion(evaluacion: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Precisión por tipo de variante y consistencia por temperatura (CSV de 4-metricas-...)."""
    ev = evaluacion.copy()
    for col in ("correcto_exacto", "correcto_juez"):
        ev[col] = ev[col].astype(str).str.lower().isin(["true", "1"])
    precision = ev.groupby("tipo_variante").agg(
        precision_exacta=("correcto_exacto", "mean"),
        precision_juez=("correcto_juez", "mean"),
        puntaje_juez=("puntaje_juez", "mean"),
        n=("caso_id", "count"),
    ).round(3).reset_index()
    ev["resp_norm"] = ev["respuesta"].fillna("").map(normalizar)
    grupos = ev.groupby(["caso_id", "tipo_variante", "temperatura"])
    acuerdo = grupos["resp_norm"].agg(lambda s: s.value_counts().iloc[0] / len(s)).rename("acuerdo")
    desviacion = grupos["puntaje_juez"].std(ddof=0).rename("desv_puntaje")
    consistencia = pd.concat([acuerdo, desviacion], axis=1).groupby("temperatura").mean().round(3).reset_index()
    return precision, consistencia


# ---------------------------------------------------------------------------
# Interfaz (solo se ejecuta con `streamlit run`)
# ---------------------------------------------------------------------------

def archivos_disponibles() -> list[Path]:
    return sorted(p for carpeta in CARPETAS_TRAZAS if carpeta.exists() for p in carpeta.glob("*.jsonl"))


def main() -> None:
    import plotly.express as px
    import streamlit as st

    st.set_page_config(page_title="Monitoreo del agente · ISY0101", layout="wide")
    st.title("Monitoreo del agente de soporte")
    st.caption("Trazas OpenTelemetry GenAI (gen_ai.*) · RA3 IL3.1-IL3.4")

    with st.sidebar:
        st.header("Fuente de datos")
        disponibles = archivos_disponibles()
        nombres = [p.relative_to(AQUI).as_posix() for p in disponibles]
        elegidos = st.multiselect("Archivos de trazas (.jsonl)", nombres, default=nombres[:2])
        subidos = st.file_uploader("…o sube tus propios .jsonl", type=["jsonl"], accept_multiple_files=True)

    registros: list[dict] = []
    for nombre in elegidos:
        registros += leer_jsonl(AQUI / nombre)
    for archivo in subidos or []:
        registros += leer_jsonl(archivo)
    spans = cargar_spans(registros)
    if spans.empty:
        st.info("No hay trazas. Genera algunas con: uv run python RA3/IL3.1/5-opentelemetry-genai.py")
        return

    with st.sidebar:
        st.header("Filtros")
        variantes = sorted(spans["variante"].unique())
        escenarios = sorted(spans["escenario"].unique())
        f_var = st.multiselect("Variante", variantes, default=variantes)
        f_esc = st.multiselect("Escenario", escenarios, default=escenarios)
    spans = spans[spans["variante"].isin(f_var) & spans["escenario"].isin(f_esc)]
    trazas = resumen_trazas(spans)
    colores = {v: PALETA[i % len(PALETA)] for i, v in enumerate(variantes)}

    tab_resumen, tab_pasos, tab_trazas, tab_comparar, tab_eval = st.tabs(
        ["Resumen", "Por paso", "Trazas y anomalías", "Antes / después", "Precisión y consistencia"])

    with tab_resumen:
        k = kpis(trazas)
        c = st.columns(6)
        c[0].metric("Peticiones", k["peticiones"])
        c[1].metric("Tasa de error", f"{k['tasa_error_pct']:.1f} %")
        c[2].metric("Latencia p50", f"{k['latencia_p50_ms']:.0f} ms")
        c[3].metric("Latencia p95", f"{k['latencia_p95_ms']:.0f} ms")
        c[4].metric("Tokens / petición", f"{k['tokens_promedio']:.0f}")
        c[5].metric("Costo / 1000 pet.", f"US$ {k['costo_por_1000_usd']:.3f}")
        if k["latencia_p95_ms"] > UMBRAL_P95_MS:
            st.warning(f"Alerta: p95 de {k['latencia_p95_ms']:.0f} ms supera el umbral de {UMBRAL_P95_MS} ms.")
        if k["tasa_error_pct"] > UMBRAL_ERROR_PCT:
            st.error(f"Alerta: tasa de error {k['tasa_error_pct']:.1f} % sobre el umbral de {UMBRAL_ERROR_PCT} %.")
        izq, der = st.columns(2)
        izq.plotly_chart(px.box(trazas, x="escenario", y="duracion_ms", color="variante", points="all",
                                color_discrete_map=colores, labels={"duracion_ms": "latencia (ms)"},
                                title="Latencia por escenario"), width="stretch")
        der.plotly_chart(px.scatter(trazas, x="inicio", y="tokens", color="variante", symbol="es_error",
                                    color_discrete_map=colores, hover_data=["trace_id", "escenario"],
                                    title="Tokens por petición en el tiempo"), width="stretch")

    with tab_pasos:
        tabla = por_paso(spans)
        st.dataframe(tabla, width="stretch", hide_index=True)
        st.plotly_chart(px.bar(tabla, x="nombre", y="errores", title="Errores por paso",
                               color_discrete_sequence=PALETA[:1]), width="stretch")

    with tab_trazas:
        anomalias = detectar_anomalias(trazas)
        st.subheader(f"Anomalías detectadas: {len(anomalias)}")
        st.dataframe(anomalias, width="stretch", hide_index=True)
        opciones = list(anomalias["trace_id"].unique()) + [t for t in trazas["trace_id"] if t not in set(anomalias["trace_id"])]
        elegida = st.selectbox("Ver traza como árbol", opciones)
        if elegida:
            st.code(arbol_traza(spans, elegida), language="text")
        st.dataframe(trazas.sort_values("duracion_ms", ascending=False), width="stretch", hide_index=True)

    with tab_comparar:
        if len(variantes) < 2:
            st.info("Carga trazas de dos variantes (p. ej. trazas_base y trazas_mejorada) para comparar.")
        else:
            a, d = st.columns(2)
            antes = a.selectbox("Antes", variantes, index=variantes.index("base") if "base" in variantes else 0)
            despues = d.selectbox("Después", variantes, index=variantes.index("mejorada") if "mejorada" in variantes else 1)
            tabla = comparar(trazas[trazas["variante"] == antes], trazas[trazas["variante"] == despues])
            st.dataframe(tabla, width="stretch", hide_index=True)
            st.caption("Copia esta tabla en la sección de resultados de docs/plantilla_informe_mejoras.md.")

    with tab_eval:
        fuente = st.file_uploader("CSV de 4-metricas-precision-consistencia.ipynb", type=["csv"])
        if fuente is None and CSV_EVALUACION.exists():
            fuente = CSV_EVALUACION
        if fuente is None:
            st.info("Ejecuta RA3/IL3.1/4-metricas-precision-consistencia.ipynb para generar salidas/metricas_evaluacion.csv.")
        else:
            precision, consistencia = resumen_evaluacion(pd.read_csv(fuente))
            st.subheader("Precisión por tipo de variante de la entrada")
            st.dataframe(precision, width="stretch", hide_index=True)
            st.plotly_chart(px.bar(precision, x="tipo_variante", y="precision_juez", range_y=[0, 1],
                                   color_discrete_sequence=PALETA[:1], title="Precisión (juez LLM)"),
                            width="stretch")
            st.subheader("Consistencia entre repeticiones por temperatura")
            st.dataframe(consistencia, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
