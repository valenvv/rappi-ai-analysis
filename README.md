# Rappi Analytics — Sistema de Análisis Inteligente de Operaciones

> Sistema de IA que democratiza el acceso a datos operacionales para los equipos de SP&A y Operations de Rappi. Permite hacer preguntas en lenguaje natural sobre métricas de 9 países y genera insights automáticos semanales.

**Rol:** AI Engineer — Proceso de selección Rappi  
**Cobertura de datos:** 9 países · 964 zonas · 13 métricas · 9 semanas de histórico  
**Registros:** 12,573 (métricas) + 1,242 (órdenes)  
**LLM:** Google Gemini 2.5 Flash · Patrón: LLM genera código → Executor lo corre → LLM narra

---

## Índice

1. [Arquitectura del sistema](#arquitectura-del-sistema)
2. [Patrón central: LLM → Código → Executor → Narrativa](#patrón-central)
3. [Setup e instalación](#setup-e-instalación)
4. [Uso del chatbot](#uso-del-chatbot)
5. [Sistema de insights automáticos](#sistema-de-insights-automáticos)
6. [Datasets y métricas](#datasets-y-métricas)
7. [Casos de uso soportados](#casos-de-uso-soportados)
8. [Estructura del proyecto](#estructura-del-proyecto)
9. [Limitaciones y próximos pasos](#limitaciones-y-próximos-pasos)

---

## Arquitectura del sistema

```
Usuario
  │
  ▼
Streamlit UI  (app.py)
  ├── pages/1_chatbot.py        ← Bot conversacional con memoria
  └── pages/2_insights.py      ← Insights automáticos + reporte ejecutivo

src/
  ├── data_loader.py            ← Carga y normaliza Excel (forward-fill de nulls)
  ├── context.py                ← Diccionario de dominio: métricas, glosario, sugerencias
  ├── llm_client.py             ← Wrapper Gemini: genera código + narrativa
  ├── executor.py               ← Sandbox seguro (namespace restringido, sin OS/FS)
  ├── query_engine.py           ← Orquestador: LLM → código → resultado → narrativa
  ├── chart_engine.py           ← Generador Plotly (line, bar, scatter, heatmap)
  ├── insights_engine.py        ← Detección 100% pandas (5 categorías sin LLM)
  ├── report_builder.py         ← HTML ejecutivo: tablas, KPI pills, secciones
  ├── history_store.py          ← SQLite: historial de chats y reportes
  └── emailer.py                ← SMTP: envío automático del reporte semanal

data/
  ├── data.xlsx                 ← Datasets: RAW_INPUT_METRICS + RAW_ORDERS
  └── history.db                ← Historial persistido (SQLite)
```

### Decisiones técnicas

| Decisión | Alternativas consideradas | Motivo |
|----------|--------------------------|--------|
| **LLM genera código pandas** | Text-to-SQL, RAG, fine-tuning | Máxima flexibilidad de queries sin esquema SQL fijo; el LLM puede combinar métricas arbitrariamente |
| **Executor con sandbox restringido** | `exec()` directo, LangChain tools | Sin acceso a OS/filesystem/red; solo pandas y numpy disponibles |
| **Retry automático ante errores** | Fallar silenciosamente | El LLM reintenta con el mensaje de error como contexto; resuelve el 90%+ de fallos |
| **Insights 100% pandas, narrativa con LLM** | Insights generados íntegros por LLM | Resultados determinísticos y reproducibles; LLM solo redacta, no calcula |
| **SQLite para historial** | Redis, PostgreSQL, archivos JSON | Sin dependencia de servicios externos; funciona completamente offline |
| **Gemini 2.5 Flash** | GPT-4o, Claude Sonnet, Llama | Mejor balance costo/capacidad para análisis de datos; JSON mode nativo reduce parsing errors |
| **Streamlit sobre FastAPI + React** | FastAPI + React, Gradio | Demo en vivo inmediata; backend desacoplado y exportable como API si se necesita |
| **HTML para reporte ejecutivo** | PDF (reportlab/WeasyPrint), Markdown | Embebible en Streamlit, enviable por email, visualizable sin dependencias |

---

## Patrón central

El núcleo del sistema es el ciclo **LLM → Código → Executor → Narrativa** implementado en `query_engine.py`:

```
Usuario: "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?"
    │
    ▼
[1] llm_client.py → Gemini analiza la pregunta + schema del DataFrame
    │               Genera código pandas + config del gráfico + template de narrativa
    │               Respuesta: JSON estricto con campo "code", "chart_type", "narrative_template"
    │
    ▼
[2] executor.py → Ejecuta el código en sandbox restringido
    │              Namespace: { pd, np, df_metrics, df_orders } — nada más
    │              Resultado almacenado en variable `result`
    │
    ▼
[3] llm_client.py → Gemini recibe result_str + pregunta original + template
    │               Genera narrativa en español, concisa, orientada a acción
    │
    ▼
[4] chart_engine.py → Genera gráfico Plotly según chart_type decidido por el LLM
    │                  (line, bar, scatter, heatmap — o None si no aplica)
    │
    ▼
Output: { narrative, result_df, figure, suggestions }
```

**Por qué no Text-to-SQL:** Los datos están en formato long (una fila por zona × métrica × semana). Las queries requieren pivots, melts y cálculos estadísticos que son difíciles de expresar en SQL estándar pero triviales en pandas. El LLM entiende la estructura del DataFrame y genera código idiomático.

**Por qué el sandbox:** El código generado por el LLM se ejecuta con `exec()`. Sin restricciones, un prompt adversarial podría ejecutar `os.remove()` o hacer requests HTTP. El sandbox limita el namespace a solo lo necesario para el análisis.

---

## Setup e instalación

### Prerrequisitos

- Python 3.10+
- Gemini API Key (gratis en [aistudio.google.com](https://aistudio.google.com/app/apikey))

### Instalación

```bash
# 1. Clonar el repositorio
git clone <repo-url>
cd rappi-ai-operaciones

# 2. Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar API Key
export GEMINI_API_KEY="tu_api_key_aqui"
# O crearla en un archivo .env:
echo 'GEMINI_API_KEY=tu_api_key_aqui' > .env

# 5. Ejecutar
streamlit run app.py
```

La app abre en **http://localhost:8501**

### Variables de entorno

| Variable | Requerida | Descripción |
|----------|-----------|-------------|
| `GEMINI_API_KEY` | **Sí** | API Key de Google Gemini |
| `SMTP_HOST` | No | Servidor SMTP para envío de reportes |
| `SMTP_PORT` | No | Puerto SMTP (default: 587) |
| `SMTP_USER` | No | Usuario SMTP |
| `SMTP_PASSWORD` | No | Contraseña SMTP |
| `SMTP_FROM` | No | Remitente visible en el correo |
| `SMTP_TLS` | No | `true`/`false` (default: true) |
| `LLM_DEBUG` | No | Si está seteado, guarda prompts y respuestas raw en `logs/` |

### Costo estimado

- **Gemini 2.5 Flash**: ~$0.02–0.08 por sesión de 10 queries (depende de la longitud del schema y los resultados)
- **Reporte ejecutivo**: ~$0.01–0.03 por generación (una sola llamada al LLM para el resumen)

---

## Uso del chatbot

### Página: Chatbot (`/Chatbot`)

El bot responde preguntas en lenguaje natural sobre las métricas operacionales. Genera tablas de datos, gráficos interactivos y sugerencias de preguntas de seguimiento.

**Filtro de país:** El sidebar permite filtrar el contexto a un país específico antes de hacer preguntas, reduciendo el ruido en las respuestas.

**Memoria conversacional:** El historial de la conversación (últimas 10 interacciones) se incluye en cada llamada al LLM, permitiendo referencias como "¿y en Colombia?" sin repetir el contexto.

**Exportación:** Cada resultado tabular tiene un botón de descarga CSV.

**Historial persistido:** Las conversaciones se guardan en SQLite y pueden recuperarse desde el sidebar.

---

## Sistema de insights automáticos

### Página: Insights Automáticos (`/Insights Automáticos`)

Detecta 5 categorías de insights usando **lógica 100% pandas** (sin LLM). El LLM solo redacta el resumen ejecutivo al final.

| Categoría | Lógica de detección | Parámetro configurable |
|-----------|--------------------|-----------------------|
| **Anomalías** | Cambio % entre L1W y L0W > umbral | Umbral de anomalía (5%–30%, default 10%) |
| **Tendencias preocupantes** | N+ semanas consecutivas de deterioro | Semanas mínimas (2–5, default 3) |
| **Benchmarking** | Z-score vs promedio del grupo (mismo país + tipo de zona) | Z-score (1.0–3.0, default 1.5) |
| **Pares divergentes** | Mejor vs peor zona en mismo grupo con brecha > X% | Brecha mínima (10%–80%, default 30%) |
| **Correlaciones** | Pearson entre métricas usando L0W por zona | Correlación mínima: 0.6 (fija) |
| **Oportunidades** | Alto volumen (> mediana de órdenes del país) con ≥2 métricas clave bajo la mediana | — |

### Reporte ejecutivo

El botón **Generar reporte con IA** produce un HTML descargable con:

- Resumen ejecutivo (intro + top 3–5 hallazgos + cierre de priorización) — generado por Gemini
- KPI pills: total de anomalías, tendencias, oportunidades, correlaciones
- Secciones detalladas con tablas y recomendaciones accionables por categoría
- Botón de envío por correo (requiere configuración SMTP)

**Historial de reportes:** Los últimos 8 reportes generados se almacenan en SQLite y pueden recargarse.

---

## Datasets y métricas

### Dataset 1: RAW_INPUT_METRICS

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `COUNTRY` | string | Código país: AR, BR, CL, CO, CR, EC, MX, PE, UY |
| `CITY` | string | Nombre de la ciudad |
| `ZONE` | string | Zona operacional o barrio |
| `ZONE_TYPE` | string | `Wealthy` / `Non Wealthy` |
| `ZONE_PRIORITIZATION` | string | `High Priority` / `Prioritized` / `Not Prioritized` |
| `METRIC` | string | Nombre de la métrica (ver diccionario abajo) |
| `L8W`–`L0W` | float | Valor de la métrica por semana (L0W = semana actual) |

**Dimensiones:** 12,573 filas · 964 zonas · 13 métricas · 9 países

### Dataset 2: RAW_ORDERS

| Columna | Descripción |
|---------|-------------|
| `COUNTRY`, `CITY`, `ZONE` | Identificadores geográficos |
| `METRIC` | Siempre "Orders" |
| `L8W`–`L0W` | Número de órdenes por semana |

**Dimensiones:** 1,242 filas · 1,188 zonas · 9 países

### Diccionario de métricas

| Métrica | Descripción | Dirección |
|---------|-------------|-----------|
| `% PRO Users Who Breakeven` | Usuarios Pro cuyo valor generado cubre el costo de membresía | ↑ mejor |
| `% Restaurants Sessions With Optimal Assortment` | Sesiones con ≥40 restaurantes disponibles | ↑ mejor |
| `Gross Profit UE` | Margen bruto / Total de órdenes | ↑ mejor |
| `Lead Penetration` | Tiendas habilitadas / (Prospectos + Habilitadas + Salidas) | ↑ mejor |
| `MLTV Top Verticals Adoption` | Usuarios activos en múltiples verticales / Total usuarios | ↑ mejor |
| `Non-Pro PTC > OP` | Conversión No-Pro de "Proceed to Checkout" a "Order Placed" | ↑ mejor |
| `Perfect Orders` | Órdenes sin cancelaciones, defectos ni demoras / Total | ↑ mejor |
| `Pro Adoption (Last Week Status)` | Usuarios con suscripción Pro / Total usuarios | ↑ mejor |
| `Restaurants Markdowns / GMV` | Descuentos en restaurantes / GMV Restaurantes | ↓ mejor |
| `Restaurants SS > ATC CVR` | Conversión de Select Store a Add to Cart | ↑ mejor |
| `Restaurants SST > SS CVR` | Usuarios que seleccionan tienda específica (restaurantes) | ↑ mejor |
| `Retail SST > SS CVR` | Usuarios que seleccionan tienda específica (supermercados) | ↑ mejor |
| `Turbo Adoption` | Usuarios Turbo / Usuarios con tiendas Turbo disponibles | ↑ mejor |

**Glosario de negocio:**

- **Zonas problemáticas:** Perfect Orders < mediana del país O Gross Profit UE < mediana del país
- **Zonas de alto potencial:** alto volumen de órdenes pero métricas operacionales por debajo de la mediana
- **Deterioro:** métrica decrece semana a semana para métricas `higher_is_better`
- **Anomalía:** cambio > 10% entre dos semanas consecutivas

---

## Casos de uso soportados

El bot maneja las 6 categorías de queries requeridas por la consigna:

| Query de ejemplo | Tipo | Gráfico generado |
|-----------------|------|-----------------|
| "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?" | Filtrado + ranking | Barras horizontales |
| "Compara Perfect Orders entre zonas Wealthy y Non Wealthy en Colombia" | Comparación segmentada | Barras agrupadas |
| "Muestra la evolución de Lead Penetration en Chapinero las últimas 8 semanas" | Tendencia temporal | Línea |
| "¿Cuál es el promedio de Gross Profit UE por país?" | Agregación | Barras |
| "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Orders?" | Análisis multivariable | Scatter |
| "¿Qué zonas crecen más en órdenes en las últimas 5 semanas y qué podría explicarlo?" | Inferencia | Barras + análisis |
| "¿Cuáles son las zonas problemáticas en México?" | Inferencia de negocio | Tabla con severidad |

---

## Estructura del proyecto

```
rappi-ai-operaciones/
├── app.py                      ← Entry point (streamlit run app.py)
├── requirements.txt            ← Dependencias Python
├── .env                        ← Variables de entorno (no committear)
├── .gitignore
│
├── pages/
│   ├── 1_chatbot.py            ← Interfaz del bot conversacional
│   └── 2_insights.py          ← Panel de insights + reporte
│
├── src/
│   ├── context.py              ← Diccionario de dominio (métricas, glosario, sugerencias)
│   ├── data_loader.py          ← Carga Excel + normalización (forward-fill)
│   ├── llm_client.py           ← Wrapper Gemini (genera código + narrativa)
│   ├── executor.py             ← Sandbox seguro (exec con namespace restringido)
│   ├── query_engine.py         ← Orquestador del ciclo completo
│   ├── chart_engine.py         ← Gráficos Plotly (4 tipos)
│   ├── insights_engine.py      ← 5 detectores determinísticos (sin LLM)
│   ├── report_builder.py       ← HTML ejecutivo
│   ├── history_store.py        ← SQLite (chats + reportes)
│   └── emailer.py              ← SMTP
│
└── data/
    ├── data.xlsx               ← Datasets fuente
    └── history.db              ← Historial (auto-generado)
```

---

## Limitaciones y próximos pasos

| Limitación | Descripción | Próximo paso |
|------------|-------------|-------------|
| **Deployment** | Solo local. Sin autenticación. | Streamlit Cloud / Railway con secrets management |
| **Autenticación** | Un solo contexto para todos | Auth por equipo (SP&A vs Operations con permisos distintos) |
| **Actualización de datos** | Requiere reemplazar data.xlsx manualmente | Pipeline de ingesta automática (dbt + Airflow / BigQuery connector) |
| **Timeout del executor** | Sin límite de tiempo (un loop infinito cuelga la app) | `concurrent.futures` con timeout de 10s |
| **Feedback loop** | No hay registro de queries mal respondidas | Logging de queries + ratings para mejorar el system prompt |
| **Alertas proactivas** | El reporte solo se genera on-demand | Cron job / Airflow DAG para envío automático semanal |
| **Costo de LLM a escala** | Cada query hace 1–2 llamadas al LLM | Caching de resultados para queries recurrentes (Redis) |