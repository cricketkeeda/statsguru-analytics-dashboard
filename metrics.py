"""Cricket-correct aggregate metrics.

Averaging per-innings strike rates or per-innings runs gives misleading
numbers. Cricket aggregates are ratios of totals:

* Strike rate     = total runs / total balls faced * 100
* Batting average = total runs / dismissals (innings - not outs)
* Bowling average = runs conceded / wickets
* Economy         = runs conceded / overs (balls / 6)
"""

from __future__ import annotations

import math

import pandas as pd


def _overs_to_balls(overs: pd.Series, balls_per_over: int = 6) -> pd.Series:
    """Convert cricket overs notation (e.g. 10.3 = 10 overs 3 balls) to balls."""
    whole = overs.fillna(0).astype(float).apply(math.floor)
    part = ((overs.fillna(0).astype(float) - whole) * 10).round()
    return whole * balls_per_over + part


def strike_rate(df: pd.DataFrame) -> float | None:
    if not {"Runs", "BF"} <= set(df.columns):
        return None
    rows = df[df["BF"].notna() & (df["BF"] > 0)]
    balls = rows["BF"].sum()
    return round(rows["Runs"].sum() / balls * 100, 2) if balls else None


def batting_average(df: pd.DataFrame) -> float | None:
    """Batting average for an innings list (needs `Not Out`) or career rows (Inns/NO)."""
    if "Runs" not in df.columns:
        return None
    if {"Inns", "NO"} <= set(df.columns):
        dismissals = df["Inns"].sum() - df["NO"].sum()
    elif "Not Out" in df.columns:
        dismissals = len(df) - int(df["Not Out"].sum())
    else:
        return None
    return round(df["Runs"].sum() / dismissals, 2) if dismissals > 0 else None


def bowling_average(df: pd.DataFrame) -> float | None:
    if not {"Runs", "Wkts"} <= set(df.columns):
        return None
    wkts = df["Wkts"].sum()
    return round(df["Runs"].sum() / wkts, 2) if wkts else None


def economy(df: pd.DataFrame) -> float | None:
    if not {"Runs", "Overs"} <= set(df.columns):
        return None
    balls = _overs_to_balls(df["Overs"]).sum()
    return round(df["Runs"].sum() / (balls / 6), 2) if balls else None


def batting_average_by(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Per-group batting average and innings count (innings lists with `Not Out`)."""
    grouped = df.groupby(group_col).agg(
        Runs=("Runs", "sum"),
        Innings=("Runs", "size"),
        NotOuts=("Not Out", "sum"),
    )
    dismissals = grouped["Innings"] - grouped["NotOuts"]
    grouped["Average"] = (grouped["Runs"] / dismissals.where(dismissals > 0)).round(2)
    return grouped.reset_index()


def format_score(runs: float, not_out: bool | None) -> str:
    if pd.isna(runs):
        return "N/A"
    return f"{int(runs)}{'*' if not_out else ''}"
