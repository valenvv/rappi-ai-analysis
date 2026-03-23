"""
report_builder.py
Genera el reporte ejecutivo HTML a partir de los insights detectados.
Decisión: HTML sobre PDF para facilitar visualización en Streamlit y portabilidad.
El LLM solo redacta el resumen ejecutivo; los datos vienen del insights_engine.
"""
import pandas as pd
from datetime import datetime
from html import escape
import re
from pathlib import Path


RAPPI_RED = "#FF441F"
RAPPI_DARK = "#2C2C2C"
RAPPI_GRAY = "#F5F5F5"
RAPPI_BORDER = "#EDEDED"
RAPPI_MUTED = "#888"


def _fmt_pct(v) -> str:
    try:
        return f"{float(v)*100:.1f}%" if abs(float(v)) < 5 else f"{float(v):.2f}"
    except Exception:
        return str(v)


def _badge(text: str, color: str) -> str:
    return f'<span style="background:{color};color:#fff;padding:2px 8px;border-radius:12px;font-size:11px;font-weight:600">{text}</span>'


_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)


def _clean_summary(text: str) -> str:
    if not text:
        return ""
    text = _EMOJI_RE.sub("", text)
    text = " ".join(text.split())
    return escape(text)


def _list_html(items: list[str], ordered: bool = False) -> str:
    if not items:
        return ""
    tag = "ol" if ordered else "ul"
    li = "".join(f"<li style='margin:6px 0'>{escape(i)}</li>" for i in items if i and i.strip())
    return f"<{tag} style='margin:8px 0 0 18px;font-size:13px;color:{RAPPI_DARK};line-height:1.5'>{li}</{tag}>"


def _recommendations_html(items: list[str]) -> str:
    if not items:
        return ""
    return (
        "<div style='margin-top:14px;padding-top:12px;border-top:1px solid #EFEFEF'>"
        "<div style='font-size:11px;font-weight:700;letter-spacing:0.05em;color:#7A7A7A;text-transform:uppercase'>"
        "Recomendaciones accionables"
        "</div>"
        f"{_list_html(items, ordered=False)}"
        "</div>"
    )


def _table_html(df: pd.DataFrame, max_rows: int = 10) -> str:
    if df is None or df.empty:
        return '<p style="color:#888;font-style:italic">Sin datos detectados.</p>'
    df = df.head(max_rows)
    rows_html = ""
    for _, row in df.iterrows():
        cells = "".join(f"<td style='padding:8px 12px;border-bottom:1px solid #eee'>{v}</td>" for v in row.values)
        rows_html += f"<tr>{cells}</tr>"
    headers = "".join(f"<th style='padding:8px 12px;text-align:left;background:{RAPPI_GRAY};font-size:12px;color:#555'>{c}</th>" for c in df.columns)
    return f"""
    <table style="width:100%;border-collapse:collapse;font-size:13px;margin-top:8px">
        <thead><tr>{headers}</tr></thead>
        <tbody>{rows_html}</tbody>
    </table>"""


def _section(icon: str, title: str, subtitle: str, content: str, accent: str = RAPPI_RED) -> str:
    icon_html = f"<span style=\"font-size:20px\">{icon}</span>" if icon else ""
    return f"""
    <div style="margin-bottom:28px;border-radius:12px;overflow:hidden;border:1px solid {RAPPI_BORDER}">
        <div style="background:{RAPPI_GRAY};padding:16px 20px;border-left:4px solid {accent}">
            <div style="display:flex;align-items:center;gap:10px">
                {icon_html}
                <div>
                    <h3 style="margin:0;font-size:15px;color:{RAPPI_DARK};font-weight:700">{title}</h3>
                    <p style="margin:2px 0 0;font-size:12px;color:{RAPPI_MUTED}">{subtitle}</p>
                </div>
            </div>
        </div>
        <div style="padding:16px 20px;background:#fff">{content}</div>
    </div>"""


