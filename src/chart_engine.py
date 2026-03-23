"""
chart_engine.py
Genera gráficos Plotly a partir de la configuración decidida por el LLM.
Decisión: Plotly sobre matplotlib por interactividad nativa en Streamlit.
"""
import pandas as pd
import numpy as np
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    px = None
    go = None
from src.context import WEEK_LABELS

RAPPI_COLORS = {
    "primary": "#FF441F",
    "secondary": "#2C2C2C",
    "accent": "#FFB800",
    "palette": ["#FF441F", "#FF8C66", "#FFB800", "#2C2C2C", "#636363", "#A0A0A0"],
}

PLOTLY_TEMPLATE = dict(
    font_family="DM Sans, sans-serif",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=RAPPI_COLORS["palette"],
    xaxis=dict(showgrid=False, linecolor="#E0E0E0"),
    yaxis=dict(gridcolor="#F0F0F0", linecolor="#E0E0E0"),
    margin=dict(l=20, r=20, t=40, b=20),
)


def make_chart(result, chart_type: str, chart_config: dict, question: str):
    """
    Genera un gráfico Plotly dado el resultado del executor y la config del LLM.
    
    Returns: figura Plotly o None si no se puede generar
    """
    if result is None:
        return None

    df = _to_dataframe(result)
    if df is None or df.empty:
        return None

    title = chart_config.get("title", question[:60])

    try:
        if chart_type == "line":
            return _make_line(df, chart_config, title)
        elif chart_type == "bar":
            return _make_bar(df, chart_config, title)
        elif chart_type == "scatter":
            return _make_scatter(df, chart_config, title)
        elif chart_type == "heatmap":
            return _make_heatmap(df, chart_config, title)
    except Exception:
        return None

    return None


def _to_dataframe(result) -> pd.DataFrame | None:
    if isinstance(result, pd.DataFrame):
        return result
    if isinstance(result, pd.Series):
        return result.reset_index()
    if isinstance(result, dict):
        return pd.DataFrame(list(result.items()), columns=["key", "value"])
    if isinstance(result, list):
        if all(isinstance(x, dict) for x in result):
            return pd.DataFrame(result)
    return None


def _style(fig):
    fig.update_layout(**PLOTLY_TEMPLATE)
    fig.update_layout(title_font_size=14, title_font_color="#2C2C2C")
    return fig


