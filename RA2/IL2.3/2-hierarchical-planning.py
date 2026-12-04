"""
IL2.3: Planificación Jerárquica con LangChain (MODO CLÁSICO)
===========================================================
Usa AgentExecutor. Compáralo con 3-langgraph-orquestacion.py (grafo supervisor).

Este módulo demuestra cómo implementar planificación jerárquica, donde un objetivo 
complejo se descompone en sub-objetivos manejables organizados en niveles de abstracción.

Conceptos Clave:
- Descomposición de objetivos complejos en sub-tareas
- Niveles de abstracción (Alto, Medio, Bajo)
- Gestión de dependencias entre sub-objetivos
- Ejecución ordenada según prioridades

Para Estudiantes:
La planificación jerárquica es útil cuando tienes tareas complejas que necesitan 
dividirse en pasos más pequeños y manejables. Por ejemplo, "Desarrollar una aplicación"
se divide en: diseñar, implementar, probar, desplegar.
"""

# Requiere: pip install langchain langchain-classic langchain-groq groq python-dotenv
# (langchain-classic es obligatorio: create_react_agent / AgentExecutor / hub viven ahi en LangChain 1.x)
from langchain_core.prompts import PromptTemplate
from groq import RateLimitError as CuotaGroq
from langchain_groq import ChatGroq
from openai import RateLimitError as CuotaOpenAI
from langchain_classic.agents import create_react_agent, AgentExecutor, Tool

from typing import List, Dict, Any
import os
import json

from _demo_utils import pause_demo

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

# Configurar LLM (ChatGroq lee GROQ_API_KEY del entorno automáticamente)
MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# --- Modelos gratuitos con respaldo -------------------------------------------
# La capa gratuita de Groq tiene cuota POR MODELO (200K tokens/día). Si un modelo
# responde 429 (cuota agotada), LangChain pasa al siguiente de la lista.
# Mistral es opcional: solo entra si definiste MISTRAL_API_KEY (2 peticiones/min).

CUOTA_AGOTADA = (CuotaGroq, CuotaOpenAI)


def modelos_gratuitos(primero=MODELO, reasoning_effort="low", **params):
    """Modelos gratuitos en orden de preferencia: [principal, respaldo1, ...].

    `params` (temperature, max_tokens…) van a todos; `reasoning_effort` solo a Groq,
    porque Mistral no lo acepta. `max_retries=1` en Groq es a propósito: un 429 de
    cuota diaria no se arregla reintentando, hay que cambiar de modelo.
    """
    groq = dict.fromkeys([primero, "openai/gpt-oss-120b", "openai/gpt-oss-20b"])
    modelos = [ChatGroq(model=m, reasoning_effort=reasoning_effort, max_retries=1, **params) for m in groq]
    if os.getenv("MISTRAL_API_KEY"):
        from langchain_openai import ChatOpenAI  # Mistral habla el mismo protocolo que OpenAI

        modelos += [
            ChatOpenAI(model=m, base_url="https://api.mistral.ai/v1",
                       api_key=os.environ["MISTRAL_API_KEY"], max_retries=6, **params)
            for m in ("ministral-14b-latest", "ministral-8b-latest", "ministral-3b-latest")
        ]
    return modelos


def llm_con_respaldo(primero=MODELO, **params):
    """Un chat que, si el modelo principal responde 429, pasa al siguiente gratuito."""
    principal, *respaldos = modelos_gratuitos(primero, **params)
    return principal.with_fallbacks(respaldos, exceptions_to_handle=CUOTA_AGOTADA)


llm = llm_con_respaldo(temperature=0.7)

print("✅ LLM configurado correctamente")


