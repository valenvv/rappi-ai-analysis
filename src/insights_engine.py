"""
insights_engine.py
Motor de detección de insights automáticos - lógica 100% pandas, sin LLM.
Decisión: separar la detección (determinística, reproducible) de la narración (LLM).
Esto garantiza que los insights sean correctos aunque el LLM falle.
"""
import pandas as pd
import numpy as np
from src.context import METRIC_CONTEXT, WEEK_LABELS


HIGHER_IS_BETTER = {
    m for m, v in METRIC_CONTEXT.items() if v.get("direction") == "higher_is_better"
}

WEEK_COLS_9 = WEEK_LABELS          # L8W ... L0W
WEEK_COLS_RECENT = WEEK_LABELS[1:] # L7W ... L0W (últimas 8 semanas)


# ─── 1. ANOMALÍAS ────────────────────────────────────────────────────────────

def detect_anomalies(df: pd.DataFrame, threshold: float = 0.10) -> pd.DataFrame:
    """
    Zonas con cambio semana a semana > threshold entre L1W y L0W.
    Retorna DataFrame ordenado por magnitud de cambio.
    """
    rows = []
    for _, row in df.iterrows():
        l1 = row["L1W"]
        l0 = row["L0W"]
        if pd.isna(l1) or pd.isna(l0) or l1 == 0:
            continue
        pct = (l0 - l1) / abs(l1)
        if abs(pct) >= threshold:
            direction = "mejora" if pct > 0 else "deterioro"
            is_bad = (pct < 0 and row["METRIC"] in HIGHER_IS_BETTER) or \
                     (pct > 0 and row["METRIC"] not in HIGHER_IS_BETTER)
            rows.append({
                "COUNTRY": row["COUNTRY"],
                "CITY": row["CITY"],
                "ZONE": row["ZONE"],
                "METRIC": row["METRIC"],
                "L1W": round(l1, 4),
                "L0W": round(l0, 4),
                "pct_change": round(pct * 100, 2),
                "direction": direction,
                "is_concerning": is_bad,
            })
    result = pd.DataFrame(rows)
    if result.empty:
        return result
    return result.sort_values("pct_change", key=abs, ascending=False).reset_index(drop=True)


# ─── 2. TENDENCIAS PREOCUPANTES ───────────────────────────────────────────────

def detect_declining_trends(df: pd.DataFrame, min_weeks: int = 3) -> pd.DataFrame:
    """
    Métricas con N+ semanas consecutivas de deterioro (últimas semanas).
    """
    rows = []
    recent = WEEK_COLS_RECENT  # L7W ... L0W

    for _, row in df.iterrows():
        vals = [row[c] for c in recent]
        if any(pd.isna(v) for v in vals):
            continue
        diffs = [vals[i+1] - vals[i] for i in range(len(vals)-1)]
        is_hib = row["METRIC"] in HIGHER_IS_BETTER

        # Deterioro = bajando para hib, subiendo para lib
        max_streak = 0
        current = 0
        for d in diffs:
            is_decline = (d < 0 and is_hib) or (d > 0 and not is_hib)
            if is_decline:
                current += 1
                max_streak = max(max_streak, current)
            else:
                current = 0

        if max_streak >= min_weeks:
            total_change = (vals[-1] - vals[0]) / abs(vals[0]) * 100 if vals[0] != 0 else 0
            rows.append({
                "COUNTRY": row["COUNTRY"],
                "CITY": row["CITY"],
                "ZONE": row["ZONE"],
                "METRIC": row["METRIC"],
                "consecutive_weeks": max_streak,
                "L0W_value": round(row["L0W"], 4),
                "total_change_pct": round(total_change, 2),
            })

    result = pd.DataFrame(rows)
    if result.empty:
        return result
    return result.sort_values("consecutive_weeks", ascending=False).reset_index(drop=True)


# ─── 3. BENCHMARKING ─────────────────────────────────────────────────────────

def detect_benchmarking_outliers(df: pd.DataFrame, z_threshold: float = 1.5) -> pd.DataFrame:
    """
    Zonas con performance significativamente diferente al promedio de
    su grupo (mismo COUNTRY + ZONE_TYPE).
    """
    rows = []
    group_cols = ["COUNTRY", "ZONE_TYPE", "METRIC"]

    grouped = df.groupby(group_cols)["L0W"]
    group_stats = grouped.agg(["mean", "std"]).reset_index()
    group_stats.columns = group_cols + ["group_mean", "group_std"]

    merged = df.merge(group_stats, on=group_cols)
    merged = merged[merged["group_std"] > 0]

    merged["z_score"] = (merged["L0W"] - merged["group_mean"]) / merged["group_std"]
    outliers = merged[merged["z_score"].abs() >= z_threshold].copy()

    if outliers.empty:
        return pd.DataFrame()

    is_hib = outliers["METRIC"].isin(HIGHER_IS_BETTER)
    outliers["is_underperformer"] = (
        ((outliers["z_score"] < 0) & is_hib) |
        ((outliers["z_score"] > 0) & ~is_hib)
    )

    return outliers[[
        "COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "METRIC",
        "L0W", "group_mean", "z_score", "is_underperformer"
    ]].rename(columns={
        "L0W": "zone_value",
        "group_mean": "group_avg",
    }).sort_values("z_score", key=abs, ascending=False).reset_index(drop=True)


