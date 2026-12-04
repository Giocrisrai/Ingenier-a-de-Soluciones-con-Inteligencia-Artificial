"""Prueba la lógica de scripts/medir_tool_calling.py en modo --simular: sin red ni claves.

El proveedor simulado responde como la API tipo OpenAI (también en streaming, que es lo que
pide el AgentExecutor), así que se ejercitan de verdad el SDK `openai`, `ChatOpenAI` y el
agente de LangChain; solo cambia el transporte HTTP.
"""
import importlib.util
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("medir_tool_calling", RAIZ / "scripts" / "medir_tool_calling.py")
medir = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = medir  # @dataclass lo necesita registrado
_spec.loader.exec_module(medir)


def _correr(tmp_path, *extra):
    salida = tmp_path / "informe.json"
    esperas = []
    assert medir.main(["--simular", "--json", str(salida), *extra], dormir=esperas.append) == 0
    informe = json.loads(salida.read_text(encoding="utf-8"))
    return {(r["modelo"], r["prueba"]): r for r in informe["resultados"]}, informe, esperas


def test_modelo_perfecto_acierta_todo_con_los_intentos_por_defecto(tmp_path):
    res, informe, _ = _correr(tmp_path, "--modelos", "sim/perfecto")
    assert [(r["aciertos"], r["intentos"]) for r in res.values()] == [(10, 10), (6, 6), (4, 4)]
    # Llamadas típicas: A una por intento, B dos (herramienta + respuesta), C tres.
    assert [r["llamadas"] for r in res.values()] == [10, 12, 12]
    assert all(r["errores_400"] == r["reintentos_429"] == r["otros_errores"] == 0 for r in res.values())
    assert informe["proveedor"] == "simulado"
    assert {"openai", "langchain-openai", "langchain-classic"} <= informe["versiones"].keys()


def test_modelo_irregular_cuenta_400_y_reintenta_429(tmp_path, capsys):
    res, _, esperas = _correr(tmp_path, "--modelos", "sim/irregular")
    a, b, c = res[("sim/irregular", "A")], res[("sim/irregular", "B")], res[("sim/irregular", "C")]
    # El 429 inicial se reintenta y no cuenta como fallo del intento.
    assert a["reintentos_429"] == 1 and 0 in esperas
    assert (a["aciertos"], a["errores_400"], a["tool_use_failed"]) == (8, 2, 2)
    assert (b["aciertos"], b["errores_400"]) == (3, 3)
    assert (c["aciertos"], c["errores_400"]) == (2, 2)
    tabla = capsys.readouterr().out
    assert "| `sim/irregular` | A: SDK crudo" in tabla and "| 8/10 | 2 (2) | 1 |" in tabla


def test_cuota_agotada_detiene_el_modelo_sin_esperar_una_hora(tmp_path):
    res, _, esperas = _correr(tmp_path, "--modelos", "sim/agotado,sim/perfecto", "--pruebas", "A,C")
    agotado_a, agotado_c = res[("sim/agotado", "A")], res[("sim/agotado", "C")]
    assert agotado_a["cuota_agotada"] and agotado_a["ejecutados"] == 0 and agotado_a["llamadas"] == 1
    assert agotado_c["cuota_agotada"] and agotado_c["llamadas"] == 0  # ni lo intenta
    assert 3600 not in esperas
    assert res[("sim/perfecto", "C")]["aciertos"] == 4  # el siguiente modelo sigue normal


def test_la_pausa_espacia_las_llamadas(tmp_path):
    _, informe, esperas = _correr(tmp_path, "--modelos", "sim/perfecto", "--pruebas", "A",
                                  "--intentos", "3", "--pausa", "31")
    assert informe["pausa_s"] == 31
    assert len([s for s in esperas if s > 30]) == 2  # 3 llamadas -> 2 esperas


def test_cadena_c_exige_que_la_nota_use_el_resultado_del_clima():
    clima = {"temperatura_celsius": 21.3, "condicion": "Nublado"}
    traza_ok = [(1, "clima", {"ciudad": "Concepción"}),
                (2, "tomar_nota", {"titulo": "Clima Concepcion", "contenido": "21,3 °C"})]
    assert medir._evaluar_c(traza_ok, clima, 1, "Listo")[0]
    # Ambas llamadas en el mismo turno: la nota no pudo conocer el clima.
    traza_paralela = [(1, "clima", {"ciudad": "Concepcion"}),
                      (1, "tomar_nota", {"titulo": "Clima Concepcion", "contenido": "pendiente"})]
    assert not medir._evaluar_c(traza_paralela, clima, 1, "Listo")[0]
    assert not medir._evaluar_c(traza_ok, clima, 1, "  ")[0]
