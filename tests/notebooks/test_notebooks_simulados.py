"""Ejecuta de punta a punta, sin GROQ_API_KEY ni red, los notebooks que tienen modo simulado.

Un notebook entra en esta prueba si define la variable ``MODO_SIMULADO`` (sin clave cambia
el LLM por uno simulado y los embeddings de Hugging Face por unos léxicos que no descargan
nada) o si su metadata trae ``"isy0101": {"ci_sin_clave": true}`` (no llama a ningún LLM). Los demás notebooks del curso llaman a Groq y solo se
ejecutan con ``scripts/e2e.py`` (gasta cuota, no corre en CI).

Se ejecuta una copia en memoria: las salidas guardadas en el repositorio no cambian.
Los archivos que el notebook genere van a ``salidas/`` junto al notebook (ignorado por git).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parents[2]
TIMEOUT_CELDA = 240


def notebooks_con_modo_simulado() -> list[Path]:
    salida = subprocess.check_output(["git", "ls-files", "*.ipynb"], cwd=RAIZ, text=True)
    rutas = [RAIZ / linea for linea in salida.splitlines() if linea]
    # Se incluyen también los notebooks nuevos aún sin commitear.
    sin_versionar = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "*.ipynb"], cwd=RAIZ, text=True
    )
    rutas += [RAIZ / linea for linea in sin_versionar.splitlines() if linea]
    return sorted(r for r in set(rutas) if r.is_file() and corre_sin_clave(r))


def corre_sin_clave(ruta: Path) -> bool:
    texto = ruta.read_text(encoding="utf-8")
    if "MODO_SIMULADO" in texto:
        return True
    nb = nbformat.reads(texto, as_version=4)
    return bool(nb.metadata.get("isy0101", {}).get("ci_sin_clave"))


NOTEBOOKS = notebooks_con_modo_simulado()


@pytest.mark.parametrize("ruta", NOTEBOOKS, ids=[r.relative_to(RAIZ).as_posix() for r in NOTEBOOKS])
def test_notebook_corre_en_modo_simulado(ruta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # El kernel hereda el entorno de este proceso.
    for variable in ("GROQ_API_KEY", "LANGSMITH_API_KEY", "OTEL_EXPORTER_OTLP_ENDPOINT"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("MODO_SIMULADO", "1")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

    nb = nbformat.read(ruta, as_version=4)
    cliente = NotebookClient(
        nb,
        timeout=TIMEOUT_CELDA,
        kernel_name="python3",
        resources={"metadata": {"path": str(ruta.parent)}},
    )
    cliente.execute()

    errores = [
        f"celda {i}: {s.get('ename')}: {s.get('evalue')}"
        for i, celda in enumerate(nb.cells)
        for s in celda.get("outputs", [])
        if s.get("output_type") == "error"
    ]
    assert not errores, errores
