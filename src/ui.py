"""
ui.py
UI helpers for Streamlit pages.
"""
from pathlib import Path
import os
import base64
import streamlit as st


def inject_header_logo(
    logo_path: str = "rappi-texto.svg",
    width: int = 140,
    height: int = 22,
    left: int = 16,
) -> None:
    logo_file = Path(logo_path)
    logo_b64 = base64.b64encode(logo_file.read_bytes()).decode("utf-8")

    st.markdown(
        f"""
        <style>
        header[data-testid="stHeader"] {{
            background: #FFFFFF;
            box-shadow: 0 1px 0 #EFEFEF;
            position: relative;
        }}
        header[data-testid="stHeader"]::before {{
            content: "";
            position: absolute;
            top: 50%;
            left: {left}px;
            transform: translateY(-50%);
            height: {height}px;
            width: {width}px;
            background-image: url("data:image/svg+xml;base64,{logo_b64}");
            background-repeat: no-repeat;
            background-size: contain;
            background-position: left center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header_config(
    label: str = "⚙️",
    help_text: str = "Necesaria para usar funcionalidades con IA",
) -> None:
    st.markdown(
        """
        <style>
        .header-config-anchor {
            display: none;
        }
        header[data-testid="stHeader"] [data-testid="stToolbarActions"] {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        header[data-testid="stHeader"] .header-config-popover {
            position: relative;
            z-index: 10001;
        }
        header[data-testid="stHeader"] .header-config-popover > button {
            border-radius: 999px;
            border: 1px solid;
            background: #FFFFFF;
            font-weight: 600;
            color: #1F1F1F;
            width: 34px;
            height: 34px;
            padding: 0;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        header[data-testid="stHeader"] .header-config-popover svg,
        header[data-testid="stHeader"] .header-config-popover span {
            margin: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_config(
    label: str = "Configuración",
    help_text: str = "Necesaria para usar funcionalidades con IA",
) -> None:
    with st.popover(label, use_container_width=True):
        api_key = st.text_input(
            "Gemini API Key",
            type="password",
            value=os.environ.get("GEMINI_API_KEY", ""),
            help=help_text,
            key="sidebar_gemini_api_key",
        )
        if api_key:
            os.environ["GEMINI_API_KEY"] = api_key
