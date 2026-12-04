"""Evalúa respuestas de un RAG con DeepEval y una métrica propia, sin clave ni red.

DeepEval no está en uv.lock (fija ``click<8.4``). Este archivo se salta si no está
instalado; en la CI se ejecuta con:

    uv run --with deepeval==4.3.7 pytest tests/ra1/test_rag_deepeval.py

La métrica es determinista (no usa un LLM juez), así que el umbral decide igual en
cada corrida: si una respuesta alucinada supera el umbral, la CI falla.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Antes de importar deepeval: que no envíe telemetría.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

deepeval = pytest.importorskip("deepeval")

from deepeval import assert_test  # noqa: E402
from deepeval.metrics import BaseMetric  # noqa: E402
from deepeval.test_case import LLMTestCase  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metricas_rag import fidelidad_lexica  # noqa: E402

CONTEXTO = [
    "El término 'inteligencia artificial' fue acuñado por John McCarthy en 1956 en la famosa "
    "Conferencia de Dartmouth, considerada el nacimiento oficial de la IA como campo de estudio.",
]


class FidelidadLexica(BaseMetric):
    """Métrica DeepEval: fracción de afirmaciones respaldadas por ``retrieval_context``."""

    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        self.async_mode = False
        self.include_reason = True

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        self.score = fidelidad_lexica(test_case.actual_output or "", test_case.retrieval_context or [])
        self.success = self.score >= self.threshold
        self.reason = f"{self.score:.0%} de las afirmaciones están respaldadas por el contexto"
        return self.score

    async def a_measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return bool(self.success)

    @property
    def __name__(self):
        return "Fidelidad léxica"


def caso(respuesta: str) -> LLMTestCase:
    return LLMTestCase(
        input="¿Quién acuñó el término 'inteligencia artificial'?",
        actual_output=respuesta,
        expected_output="John McCarthy, en 1956, en la Conferencia de Dartmouth.",
        retrieval_context=CONTEXTO,
    )


RESPUESTA_BUENA = "El término lo acuñó John McCarthy en 1956, en la Conferencia de Dartmouth."
RESPUESTA_ALUCINADA = (
    "Lo acuñó Alan Turing en 1950 durante un congreso en Londres. "
    "Ganó por ello el premio Nobel de Física."
)


def test_respuesta_fiel_supera_el_umbral():
    metrica = FidelidadLexica(threshold=0.7)
    metrica.measure(caso(RESPUESTA_BUENA))
    assert metrica.score == 1.0
    assert metrica.is_successful()


def test_respuesta_alucinada_no_supera_el_umbral():
    metrica = FidelidadLexica(threshold=0.7)
    metrica.measure(caso(RESPUESTA_ALUCINADA))
    assert metrica.score < 0.7
    assert not metrica.is_successful()


def test_assert_test_pasa_offline_con_la_respuesta_fiel():
    assert_test(caso(RESPUESTA_BUENA), [FidelidadLexica(threshold=0.7)], run_async=False)


def test_assert_test_falla_con_la_respuesta_alucinada():
    # Esto es lo que vería la CI: assert_test lanza AssertionError si alguna métrica no pasa.
    with pytest.raises(AssertionError):
        assert_test(caso(RESPUESTA_ALUCINADA), [FidelidadLexica(threshold=0.7)], run_async=False)
