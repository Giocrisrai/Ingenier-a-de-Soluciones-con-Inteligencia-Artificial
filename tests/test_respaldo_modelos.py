"""Todo archivo que llama a Groq rota entre modelos gratuitos ante un 429.

La capa gratuita de Groq tiene cuota POR MODELO (200K tokens/día): sin respaldo, una
pasada del curso deja los notebooks fallando a media tarde. Ver GUIA_DEL_ESTUDIANTE.md §4.b.
Test estático: no llama a ninguna API.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# Archivos SIN respaldo a propósito: miden o diagnostican un modelo concreto, y rotar
# mezclaría modelos y falsearía el resultado.
SIN_RESPALDO = {
    "scripts/medir_tool_calling.py": "mide el tool calling de cada modelo por separado",
    "scripts/verify_groq.py": "diagnostica la clave y el modelo de Groq configurados",
    "RA3/IL3.1/4-metricas-precision-consistencia.ipynb": "mide precisión y consistencia de un modelo (solo el juez rota)",
}
# SDK crudo usado a propósito sin completar(): comparación directa de APIs/modelos.
SDK_SIN_COMPLETAR = {
    "RA1/IL1.1/2-langchain_model_api.ipynb": "compara LangChain con el SDK de Groq directo",
}

CHATGROQ = re.compile(r"\bChatGroq\(")
SDK_CRUDO = re.compile(r"(?<![\w.])Groq\(")
CREWAI_LLM = re.compile(r"\bLLMGroq\(\s*\n?\s*model=")


def codigo(ruta: Path) -> str:
    """Código del archivo sin las líneas de comentario."""
    if ruta.suffix == ".ipynb":
        nb = json.loads(ruta.read_text(encoding="utf-8"))
        texto = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    else:
        texto = ruta.read_text(encoding="utf-8")
    return "\n".join(linea for linea in texto.splitlines() if not linea.lstrip().startswith("#"))


def archivos() -> list[str]:
    salida = subprocess.check_output(["git", "ls-files", "*.py", "*.ipynb"], cwd=RAIZ, text=True)
    return [r for r in salida.splitlines() if not r.startswith(("tests/", "deploy/"))]


def con_llm() -> list[tuple[str, str]]:
    return [(r, codigo(RAIZ / r)) for r in archivos()
            if r not in SIN_RESPALDO and (RAIZ / r).exists()]


@pytest.mark.parametrize("ruta,fuente", [(r, f) for r, f in con_llm() if CHATGROQ.search(f)])
def test_chatgroq_con_respaldo(ruta, fuente):
    assert "def modelos_gratuitos" in fuente, f"{ruta}: crea ChatGroq sin modelos_gratuitos()"
    assert "with_fallbacks" in fuente or "ModelFallbackMiddleware" in fuente, ruta
    if "create_agent(" in fuente:
        assert "ModelFallbackMiddleware" in fuente, f"{ruta}: create_agent sin ModelFallbackMiddleware"


@pytest.mark.parametrize("ruta,fuente", [(r, f) for r, f in con_llm()
                                         if SDK_CRUDO.search(f) and r not in SDK_SIN_COMPLETAR])
def test_sdk_crudo_con_completar(ruta, fuente):
    assert "def completar" in fuente, f"{ruta}: usa Groq() sin completar()"
    assert 'params["messages"] = [mensaje_estandar(m) for m in params["messages"]]' in fuente, (
        f"{ruta}: completar() no limpia el historial antes de pasarlo a Mistral")


@pytest.mark.parametrize("ruta,fuente", [(r, f) for r, f in con_llm() if CREWAI_LLM.search(f)])
def test_crewai_con_fallbacks(ruta, fuente):
    assert "fallbacks=respaldos_gratuitos(" in fuente, ruta
    assert '"num_retries"' in fuente, f"{ruta}: Mistral (2 peticiones/min por modelo) necesita reintentos"


@pytest.mark.parametrize("ruta,fuente", [(r, f) for r, f in con_llm()
                                         if r.endswith(".ipynb") and ("def modelos_gratuitos" in f
                                                                      or "def completar" in f
                                                                      or "def respaldos_gratuitos" in f)])
def test_colab_lee_la_clave_de_mistral(ruta, fuente):
    """En Colab la clave opcional de Mistral también sale de los Secrets."""
    if "google.colab" in fuente:
        assert 'userdata.get("MISTRAL_API_KEY")' in fuente, ruta


def test_mensaje_estandar_quita_reasoning():
    """Un historial con la respuesta de gpt-oss (trae `reasoning`) debe llegar limpio a Mistral."""
    from groq.types.chat import ChatCompletionMessage

    fuente = codigo(RAIZ / "RA2/IL2.2/3-herramientas-externas.ipynb")
    inicio = fuente.index("CAMPOS_ESTANDAR =")
    fin = fuente.index("def completar")
    espacio: dict = {}
    exec(fuente[inicio:fin], espacio)
    respuesta = ChatCompletionMessage.model_validate({
        "role": "assistant", "content": None, "reasoning": "primero llamo a clima",
        "tool_calls": [{"id": "fc_1", "type": "function",
                        "function": {"name": "clima", "arguments": '{"ciudad": "Concepcion"}'}}],
    })
    limpio = espacio["mensaje_estandar"](respuesta)
    assert limpio == {"role": "assistant", "tool_calls": [
        {"id": "fc_1", "type": "function", "function": {"name": "clima", "arguments": '{"ciudad": "Concepcion"}'}}]}
    assert espacio["mensaje_estandar"]({"role": "user", "content": "hola"}) == {"role": "user", "content": "hola"}


def test_backend_tiene_respaldo():
    fuente = (RAIZ / "deploy/backend/agent.py").read_text(encoding="utf-8")
    assert "RESPALDO_MISTRAL" in fuente and "RateLimitError" in fuente


def test_excepciones_existen():
    for ruta in {**SIN_RESPALDO, **SDK_SIN_COMPLETAR}:
        assert (RAIZ / ruta).exists(), ruta