class HierarchicalPlanner:
    """
    Planificador Jerárquico que descompone objetivos en múltiples niveles
    
    Atributos:
        llm: Modelo de lenguaje para generar planes
        levels: Niveles de abstracción (alto, medio, bajo)
        plan_hierarchy: Estructura del plan jerárquico
    """
    
    def __init__(self, llm):
        self.llm = llm
        self.levels = ["Alto", "Medio", "Bajo"]
        self.plan_hierarchy = {}
    
    def decompose_goal(self, goal: str) -> Dict[str, List[str]]:
        """
        Descompone un objetivo en sub-objetivos jerárquicos
        
        Args:
            goal: Objetivo principal a descomponer
            
        Returns:
            Diccionario con niveles y sus sub-objetivos
        """
        print(f"\n🎯 Descomponiendo objetivo: '{goal}'")
        print("=" * 60)
        
        # Prompt para descomposición jerárquica
        decomposition_prompt = f"""
        Descompón el siguiente objetivo en 3 niveles jerárquicos:
        
        Objetivo Principal: {goal}
        
        Proporciona la descomposición en formato JSON con esta estructura:
        {{
            "Alto": ["sub-objetivo 1", "sub-objetivo 2", ...],
            "Medio": ["tarea 1", "tarea 2", ...],
            "Bajo": ["acción 1", "acción 2", ...]
        }}
        
        - Nivel Alto: Grandes fases o etapas del proyecto
        - Nivel Medio: Tareas específicas dentro de cada fase
        - Nivel Bajo: Acciones concretas y detalladas
        
        Responde SOLO con el JSON, sin texto adicional.
        """
        
        try:
            response = self.llm.invoke(decomposition_prompt)
            import re as _re
            _raw = response.content.strip()
            _match = _re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', _raw)
            _cleaned = _match.group(1) if _match else _raw
            hierarchy = json.loads(_cleaned)
            
            # Mostrar la jerarquía
            for level in self.levels:
                print(f"\n📊 Nivel {level}:")
                for i, item in enumerate(hierarchy.get(level, []), 1):
                    print(f"   {i}. {item}")
            
            self.plan_hierarchy = hierarchy
            return hierarchy
            
        except Exception as e:
            print(f"⚠️ Error en descomposición: {e}")
            # Plan por defecto
            return {
                "Alto": ["Fase 1", "Fase 2", "Fase 3"],
                "Medio": ["Tarea 1", "Tarea 2", "Tarea 3"],
                "Bajo": ["Acción 1", "Acción 2", "Acción 3"]
            }
    
    def create_execution_plan(self, hierarchy: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        """
        Crea un plan de ejecución ordenado desde el nivel más bajo al más alto
        
        Args:
            hierarchy: Jerarquía de objetivos
            
        Returns:
            Lista de tareas ordenadas para ejecución
        """
        print("\n\n📋 Generando Plan de Ejecución...")
        print("=" * 60)
        
        execution_plan = []
        task_id = 1
        
        # Ejecutar desde el nivel más bajo (acciones concretas) hacia arriba
        for level in reversed(self.levels):
            items = hierarchy.get(level, [])
            priority = self.levels.index(level) + 1
            
            for item in items:
                task = {
                    "id": task_id,
                    "level": level,
                    "description": item,
                    "priority": priority,
                    "status": "pending"
                }
                execution_plan.append(task)
                task_id += 1
        
        # Mostrar plan de ejecución
        print("\n🔢 Orden de Ejecución (del detalle a lo general):")
        for task in execution_plan:
            print(f"   [{task['id']}] {task['level']}: {task['description']} (Prioridad: {task['priority']})")
        
        return execution_plan
    
    def execute_plan(self, execution_plan: List[Dict[str, Any]]) -> None:
        """
        Simula la ejecución del plan jerárquico
        
        Args:
            execution_plan: Plan de ejecución a ejecutar
        """
        print("\n\n🚀 Ejecutando Plan Jerárquico...")
        print("=" * 60)
        
        for task in execution_plan:
            print(f"\n▶️  Ejecutando Tarea #{task['id']}")
            print(f"    Nivel: {task['level']}")
            print(f"    Descripción: {task['description']}")
            print(f"    Prioridad: {task['priority']}")
            
            # Simular ejecución
            task['status'] = "completed"
            print(f"    ✅ Estado: Completada")
        
        print("\n\n🎉 Plan Jerárquico Completado Exitosamente!")
        
        # Resumen
        print("\n📊 Resumen de Ejecución:")
        for level in reversed(self.levels):
            count = sum(1 for t in execution_plan if t['level'] == level)
            print(f"   - Nivel {level}: {count} tareas completadas")


def demo_hierarchical_planning():
    """
    Demostración educativa de planificación jerárquica
    """
    print("\n" + "="*70)
    print("  🎓 DEMOSTRACIÓN: PLANIFICACIÓN JERÁRQUICA CON LANGCHAIN")
    print("="*70)
    
    # Crear planificador
    planner = HierarchicalPlanner(llm)
    
    # Ejemplo 1: Desarrollo de Software
    print("\n\n📚 EJEMPLO 1: Desarrollo de una Aplicación Web")
    print("-" * 70)
    
    goal1 = "Desarrollar una aplicación web de gestión de tareas"
    hierarchy1 = planner.decompose_goal(goal1)
    plan1 = planner.create_execution_plan(hierarchy1)
    planner.execute_plan(plan1)
    
    # Ejemplo 2: Investigación Académica
    print("\n\n" + "="*70)
    print("\n📚 EJEMPLO 2: Investigación sobre Inteligencia Artificial")
    print("-" * 70)
    
    goal2 = "Realizar una investigación académica sobre IA en educación"
    hierarchy2 = planner.decompose_goal(goal2)
    plan2 = planner.create_execution_plan(hierarchy2)
    planner.execute_plan(plan2)
    
    # Lecciones aprendidas
    print("\n\n" + "="*70)
    print("  💡 LECCIONES CLAVE PARA ESTUDIANTES")
    print("="*70)
    print("""
    1. La planificación jerárquica ayuda a manejar la complejidad
    2. Dividir objetivos grandes en pasos pequeños facilita la ejecución
    3. Los niveles de abstracción permiten ver el proyecto desde diferentes perspectivas
    4. La priorización asegura que se completen primero las tareas fundamentales
    5. Un plan bien estructurado mejora la organización y el seguimiento
    """)


def demo_with_agent():
    """
    Demostración usando un agente LangChain con herramienta de planificación
    """
    print("\n\n" + "="*70)
    print("  🤖 DEMOSTRACIÓN: AGENTE CON PLANIFICACIÓN JERÁRQUICA")
    print("="*70)
    
    # Herramienta de planificación
    def plan_hierarchically(objetivo: str) -> str:
        """Crea un plan jerárquico para un objetivo dado"""
        planner = HierarchicalPlanner(llm)
        hierarchy = planner.decompose_goal(objetivo)
        
        # Formatear resultado
        result = f"Plan Jerárquico para: {objetivo}\n\n"
        for level in ["Alto", "Medio", "Bajo"]:
            result += f"Nivel {level}:\n"
            for item in hierarchy.get(level, []):
                result += f"  - {item}\n"
            result += "\n"
        return result
    
    # Crear herramienta
    planning_tool = Tool(
        name="PlanificadorJerarquico",
        func=plan_hierarchically,
        description="Crea un plan jerárquico descomponiendo un objetivo complejo en sub-objetivos organizados por niveles de abstracción."
    )
    
    # Crear agente
    # El prompt ReAct, definido aquí en vez de descargarlo del hub de LangChain.
    # Antes era `hub.pull("hwchase17/react")`: necesitaba red y deserializaba un objeto
    # de un tercero. Tenerlo a la vista es además mejor para entender cómo razona el agente.
    PLANTILLA_REACT = """Answer the following questions as best you can. You have access to the following tools:

    {tools}

    Use the following format:

    Question: the input question you must answer
    Thought: you should always think about what to do
    Action: the action to take, should be one of [{tool_names}]
    Action Input: the input to the action
    Observation: the result of the action
    ... (this Thought/Action/Action Input/Observation can repeat N times)
    Thought: I now know the final answer
    Final Answer: the final answer to the original input question

    Begin!

    Question: {input}
    Thought:{agent_scratchpad}"""

    prompt = PromptTemplate.from_template(PLANTILLA_REACT)
    agent = create_react_agent(llm, tools=[planning_tool], prompt=prompt)
    agent_executor = AgentExecutor(
        agent=agent,
        tools=[planning_tool],
        verbose=True,
        # El ReAct por texto falla si el modelo se sale del formato "Action:/Final Answer:".
        # Con esto el error vuelve al modelo como observación y puede corregirse.
        handle_parsing_errors=True,
        max_iterations=6,
    )

    # Ejecutar agente
    print("\n🤖 Agente trabajando en planificación...\n")
    resultado = agent_executor.invoke({"input": "Crea un plan jerárquico para organizar un evento académico de IA"})["output"]
    print(f"\n📋 Resultado del Agente:\n{resultado}")


if __name__ == "__main__":
    # Ejecutar demostraciones
    demo_hierarchical_planning()
    
    print("\n\n" + "="*70)
    pause_demo("Presiona ENTER para ver la demostración con agente...")
    demo_with_agent()
    
    print("\n\n✅ Demostración completada. ¡Experimenta con tus propios objetivos!")

