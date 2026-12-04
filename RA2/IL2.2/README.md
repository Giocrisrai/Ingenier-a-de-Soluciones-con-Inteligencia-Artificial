# Módulo IL2.2: Sistemas de Memoria e Integración de Herramientas

Este módulo se centra en dotar a los agentes de IA de **memoria**, una capacidad crucial para pasar de interacciones simples a conversaciones coherentes y contextuales. Exploramos cómo los agentes pueden recordar información pasada para responder preguntas de seguimiento y mantener un diálogo fluido. En la segunda mitad damos el salto al **mundo exterior**: herramientas externas, un registro dinámico de herramientas y el patrón MCP.

## Antes de empezar

- **`GROQ_API_KEY`** en el archivo `.env` (local) o en los **Secrets** de Google Colab.
  Se consigue gratis en [console.groq.com](https://console.groq.com/).
- Modelos que usa cada notebook (están en `.env.example`, no hay que inventarlos):
  - `1-memory-agent` y `2-memory-agent-advanced` → **`GROQ_MODEL`** (`openai/gpt-oss-120b`).
  - `3-herramientas-externas` → **`GROQ_MODEL_TOOLS`** (`openai/gpt-oss-20b`) para cadenas multi-paso.
  - `4-memoria-largo-plazo` y `5-mcp-real` → **`GROQ_MODEL`**. Estos dos corren también **sin clave**
    (modo simulado: LLM con guion y, en el 4, embeddings léxicos en vez de Hugging Face).
- Dependencias: ya vienen en el entorno del repo (`uv sync`). En Colab, la primera celda de
  cada notebook las instala con `pip`.
- **Cuota**: la capa gratuita de Groq limita a 30 peticiones/min y 200K tokens/día en gpt-oss.
  Si aparece un error `429`, no está roto el código: hay que esperar o cambiar de modelo.

## Contenidos del Módulo

### 1. Agentes con Memoria Conversacional
- **`1-memory-agent.ipynb`**: El mismo puente de RA1 (`InMemorySaver` + `thread_id`) ahora vive en un **agente con herramientas** (`create_agent`). No re-ejecuta `AgentExecutor`: esa API quedó como contraste en IL2.1.

### 2. Sistemas de Memoria Avanzados
- **`2-memory-agent-advanced.ipynb`**: Las tres estrategias de RA1, aplicadas al agente:
  - **Buffer**: el checkpointer guarda todo el hilo.
  - **Ventana**: middleware que recorta a los últimos `k` intercambios.
  - **Resumen**: `SummarizationMiddleware` (recambio de `ConversationSummaryMemory`).
  - `ConversationBufferMemory` / `AgentExecutor` no se usan: están deprecados.

### 3. Herramientas Externas y MCP
- **`3-herramientas-externas.ipynb`**: Del historial interno al mundo exterior. Se define el
  *tool execution loop* completo con el SDK crudo de Groq, un `RegistroHerramientas` dinámico,
  herramientas con estado (carrito, lista de tareas), orquestación multi-paso y una simulación
  de servidor y cliente **MCP**. Cierra con un ejercicio de asistente de productividad.

  **Robustez: el agente que funciona en la demo y se cae con uso real.** La función
  `_pedir_al_modelo` de este notebook no llama al modelo "a pelo": reintenta ante los dos
  fallos normales de un agente en producción, y además desconfía de lo que le devuelve el modelo:

  | Qué falla | Cómo se ve | Cómo se maneja aquí |
  |---|---|---|
  | El modelo genera la llamada a la función mal formada | `400` con el código `tool_use_failed` | Reintento con espera creciente (no es un bug del código: es un fallo probabilístico del modelo) |
  | Se agota la cuota por minuto de la capa gratuita | `429` `rate_limit_exceeded` | Reintento esperando unos segundos |
  | El modelo manda argumentos basura (p. ej. `{"": ""}`) | `TypeError` al invocar la función de Python | Se sanean los argumentos antes de ejecutar nada |

  La idea de fondo: **la salida del LLM es entrada no confiable**. Un agente que no contempla
  estos tres casos parece perfecto en clase y se rompe en cuanto lo usa gente de verdad.

### 4. Memoria de Largo Plazo con Recuperación Semántica
- **`4-memoria-largo-plazo.ipynb`**: memoria de corto plazo (checkpointer, por `thread_id`) frente a
  memoria de largo plazo (`InMemoryStore` con índice de embeddings, por *namespace*). Uso directo del
  store (`put`, `search` con `score`, `get`, `delete`), un agente con herramientas `guardar_recuerdo` y
  `buscar_recuerdos` que acceden al store vía `ToolRuntime` y recuerda en un hilo nuevo lo aprendido en
  otro. Cierra con qué guardar y qué no (datos personales, minimización), borrado por derecho de
  supresión, caducidad y el paso a `PostgresStore` en producción.

### 5. MCP Real: Servidor, Cliente y Agente
- **`mcp_servidor_inventario.py`**: servidor MCP con el SDK oficial (`FastMCP`, transporte stdio) del
  inventario de una empresa ficticia: `consultar_stock` (lectura), `registrar_pedido` (escritura con
  validación) y el recurso `inventario://catalogo`. Se prueba en `tests/ra2/test_mcp_servidor.py`.
- **`5-mcp-real.ipynb`**: qué es MCP (primitivas y transportes stdio / Streamable HTTP) y en qué se
  diferencia de la simulación del notebook 3; el cliente oficial sin LLM (`ClientSession`:
  `initialize`, `list_tools`, `call_tool`, `read_resource`); un agente con `MultiServerMCPClient`
  (sesión por llamada frente a sesión persistente); seguridad (confirmación humana con
  `HumanInTheLoopMiddleware`, servidores de terceros, mínimo privilegio) y MCP frente a A2A.
  En Colab hay que subir `mcp_servidor_inventario.py` cuando el notebook lo pida.

## Conceptos Clave

- **Memoria Conversacional**: La capacidad de un agente para retener y utilizar información de interacciones pasadas.
- **Gestión de Estado (Stateful vs. Stateless)**: La diferencia entre un agente que recuerda el contexto (stateful) y uno que no lo hace (stateless).
- **Estrategias de Memoria**: Diferentes enfoques para gestionar el historial de una conversación, cada uno con sus propias ventajas y casos de uso (Buffer, Window, Summary).
- **Integración de Herramientas (Tool Integration)**: La capacidad de los agentes para utilizar herramientas externas (APIs, bases de datos, etc.) para realizar acciones y obtener información del mundo real.
- **Memoria de Largo Plazo**: hechos sobre el usuario que sobreviven entre conversaciones y se recuperan por similitud semántica (store + namespaces).
- **Model Context Protocol (MCP)**: protocolo estándar cliente/servidor para exponer herramientas, recursos y prompts a cualquier agente.

## Próximos Pasos

Una vez que un agente puede recordar conversaciones y usar herramientas, el siguiente paso es enseñarle a planificar. El **Módulo IL2.3** se centra en la **planificación y orquestación**. El contrato de memoria (`thread_id`) y de tools/MCP se documenta en **IL2.4** (`0-arquitectura-ra2.md`).