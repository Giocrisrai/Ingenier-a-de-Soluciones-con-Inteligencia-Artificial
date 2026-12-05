# IL2.1: Arquitectura y Frameworks de Agentes

## 📋 Descripción General

En este módulo exploramos los fundamentos de la arquitectura de agentes inteligentes basados en LLM, progresando desde implementaciones básicas hasta **varios runtimes en paralelo**: grafo LangGraph (camino actual), `AgentExecutor` clásico y CrewAI. El objetivo no es memorizar una API: es **armar criterio** midiendo el mismo problema en cada una. Incluye configuraciones específicas para Groq.

## 🎯 Objetivos de Aprendizaje

- Comprender qué es un agente inteligente y sus componentes fundamentales (cerebro, memoria, herramientas, planificación)
- Dominar el ciclo de razonamiento ReAct (Reason + Act) y el Function Calling (tool calling) nativo de Groq
- Implementar agentes desde cero y comparar LangGraph, LangChain clásico (`AgentExecutor`) y CrewAI
- Configurar correctamente frameworks con la API de Groq
- Diseñar equipos de agentes colaborativos para tareas complejas
- Entender criterios de selección entre diferentes frameworks

## 📚 Contenido del Módulo

### 1. Fundamentos de Agentes Inteligentes
- **[1-agent-fundamentals.ipynb](1-agent-fundamentals.ipynb)** - Implementación de agente básico desde cero
  - Conceptos fundamentales: cerebro, memoria, herramientas
  - Ciclo ReAct (Reason + Act) manual
  - Parsing de texto y gestión de estado
  - Limitaciones y motivación para frameworks

### 2. Function Calling Nativo
- **[2-agent-function-calling.ipynb](2-agent-function-calling.ipynb)** - Mecanismo estructurado de tool calling
  - Definición de herramientas con JSON Schema
  - Ventajas sobre parsing manual: confiabilidad, seguridad
  - Flujo de llamadas estructuradas
  - Integración con Wikipedia API

### 3. LangGraph (camino actual)
- **[3-langgraph-agent.ipynb](3-langgraph-agent.ipynb)** - El runtime de agentes de LangChain 1.x
  - Puente con RA1: `StateGraph`, `MessagesState`, `InMemorySaver`
  - ReAct como grafo visible (`ToolNode` + `tools_condition`)
  - `create_agent` (no uses `create_react_agent` de LangGraph: está deprecado)
  - Grafo agentico con ruta condicional (no todo es un loop de herramientas)
  - Memoria de hilo con `thread_id`

### 3b. LangChain clásico (contraste)
- **[3-langchain-agent.ipynb](3-langchain-agent.ipynb)** - El mismo Marie Curie con `AgentExecutor`
  - `create_openai_tools_agent` + `AgentExecutor` (vive en `langchain_classic`)
  - Sigue apareciendo en tutoriales y repos de 2023-2025: hay que saber leerlo
  - No es el default para código nuevo

### 4. Framework CrewAI
- **[4-crewai-agent.ipynb](4-crewai-agent.ipynb)** - Equipos colaborativos de agentes
  - Conceptos: Agent, Task, Crew, Process
  - Especialización por roles: Investigador, Escritor
  - Coordinación secuencial con dependencias
  - **🔧 CONFIGURACIÓN CRÍTICA**: Prefijo `groq/` en el modelo (CrewAI usa LiteLLM)

### 5. Criterio
- **[5-criterio-frameworks.md](5-criterio-frameworks.md)** - Tabla para decidir con evidencia después de correr 3, 3b y 4

## 🔧 Configuraciones Técnicas Importantes

### Variables de Entorno Requeridas
```bash
export GROQ_API_KEY="gsk_tu_api_key_de_groq"
export GROQ_MODEL="openai/gpt-oss-120b"
export GROQ_MODEL_FAST="openai/gpt-oss-20b"
export GROQ_MODEL_TOOLS="openai/gpt-oss-20b"
```

