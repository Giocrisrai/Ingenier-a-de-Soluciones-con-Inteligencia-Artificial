# 3. Marco normativo y privacidad para agentes de IA

> **No es asesoría legal.** Es un mapa para ingenieros: qué piden las normas y qué
> control técnico del curso responde a cada exigencia. Antes de un despliegue real,
> la lectura la hace un abogado. Todas las fuentes se consultaron el **3-dic-2026**;
> las normas cambian, así que vuelve a revisarlas antes de citarlas.

Caso de referencia: **Andes Retail** (empresa ficticia chilena) quiere poner un
asistente de posventa con RAG y herramientas, que atiende clientes en Chile y
también compradores en España.

---

## 1. Unión Europea: AI Act (Reglamento (UE) 2024/1689)

**Enfoque por niveles de riesgo.** El reglamento clasifica los usos en cuatro
niveles: riesgo inaceptable (prohibido), alto riesgo (obligaciones antes de salir
al mercado: gestión de riesgos, calidad de datos, registro de eventos,
documentación, supervisión humana, robustez), riesgo de transparencia (avisar) y
riesgo mínimo (sin reglas específicas; el ejemplo oficial es un filtro de spam)
([Comisión Europea, "AI Act"](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), consultado el 3-dic-2026).

**Prácticas prohibidas.** La Comisión enumera nueve: manipulación o engaño
dañinos, explotación de vulnerabilidades, puntuación social, predicción del
riesgo de delito de una persona, *scraping* masivo de rostros, reconocimiento de
emociones en trabajo y educación, categorización biométrica para inferir rasgos
protegidos, identificación biométrica remota en tiempo real por la policía en
espacios públicos y —agregada por el Omnibus— sistemas que generan contenido
íntimo no consentido o material de abuso sexual infantil
([Comisión Europea](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), consultado el 3-dic-2026).

**Transparencia (art. 50).** Quien provee un sistema que conversa con personas
debe diseñarlo para que sepan que hablan con una IA (salvo que sea obvio); el
contenido sintético se marca en formato legible por máquina; el *deepfake* y el
texto de interés público generado por IA se declaran
([AI Act Service Desk, art. 50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50), consultado el 3-dic-2026).

**Modelos de propósito general (GPAI).** Sus proveedores tienen obligaciones de
transparencia y de derechos de autor; si el modelo puede tener riesgo sistémico,
además deben evaluarlo y mitigarlo. Se aplican desde el 2-ago-2025
([Comisión Europea](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), consultado el 3-dic-2026).
Andes Retail **usa** un GPAI (vía Groq): no es su proveedor, pero sí responde por
el sistema que arma encima.

**Robustez.** Para alto riesgo, el art. 15(5) nombra expresamente el
envenenamiento de datos y de modelos y los ejemplos adversarios: los ataques del
notebook 4 no son una rareza académica
([AI Act Service Desk, art. 15](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-15), consultado el 3-dic-2026).

**Multas (art. 99).** Hasta 35 M€ o 7 % de la facturación mundial (prácticas
prohibidas); 15 M€ o 3 % (otras obligaciones, incluida la transparencia del art. 50);
7,5 M€ o 1 % (información falsa a la autoridad). Para pymes rige la cifra menor
([AI Act Service Desk, art. 99](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-99), consultado el 3-dic-2026).

### Calendario y estado del "Digital Omnibus" (a dic-2026)

