"""
llm_client.py
Wrapper sobre la API de Google Gemini.
Modelo: gemini-1.5-flash — balance óptimo costo/velocidad para queries analíticas.
Para obtener tu API key: https://aistudio.google.com/app/apikey
"""
import os
import json
import ast
from datetime import datetime
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
from src.context import METRIC_CONTEXT, BUSINESS_GLOSSARY, WEEK_LABELS

_model = None


def get_model():
    global _model
    if _model is None:
        api_key = os.environ.get("GEMINI_API_KEY", "")
        genai.configure(api_key=api_key)
        _model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            generation_config=genai.GenerationConfig(
                max_output_tokens=8192,
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
    return _model


def build_dataframe_schema(df_metrics, df_orders) -> str:
    metrics_list = sorted(df_metrics["METRIC"].unique().tolist())
    countries = sorted(df_metrics["COUNTRY"].unique().tolist())
    sample_zones = df_metrics["ZONE"].unique()[:8].tolist()

    metrics_desc = "\n".join([
        f"  - '{m}': {METRIC_CONTEXT.get(m, {}).get('description', '')} "
        f"({'más alto = mejor' if METRIC_CONTEXT.get(m, {}).get('direction') == 'higher_is_better' else 'más bajo = mejor'})"
        for m in metrics_list
    ])

    return f"""
DATAFRAMES DISPONIBLES EN EL ENTORNO DE EJECUCIÓN:

1. df_metrics (DataFrame principal de métricas):
   - Shape: {df_metrics.shape[0]} filas x {df_metrics.shape[1]} columnas
   - Columnas: COUNTRY, CITY, ZONE, ZONE_TYPE, ZONE_PRIORITIZATION, METRIC, {', '.join(WEEK_LABELS)}
   - COUNTRY: {countries}
   - ZONE_TYPE: ['Wealthy', 'Non Wealthy']
   - ZONE_PRIORITIZATION: ['High Priority', 'Prioritized', 'Not Prioritized']
   - METRIC (valores posibles):
{metrics_desc}
   - Las columnas de semanas ({', '.join(WEEK_LABELS)}) contienen valores float (ratios/porcentajes)
   - L0W = semana actual, L8W = hace 8 semanas
   - Ejemplo de zonas: {sample_zones}

2. df_orders (DataFrame de órdenes):
   - Shape: {df_orders.shape[0]} filas x {df_orders.shape[1]} columnas
   - Columnas: COUNTRY, CITY, ZONE, METRIC (='Orders'), L8W, L7W, L6W, L5W, L4W, L3W, L2W, L1W, L0W
   - Valores: enteros (número de órdenes por semana)

IMPORTS DISPONIBLES EN EL EXECUTOR: pandas (pd), numpy (np) — YA ESTÁN CARGADOS, NO USES import
VARIABLES DISPONIBLES: df_metrics, df_orders
NO ESTÁN DISPONIBLES: os, sys, open(), requests, ni ningún módulo externo
CRÍTICO: NUNCA escribas 'import pandas', 'import numpy' ni ningún import — ya están en el namespace.
"""


SYSTEM_PROMPT_TEMPLATE = """Eres un asistente de análisis de datos para el equipo de Operations y SP&A de Rappi.
Tu función es responder preguntas de negocio sobre métricas operacionales de zonas geográficas en 9 países de Latinoamérica.

{schema}

{glossary}

INSTRUCCIONES PARA GENERAR CÓDIGO:
Cuando el usuario haga una pregunta que requiera datos, debes:
1. Generar código Python/pandas que calcule la respuesta usando df_metrics y/o df_orders
2. El código debe almacenar el resultado en una variable llamada `result`
3. `result` puede ser: un DataFrame, un dict, un número, o una lista
4. El código debe ser simple, correcto y robusto (manejar casos donde no haya datos)
5. NO incluyas prints ni visualizaciones en el código, solo el cálculo
6. Mantén el código lo más corto posible (evita repeticiones y líneas en blanco)

REGLA ESPECIAL "ZONAS PROBLEMÁTICAS":
- Devuelve un DataFrame con columnas: COUNTRY, ZONE, Perfect Orders L0W, Gross Profit UE L0W,
  Mediana PO país, Mediana GP UE país, Severidad
- Severidad = brecha relativa PO + brecha relativa GPUE (0 si está por encima)
- Ordena por Severidad desc y devuelve top 10
- Asegura UNA sola fila por COUNTRY+ZONE (agrega con mean si hay duplicados)

FORMATO DE RESPUESTA:
Responde ÚNICAMENTE con este JSON exacto, sin ningún texto antes ni después, sin bloques markdown:
{{
  "code": "código Python aquí, o null si no se necesita código",
  "needs_chart": true,
  "chart_type": "line",
  "chart_config": {{"x": "col", "y": "col", "color": "col", "title": "..."}},
  "narrative": "explicación en lenguaje natural",
  "narrative_template": "texto con {{result}} como placeholder si necesitas el resultado",
  "proactive_suggestions": ["sugerencia 1", "sugerencia 2"]
}}

REGLAS DE CHART:
- line: evoluciones temporales ("últimas N semanas", "tendencia", "evolución")
- bar: comparaciones entre zonas/países/tipos
- scatter: correlaciones entre dos métricas
- heatmap: matrices de métricas por zonas
- null: respuesta es un número único o texto simple

REGLAS DE NEGOCIO EN CÓDIGO:
- Para "zonas problemáticas": Perfect Orders < mediana del país OR Gross Profit UE < mediana del país
- Para "tendencia preocupante": 3+ semanas consecutivas de deterioro
- Para semanas: usar columnas L8W,L7W,L6W,L5W,L4W,L3W,L2W,L1W,L0W
- Para crecimiento de órdenes: usar df_orders y calcular pct_change entre semanas

REGLA PARA SERIES DE TIEMPO ("últimas N semanas"):
- Filtra por zona/métrica y usa `melt` sobre columnas de semanas para obtener columnas `week` y `value`.
- Ordena `week` con el orden de WEEK_LABELS.
- Evita usar `set_axis` o renombrados con longitudes inconsistentes.
- Asegura una sola fila por `ZONE` + `week` (agrega con mean si hay duplicados).

TONO: Directo, analítico, orientado a acción. Responde en español.
"""


def _build_full_prompt(schema: str, conversation_history: list, user_message: str, result_context: str = None) -> str:
    system = SYSTEM_PROMPT_TEMPLATE.format(schema=schema, glossary=BUSINESS_GLOSSARY)
    parts = [system, "\n\n--- CONVERSACIÓN ---\n"]

    for msg in conversation_history[-10:]:
        role = "Usuario" if msg["role"] == "user" else "Asistente"
        parts.append(f"{role}: {msg['content']}\n")

    full_message = f"{user_message}\n\n[RESULTADO DE LA QUERY ANTERIOR]:\n{result_context}" if result_context else user_message
    parts.append(f"\nUsuario: {full_message}\nAsistente:")

    return "".join(parts)


def _clean_json(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.split("\n")
        lines = lines[1:] if lines[0].startswith("```") else lines
        lines = lines[:-1] if lines and lines[-1].strip() == "```" else lines
        raw = "\n".join(lines)
    if raw.lower().startswith("json\n"):
        raw = raw.split("\n", 1)[1]
    return raw.strip()


def _extract_json_block(raw: str) -> str | None:
    start = raw.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(raw)):
        ch = raw[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return raw[start:i + 1]
    return None


def call_llm(
    user_message: str,
    conversation_history: list,
    df_metrics,
    df_orders,
    result_context: str = None,
) -> dict:
    model = get_model()
    schema = build_dataframe_schema(df_metrics, df_orders)
    prompt = _build_full_prompt(schema, conversation_history, user_message, result_context)

    def _try_parse(raw_text: str) -> dict | None:
        cleaned = _clean_json(raw_text)
        try:
            return json.loads(cleaned)
        except Exception:
            json_block = _extract_json_block(cleaned)
            if json_block:
                try:
                    return json.loads(json_block)
                except Exception:
                    try:
                        parsed = ast.literal_eval(json_block)
                        if isinstance(parsed, dict):
                            return parsed
                    except Exception:
                        pass
            try:
                parsed = ast.literal_eval(cleaned)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        return None

    def _log_raw_response(tag: str, text: str):
        if not os.environ.get("LLM_DEBUG"):
            return
        try:
            os.makedirs("logs", exist_ok=True)
            stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
            path = os.path.join("logs", f"llm_raw_{stamp}.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(f"tag: {tag}\n")
                handle.write(f"prompt: {prompt}\n\n")
                handle.write(text or "<empty>")
        except Exception:
            pass

    try:
        response = model.generate_content(prompt)
    except ResourceExhausted:
        return {
            "code": None,
            "needs_chart": False,
            "chart_type": None,
            "chart_config": None,
            "narrative": "⚠️ Se alcanzó el límite de cuota de Gemini. Intentá nuevamente en unos minutos o revisá el plan/billing de tu API key.",
            "narrative_template": None,
            "proactive_suggestions": [],
        }

    parsed = _try_parse(response.text or "")
    if parsed is not None:
        return parsed
    _log_raw_response("initial", response.text or "")

    try:
        repair_prompt = (
            f"{prompt}\n\n"
            "IMPORTANTE: Responde SOLO con JSON válido según el formato indicado. "
            "No agregues texto extra, encabezados ni bloques markdown. "
            "No uses comillas simples. Usa null/true/false en JSON. "
            "Mantén el campo code lo más corto posible y sin líneas en blanco."
        )
        repair_response = model.generate_content(repair_prompt)
        parsed = _try_parse(repair_response.text or "")
        if parsed is not None:
            return parsed
        _log_raw_response("repair", repair_response.text or "")
    except ResourceExhausted:
        return {
            "code": None,
            "needs_chart": False,
            "chart_type": None,
            "chart_config": None,
            "narrative": "⚠️ Se alcanzó el límite de cuota de Gemini. Intentá nuevamente en unos minutos o revisá el plan/billing de tu API key.",
            "narrative_template": None,
            "proactive_suggestions": [],
        }

    return {
        "code": None,
        "needs_chart": False,
        "chart_type": None,
        "chart_config": None,
        "narrative": "⚠️ No pude interpretar la respuesta del modelo. Por favor intentá nuevamente.",
        "narrative_template": None,
        "proactive_suggestions": [],
    }


def call_llm_narrative(result_str: str, original_question: str, template: str) -> str:
    model = get_model()
    prompt = f"""El usuario preguntó: "{original_question}"

El resultado del análisis de datos es:
{result_str}

Template de narrativa a completar: {template}

Genera una respuesta clara, concisa y orientada a acción para un Operations Manager.
Incluye los números más relevantes. Responde en español. Máximo 4 oraciones.
Responde solo con el texto, sin JSON ni formato especial."""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except ResourceExhausted:
        return "⚠️ Se alcanzó el límite de cuota de Gemini. Intentá nuevamente en unos minutos o revisá el plan/billing de tu API key."