def _make_line(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")

    # Si el df tiene columnas de semanas en formato wide, hacer melt
    week_cols = [c for c in df.columns if c in WEEK_LABELS]
    if week_cols and "week" not in df.columns:
        id_cols = [c for c in df.columns if c not in WEEK_LABELS]
        df = df.melt(id_vars=id_cols, value_vars=week_cols, var_name="week", value_name="value")
        x = "week"
        y = "value"
        # Color por primera columna id que tenga variedad
        for c in id_cols:
            if df[c].nunique() > 1:
                color = c
                break

    if color and color in df.columns:
        fig = px.line(df, x=x, y=y, color=color, title=title,
                      color_discrete_sequence=RAPPI_COLORS["palette"])
    else:
        fig = px.line(df, x=x, y=y, title=title,
                      color_discrete_sequence=[RAPPI_COLORS["primary"]])

    fig.update_traces(line_width=2.5)
    return _style(fig)


def _make_bar(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")

    if color and color in df.columns:
        fig = px.bar(df, x=x, y=y, color=color, title=title,
                     color_discrete_sequence=RAPPI_COLORS["palette"],
                     barmode="group")
    else:
        fig = px.bar(df, x=x, y=y, title=title,
                     color_discrete_sequence=[RAPPI_COLORS["primary"]])

    fig.update_traces(marker_line_width=0)
    return _style(fig)


def _make_scatter(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")
    hover = cfg.get("hover") or (["ZONE"] if "ZONE" in df.columns else None)

    fig = px.scatter(df, x=x, y=y, color=color, title=title,
                     hover_name=hover[0] if isinstance(hover, list) else hover,
                     color_discrete_sequence=RAPPI_COLORS["palette"],
                     trendline="ols" if len(df) > 5 else None)
    fig.update_traces(marker_size=8, marker_opacity=0.75)
    return _style(fig)


def _make_heatmap(df: pd.DataFrame, cfg: dict, title: str):
    # Intentar pivotar si no es una matrix ya
    if df.shape[1] == 3:
        try:
            x = cfg.get("x") or df.columns[1]
            y = cfg.get("y") or df.columns[0]
            v = cfg.get("value") or df.columns[2]
            df = df.pivot(index=y, columns=x, values=v)
        except Exception:
            pass

    fig = go.Figure(data=go.Heatmap(
        z=df.values,
        x=df.columns.tolist(),
        y=df.index.tolist(),
        colorscale=[[0, "#FFE5DE"], [0.5, "#FF8C66"], [1, "#FF441F"]],
        showscale=True,
    ))
    fig.update_layout(title=title, **PLOTLY_TEMPLATE)
    return fig
"""
chart_engine.py
Genera gráficos Plotly a partir de la configuración decidida por el LLM.
Decisión: Plotly sobre matplotlib por interactividad nativa en Streamlit.
"""
import pandas as pd
import numpy as np
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    px = None
    go = None
from src.context import WEEK_LABELS

RAPPI_COLORS = {
    "primary": "#FF441F",
    "secondary": "#2C2C2C",
    "accent": "#FFB800",
    "palette": ["#FF441F", "#FF8C66", "#FFB800", "#2C2C2C", "#636363", "#A0A0A0"],
}

PLOTLY_TEMPLATE = dict(
    font_family="DM Sans, sans-serif",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=RAPPI_COLORS["palette"],
    xaxis=dict(showgrid=False, linecolor="#E0E0E0"),
    yaxis=dict(gridcolor="#F0F0F0", linecolor="#E0E0E0"),
    margin=dict(l=20, r=20, t=40, b=20),
)


def make_chart(result, chart_type: str, chart_config: dict, question: str):
    """
    Genera un gráfico Plotly dado el resultado del executor y la config del LLM.
    
    Returns: figura Plotly o None si no se puede generar
    """
    if result is None:
        return None

    df = _to_dataframe(result)
    if df is None or df.empty:
        return None

    title = chart_config.get("title", question[:60])

    try:
        if chart_type == "line":
            return _make_line(df, chart_config, title)
        elif chart_type == "bar":
            return _make_bar(df, chart_config, title)
        elif chart_type == "scatter":
            return _make_scatter(df, chart_config, title)
        elif chart_type == "heatmap":
            return _make_heatmap(df, chart_config, title)
    except Exception:
        return None

    return None


def _to_dataframe(result) -> pd.DataFrame | None:
    if isinstance(result, pd.DataFrame):
        return result
    if isinstance(result, pd.Series):
        return result.reset_index()
    if isinstance(result, dict):
        return pd.DataFrame(list(result.items()), columns=["key", "value"])
    if isinstance(result, list):
        if all(isinstance(x, dict) for x in result):
            return pd.DataFrame(result)
    return None


def _style(fig):
    fig.update_layout(**PLOTLY_TEMPLATE)
    fig.update_layout(title_font_size=14, title_font_color="#2C2C2C")
    return fig


def _make_line(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")

    # Si el df tiene columnas de semanas en formato wide, hacer melt
    week_cols = [c for c in df.columns if c in WEEK_LABELS]
    if week_cols and "week" not in df.columns:
        id_cols = [c for c in df.columns if c not in WEEK_LABELS]
        df = df.melt(id_vars=id_cols, value_vars=week_cols, var_name="week", value_name="value")
        x = "week"
        y = "value"
        # Color por primera columna id que tenga variedad
        for c in id_cols:
            if df[c].nunique() > 1:
                color = c
                break

    if color and color in df.columns:
        fig = px.line(df, x=x, y=y, color=color, title=title,
                      color_discrete_sequence=RAPPI_COLORS["palette"])
    else:
        fig = px.line(df, x=x, y=y, title=title,
                      color_discrete_sequence=[RAPPI_COLORS["primary"]])

    fig.update_traces(line_width=2.5)
    return _style(fig)


def _make_bar(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")

    if color and color in df.columns:
        fig = px.bar(df, x=x, y=y, color=color, title=title,
                     color_discrete_sequence=RAPPI_COLORS["palette"],
                     barmode="group")
    else:
        fig = px.bar(df, x=x, y=y, title=title,
                     color_discrete_sequence=[RAPPI_COLORS["primary"]])

    fig.update_traces(marker_line_width=0)
    return _style(fig)


def _make_scatter(df: pd.DataFrame, cfg: dict, title: str):
    x = cfg.get("x") or df.columns[0]
    y = cfg.get("y") or df.columns[1]
    color = cfg.get("color")
    hover = cfg.get("hover") or (["ZONE"] if "ZONE" in df.columns else None)

    fig = px.scatter(df, x=x, y=y, color=color, title=title,
                     hover_name=hover[0] if isinstance(hover, list) else hover,
                     color_discrete_sequence=RAPPI_COLORS["palette"],
                     trendline="ols" if len(df) > 5 else None)
    fig.update_traces(marker_size=8, marker_opacity=0.75)
    return _style(fig)


def _make_heatmap(df: pd.DataFrame, cfg: dict, title: str):
    # Intentar pivotar si no es una matrix ya
    if df.shape[1] == 3:
        try:
            x = cfg.get("x") or df.columns[1]
            y = cfg.get("y") or df.columns[0]
            v = cfg.get("value") or df.columns[2]
            df = df.pivot(index=y, columns=x, values=v)
        except Exception:
            pass

    fig = go.Figure(data=go.Heatmap(
        z=df.values,
        x=df.columns.tolist(),
        y=df.index.tolist(),
        colorscale=[[0, "#FFE5DE"], [0.5, "#FF8C66"], [1, "#FF441F"]],
        showscale=True,
    ))
    fig.update_layout(title=title, **PLOTLY_TEMPLATE)
    return fig