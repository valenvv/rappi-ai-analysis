"""
app.py - Entry point del sistema de análisis Rappi.
Ejecutar con: streamlit run app.py
"""
import streamlit as st
from dotenv import load_dotenv
from pathlib import Path
from urllib.parse import quote

load_dotenv()

st.set_page_config(
    page_title="Rappi Analytics",
    page_icon="rappi-logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

logo_svg = Path("rappi-texto.svg").read_text(encoding="utf-8")
logo_svg_uri = quote(logo_svg)

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,400,0,0');

:root {{
    --rappi-red: #FF441F;
    --rappi-dark: #1F1F1F;
    --rappi-muted: #7A7A7A;
    --rappi-bg: #F7F7F9;
    --rappi-card: #FFFFFF;
    --rappi-border: #EDEDED;
}}

html, body, p, div, span, input, textarea, button, label, h1, h2, h3, h4, h5, h6 {{
    font-family: 'Poppins', sans-serif !important;
}}

[data-testid="stSidebarCollapseButton"] *,
[data-testid="collapsedControl"] *,
[data-testid="stIconMaterial"] {{
    font-family: 'Material Symbols Outlined' !important;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}}

.stApp {{
    background: var(--rappi-bg);
}}


[data-testid="stSidebar"] {{
    background: #F7F7F9;
    border-right: 1px solid #EDEDED;
}}

[data-testid="stSidebar"] * {{
    color: #1F1F1F !important;
}}

[data-testid="stSidebar"] h1 {{ font-size: 22px; line-height: 1.2; }}
[data-testid="stSidebar"] h2 {{ font-size: 18px; line-height: 1.25; }}
[data-testid="stSidebar"] h3 {{ font-size: 16px; line-height: 1.3; }}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] button {{ font-size: 13px; line-height: 1.35; }}
[data-testid="stSidebar"] div[data-testid="stMetric"] label {{ font-size: 12px; }}

[data-testid="stSidebarNav"] li > a,
[data-testid="stSidebarNav"] li > div > a {{
    font-size: 15px;
    font-weight: 700;
    padding: 10px 14px;
    border-radius: 10px;
}}

[data-testid="stSidebar"] div[data-testid="stMetric"] * {{
    color: #1F1F1F !important;
}}

div[data-testid="stAppViewContainer"] > .main {{
    padding-top: 0.25rem;
}}
section.main > div {{
    padding-top: 0.2rem;
}}
div[data-testid="stMainBlockContainer"] {{
    padding-top: 0.25rem;
    margin-top: 0;
}}

div[data-testid="stMetric"] {{
    background: var(--rappi-card);
    border: 1px solid var(--rappi-border);
    border-radius: 12px;
    padding: 12px 14px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}}

.stButton > button, .stDownloadButton > button {{
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid var(--rappi-border);
}}

.stButton > button[data-baseweb="button"]:hover {{
    border-color: var(--rappi-red);
    color: var(--rappi-red);
}}

.stDataFrame {{
    border: 1px solid var(--rappi-border);
    border-radius: 12px;
    overflow: hidden;
}}

.stChatMessage {{
    border-radius: 14px !important;
}}

[data-testid="stChatMessageAvatar"],
[data-testid^="stChatMessageAvatar"],
[data-testid="stChatMessageIcon"],
[data-testid^="stChatMessageIcon"] {{
    display: none !important;
}}

[data-testid="stChatMessage"] > div:first-child {{
    display: none !important;
}}

header[data-testid="stHeader"],
footer {{
    display: block;
}}

[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stDeployButton"],
button[title="View app"] {{
    display: none !important;
}}

header [data-testid="stToolbar"] button[title="Rerun"],
header [data-testid="stToolbar"] button[aria-label="Rerun"],
header [data-testid="stToolbar"] button[title="Main menu"],
header [data-testid="stToolbar"] button[aria-label="Main menu"],
header [data-testid="stToolbar"] button[title="Settings"],
header [data-testid="stToolbar"] button[aria-label="Settings"],
header [data-testid="stToolbar"] button[title="View app"],
header [data-testid="stToolbar"] button[aria-label="View app"] {{
    display: none !important;
}}

[data-testid="stImage"] img {{
    image-rendering: -webkit-optimize-contrast;
}}

[data-testid="stImage"] button,
[data-testid="stImage"] [data-testid="stImageToolbar"],
[data-testid="stImage"] [data-testid="stToolbar"],
[data-testid="stImage"] [role="button"] {{
    display: none !important;
}}

.stImageToolbar {{
    display: none !important;
}}

[data-testid="collapsedControl"] {{
    display: flex !important;
    align-items: center;
    gap: 10px;
    padding-right: 8px;
}}
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapseButton"] * {{
    opacity: 1 !important;
    visibility: visible !important;
}}

[data-testid="collapsedControl"]::after {{
    content: "";
    width: 120px;
    height: 20px;
    background: url("data:image/svg+xml;utf8,{logo_svg_uri}") no-repeat center left;
    background-size: contain;
    display: inline-block;
}}

</style>
        """,
        unsafe_allow_html=True,
)


chatbot_page = st.Page("pages/1_chatbot.py", title="Chatbot")
insights_page = st.Page("pages/2_insights.py", title="Insights Automáticos")

pg = st.navigation([chatbot_page, insights_page])
pg.run()
