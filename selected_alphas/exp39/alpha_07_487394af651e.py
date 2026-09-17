"""Hybrid Alpha: Volume-Weighted Residual Momentum. Combines price-momentum (P1) with range-volume dynamics (P2) and market residualization."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import *


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required price and volume fields
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]  # Market return is identical across rows

    # 1. Core Momentum Signal: 1-day (10 bars) price change
    # We use ZSCORE to normalize the cross-section immediately
    price_mom = ZSCORE(c - SHIFT(c, 10))

    # 2. Conviction Weight: Intraday range normalized by volume
    # High range/volume indicates high volatility per unit of liquidity
    conviction = (h - l) / (v + 1e-6)
    weighted_signal = price_mom * conviction

    # 3. Market Neutralization (Residualization)
    # Estimate trailing 250-bar (1 month) beta to IMOEX
    beta = REGBETA(ret, mkt_ret, 250)
    # Subtract market component: signal_t = raw_t - beta_{t-1} * mkt_ret_t
    # We use SHIFT(1) on beta to ensure causality
    residual_signal = weighted_signal.sub(beta.shift(1).mul(mkt_ret, axis=0), axis=0)

    # 4. Smoothing and Final Normalization
    # Use SMA_CN with a 50-bar (1 week) window to balance reactivity and turnover
    # Final RANK ensures the output is a deterministic continuous factor
    alpha = SMA_CN(residual_signal, 50, 1)
    
    return RANK(alpha)