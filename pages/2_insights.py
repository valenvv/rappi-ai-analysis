"""
pages/2_insights.py
Panel de insights automáticos y generación del reporte ejecutivo.
"""
import streamlit as st
import sys
import os
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import uuid
import json
import google.generativeai as genai
from src.data_loader import load_data
from src.insights_engine import run_all_insights
from src.report_builder import build_report
from src.emailer import send_html_report, EmailConfigError
from src.chart_engine import RAPPI_COLORS
import plotly.express as px
from src.ui import inject_header_logo, render_sidebar_config
from src.history_store import init_db, save_report, list_reports, get_report

inject_header_logo()


def _safe_json_from_text(text: str) -> dict | None:
    if not text:
        return None
    cleaned = text.strip()
    cleaned = cleaned.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        cleaned = cleaned[start:end+1]
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');

.insight-header {{
    display: flex; align-items: center; gap: 14px;
    padding: 0 0 22px; border-bottom: 1px solid #EFEFEF; margin-bottom: 24px;
}}
.rappi-logo {{
    width: 44px; height: 44px; border-radius: 12px; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
    background: #FF441F10; border: 1px solid #FFE2DA;
}}
.rappi-logo img {{ width: 34px; height: 34px; object-fit: contain; }}
.rappi-logo-svg {
    width: 72px;
    max-width: 100%;
    height: auto;
}
.rappi-logo-svg svg { width: 100%; height: auto; display: block; }
</style>
""", unsafe_allow_html=True)

# ── Datos ─────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def get_data():
    return load_data()

with st.spinner("Cargando datos…"):
    df_metrics, df_orders = get_data()

init_db()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Configuración")
    render_sidebar_config(help_text="Necesaria para generar el resumen ejecutivo con IA")

# ── Header ────────────────────────────────────────────────────────────────────
logo_col, title_col = st.columns([1.1, 10.9], gap="small")
with logo_col:
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    svg_logo = Path("bigote-rappi.svg").read_text(encoding="utf-8")
    st.markdown(f"<div class='rappi-logo-svg'>{svg_logo}</div>", unsafe_allow_html=True)
with title_col:
    st.markdown("""
    <div style="margin-top:10px">
        <div style="font-size:20px;font-weight:700;color:#1A1A1A">Insights Automáticos</div>
        <div style="font-size:12px;color:#888">Análisis semanal generado automáticamente por el sistema</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

# ── Parámetros y filtros ─────────────────────────────────────────────────────
st.markdown("### Parámetros")
param_col1, param_col2, param_col3, param_col4 = st.columns(4)
with param_col1:
    anomaly_threshold = st.slider("Umbral anomalía (%)", 5, 30, 10) / 100
with param_col2:
    trend_weeks = st.slider("Semanas deterioro mínimas", 2, 5, 3)
with param_col3:
    bench_zscore = st.slider("Z-score benchmarking", 1.0, 3.0, 1.5, 0.25)
with param_col4:
    bench_min_diff = st.slider("Brecha mínima benchmarking (%)", 10, 80, 30) / 100

st.markdown("### Filtros")
countries_filter = st.multiselect(
    "Países a analizar",
    options=sorted(df_metrics["COUNTRY"].unique()),
    default=sorted(df_metrics["COUNTRY"].unique()),
)

# ── Filtro ────────────────────────────────────────────────────────────────────
df_m = df_metrics[df_metrics["COUNTRY"].isin(countries_filter)].copy() if countries_filter else df_metrics.copy()
df_o = df_orders[df_orders["COUNTRY"].isin(countries_filter)].copy() if countries_filter else df_orders.copy()

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

# ── Botón principal ───────────────────────────────────────────────────────────
if "insights_data" not in st.session_state:
    st.session_state.insights_data = None

col_btn, col_status = st.columns([2, 5])
with col_btn:
    run_btn = st.button("Generar análisis", type="primary", use_container_width=True)

if run_btn:
    with st.spinner("Detectando insights en los datos…"):
        insights = run_all_insights.__wrapped__(df_m, df_o) if hasattr(run_all_insights, '__wrapped__') else run_all_insights(df_m, df_o)
        # Usar parámetros del sidebar
        from src.insights_engine import detect_anomalies, detect_declining_trends, detect_benchmarking_outliers, detect_divergent_pairs, detect_correlations, detect_opportunities
        insights = {
            "anomalies": detect_anomalies(df_m, threshold=anomaly_threshold),
            "declining_trends": detect_declining_trends(df_m, min_weeks=trend_weeks),
            "benchmarking": detect_benchmarking_outliers(df_m, z_threshold=bench_zscore),
            "benchmarking_pairs": detect_divergent_pairs(df_m, metric=None, min_diff_pct=bench_min_diff),
            "correlations": detect_correlations(df_m),
            "opportunities": detect_opportunities(df_m, df_o),
        }
        st.session_state.insights_data = insights

