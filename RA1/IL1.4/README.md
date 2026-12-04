# Módulo 4: Evaluación y Optimización de LLMs y RAG

Este módulo se centra en un aspecto crítico del desarrollo de sistemas de IA: la **evaluación y optimización**. A través de herramientas prácticas y conceptos teóricos, aprenderás a medir y mejorar el rendimiento de los sistemas de Generación Aumentada por Recuperación (RAG).

## Objetivos de Aprendizaje

- **Comprender la importancia de la evaluación sistemática** en los sistemas RAG para identificar fallos en la recuperación y generación.
- **Identificar y aplicar métricas clave** como la Precisión del Contexto, Fidelidad de la Respuesta y Relevancia.
- **Utilizar LangSmith** como plataforma para la trazabilidad, monitoreo y evaluación automatizada de pipelines de RAG.
- **Implementar un ciclo de mejora continua**: evaluar, analizar resultados y optimizar el sistema de forma iterativa.

## Contenido del Módulo

### Conceptos Fundamentales

- **¿Por qué evaluar?**: Se explora la necesidad de ir más allá de la intuición y adoptar un enfoque basado en datos para la optimización de sistemas RAG.
- **Métricas Clave**:
    - **Recuperación (Retrieval)**: `Context Precision` y `Context Recall`.
    - **Generación (Generation)**: `Faithfulness` (Fidelidad) y `Answer Relevancy` (Relevancia de la Respuesta).

### Archivos y Actividades Prácticas

1.  **`1-evaluation-metrics.ipynb`**
    - **Descripción**: Notebook que implementa las métricas clave de evaluación RAG: Faithfulness, Answer Relevancy y Context Precision. Incluye un dataset de evaluación con 7 ejemplos sobre tecnología.
    - **Actividades**: Evaluar respuestas generadas vs esperadas, calcular tasas de error y analizar resultados.

2.  **`1-evaluation-rag.py`**
    - **Descripción**: Una aplicación interactiva construida con **Streamlit** que permite visualizar un sistema RAG en acción. Podrás modificar documentos, realizar consultas y ver métricas de rendimiento y calidad en tiempo real.
    - **Uso**: Ejecuta este script para obtener una comprensión práctica de cómo las métricas de RAG se comportan en un entorno dinámico.

3.  **`2-langsmith-evaluation.ipynb`**
    - **Descripción**: Un Jupyter Notebook que te guía paso a paso en el uso de **LangSmith** para una evaluación más formal y sistemática. Las salidas de las celdas de evaluación se vaciaron: una corrida anterior se quedó sin cuota y el error traía el id de la organización. Vuelve a ejecutarlas en casa cuando tengas tokens ([límites](https://console.groq.com/docs/rate-limits)) y, si quieres trazas, una key en [LangSmith](https://smith.langchain.com/).
    - **Actividades**:
        - Configurar la trazabilidad con LangSmith.
        - Crear un dataset de evaluación con preguntas y respuestas de referencia (`ground truth`).
        - Ejecutar evaluadores automáticos para medir la calidad del sistema.
        - Analizar los resultados para identificar puntos débiles.

4.  **`3-evaluacion-rag-deepeval.ipynb`**
    - **Descripción**: Reconstruye el RAG de `RA1/IL1.3/4-vector-rag.ipynb` y lo evalúa con *context precision*, *context recall*, *faithfulness* y *answer relevancy* (definiciones de RAGAS), incluido un caso alucinado. Corre sin clave en modo simulado. La sección de **DeepEval** es opcional: `uv run --with deepeval==4.3.7 jupyter lab` (no está en `uv.lock` porque fija `click<8.4`).
    - **Actividades**: Comparar métricas de recuperación y de generación, escribir una métrica propia de DeepEval y ver cómo su umbral hace fallar la CI (`tests/ra1/test_rag_deepeval.py`).

5.  **`presentacion.md`**
    - **Descripción**: Documento de apoyo que resume los conceptos teóricos y los pasos prácticos cubiertos en las actividades. Úsalo como guía de referencia rápida y para consolidar tu aprendizaje.

## Proveedores usados en este módulo

| Pieza | Dónde se ejecuta | Modelo |
|---|---|---|
| Chat / LLM-como-juez | API de **Groq** | `openai/gpt-oss-120b` (y `openai/gpt-oss-20b` para las métricas, que hacen muchas llamadas cortas) |
| Embeddings (`1-evaluation-rag.py`) | **Tu propia máquina** (HuggingFace) | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Trazabilidad y experimentos | LangSmith (nube) | — |

**¿Por qué los embeddings son locales?** Porque **Groq no ofrece un endpoint de embeddings**: su API solo expone chat/completions. La app de Streamlit calcula los vectores con `langchain-huggingface`, que no necesita API key y no cobra por token. La contrapartida: la **primera ejecución descarga ~470 MB** del modelo desde HuggingFace (después queda en caché) y los vectores tienen **384 dimensiones** en lugar de las 1536 de los modelos comerciales.

Esto tiene un efecto directo sobre las métricas de este módulo: en el dashboard verás que el **tiempo de recuperación baja mucho** respecto a usar una API de embeddings remota (no hay latencia de red al indexar), mientras que el **tiempo de generación** sigue dependiendo de la API de Groq. Es un buen ejemplo de cómo una decisión de arquitectura se ve reflejada en la observabilidad.

## ¿Cómo Empezar?

1.  **Configura tu Entorno**: Asegúrate de tener las variables de entorno necesarias en un archivo `.env` (`GROQ_API_KEY`, `GROQ_MODEL`, `EMBEDDING_MODEL`, `LANGSMITH_API_KEY`), como se describe en `1-evaluation-rag.py` y `2-langsmith-evaluation.ipynb`. Tu API key de Groq se crea gratis en [console.groq.com](https://console.groq.com/); la de LangSmith, en [smith.langchain.com](https://smith.langchain.com).
2.  **Explora la Aplicación Interactiva**:
    ```bash
    streamlit run RA1/IL1.4/1-evaluation-rag.py
    ```
3.  **Realiza la Evaluación Sistemática**:
    - Abre y ejecuta las celdas del notebook `2-langsmith-evaluation.ipynb`.
    - Crea tu propia cuenta de LangSmith para visualizar las trazas y los resultados de los experimentos.
4.  **Itera y Mejora**: Basándote en los resultados de la evaluación, intenta modificar el sistema (por ejemplo, cambiando los prompts o la lógica de recuperación) y vuelve a evaluar para medir el impacto de tus cambios.