def build_report(
    insights: dict,
    executive_summary: str,
    executive_intro: str | None = None,
    critical_findings: list[str] | None = None,
    executive_closing: str | None = None,
    recommendations: dict | None = None,
) -> str:
    """
    Genera el HTML completo del reporte ejecutivo.

    Args:
        insights: dict con claves anomalies, declining_trends, benchmarking, benchmarking_pairs, correlations, opportunities
        executive_summary: texto generado por el LLM (resumen ejecutivo)
    """
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    safe_summary = _clean_summary(executive_summary)
    safe_intro = _clean_summary(executive_intro) if executive_intro else safe_summary
    safe_closing = _clean_summary(executive_closing) if executive_closing else ""
    critical_findings = critical_findings or []
    recommendations = recommendations or {}

    # ── Anomalías ──
    anom = insights.get("anomalies", pd.DataFrame())
    if not anom.empty:
        concerning = anom[anom["is_concerning"] == True].head(8)
        anom_content = _table_html(concerning[[
            "COUNTRY", "ZONE", "METRIC", "L1W", "L0W", "pct_change", "direction"
        ]].rename(columns={"pct_change": "cambio_%"}))
        anom_subtitle = f"{len(anom)} anomalías detectadas, {anom['is_concerning'].sum()} preocupantes"
    else:
        anom_content = "<p>Sin anomalías detectadas.</p>"
        anom_subtitle = "Sin anomalías"
    anom_content += _recommendations_html(recommendations.get("anomalies", []))

    # ── Tendencias ──
    trends = insights.get("declining_trends", pd.DataFrame())
    if not trends.empty:
        trend_content = _table_html(trends.head(10)[[
            "COUNTRY", "ZONE", "METRIC", "consecutive_weeks", "total_change_pct"
        ]].rename(columns={"consecutive_weeks": "semanas_deterioro", "total_change_pct": "cambio_total_%"}))
        trend_subtitle = f"{len(trends)} zonas con deterioro sostenido (3+ semanas)"
    else:
        trend_content = "<p>Sin tendencias preocupantes detectadas.</p>"
        trend_subtitle = "Sin tendencias preocupantes"
    trend_content += _recommendations_html(recommendations.get("declining_trends", []))

    # ── Benchmarking ──
    bench_pairs = insights.get("benchmarking_pairs", pd.DataFrame())
    if not bench_pairs.empty:
        bench_content = _table_html(bench_pairs.head(10)[[
            "COUNTRY", "ZONE_TYPE", "METRIC", "best_zone", "worst_zone", "best_value", "worst_value", "gap_pct"
        ]].rename(columns={
            "best_zone": "mejor_zona",
            "worst_zone": "peor_zona",
            "best_value": "valor_mejor",
            "worst_value": "valor_peor",
            "gap_pct": "brecha_%",
        }))
        bench_subtitle = f"{len(bench_pairs)} pares divergentes detectados"
    else:
        bench_content = "<p>Sin pares divergentes de benchmarking detectados.</p>"
        bench_subtitle = ""
    bench_content += _recommendations_html(recommendations.get("benchmarking", []))

    # ── Correlaciones ──
    corr = insights.get("correlations", pd.DataFrame())
    if not corr.empty:
        corr_content = _table_html(corr.head(8))
        corr_subtitle = f"{len(corr)} correlaciones significativas entre métricas"
    else:
        corr_content = "<p>Sin correlaciones significativas.</p>"
        corr_subtitle = ""

    # ── Oportunidades ──
    opps = insights.get("opportunities", pd.DataFrame())
    if not opps.empty:
        opps_content = _table_html(opps.head(10).rename(columns={
            "orders_l0w": "órdenes_semana",
            "metrics_below_median": "métricas_bajo_mediana"
        }))
        opps_subtitle = f"{len(opps)} zonas de alto volumen con operaciones por mejorar"
    else:
        opps_content = "<p>Sin oportunidades de alta prioridad identificadas.</p>"
        opps_subtitle = ""
    opps_content += _recommendations_html(recommendations.get("opportunities", []))

    logo_svg = ""
    try:
        logo_svg = (Path(__file__).parent.parent / "rappi-texto.svg").read_text(encoding="utf-8")
        if "<svg" in logo_svg:
            logo_svg = logo_svg.replace(
                "<svg",
                "<svg style=\"width:48px;height:18px;display:block\"",
                1,
            )
    except Exception:
        logo_svg = ""

    logo_html = (
        f"<div style=\"display:flex;align-items:center;justify-content:flex-end\">{logo_svg}</div>"
        if logo_svg
        else "<div style=\"font-size:14px;font-weight:700;color:#111\">Rappi</div>"
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reporte Operacional Rappi — {now}</title>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #F6F6F6; color: {RAPPI_DARK}; }}
    .wrapper {{ max-width: 900px; margin: 0 auto; padding: 32px 24px; }}
    table td {{ vertical-align: top; }}
</style>
</head>
<body>
<div class="wrapper">

  <!-- Header -->
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:32px;padding-bottom:20px;border-bottom:1px solid {RAPPI_BORDER}">
    <div>
      <h1 style="font-size:24px;font-weight:800;color:{RAPPI_DARK}">Reporte Operacional Semanal</h1>
      <p style="font-size:13px;color:#888;margin-top:4px">Generado el {now} · Sistema de Análisis Inteligente Rappi</p>
    </div>
        {logo_html}
  </div>

  <!-- Executive Summary -->
    <div style="background:#FFFFFF;border:1px solid {RAPPI_BORDER};border-radius:12px;padding:20px 24px;margin-bottom:28px">
    <h2 style="font-size:14px;font-weight:700;color:{RAPPI_RED};letter-spacing:0.05em;text-transform:uppercase;margin-bottom:10px">Resumen Ejecutivo</h2>
          <p style="font-size:14px;line-height:1.7;color:{RAPPI_DARK}">{safe_intro}</p>
          <div style="margin-top:10px;font-size:12px;color:#7A7A7A;font-weight:600;text-transform:uppercase;letter-spacing:0.04em">Top hallazgos críticos (3-5)</div>
          {_list_html(critical_findings, ordered=True) if critical_findings else "<p style='font-size:13px;color:#666;margin-top:8px'>No se identificaron hallazgos críticos adicionales.</p>"}
          {f"<p style='font-size:13px;line-height:1.6;color:{RAPPI_DARK};margin-top:10px'>{safe_closing}</p>" if safe_closing else ""}
  </div>

  <!-- KPI Pills -->
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:28px">
        {_kpi_pill("Anomalías", str(len(anom)), RAPPI_RED if not anom.empty else RAPPI_MUTED)}
        {_kpi_pill("Tendencias preocupantes", str(len(trends)), RAPPI_RED if not trends.empty else RAPPI_MUTED)}
        {_kpi_pill("Oportunidades", str(len(opps)), RAPPI_RED if not opps.empty else RAPPI_MUTED)}
        {_kpi_pill("Correlaciones", str(len(corr)), RAPPI_RED if not corr.empty else RAPPI_MUTED)}
  </div>

  <!-- Sections -->
    {_section("", "Anomalías detectadas", anom_subtitle, anom_content, accent=RAPPI_RED)}
    {_section("", "Tendencias preocupantes", trend_subtitle, trend_content, accent=RAPPI_RED)}
    {_section("", "Benchmarking entre zonas similares", bench_subtitle, bench_content, accent=RAPPI_RED)}
    {_section("", "Correlaciones entre métricas", corr_subtitle, corr_content, accent=RAPPI_RED)}
    {_section("", "Oportunidades de alto impacto", opps_subtitle, opps_content, accent=RAPPI_RED)}

  <p style="text-align:center;font-size:11px;color:#bbb;margin-top:32px">
    Sistema de Análisis Inteligente · Rappi SP&A · {now}
  </p>
</div>
</body>
</html>"""
    return html


def _kpi_pill(label: str, value: str, color: str) -> str:
    return f"""
    <div style="background:#fff;border:1px solid #eee;border-radius:10px;padding:12px 16px;min-width:120px;text-align:center">
        <div style="font-size:24px;font-weight:800;color:{color}">{value}</div>
        <div style="font-size:11px;color:#888;margin-top:2px">{label}</div>
    </div>"""