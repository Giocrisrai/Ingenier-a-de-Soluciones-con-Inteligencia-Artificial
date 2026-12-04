"""Trazas OpenTelemetry GenAI (IL3.1/IL3.2) y dashboard de monitoreo, sin llamar a Groq.

Se ejecuta el agente con el LLM simulado y latencias reducidas: lo que se prueba es el
contrato del JSONL (lo leen el notebook de logs y el dashboard), que los atributos sigan
las convenciones gen_ai.* y que la variante mejorada corte el bucle y el error transitorio.
"""

import pytest
from cargar import RAIZ, cargar_modulo

otel = cargar_modulo("RA3/IL3.1/5-opentelemetry-genai.py")
tablero = cargar_modulo("RA3/IL3.1/6-dashboard-streamlit.py")

CAMPOS = {"trace_id", "span_id", "parent_span_id", "nombre", "operacion", "inicio", "fin",
          "duracion_ms", "estado", "error", "atributos"}


@pytest.fixture(scope="module")
def trazas_generadas(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("trazas")
    rutas = {}
    for variante in ("base", "mejorada"):
        ruta = carpeta / f"{variante}.jsonl"
        otel.ejecutar_corridas(30, variante, simulado=True, salida=ruta, semilla=7, escala_tiempo=0.01)
        rutas[variante] = ruta
    return rutas


def test_cada_linea_cumple_el_contrato(trazas_generadas):
    registros = tablero.leer_jsonl(trazas_generadas["base"])
    assert registros
    for r in registros:
        assert set(r) == CAMPOS
        assert len(r["trace_id"]) == 32 and len(r["span_id"]) == 16


def test_atributos_siguen_las_convenciones_gen_ai(trazas_generadas):
    registros = tablero.leer_jsonl(trazas_generadas["base"])
    chats = [r for r in registros if r["operacion"] == "chat"]
    herramientas = [r for r in registros if r["operacion"] == "execute_tool"]
    raices = [r for r in registros if r["parent_span_id"] is None]
    assert chats and herramientas and raices
    assert all(r["nombre"].startswith("chat ") for r in chats)
    assert all(r["atributos"]["gen_ai.usage.input_tokens"] > 0 for r in chats)
    assert all("gen_ai.tool.name" in r["atributos"] for r in herramientas)
    assert all(r["atributos"]["gen_ai.operation.name"] == "invoke_agent" for r in raices)
    # Lo propio de la aplicación va en app.*, nunca dentro de gen_ai.*
    assert all("app.escenario" in r["atributos"] for r in raices)


def test_la_variante_mejorada_corta_bucles_y_errores(trazas_generadas):
    base = tablero.resumen_trazas(tablero.cargar_spans(tablero.leer_jsonl(trazas_generadas["base"])))
    mejor = tablero.resumen_trazas(tablero.cargar_spans(tablero.leer_jsonl(trazas_generadas["mejorada"])))
    assert base["es_error"].sum() > 0
    assert mejor["es_error"].sum() < base["es_error"].sum()
    bucle_base = base[base["escenario"] == "bucle"]["herramientas"]
    bucle_mejor = mejor[mejor["escenario"] == "bucle"]["herramientas"]
    assert bucle_base.min() >= tablero.UMBRAL_HERRAMIENTAS_BUCLE
    assert bucle_mejor.max() <= 3
    comparacion = tablero.comparar(base, mejor).set_index("kpi")
    assert comparacion.loc["tasa_error_pct", "despues"] < comparacion.loc["tasa_error_pct", "antes"]


def test_kpis_y_anomalias_con_datos_controlados():
    registros = [
        {"trace_id": "t1", "span_id": "r1", "parent_span_id": None, "nombre": "invoke_agent soporte",
         "operacion": "invoke_agent", "inicio": "2026-12-01T10:00:00+00:00", "fin": "", "duracion_ms": 1000,
         "estado": "UNSET", "error": None, "atributos": {"app.escenario": "normal", "app.variante": "base"}},
        {"trace_id": "t1", "span_id": "c1", "parent_span_id": "r1", "nombre": "chat openai/gpt-oss-20b",
         "operacion": "chat", "inicio": "2026-12-01T10:00:00+00:00", "fin": "", "duracion_ms": 900,
         "estado": "UNSET", "error": None,
         "atributos": {"gen_ai.request.model": "openai/gpt-oss-20b",
                       "gen_ai.usage.input_tokens": 1_000_000, "gen_ai.usage.output_tokens": 0}},
        {"trace_id": "t2", "span_id": "r2", "parent_span_id": None, "nombre": "invoke_agent soporte",
         "operacion": "invoke_agent", "inicio": "2026-12-01T10:01:00+00:00", "fin": "", "duracion_ms": 5000,
         "estado": "ERROR", "error": "GraphRecursionError", "atributos": {"app.escenario": "bucle", "app.variante": "base"}},
    ] + [
        {"trace_id": "t2", "span_id": f"h{i}", "parent_span_id": "r2", "nombre": "execute_tool consultar_politica",
         "operacion": "execute_tool", "inicio": "2026-12-01T10:01:00+00:00", "fin": "", "duracion_ms": 10,
         "estado": "UNSET", "error": None, "atributos": {"gen_ai.tool.name": "consultar_politica"}}
        for i in range(5)
    ]
    spans = tablero.cargar_spans(registros)
    trazas = tablero.resumen_trazas(spans)
    k = tablero.kpis(trazas)
    assert k["peticiones"] == 2
    assert k["tasa_error_pct"] == 50.0
    assert k["costo_total_usd"] == pytest.approx(0.17)  # 1M tokens de entrada a US$0,17 (gpt-oss-20b)
    motivos = " ".join(tablero.detectar_anomalias(trazas)["motivo"])
    assert "bucle" in motivos and "lenta" in motivos and "error" in motivos
    assert "execute_tool consultar_politica" in tablero.arbol_traza(spans, "t2")
    assert tablero.kpis(trazas.iloc[0:0])["peticiones"] == 0


def test_resumen_evaluacion_precision_y_consistencia():
    import pandas as pd

    filas = []
    for rep in range(3):
        filas.append({"caso_id": "c1", "tipo_variante": "original", "repeticion": rep, "temperatura": 0.0,
                      "respuesta": "30 días", "correcto_exacto": True, "puntaje_juez": 1.0, "correcto_juez": True})
        filas.append({"caso_id": "c1", "tipo_variante": "typos", "repeticion": rep, "temperatura": 0.8,
                      "respuesta": ["30 días", "15 días", "30 dias"][rep], "correcto_exacto": rep != 1,
                      "puntaje_juez": [1.0, 0.0, 0.9][rep], "correcto_juez": rep != 1})
    precision, consistencia = tablero.resumen_evaluacion(pd.DataFrame(filas))
    p = precision.set_index("tipo_variante")
    assert p.loc["original", "precision_juez"] == 1.0
    assert p.loc["typos", "precision_juez"] == pytest.approx(2 / 3, abs=1e-3)
    c = consistencia.set_index("temperatura")
    assert c.loc[0.0, "acuerdo"] == 1.0
    assert c.loc[0.8, "acuerdo"] == pytest.approx(1 / 3, abs=1e-3)


def test_dashboard_renderiza_con_las_trazas_de_ejemplo():
    from streamlit.testing.v1 import AppTest

    assert (RAIZ / "RA3/IL3.1/datos/trazas_base.jsonl").exists()
    app = AppTest.from_file(str(RAIZ / "RA3/IL3.1/6-dashboard-streamlit.py"), default_timeout=60).run()
    assert not app.exception, app.exception
    assert app.title[0].value == "Monitoreo del agente de soporte"
    assert len(app.metric) == 6
