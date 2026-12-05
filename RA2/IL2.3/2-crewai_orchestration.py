"""
IL2.3: Orquestación Multi-Agente con CrewAI
==========================================
Ejemplo de cómo dos agentes CrewAI colaboran para resolver una tarea.
"""

# Requiere: pip install "crewai[litellm]" crewai-tools python-dotenv
# (el extra [litellm] es obligatorio: sin el, LLM(model="groq/...") falla con ImportError)
from crewai import Agent, Task, Crew, LLM
import logging
import os

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️ python-dotenv no está instalado. Instálalo con: pip install python-dotenv")
    exit(1)

# Obtener variables de entorno
if not os.getenv("GROQ_API_KEY"):
    print("❌ GROQ_API_KEY no está configurada. Por favor verifica tu archivo .env")
    print("💡 Tu archivo .env debe contener: GROQ_API_KEY=gsk_tu_clave_aqui")
    exit(1)

class LLMGroq(LLM):
    """crewai.LLM que no envía a Groq el marcador interno `cache_breakpoint` de CrewAI.

    CrewAI 1.15 marca el mensaje de sistema para el prompt caching de Anthropic y, en la
    ruta de LiteLLM, no lo borra antes de enviar; Groq rechaza el campo con un 400.
    """

    def _format_messages_for_provider(self, messages):
        limpios = [{k: v for k, v in m.items() if k != "cache_breakpoint"} for m in messages]
        return super()._format_messages_for_provider(limpios)


# --- Modelos gratuitos con respaldo (LiteLLM) ---------------------------------
# La capa gratuita de Groq tiene cuota POR MODELO (200K tokens/día). LiteLLM, el motor
# que usa CrewAI, acepta `fallbacks`: si el modelo falla (p. ej. 429, cuota agotada),
# repite la llamada con el siguiente de la lista.
# Mistral es opcional: solo entra si definiste MISTRAL_API_KEY (2 peticiones/min).
def respaldos_gratuitos(primero):
    """Modelos de respaldo para LiteLLM, en orden de preferencia (sin el principal)."""
    respaldos = [f"groq/{m}" for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b") if m != primero]
    if os.getenv("MISTRAL_API_KEY"):
        # drop_params: LiteLLM quita lo que Mistral no acepta (p. ej. reasoning_effort).
        # num_retries: la capa gratuita de Mistral admite ~2 peticiones/min y un agente de
        # CrewAI encadena varias; ante un 429 LiteLLM espera (1, 2, 4… hasta 10 s) y reintenta.
        respaldos += [{"model": f"mistral/{m}", "drop_params": True, "num_retries": 8}
                      for m in ("ministral-14b-latest", "ministral-8b-latest", "ministral-3b-latest")]
    return respaldos


# LiteLLM imprime la traza completa de cada intento fallido; el respaldo ya lo resuelve.
logging.getLogger("LiteLLM").setLevel(logging.CRITICAL)


# LLM de CrewAI apuntando a Groq (el prefijo "groq/" es obligatorio: CrewAI usa LiteLLM)
MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
llm = LLMGroq(
    model=f"groq/{MODELO}",
    temperature=0.2,
    reasoning_effort="low",
    fallbacks=respaldos_gratuitos(MODELO),  # si el modelo responde 429, LiteLLM prueba estos
)

print("✅ LLM de Groq configurado para CrewAI")

# Agente 1: Investigador
investigador = Agent(
    role="Investigador",
    goal="Buscar información sobre la capital de Francia",
    backstory="Eres experto en encontrar datos rápidos.",
    llm=llm
)

# Agente 2: Redactor
redactor = Agent(
    role="Redactor",
    goal="Redactar una respuesta clara y breve",
    backstory="Eres especialista en explicar conceptos de forma sencilla.",
    llm=llm
)

# Tareas
tarea_investigar = Task(
    description="Busca cuál es la capital de Francia",
    expected_output="El nombre de la capital de Francia",
    agent=investigador
)
tarea_redactar = Task(
    description="Redacta una respuesta usando la información encontrada",
    expected_output="Una respuesta clara y breve sobre la capital de Francia",
    agent=redactor,
    context=[tarea_investigar]
)

# Crew (equipo)
crew = Crew(
    agents=[investigador, redactor],
    tasks=[tarea_investigar, tarea_redactar],
    verbose=True
)

if __name__ == "__main__":
    print("Orquestación multi-agente con CrewAI:")
    print(crew.kickoff()) 