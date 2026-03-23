"""
data_loader.py
Carga y normaliza ambos datasets desde el archivo Excel.
Decisión: cache en memoria con @st.cache_data para evitar re-lecturas.
Los nulls históricos (L8W–L1W) se rellenan con forward-fill por zona+métrica.
"""
import pandas as pd
import numpy as np
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent / "data" / "data.xlsx"

WEEK_COLS = ["L8W_ROLL", "L7W_ROLL", "L6W_ROLL", "L5W_ROLL",
             "L4W_ROLL", "L3W_ROLL", "L2W_ROLL", "L1W_ROLL", "L0W_ROLL"]

WEEK_LABELS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

ORDER_COLS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

ID_COLS = ["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC"]


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns:
        df_metrics: métricas operacionales, nulls históricos resueltos
        df_orders:  volumen de órdenes por zona
    """
    xl = pd.read_excel(DATA_PATH, sheet_name=None)

    # --- Métricas ---
    df_m = xl["RAW_INPUT_METRICS"].copy()
    # Renombrar columnas de semanas a etiquetas cortas
    rename = {old: new for old, new in zip(WEEK_COLS, WEEK_LABELS)}
    df_m.rename(columns=rename, inplace=True)
    # Forward-fill nulls históricos dentro de cada zona+métrica
    key = ["COUNTRY", "CITY", "ZONE", "METRIC"]
    df_m[WEEK_LABELS] = (
        df_m.groupby(key)[WEEK_LABELS]
        .transform(lambda g: g.ffill().bfill())
    )

    # --- Órdenes ---
    df_o = xl["RAW_ORDERS"].copy()

    return df_m, df_o


def get_metric_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve un resumen wide por zona con L0W de todas las métricas."""
    return (
        df[["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC", "L0W"]]
        .pivot_table(
            index=["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION"],
            columns="METRIC",
            values="L0W",
            aggfunc="mean",
        )
        .reset_index()
    )


def get_zone_trend(df: pd.DataFrame, zone: str, metric: str) -> pd.DataFrame:
    """Trend temporal de una zona+métrica."""
    row = df[(df["ZONE"] == zone) & (df["METRIC"] == metric)]
    if row.empty:
        return pd.DataFrame()
    vals = row[WEEK_LABELS].values[0]
    return pd.DataFrame({"week": WEEK_LABELS, "value": vals})
"""
data_loader.py
Carga y normaliza ambos datasets desde el archivo Excel.
Decisión: cache en memoria con @st.cache_data para evitar re-lecturas.
Los nulls históricos (L8W–L1W) se rellenan con forward-fill por zona+métrica.
"""
import pandas as pd
import numpy as np
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent / "data" / "data.xlsx"

WEEK_COLS = ["L8W_ROLL", "L7W_ROLL", "L6W_ROLL", "L5W_ROLL",
             "L4W_ROLL", "L3W_ROLL", "L2W_ROLL", "L1W_ROLL", "L0W_ROLL"]

WEEK_LABELS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

ORDER_COLS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

ID_COLS = ["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC"]


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns:
        df_metrics: métricas operacionales, nulls históricos resueltos
        df_orders:  volumen de órdenes por zona
    """
    xl = pd.read_excel(DATA_PATH, sheet_name=None)

    # --- Métricas ---
    df_m = xl["RAW_INPUT_METRICS"].copy()
    # Renombrar columnas de semanas a etiquetas cortas
    rename = {old: new for old, new in zip(WEEK_COLS, WEEK_LABELS)}
    df_m.rename(columns=rename, inplace=True)
    # Forward-fill nulls históricos dentro de cada zona+métrica
    key = ["COUNTRY", "CITY", "ZONE", "METRIC"]
    df_m[WEEK_LABELS] = (
        df_m.groupby(key)[WEEK_LABELS]
        .transform(lambda g: g.ffill().bfill())
    )

    # --- Órdenes ---
    df_o = xl["RAW_ORDERS"].copy()

    return df_m, df_o


def get_metric_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve un resumen wide por zona con L0W de todas las métricas."""
    return (
        df[["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC", "L0W"]]
        .pivot_table(
            index=["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION"],
            columns="METRIC",
            values="L0W",
            aggfunc="mean",
        )
        .reset_index()
    )


def get_zone_trend(df: pd.DataFrame, zone: str, metric: str) -> pd.DataFrame:
    """Trend temporal de una zona+métrica."""
    row = df[(df["ZONE"] == zone) & (df["METRIC"] == metric)]
    if row.empty:
        return pd.DataFrame()
    vals = row[WEEK_LABELS].values[0]
    return pd.DataFrame({"week": WEEK_LABELS, "value": vals})