Consigue tu API key gratuita en [console.groq.com](https://console.groq.com/).

> **Cuota de la capa gratuita.** Ambos gpt-oss: 30 peticiones/min, 1.000/día,
> 8K tokens/min y **200K tokens/día**. El límite que se agota primero es el diario de tokens.
> Si aparece un error **`429`**, no está roto el código: hay que esperar o cambiar de modelo
> (`GROQ_MODEL=openai/gpt-oss-20b`).

### ⚠️ Qué modelo usar según el tipo de agente

El *tool calling* no lo resuelve la API por su cuenta: es el **modelo** el que debe generar la
llamada a la función con el formato exacto que la API espera. Si se equivoca, Groq responde
con un error `400` y el código `tool_use_failed`.

Lo medimos con las herramientas de estos mismos notebooks, y el resultado es menos intuitivo
de lo que parece:

| Vía de código | `openai/gpt-oss-120b` | `openai/gpt-oss-20b` |
|---|---|---|
| A. SDK crudo de Groq, esquema JSON escrito a mano, prompt en español (10 intentos) | 7/10 | **10/10** |
| B. LangChain `create_openai_tools_agent` + `AgentExecutor` (6 intentos) | 6/6 | 6/6 |
| C. Cadena multi-paso clima → tomar_nota, SDK crudo (4 intentos) | **4/4** | 3/4 (1 × `tool_use_failed`) |

Medición del 5 de diciembre de 2026 con `scripts/medir_tool_calling.py`. En la prueba A los tres
fallos del modelo grande no son errores de la API: **respondió de memoria sin llamar a la
herramienta**, algo que con `tool_choice="auto"` el modelo tiene permitido hacer.

**El "mejor modelo para herramientas" depende de la vía.** El modelo pequeño gana con una sola
llamada y prompt en español; el grande gana en la cadena de varios pasos; con el agente de
LangChain empatan. (En agosto de 2026, con otro prompt, la prueba B dio 6/6 contra 4/6 a favor del
grande: el mismo test cambia entre versiones del modelo y del prompt.) Con 4 a 10 intentos, una
diferencia de un acierto es una pista, no una conclusión.

> **Reproducir la medición:** `uv run python scripts/medir_tool_calling.py --proveedor groq` (o `--proveedor mistral --modelos ministral-8b-latest`) corre las tres pruebas (SDK crudo, agente de LangChain y cadena multi-paso) con estas mismas herramientas y entrega la tabla en Markdown; `--simular` prueba el script sin red ni cuota.

La prueba C es el caso más exigente: el agente encadena **varias** llamadas a herramientas dentro
de una misma conversación. En agosto de 2026, con los Llama ya retirados, `llama-3.1-8b` acertó 2/4 y
`openai/gpt-oss-20b` 4/4; por eso existe `GROQ_MODEL_TOOLS` (`openai/gpt-oss-20b`, un modelo
open-weight servido por Groq, no la API de OpenAI). En diciembre el 20b falló una de cuatro con
`tool_use_failed`: el notebook lo maneja con reintento, que es justo la lección del final.

Por eso en este curso:

- **Herramientas con el SDK crudo, una llamada por consulta** → `GROQ_MODEL_FAST`
  (`openai/gpt-oss-20b`). Notebook `2-agent-function-calling`.
- **Cadenas multi-paso de herramientas** → `GROQ_MODEL_TOOLS` (`openai/gpt-oss-20b`).
  Notebook `3-herramientas-externas` de IL2.2.
- **Agentes LangGraph / `create_agent`** → `GROQ_MODEL` (`openai/gpt-oss-120b`).
  Notebooks `3-langgraph-agent` y, en IL2.2, `1-memory-agent` y `2-memory-agent-advanced`.
- **Agentes LangChain clásicos (`AgentExecutor`)** → `GROQ_MODEL`.
  Notebook `3-langchain-agent` (contraste).
- **Agentes ReAct por prompt** (`langchain_classic.agents.create_react_agent`) → `GROQ_MODEL`.
  No les afecta el formato de tool calling: el modelo escribe texto plano. IL2.3 modo clásico.

### El mismo test, en otro proveedor

Repetimos exactamente la misma medición contra **Mistral**, que habla el mismo protocolo
(lo viste en IL1.1) y también tiene capa gratuita:

| Modelo | A. SDK crudo (10) | B. Agente LangChain (6) | C. Multi-paso (4) |
|---|---|---|---|
| `openai/gpt-oss-120b` (Groq) | 7/10 | 6/6 | 4/4 |
| `openai/gpt-oss-20b` (Groq) | 10/10 | 6/6 | 3/4 |
| `ministral-8b-latest` (Mistral) | **10/10** | **6/6** | **4/4** |

Medición del 4 y 5 de diciembre de 2026. La capa gratuita de Mistral ya no da acceso a
`mistral-small-latest` (responde `429` con límite de 0 peticiones por minuto); el modelo gratuito
con herramientas es `ministral-8b-latest`, con 2 peticiones por minuto **por modelo**. El script
espera entre llamadas por eso. En agosto, `mistral-small-latest` también había sacado 10/10 y 4/4.

Mistral no falló ninguna, y es un modelo de 8B. **Eso no significa que Mistral sea "mejor"**:
significa que el formato de llamada a herramientas se le da bien. Otro modelo puede ganarle en
razonamiento, en velocidad (Groq es varias veces más rápido) o en coste. Por eso en el curso es
el **respaldo** cuando Groq agota la cuota diaria, no el modelo principal.

La conclusión práctica no es "usa Mistral", sino: **cuando montes un agente, mide el
proveedor y el modelo con TUS herramientas antes de decidir.** Es barato de medir y caro
de descubrir en producción.

Dos lecciones que se llevan a producción:

1. **El modelo más grande no es automáticamente el mejor para un agente.** Cuando el agente
   depende de un formato de salida exacto, la fiabilidad de ese formato pesa tanto como la
   capacidad de razonamiento.
2. **Hay que medirlo, no suponerlo**, y medirlo con *tu* prompt y *tus* herramientas: cambiar
   el prompt del sistema fue suficiente para invertir qué modelo era el más fiable.

Y en cualquier caso, trata `tool_use_failed` como un error **esperable**: en producción se
maneja con reintento, no se asume que no va a ocurrir.

### Configuración para LangChain
```python
# ChatGroq lee GROQ_API_KEY del entorno automáticamente
from langchain_groq import ChatGroq
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
```

### Configuración para CrewAI (CRÍTICA)
```python
# CrewAI enruta por LiteLLM: el prefijo "groq/" es obligatorio
import os
from crewai import LLM
llm = LLM(model=f"groq/{os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')}", temperature=0)
```

> **Instalación:** el extra es obligatorio → `pip install "crewai[litellm]" crewai-tools`.
> Desde CrewAI 1.x LiteLLM ya no viene incluido y Groq no es un proveedor nativo, así que sin
> ese extra `LLM(model="groq/...")` falla con `ImportError`. En el repo ya está en `pyproject.toml`.

## ⚠️ Problemas Comunes y Soluciones

### 1. Error de Autenticación o de proveedor en CrewAI
**Síntoma**: `AuthenticationError: Incorrect API key provided` / `LLM Provider NOT provided`
**Causa**: Falta `GROQ_API_KEY` en el entorno, o el modelo no lleva el prefijo del proveedor
**Solución**: Definir `GROQ_API_KEY` en `.env` (o en los Secrets de Colab) y usar `model="groq/openai/gpt-oss-120b"`

### 2. Error de Herramientas en CrewAI
**Síntoma**: `'Tool' object is not callable`
**Causa**: Mezclar decorador `@tool` de LangChain con CrewAI
**Solución**: Usar `BaseTool` de `crewai_tools`

### 3. Error de Parámetro Verbose
**Síntoma**: `ValidationError: Input should be a valid boolean`
**Causa**: Usar `verbose=2` en lugar de boolean
**Solución**: Usar `verbose=True` en Crew

## 🏗️ Patrones Arquitectónicos Implementados

| **Patrón** | **Notebook** | **Características** |
|------------|--------------|-------------------|
| **Monolítico** | 1-agent-fundamentals | Toda la lógica en una función, parsing manual |
| **Estructurado** | 2-agent-function-calling | JSON Schema, llamadas nativas |
| **Grafo (actual)** | 3-langgraph-agent | Estado, nodos, aristas, checkpointer |
| **Caja clásica** | 3-langchain-agent | `AgentExecutor` oculta el ciclo |
| **Colaborativo** | 4-crewai-agent | Múltiples agentes especializados |

## 🔄 Comparación de Frameworks

La tabla larga y la pauta de clase están en [5-criterio-frameworks.md](5-criterio-frameworks.md).

| **Criterio** | **LangGraph / `create_agent`** | **AgentExecutor (clásico)** | **CrewAI** |
|-------------|--------------|------------|------------|
| **Especialización** | Agente individual o grafo con rutas | Agente individual | Equipos por roles |
| **Qué ves al depurar** | Nodos, estado, `thread_id` | Cadena opaca del executor | Roles, tasks, handoff |
| **Código nuevo en 2026** | **Sí, default** | No: solo lectura | Sí, si hay equipo real |
| **Configuración Groq** | `ChatGroq` + `GROQ_API_KEY` | Igual | Prefijo `groq/` (LiteLLM) |
| **Memoria** | Checkpointer | Lista `chat_history` | Depende del Crew |

## 📝 Actividades Prácticas

### Ejercicios Implementados
1. **Agente Básico**: Implementación desde cero con ReAct manual
2. **Function Calling**: Agente con Wikipedia usando JSON Schema
3. **LangGraph**: Grafo ReAct + `create_agent` + ruta condicional
4. **Clásico**: El mismo problema con `AgentExecutor` (contraste)
5. **Equipo CrewAI**: Investigador + Escritor colaborativo
6. **Criterio**: Tabla en `5-criterio-frameworks.md`

### Casos de Uso Desarrollados
- **Investigación Automatizada**: Búsqueda y síntesis de información
- **Generación de Contenido**: Biografías basadas en investigación
- **Workflows Multi-agente**: Coordinación secuencial especializada

## 🎓 Preparación para IL2.2

### Conceptos Avanzados Siguientes
- **Memory Systems**: Sistemas de memoria persistente y contextual
- **Model Context Protocol (MCP)**: Estándar para integración de herramientas
- **Advanced Planning**: Algoritmos de planificación y re-planificación
- **Tool Integration**: APIs complejas y bases de datos

### Base Establecida
- ✅ Fundamentos sólidos de agentes inteligentes
- ✅ Experiencia con frameworks principales
- ✅ Configuraciones de producción para la API de Groq
- ✅ Patrones de colaboración entre agentes
- ✅ Debugging y troubleshooting de sistemas complejos

## 🔗 Recursos Adicionales

### Documentación Oficial
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)
- [CrewAI Documentation](https://docs.crewai.com/)
- [Groq Tool Use (Function Calling)](https://console.groq.com/docs/tool-use)

### Herramientas de Desarrollo
- [LangSmith](https://smith.langchain.com/) - Observabilidad para agentes LangChain
- [Groq Console](https://console.groq.com/) - API keys, modelos disponibles y límites de uso

### Troubleshooting y Soporte
- [GitHub Issues - CrewAI](https://github.com/crewAIInc/crewAI/issues)
- [LangChain Community](https://github.com/langchain-ai/langchain/discussions)

## 💡 Mejores Prácticas Identificadas

1. **Configuración de Entorno**: Verificar variables antes de ejecutar agentes
2. **Manejo de Errores**: Implementar validación robusta en herramientas
3. **Documentación de Herramientas**: Descripciones claras para mejor selección
4. **Debugging**: Usar modo verbose para observar flujo de decisiones
5. **Versionado**: Mantener compatibilidad entre versiones de frameworks
6. **Testing**: Probar configuraciones en entornos similares a producción