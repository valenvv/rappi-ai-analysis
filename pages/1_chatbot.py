"""
pages/1_chatbot.py
Interfaz conversacional del bot de análisis de datos.
"""
import streamlit as st
import sys
import os
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import uuid
import plotly.io as pio
from src.data_loader import load_data
from src.query_engine import process_query
from src.context import SUGGESTED_QUERIES
from src.ui import inject_header_logo, render_sidebar_config
from src.history_store import (
    init_db,
    save_chat_session,
    save_chat_message,
    list_chat_sessions,
    load_chat_messages,
    get_assets_dir,
    delete_chat_session,
)

# ── Estilos ───────────────────────────────────────────────────────────────────
inject_header_logo()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');

.rappi-header {
    display: flex; align-items: center; gap: 14px;
    padding: 0 0 22px; border-bottom: 1px solid #EFEFEF; margin-bottom: 22px;
}
.rappi-logo {
    width: 44px; height: 44px; border-radius: 12px; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
    background: #FF441F10; border: 1px solid #FFE2DA;
}
.rappi-logo img { width: 34px; height: 34px; object-fit: contain; }
.rappi-title { font-size: 22px; font-weight: 700; color: #1F1F1F; }
.rappi-subtitle { font-size: 12px; color: #7A7A7A; margin-top: 2px; }

.rappi-logo-svg {
    width: 72px;
    max-width: 100%;
    height: auto;
}
.rappi-logo-svg svg { width: 100%; height: auto; display: block; }

.suggestion-label {
    font-size: 11px; font-weight: 600; color: #7A7A7A;
    text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;
}
div[data-testid="stHorizontalBlock"] > div { gap: 10px !important; }

.result-label {
    font-size: 11px; color: #7A7A7A; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.05em;
    margin: 10px 0 6px;
}

.metric-row { display: flex; gap: 12px; margin: 12px 0; flex-wrap: wrap; }
.metric-card {
    background: #FFFFFF; border-radius: 12px; padding: 12px 16px;
    min-width: 120px; text-align: center; border: 1px solid #EEE;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.metric-val { font-size: 22px; font-weight: 800; color: #FF441F; }
.metric-lbl { font-size: 11px; color: #7A7A7A; margin-top: 2px; }

[data-testid="stChatMessageAvatar"],
[data-testid^="stChatMessageAvatar"],
[data-testid="stChatMessageIcon"],
[data-testid^="stChatMessageIcon"] { display: none !important; }
[data-testid="stChatMessage"] > div:first-child { display: none !important; }
[data-testid="stChatMessage"] {
    padding-left: 0 !important;
    padding-right: 0 !important;
    background: transparent !important;
    box-shadow: none !important;
}
.chat-bubble {
    display: inline-block;
    max-width: 85%;
    padding: 10px 14px;
    border-radius: 14px;
    margin: 4px 0;
    line-height: 1.4;
}
.chat-bubble.user {
    background: #FFFFFF;
    border: none;
}
.chat-bubble.assistant {
    background: #F3F4F6;
    border: 1px solid #E5E7EB;
}
.chat-row {
    display: flex;
}
.chat-row.user { justify-content: flex-end; }
.chat-row.assistant { justify-content: flex-start; }
</style>
""", unsafe_allow_html=True)

# ── Carga de datos ────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def get_data():
    return load_data()

with st.spinner("Cargando datos…"):
    df_metrics, df_orders = get_data()

init_db()

# ── Estado de sesión ──────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "history" not in st.session_state:
    st.session_state.history = []   # historial para el LLM (role/content)
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Dataset")
    col1, col2 = st.columns(2)
    col1.metric("Registros", f"{len(df_metrics):,}")
    col2.metric("Zonas", f"{df_metrics['ZONE'].nunique():,}")
    col1.metric("Países", df_metrics["COUNTRY"].nunique())
    col2.metric("Métricas", df_metrics["METRIC"].nunique())

    st.divider()
    countries = ["Todos"] + sorted(df_metrics["COUNTRY"].unique().tolist())
    selected_country = st.selectbox("Filtrar por país", countries)

    if st.button("Limpiar conversación", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history = []
        st.session_state.pending_query = None
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    with st.expander("Historial de chats"):
        sessions = list_chat_sessions(limit=10)
        if not sessions:
            st.caption("Aún no hay conversaciones guardadas.")
        else:
            for s in sessions:
                label = f"{s['created_at']} · {s['title']}"
                row_left, row_right = st.columns([5, 1])
                with row_left:
                    if st.button(label, key=f"chat_session_{s['session_id']}", use_container_width=True):
                        rows = load_chat_messages(s["session_id"])
                        hydrated = []
                        for r in rows:
                            msg = {"role": r["role"], "content": r["content"]}
                            if r["dataframe_csv_path"] and Path(r["dataframe_csv_path"]).exists():
                                msg["dataframe"] = pd.read_csv(r["dataframe_csv_path"])
                            if r["figure_json_path"] and Path(r["figure_json_path"]).exists():
                                msg["figure"] = pio.from_json(Path(r["figure_json_path"]).read_text(encoding="utf-8"))
                            hydrated.append(msg)
                        st.session_state.messages = hydrated
                        st.session_state.history = [
                            {"role": r["role"], "content": r["content"]} for r in rows
                        ]
                        st.session_state.session_id = s["session_id"]
                        st.rerun()
                with row_right:
                    if st.button("×", key=f"delete_chat_{s['session_id']}", use_container_width=True):
                        delete_chat_session(s["session_id"])
                        if st.session_state.session_id == s["session_id"]:
                            st.session_state.messages = []
                            st.session_state.history = []
                            st.session_state.pending_query = None
                            st.session_state.session_id = str(uuid.uuid4())
                        st.rerun()
    
    render_sidebar_config(help_text="Obtené tu key en https://aistudio.google.com/app/apikey")

# ── Filtro global de datos ────────────────────────────────────────────────────
if selected_country != "Todos":
    df_m_filtered = df_metrics[df_metrics["COUNTRY"] == selected_country].copy()
    df_o_filtered = df_orders[df_orders["COUNTRY"] == selected_country].copy()
else:
    df_m_filtered = df_metrics
    df_o_filtered = df_orders

# ── Header ────────────────────────────────────────────────────────────────────
logo_col, title_col = st.columns([1.1, 10.9], gap="small")
with logo_col:
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    svg_logo = Path("bigote-rappi.svg").read_text(encoding="utf-8")
    st.markdown(f"<div class='rappi-logo-svg'>{svg_logo}</div>", unsafe_allow_html=True)
with title_col:
    st.markdown("""
    <div style="margin-top:10px">
        <div class="rappi-title">Analytics Chatbot</div>
        <div class="rappi-subtitle">Preguntá sobre métricas operacionales en lenguaje natural</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

# ── Sugerencias proactivas (solo si no hay mensajes aún) ──────────────────────
if not st.session_state.messages:
    st.markdown('<div class="suggestion-label">Sugerencias para empezar</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for i, q in enumerate(SUGGESTED_QUERIES[:4]):
        with cols[i % 2]:
            if st.button(q, key=f"sug_{i}", use_container_width=True):
                st.session_state.pending_query = q
                st.rerun()

# ── Historial de mensajes ─────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        role_class = "user" if msg["role"] == "user" else "assistant"
        st.markdown(
            f"<div class='chat-row {role_class}'><div class='chat-bubble {role_class}'>{msg['content']}</div></div>",
            unsafe_allow_html=True,
        )
        if msg.get("dataframe") is not None:
            st.markdown('<div class="result-label">Datos</div>', unsafe_allow_html=True)
            st.dataframe(msg["dataframe"], use_container_width=True, height=250)
        if msg.get("figure") is not None:
            st.plotly_chart(msg["figure"], use_container_width=True)
        if msg.get("suggestions"):
            st.markdown("---")
            st.markdown('<div class="suggestion-label">También podés preguntar</div>', unsafe_allow_html=True)
            sug_cols = st.columns(len(msg["suggestions"]))
            for j, sug in enumerate(msg["suggestions"]):
                with sug_cols[j]:
                    if st.button(sug, key=f"follow_{id(msg)}_{j}", use_container_width=True):
                        st.session_state.pending_query = sug
                        st.rerun()

# ── Input del usuario ─────────────────────────────────────────────────────────
user_input = st.chat_input("Ej: ¿Cuáles son las zonas con mayor Lead Penetration?")

# Resolución del query (input directo o chip clickeado)
query = st.session_state.pending_query or user_input
if st.session_state.pending_query:
    st.session_state.pending_query = None

if query:
    if not os.environ.get("GEMINI_API_KEY"):
        st.error("⚠️ Ingresá tu Gemini API Key en el panel lateral para usar el chatbot.")
        st.stop()

    if not st.session_state.history and st.session_state.session_id:
        rows = load_chat_messages(st.session_state.session_id)
        if rows:
            st.session_state.history = [
                {"role": r["role"], "content": r["content"]} for r in rows
            ]

    # Mostrar mensaje del usuario
    st.session_state.messages.append({"role": "user", "content": query})
    title = query.strip()[:60]
    save_chat_session(st.session_state.session_id, title)
    save_chat_message(st.session_state.session_id, "user", query)
    with st.chat_message("user"):
        st.markdown(
            f"<div class='chat-row user'><div class='chat-bubble user'>{query}</div></div>",
            unsafe_allow_html=True,
        )

    # Procesar con el engine
    with st.chat_message("assistant"):
        with st.spinner("Analizando datos…"):
            output = process_query(
                user_message=query,
                conversation_history=st.session_state.history,
                df_metrics=df_m_filtered,
                df_orders=df_o_filtered,
            )

        narrative = output["narrative"]
        result_df = output["result_df"]
        figure = output["figure"]
        suggestions = output["suggestions"]

        st.markdown(
            f"<div class='chat-row assistant'><div class='chat-bubble assistant'>{narrative}</div></div>",
            unsafe_allow_html=True,
        )

        csv_path = None
        fig_path = None
        assets_dir = get_assets_dir(st.session_state.session_id)
        if result_df is not None and not result_df.empty:
            csv_path = str(assets_dir / f"{len(st.session_state.messages)}_data.csv")
            result_df.to_csv(csv_path, index=False)
        if figure is not None:
            fig_path = str(assets_dir / f"{len(st.session_state.messages)}_figure.json")
            Path(fig_path).write_text(figure.to_json(), encoding="utf-8")

        save_chat_message(
            st.session_state.session_id,
            "assistant",
            narrative,
            dataframe_csv_path=csv_path,
            figure_json_path=fig_path,
        )

        if result_df is not None and not result_df.empty:
            st.markdown('<div class="result-label">Datos</div>', unsafe_allow_html=True)
            st.dataframe(result_df, use_container_width=True, height=280)

            # Export CSV
            csv = result_df.to_csv(index=False).encode("utf-8")
            st.download_button("Descargar CSV", csv, "resultado.csv", "text/csv", key=f"csv_{len(st.session_state.messages)}")

        if figure is not None:
            st.plotly_chart(figure, use_container_width=True)

        if suggestions:
            st.markdown("---")
            st.markdown('<div class="suggestion-label">También podés preguntar</div>', unsafe_allow_html=True)
            s_cols = st.columns(len(suggestions))
            for j, sug in enumerate(suggestions):
                with s_cols[j]:
                    if st.button(sug, key=f"sug_resp_{len(st.session_state.messages)}_{j}", use_container_width=True):
                        st.session_state.pending_query = sug
                        st.rerun()

    # Actualizar historial LLM
    st.session_state.history.append({"role": "user", "content": query})
    st.session_state.history.append({"role": "assistant", "content": narrative})

    # Guardar en session state para re-render
    st.session_state.messages.append({
        "role": "assistant",
        "content": narrative,
        "dataframe": result_df,
        "figure": figure,
        "suggestions": suggestions,
    })

    # Mantener historial acotado (últimas 10 interacciones)
    if len(st.session_state.history) > 20:
        st.session_state.history = st.session_state.history[-20:]