insights = st.session_state.insights_data

if insights is None:
    st.markdown(
        """
        <div style="
            padding: 12px 16px;
            background: #CFCFD1;
            color: #4a4a4a;
            border-radius: 10px;
            font-size: 0.95rem;">
            Hacé clic en <strong>Generar análisis</strong> para detectar insights automáticamente en los datos.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ── KPIs resumen ──────────────────────────────────────────────────────────────
anom = insights["anomalies"]
trends = insights["declining_trends"]
bench = insights["benchmarking"]
bench_pairs = insights.get("benchmarking_pairs", pd.DataFrame())
corr = insights["correlations"]
opps = insights["opportunities"]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Anomalías", len(anom), help="Cambios > umbral entre L1W y L0W")
k2.metric("Tendencias bajas", len(trends), help=f"{trend_weeks}+ semanas consecutivas de deterioro")
k3.metric("Pares divergentes", len(bench_pairs), help="Zonas similares (mismo país/tipo) con brecha de performance")
k4.metric("Correlaciones", len(corr))
k5.metric("Oportunidades", len(opps))

st.divider()

# ── Tabs por categoría ────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Anomalías", "Tendencias", "Benchmarking",
    "Correlaciones", "Oportunidades", "Reporte"
])

# TAB 1 — Anomalías
with tab1:
    st.subheader("Anomalías: cambios bruscos L1W → L0W")
    if anom.empty:
        st.success("No se detectaron anomalías con el umbral configurado.")
    else:
        col_f, col_m = st.columns([1, 2])
        with col_f:
            only_bad = st.checkbox("Solo preocupantes", value=True)
        show_anom = anom[anom["is_concerning"]] if only_bad else anom
        st.dataframe(show_anom, use_container_width=True, height=350)

        # Chart: top anomalías por magnitud
        top10 = anom.head(15).copy()
        top10["label"] = top10["ZONE"] + " / " + top10["METRIC"].str[:20]
        fig = px.bar(top10, x="pct_change", y="label", orientation="h",
                     color="is_concerning",
                     color_discrete_map={True: RAPPI_COLORS["primary"], False: "#A0A0A0"},
                     title="Top anomalías por magnitud de cambio (%)",
                     labels={"pct_change": "Cambio %", "label": ""})
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                         showlegend=False, margin=dict(l=0,r=0,t=40,b=0))
        st.plotly_chart(fig, use_container_width=True)

# TAB 2 — Tendencias
with tab2:
    st.subheader(f"Tendencias preocupantes: {trend_weeks}+ semanas de deterioro consecutivo")
    if trends.empty:
        st.success("✅ No se detectaron tendencias preocupantes.")
    else:
        st.dataframe(trends, use_container_width=True, height=350)

        fig2 = px.histogram(trends, x="consecutive_weeks", color="COUNTRY",
                            title="Distribución de semanas de deterioro por país",
                            color_discrete_sequence=RAPPI_COLORS["palette"],
                            nbins=8)
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          margin=dict(l=0,r=0,t=40,b=0))
        st.plotly_chart(fig2, use_container_width=True)

# TAB 3 — Benchmarking
with tab3:
    st.subheader("Benchmarking: zonas similares con performance divergente")
    if bench_pairs.empty:
        st.success("✅ Sin pares divergentes significativos.")
    else:
        st.dataframe(bench_pairs, use_container_width=True, height=350)

    st.markdown("#### Outliers vs promedio de grupo (z-score)")
    if bench.empty:
        st.info("Sin outliers significativos de benchmarking.")
    else:
        underperformers = bench[bench["is_underperformer"]].copy()
        st.dataframe(underperformers, use_container_width=True, height=300)

        if not underperformers.empty:
            top_bench = underperformers.head(20).copy()
            top_bench["label"] = top_bench["ZONE"] + " (" + top_bench["ZONE_TYPE"] + ")"
            fig3 = px.scatter(top_bench, x="group_avg", y="zone_value",
                             color="METRIC", hover_name="label",
                             title="Valor de zona vs promedio del grupo",
                             color_discrete_sequence=RAPPI_COLORS["palette"])
            fig3.add_shape(type="line", x0=0, y0=0, x1=1, y1=1,
                          xref="paper", yref="paper",
                          line=dict(color="#ccc", dash="dash"))
            fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              margin=dict(l=0,r=0,t=40,b=0))
            st.plotly_chart(fig3, use_container_width=True)

# TAB 4 — Correlaciones
with tab4:
    st.subheader("Correlaciones entre métricas operacionales")
    if corr.empty:
        st.info("Sin correlaciones significativas detectadas.")
    else:
        st.dataframe(corr, use_container_width=True, height=300)

        # Heatmap de correlaciones
        pivot = df_m.pivot_table(
            index=["COUNTRY","CITY","ZONE"], columns="METRIC", values="L0W", aggfunc="mean"
        ).dropna(how="all")
        corr_matrix = pivot.corr().round(2)
        fig4 = px.imshow(corr_matrix,
                         color_continuous_scale=[[0,"#FFE5DE"],[0.5,"#FF8C66"],[1,"#FF441F"]],
                         title="Matriz de correlaciones entre métricas",
                         aspect="auto")
        fig4.update_layout(paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0,r=0,t=40,b=0))
        st.plotly_chart(fig4, use_container_width=True)

# TAB 5 — Oportunidades
with tab5:
    st.subheader("Oportunidades: zonas de alto volumen con operaciones mejorables")
    if opps.empty:
        st.info("Sin oportunidades detectadas con los filtros actuales.")
    else:
        st.dataframe(opps, use_container_width=True, height=350)

        fig5 = px.bar(opps.head(20), x="ZONE", y="orders_l0w",
                     color="COUNTRY",
                     title="Órdenes semanales de zonas con oportunidad de mejora",
                     color_discrete_sequence=RAPPI_COLORS["palette"],
                     labels={"orders_l0w": "Órdenes L0W", "ZONE": "Zona"})
        fig5.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          margin=dict(l=0,r=0,t=40,b=0), xaxis_tickangle=-35)
        st.plotly_chart(fig5, use_container_width=True)

# TAB 6 — Reporte
with tab6:
    st.subheader("Reporte Ejecutivo HTML")

    gen_report = st.button("Generar reporte con IA", type="primary")

    if gen_report:
        if not os.environ.get("GEMINI_API_KEY"):
            st.error("Necesitás una API Key para generar el resumen ejecutivo.")
        else:
            with st.spinner("Generando resumen ejecutivo con IA…"):
                try:
                    genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
                    model = genai.GenerativeModel("gemini-2.5-flash")

                    summary_prompt = f"""Sos el Head of Operations de Rappi. Devolvé EXCLUSIVAMENTE JSON válido (sin markdown) con esta estructura:
{{
    "executive_intro": "2 oraciones",
    "critical_findings": ["hallazgo 1", "hallazgo 2", "hallazgo 3"],
    "executive_closing": "1 oración de priorización",
    "recommendations": {{
        "anomalies": ["[ZONA/PAÍS]: acción concreta"],
        "declining_trends": ["[ZONA/PAÍS]: acción concreta"],
        "benchmarking": ["[ZONA/PAÍS]: acción concreta"],
        "opportunities": ["[ZONA/PAÍS]: acción concreta"]
    }}
}}

Reglas:
- Resumen ejecutivo con: (1) intro de 2 oraciones, (2) 3 a 5 hallazgos críticos numerables, (3) cierre con acción prioritaria.
- Para cada categoría (anomalías, tendencias, benchmarking, oportunidades) generá 1 a 2 recomendaciones accionables específicas basadas en datos.
- Tono corporate, español, sin emojis.

Datos del análisis semanal:

- Anomalías detectadas: {len(anom)} ({anom['is_concerning'].sum() if not anom.empty else 0} preocupantes)
- Tendencias de deterioro sostenido: {len(trends)} zonas
- Pares divergentes de benchmarking (mismo país/tipo): {len(bench_pairs)}
- Outliers de benchmarking (underperformers): {int(bench['is_underperformer'].sum()) if not bench.empty else 0}
- Correlaciones significativas entre métricas: {len(corr)}
- Oportunidades de alto impacto: {len(opps)} zonas

Top anomalías preocupantes:
{anom[anom['is_concerning']].head(3)[['ZONE','METRIC','pct_change']].to_string(index=False) if not anom.empty else 'ninguna'}

Top oportunidades:
{opps.head(3).to_string(index=False) if not opps.empty else 'ninguna'}

Top pares divergentes:
{bench_pairs.head(3)[['COUNTRY','ZONE_TYPE','METRIC','best_zone','worst_zone','gap_pct']].to_string(index=False) if not bench_pairs.empty else 'ninguna'}
"""

                    response = model.generate_content(summary_prompt)
                    structured = _safe_json_from_text(response.text.strip())
                    if structured:
                        exec_intro = str(structured.get("executive_intro", "")).strip()
                        critical_findings = [
                            str(x).strip() for x in structured.get("critical_findings", []) if str(x).strip()
                        ][:5]
                        exec_closing = str(structured.get("executive_closing", "")).strip()
                        recommendations = structured.get("recommendations", {}) or {}
                    else:
                        exec_intro = ""
                        critical_findings = []
                        exec_closing = ""
                        recommendations = {}

                    exec_summary = " ".join(
                        part for part in [exec_intro, exec_closing] if part
                    ).strip() or response.text.strip()
                except Exception as e:
                    exec_summary = f"Semana con {len(anom)} anomalías detectadas, {len(trends)} tendencias de deterioro sostenido y {len(opps)} oportunidades de mejora identificadas. Se recomienda priorizar las zonas con mayor volumen de órdenes y peor performance operacional."
                    exec_intro = exec_summary
                    critical_findings = []
                    exec_closing = ""
                    recommendations = {}

            html_report = build_report(
                insights,
                exec_summary,
                executive_intro=exec_intro,
                critical_findings=critical_findings,
                executive_closing=exec_closing,
                recommendations=recommendations,
            )
            st.session_state["html_report"] = html_report
            report_id = str(uuid.uuid4())
            save_report(report_id, exec_summary, html_report)
            st.session_state["current_report_id"] = report_id

    if "html_report" in st.session_state:
        st.components.v1.html(st.session_state["html_report"], height=800, scrolling=True)
        st.download_button(
            "Descargar reporte HTML",
            data=st.session_state["html_report"].encode("utf-8"),
            file_name="reporte_rappi_semanal.html",
            mime="text/html",
        )

        st.markdown("#### Enviar por correo")
        email_col1, email_col2 = st.columns([2.2, 1.4])
        with email_col1:
            recipients = st.text_input(
                "Destinatarios (separados por coma)",
                placeholder="operaciones@rappi.com, liderazgo@rappi.com",
                key="report_recipients",
            )
        with email_col2:
            subject = st.text_input(
                "Asunto",
                value="Reporte Operacional Semanal Rappi",
                key="report_subject",
            )

        recipient_list = [r.strip() for r in recipients.replace(";", ",").split(",") if r.strip()]
        invalid_recipients = [r for r in recipient_list if "@" not in r or r.startswith("@") or r.endswith("@")]
        if recipients and invalid_recipients:
            st.warning("Algunos destinatarios no parecen válidos. Revisá el formato de correo.")

        with st.expander("Vista previa del correo", expanded=False):
            st.markdown(f"**Para:** {', '.join(recipient_list) if recipient_list else '—'}")
            st.markdown(f"**Asunto:** {subject if subject else '—'}")
            st.components.v1.html(st.session_state["html_report"], height=360, scrolling=True)

        send_disabled = (not recipient_list) or bool(invalid_recipients)
        send_report = st.button("Enviar reporte", type="secondary", disabled=send_disabled)
        if send_report:
            try:
                send_html_report(
                    recipients=recipients,
                    subject=subject,
                    html_content=st.session_state["html_report"],
                )
                st.success("Reporte enviado por correo.")
            except EmailConfigError as e:
                st.error(str(e))
            except Exception as e:
                st.error("No se pudo enviar el reporte. Verificá la configuración SMTP y los destinatarios.")


    st.markdown("#### Historial de reportes")
    reports = list_reports(limit=8)
    if not reports:
        st.caption("Aún no hay reportes guardados.")
    else:
        options = {
            f"{r['created_at']} · {r['summary'][:60]}": r["report_id"] for r in reports
        }
        selected_label = st.selectbox(
            "Seleccionar reporte", list(options.keys()), key="report_history_select"
        )
        if st.button("Cargar reporte", key="load_report_btn"):
            report_row = get_report(options[selected_label])
            if report_row:
                st.session_state["html_report"] = report_row["html"]
                st.session_state["current_report_id"] = report_row["report_id"]
                st.rerun()
