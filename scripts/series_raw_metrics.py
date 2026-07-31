#!/usr/bin/env python
"""Сырые метрики дневного ряда для отчётного слоя серии Э-3.

Правило пользователя (07-30): метрики в отчётах считаются БЕЗ вычета RUONIA.
tz_metrics книги B1 считает Sharpe/Sortino по избытку над ставкой — это контракт
фитнеса и он не меняется; здесь отдельный слой для таблиц и статистики.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def raw_sharpe(returns) -> float:
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    sd = r.std(ddof=1) if len(r) > 2 else 0.0
    return float(r.mean() / sd * np.sqrt(252.0)) if sd > 1e-14 else float("nan")


def raw_sortino(returns) -> float:
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    dn = r[r < 0]
    sd = dn.std(ddof=1) if len(dn) > 2 else 0.0
    return float(r.mean() / sd * np.sqrt(252.0)) if sd > 1e-14 else float("nan")


def daily_returns(csv_path: Path, col: str = "ret") -> pd.Series | None:
    """Дневной ряд из csv карты; для B2 col='net'."""
    if not Path(csv_path).is_file():
        return None
    df = pd.read_csv(csv_path, index_col=0, parse_dates=True)
    if col not in df.columns:
        return None
    return pd.to_numeric(df[col], errors="coerce")


def sharpe_from_csv(csv_path: Path, col: str = "ret") -> float:
    r = daily_returns(csv_path, col)
    return raw_sharpe(r.values) if r is not None else float("nan")
