"""
query_engine.py
Orquesta el flujo completo de una query del usuario:
  1. LLM genera código + config
  2. Executor corre el código
  3. LLM genera narrativa con el resultado
  4. Chart engine genera visualización si aplica
"""
import pandas as pd
from src.llm_client import call_llm, call_llm_narrative
from src.executor import safe_execute, result_to_string
from src.chart_engine import make_chart


def process_query(
    user_message: str,
    conversation_history: list[dict],
    df_metrics: pd.DataFrame,
    df_orders: pd.DataFrame,
) -> dict:
    """
    Procesa una query completa del usuario.
    
    Returns:
        {
            "narrative": str,
            "result_df": pd.DataFrame | None,
            "figure": plotly Figure | None,
            "suggestions": list[str],
            "error": str | None,
            "code": str | None,
        }
    """
    # ── Paso 1: LLM analiza intención y genera código ──────────────────────────
    llm_response = call_llm(
        user_message=user_message,
        conversation_history=conversation_history,
        df_metrics=df_metrics,
        df_orders=df_orders,
    )

    if llm_response.get("narrative", "").startswith("⚠️ No pude interpretar"):
        pass

    code = llm_response.get("code")
    needs_chart = llm_response.get("needs_chart", False)
    chart_type = llm_response.get("chart_type")
    chart_config = llm_response.get("chart_config") or {}
    narrative_template = llm_response.get("narrative_template")
    initial_narrative = llm_response.get("narrative", "")
    suggestions = llm_response.get("proactive_suggestions", [])

    # ── Paso 2: Ejecutar código en sandbox ────────────────────────────────────
    result = None
    error = None
    result_df = None

    if code and code.strip():
        result, error = safe_execute(code, df_metrics, df_orders)
        if isinstance(result, pd.DataFrame):
            result_df = result
        elif isinstance(result, pd.Series):
            result_df = result.reset_index()

    # ── Paso 3: Narrativa final con el resultado ───────────────────────────────
    if result is not None and narrative_template:
        result_str = result_to_string(result, max_rows=30)
        narrative = call_llm_narrative(result_str, user_message, narrative_template)
    elif result is not None and not initial_narrative:
        result_str = result_to_string(result, max_rows=30)
        narrative = f"Resultado del análisis:\n{result_str}"
    else:
        narrative = initial_narrative

    if error:
        retry_response = call_llm(
            user_message=user_message,
            conversation_history=conversation_history,
            df_metrics=df_metrics,
            df_orders=df_orders,
            result_context=f"Error al ejecutar el código: {error}\nGenera una versión corregida y más robusta.",
        )

        retry_code = retry_response.get("code")
        if retry_code and retry_code.strip():
            result, error = safe_execute(retry_code, df_metrics, df_orders)
            if isinstance(result, pd.DataFrame):
                result_df = result
            elif isinstance(result, pd.Series):
                result_df = result.reset_index()
            else:
                result_df = None

            narrative_template = retry_response.get("narrative_template")
            retry_narrative = retry_response.get("narrative", "")
            if result is not None and narrative_template:
                result_str = result_to_string(result, max_rows=30)
                narrative = call_llm_narrative(result_str, user_message, narrative_template)
            elif result is not None and not retry_narrative:
                result_str = result_to_string(result, max_rows=30)
                narrative = f"Resultado del análisis:\n{result_str}"
            else:
                narrative = retry_narrative

        if error:
            narrative = "⚠️ No pude ejecutar el análisis con los datos actuales. Probá reformular la pregunta o elegir otra zona/métrica."

    if result_df is not None:
        has_week = "week" in result_df.columns
        has_zone = "ZONE" in result_df.columns
        if has_week and has_zone:
            group_cols = ["ZONE", "week"]
            if "COUNTRY" in result_df.columns:
                group_cols = ["COUNTRY"] + group_cols
            numeric_cols = result_df.select_dtypes(include=["number"]).columns.tolist()
            if numeric_cols:
                result_df = result_df.groupby(group_cols, as_index=False)[numeric_cols].mean()

    if result_df is not None and "zonas problemáticas" in user_message.lower():
        if {"COUNTRY", "ZONE"}.issubset(result_df.columns):
            result_df = result_df.drop_duplicates(subset=["COUNTRY", "ZONE"]).copy()

    # ── Paso 4: Gráfico ───────────────────────────────────────────────────────
    figure = None
    if needs_chart and result is not None and not error:
        figure = make_chart(result, chart_type, chart_config, user_message)

    return {
        "narrative": narrative,
        "result_df": result_df,
        "figure": figure,
        "suggestions": suggestions[:3],
        "error": error,
        "code": code,
    }