def detect_divergent_pairs(df: pd.DataFrame, metric: str, min_diff_pct: float = 0.3) -> pd.DataFrame:
    """
    Para cada COUNTRY+ZONE_TYPE+METRIC, encuentra el par (mejor zona, peor zona)
    con mayor brecha relativa. Si metric es None, evalúa todas las métricas.
    """
    if metric is not None:
        working = df[df["METRIC"] == metric].copy()
    else:
        working = df.copy()

    rows = []
    group_cols = ["COUNTRY", "ZONE_TYPE", "METRIC"]

    for (country, zone_type, metric_name), group in working.groupby(group_cols):
        if len(group) < 2:
            continue

        is_hib = metric_name in HIGHER_IS_BETTER
        best_idx = group["L0W"].idxmax() if is_hib else group["L0W"].idxmin()
        worst_idx = group["L0W"].idxmin() if is_hib else group["L0W"].idxmax()

        best_row = group.loc[best_idx]
        worst_row = group.loc[worst_idx]

        best_val = best_row["L0W"]
        worst_val = worst_row["L0W"]

        if pd.isna(best_val) or pd.isna(worst_val) or abs(worst_val) == 0:
            continue

        diff_pct = (best_val - worst_val) / abs(worst_val)
        if diff_pct < min_diff_pct:
            continue

        rows.append({
            "COUNTRY": country,
            "ZONE_TYPE": zone_type,
            "METRIC": metric_name,
            "best_zone": best_row["ZONE"],
            "best_city": best_row["CITY"],
            "best_value": round(best_val, 4),
            "worst_zone": worst_row["ZONE"],
            "worst_city": worst_row["CITY"],
            "worst_value": round(worst_val, 4),
            "gap_pct": round(diff_pct * 100, 2),
        })

    result = pd.DataFrame(rows)
    if result.empty:
        return result
    return result.sort_values("gap_pct", ascending=False).reset_index(drop=True)


# ─── 4. CORRELACIONES ────────────────────────────────────────────────────────

def detect_correlations(df: pd.DataFrame, min_corr: float = 0.6) -> pd.DataFrame:
    """
    Pares de métricas con correlación fuerte entre zonas (usando L0W).
    """
    pivot = df.pivot_table(
        index=["COUNTRY", "CITY", "ZONE"],
        columns="METRIC",
        values="L0W",
        aggfunc="mean",
    ).dropna(how="all")

    if pivot.shape[1] < 2:
        return pd.DataFrame()

    corr = pivot.corr()
    rows = []
    metrics = corr.columns.tolist()
    for i in range(len(metrics)):
        for j in range(i+1, len(metrics)):
            c = corr.iloc[i, j]
            if not pd.isna(c) and abs(c) >= min_corr:
                rows.append({
                    "metric_a": metrics[i],
                    "metric_b": metrics[j],
                    "correlation": round(c, 3),
                    "type": "positiva" if c > 0 else "negativa",
                })

    result = pd.DataFrame(rows)
    if result.empty:
        return result
    return result.sort_values("correlation", key=abs, ascending=False).reset_index(drop=True)


# ─── 5. OPORTUNIDADES ────────────────────────────────────────────────────────

def detect_opportunities(df: pd.DataFrame, df_orders: pd.DataFrame) -> pd.DataFrame:
    """
    Zonas con alto volumen de órdenes pero métricas operacionales por debajo
    de la mediana de su país. Son las de mayor ROI potencial.
    """
    # Órdenes actuales
    orders_now = df_orders[["COUNTRY", "CITY", "ZONE", "L0W"]].rename(columns={"L0W": "orders_l0w"})
    # Mediana de órdenes por país
    country_order_median = orders_now.groupby("COUNTRY")["orders_l0w"].median()

    # Zonas de alto volumen (> mediana de su país)
    orders_now = orders_now.merge(
        country_order_median.rename("country_median"), on="COUNTRY"
    )
    high_volume = orders_now[orders_now["orders_l0w"] > orders_now["country_median"]]

    # Métricas de calidad clave por zona
    key_metrics = ["Perfect Orders", "Gross Profit UE", "Lead Penetration"]
    df_key = df[df["METRIC"].isin(key_metrics)][
        ["COUNTRY", "CITY", "ZONE", "METRIC", "L0W"]
    ]

    # Mediana por país+métrica
    country_metric_median = df_key.groupby(["COUNTRY", "METRIC"])["L0W"].median().rename("country_metric_median")
    df_key = df_key.merge(country_metric_median, on=["COUNTRY", "METRIC"])
    df_key["below_median"] = df_key["L0W"] < df_key["country_metric_median"]

    # Zonas con al menos 2 métricas clave por debajo de la mediana
    below_count = df_key.groupby(["COUNTRY", "CITY", "ZONE"])["below_median"].sum().rename("metrics_below_median")
    weak_ops = below_count[below_count >= 2].reset_index()

    # Intersección: alto volumen Y operaciones débiles
    opps = high_volume.merge(weak_ops, on=["COUNTRY", "CITY", "ZONE"])
    opps = opps.sort_values("orders_l0w", ascending=False).reset_index(drop=True)

    return opps[["COUNTRY", "CITY", "ZONE", "orders_l0w", "metrics_below_median"]]


# ─── RUNNER PRINCIPAL ─────────────────────────────────────────────────────────

def run_all_insights(df_metrics: pd.DataFrame, df_orders: pd.DataFrame) -> dict:
    """
    Ejecuta los 5 detectores y retorna un dict con todos los resultados.
    """
    return {
        "anomalies": detect_anomalies(df_metrics),
        "declining_trends": detect_declining_trends(df_metrics),
        "benchmarking": detect_benchmarking_outliers(df_metrics),
        "benchmarking_pairs": detect_divergent_pairs(df_metrics, metric=None),
        "correlations": detect_correlations(df_metrics),
        "opportunities": detect_opportunities(df_metrics, df_orders),
    }
