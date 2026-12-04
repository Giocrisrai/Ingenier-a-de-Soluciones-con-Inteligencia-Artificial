"""Métrica de fidelidad léxica para evaluar un RAG sin llamar a ningún LLM.

Imita la idea de *faithfulness* de RAGAS: se parte la respuesta en afirmaciones
(oraciones) y se cuenta qué fracción está respaldada por el contexto recuperado.
Aquí "respaldada" se decide por solapamiento de palabras de contenido, no por un juez
LLM: es determinista y corre en la CI, a cambio de ser más tosca.

    fidelidad = afirmaciones respaldadas / afirmaciones totales
"""

from __future__ import annotations

import re
import unicodedata

PALABRAS_VACIAS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "a",
    "en", "y", "o", "que", "por", "para", "con", "sin", "se", "su", "sus", "es",
    "fue", "como", "lo", "le", "más", "mas", "pero", "sobre", "entre", "este", "esta",
}


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes: 'Década' -> 'decada'."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sin_tildes.lower()


def palabras_contenido(texto: str) -> set[str]:
    """Palabras (o números) que aportan significado: sin palabras vacías ni monosílabos."""
    fichas = re.findall(r"[a-z0-9]+", normalizar(texto))
    return {f for f in fichas if f not in PALABRAS_VACIAS and (len(f) > 2 or f.isdigit())}


def afirmaciones(respuesta: str) -> list[str]:
    """Parte la respuesta en oraciones; cada una se trata como una afirmación."""
    partes = re.split(r"(?<=[.;!?])\s+", respuesta.strip())
    return [p for p in partes if palabras_contenido(p)]


def fidelidad_lexica(respuesta: str, contexto: list[str], umbral_afirmacion: float = 0.7) -> float:
    """Fracción de afirmaciones cuyo vocabulario aparece, en su mayoría, en el contexto.

    Una afirmación cuenta como respaldada si al menos ``umbral_afirmacion`` de sus
    palabras de contenido están en el contexto. Respuesta vacía -> 0.0.
    """
    vocabulario = palabras_contenido(" ".join(contexto))
    lista = afirmaciones(respuesta)
    if not lista:
        return 0.0
    respaldadas = 0
    for afirmacion in lista:
        palabras = palabras_contenido(afirmacion)
        if len(palabras & vocabulario) / len(palabras) >= umbral_afirmacion:
            respaldadas += 1
    return respaldadas / len(lista)