La propuesta de la Comisión de noviembre de 2025 **sí se aprobó**. Acuerdo político
el 7-may-2026 y entrada en vigor el 27-jul-2026
([Comisión Europea](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), consultado el 3-dic-2026).
El texto final está en EUR-Lex
([ELI reg/2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj?locale=en), consultado el 3-dic-2026;
texto aprobado por el Consejo: [PE-CONS 30/1/26 REV 1](https://data.consilium.europa.eu/doc/document/PE-30-2026-REV-1/en/pdf), consultado el 3-dic-2026).
El número 2026/1744 sale de ese identificador ELI. No pude abrir la página de EUR-Lex
(se cargó vacía); los cambios de abajo se verificaron en el PDF del Consejo y en la
página de la Comisión.

| Hito | Fecha |
|---|---|
| Entrada en vigor del AI Act | 1-ago-2024 |
| Prohibiciones 1–8 y alfabetización en IA | 2-feb-2025 |
| Obligaciones GPAI y gobernanza | 2-ago-2025 |
| Aplicación general y transparencia (art. 50) | 2-ago-2026 |
| Marcado (art. 50(2)) para sistemas ya en el mercado antes del 2-ago-2026 | **2-dic-2026** (Omnibus, art. 111(4) nuevo) |
| Prohibición 9 (contenido íntimo no consentido / abuso infantil) | **2-dic-2026** (Omnibus) |
| Alto riesgo del Anexo III (empleo, educación, crédito…) | **2-dic-2027** (antes 2-ago-2026) |
| Alto riesgo del Anexo I (productos regulados) | **2-ago-2028** |

Fuentes de la tabla: [Comisión Europea](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai) y
[PE-CONS 30/1/26 REV 1, art. 113 modificado](https://data.consilium.europa.eu/doc/document/PE-30-2026-REV-1/en/pdf), ambos consultados el 3-dic-2026.
Otro cambio del Omnibus: el art. 4 ya no exige "asegurar" la alfabetización en IA
del personal, sino **tomar medidas para apoyarla**, sin garantizar un nivel
individual (mismo PDF, punto 5).

### Por qué le importa a una empresa chilena

El art. 2(1) alcanza a proveedores de otros países que ponen sistemas en el
mercado de la UE y a proveedores y responsables de despliegue fuera de la UE
**cuando la salida del sistema se usa en la Unión**
([AI Act Service Desk, art. 2](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2), consultado el 3-dic-2026).
Si el asistente de Andes Retail atiende a compradores en España, el art. 50
(avisar que es IA) le aplica, aunque los servidores estén en Santiago.

## 2. Marcos voluntarios: NIST e ISO

- **NIST AI RMF 1.0** (NIST AI 100-1, 26-ene-2023), de uso voluntario. Cuatro
  funciones: **Govern** (cultura, políticas y responsables; atraviesa a las demás),
  **Map** (contexto, riesgos e impactos del sistema), **Measure** (probar y medir
  esos riesgos) y **Manage** (priorizar, responder y comunicar incidentes)
  ([NIST](https://www.nist.gov/itl/ai-risk-management-framework);
  [NIST AIRC, sección 5](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/), consultados el 3-dic-2026).
  NIST indica que el marco está en revisión, sin fecha de versión nueva.
- **NIST AI 600-1** (26-jul-2024): perfil de IA generativa del mismo marco, con
  los riesgos propios de estos modelos ([NIST](https://www.nist.gov/itl/ai-risk-management-framework), consultado el 3-dic-2026).
- **ISO/IEC 42001:2023**: requisitos para un *sistema de gestión* de IA
  certificable, con la misma estructura que ISO 27001
  ([ISO](https://www.iso.org/standard/42001), consultado el 3-dic-2026 vía buscador;
  la página devolvió 403 al abrirla directo).

En el curso, **Measure** es lo que hacen IL3.1–IL3.2 (métricas, trazas) y el
notebook 4 (tasa de éxito de ataques); **Manage** son las mitigaciones.

## 3. Chile

### Ley 21.719 de protección de datos personales

- **Publicación:** Diario Oficial del 13-dic-2024; modifica la Ley 19.628 y crea la
  **Agencia de Protección de Datos Personales**, corporación autónoma de derecho
  público que se relaciona con el Presidente vía el Ministerio de Economía (art. 30)
  ([Ley 21.719, BCN](https://www.bcn.cl/leychile/navegar?idNorma=1209272), consultado el 3-dic-2026).
- **Entrada en vigencia — ya NO es el 1-dic-2026.** La fecha original era el
  1-dic-2026, pero la **Ley 21.855** (promulgada el 19-nov-2026, publicada el
  23-nov-2026) la cambió por el **15 de octubre de 2027**
  ([Ley 21.855, BCN](https://www.leychile.cl/Consulta/obtxml?opt=7&idLey=21855), consultado el 3-dic-2026).
  También agranda el consejo directivo de la Agencia de tres a cinco miembros
  ([Garrigues](https://www.garrigues.com/es_ES/noticia/chile-aplaza-octubre-2027-entrada-vigencia-nueva-ley-proteccion-datos-personales-modifica), fuente secundaria, consultado el 3-dic-2026).
- **Principios (art. 3):** licitud y lealtad, finalidad, proporcionalidad,
  calidad, responsabilidad, seguridad, transparencia e información, y
  confidencialidad.
- **Derechos:** acceso, rectificación, supresión, oposición, **oposición a
  decisiones individuales automatizadas** incluida la elaboración de perfiles
  (art. 8 bis), bloqueo temporal (art. 8 ter) y **portabilidad** (art. 9).
- **Evaluación de impacto (art. 15 ter):** obligatoria antes de tratamientos de
  alto riesgo, por ejemplo perfiles con efectos jurídicos significativos o
  tratamiento masivo.
- **Brechas (art. 14 sexies):** se notifican a la Agencia "sin dilaciones
  indebidas" cuando hay riesgo razonable para los titulares (sin plazo en horas);
  también a los titulares si hay datos sensibles, de menores de 14 años o
  financieros.
- **Sanciones (arts. 34 bis–35):** infracciones leves (amonestación o hasta
  5.000 UTM), graves (hasta 10.000 UTM) y gravísimas (hasta 20.000 UTM); en
  reincidencia de empresas que no son de menor tamaño, hasta 2 % o 4 % de los
  ingresos anuales. Registro Nacional de Sanciones y Cumplimiento público (art. 39).

Fuente de los cinco puntos anteriores: [texto de la Ley 21.719 en BCN](https://www.leychile.cl/Consulta/obtxml?opt=7&idNorma=1209272), consultado el 3-dic-2026.

### Proyecto de ley de IA (boletines 16821-19 y 15869-19, refundidos)

Ingresó en mayo de 2024 y sigue un enfoque por riesgo parecido al europeo. Está en
**segundo trámite constitucional en el Senado**. La Comisión de Desafíos del
Futuro lo aprobó **en general** a fines de octubre de 2026 y lo envió a la Sala.
Se propuso el 4-dic-2026 como plazo de indicaciones. El Gobierno anunció una
indicación sustitutiva (enfoque por contexto de uso, certificación voluntaria),
que no se había ingresado a fines de octubre
([NIVEL4, 28-oct-2026](https://blog.nivel4.com/legislacion/ley-ia-avanza-senado-chile);
[Diario Constitucional, 8-nov-2026](https://www.diarioconstitucional.cl/opinion/ley-de-ia-en-chile-el-riesgo-de-llegar-tarde-a-regular-el-futuro);
[Senado, sesión con el Ejecutivo](https://www.senado.cl/comunicaciones/noticias/senadores-conocen-propuesta-del-ejecutivo-para-ley-marco-de-ia), consultados el 3-dic-2026).
**No pude verificarlo en la fuente oficial**: tramitacion.senado.cl bloquea el
acceso automatizado. Antes de citar el estado, revisa el boletín 16821-19 ahí.
**Hoy no es ley**.

### Política Nacional de IA

Vigente desde 2021. Su actualización de 2024 (Decreto N.º 12 de Ciencia,
11-abr-2024) se publicó en el Diario Oficial el 28-ene-2025. Reforzó el eje de
ética y gobernanza, y trae un plan de acción
([BCN, decreto](https://www.bcn.cl/leychile/navegar?idNorma=1210664);
[Diario Oficial](https://www.diariooficial.interior.gob.cl/publicaciones/2025/01/28/44060/01/2600578.pdf), consultados el 3-dic-2026 vía buscador).
Es política pública, no obligación legal para privados.

## 4. De la obligación al control técnico en este repositorio

| Obligación o principio | Fuente | Control técnico en el repo |
|---|---|---|
| Minimización, proporcionalidad, confidencialidad (no mandar PII al modelo ni al log) | Ley 21.719 art. 3; AI Act (gobernanza de datos, alto riesgo) | `sanitizar_pii` en `deploy/backend/guardrails.py`; `RA3/IL3.3/1-security_ethics.py` |
| Registro de eventos / trazabilidad | AI Act art. 12 (alto riesgo); NIST *Measure* | Trazas y métricas de `RA3/IL3.1/2-observability-practice.ipynb` y `RA3/IL3.2/2-traceability-practice.ipynb` |
| Supervisión humana; oposición a decisiones automatizadas | AI Act art. 14; Ley 21.719 art. 8 bis | `HumanInTheLoopMiddleware` de `langchain.agents.middleware` (pausa antes de una acción irreversible); cola humana en `RA3/IL3.3/2-security-ethics-practice.ipynb` |
| Supresión y bloqueo | Ley 21.719 arts. 7 y 8 ter | Borrar la memoria de largo plazo del usuario: `RA2/IL2.2/4-memoria-largo-plazo.ipynb` |
| Portabilidad | Ley 21.719 art. 9 | Exportar en JSON lo que la memoria guarda de un usuario (mismo notebook) |
| Transparencia: avisar que es IA | AI Act art. 50(1); Ley 21.719 art. 3 | El título "Agente IA" de `deploy/frontend/app_frontend.py` ya lo anuncia; en tu proyecto, un primer mensaje explícito ("soy un asistente de IA…") |
| Robustez frente a envenenamiento e inyección | AI Act art. 15(5); NIST AI 600-1 | `RA3/IL3.3/4-red-team-rag-y-agentes.ipynb` (procedencia y firma del corpus, detector, verificación de salida) |
| Seguridad y continuidad (consumo sin control) | Ley 21.719 art. 3 (seguridad); NIST *Manage* | Límites de llamadas, tokens y tiempo en el mismo notebook 4; `LimitadorTasa` en `1-security_ethics.py` |
| Notificar brechas | Ley 21.719 art. 14 sexies | Alertas sobre los contadores de IL3.1 (por ejemplo `bloqueados`); un procedimiento escrito de quién avisa |
| Evaluación de impacto | Ley 21.719 art. 15 ter; NIST *Map* | La tabla de riesgos de tu documentación (IL2.4) y `RA3/IL3.5/mapa-owasp-2026.md` |

## 5. Checklist para el proyecto del curso

- [ ] El asistente dice que es una IA en el primer mensaje.
- [ ] Ningún dato personal llega al prompt ni al log sin pasar por la redacción de PII.
- [ ] Sabes qué datos guardas, para qué y por cuánto tiempo. Puedes borrar y exportar los de un usuario.
- [ ] Toda acción irreversible (pagar, borrar, enviar) pasa por una persona.
- [ ] El corpus del RAG viene de fuentes permitidas y tiene huella (hash) al indexar.
- [ ] Hay tope de pasos, de llamadas y de tokens por ejecución del agente.
- [ ] Cada riesgo de tu tabla tiene un código OWASP con año y un control: aplicado, parcial o en la defensa.
- [ ] Si un cliente europeo puede usarlo, revisa el art. 50 del AI Act.
- [ ] Citas normas con fecha de consulta y no copias su texto. Esto no reemplaza a un abogado.
