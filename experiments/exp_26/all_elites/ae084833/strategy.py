from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data to perform cross-sectional calculations
    # Using adj_close for momentum and close/vwap/vol for microstructure
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure pressure: Close-to-VWAP divergence
    # Deviation from VWAP captures intraday liquidity shocks and institutional flow pressure
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity-adjusted volume momentum
    # Use volume-weighted returns to identify 'informed' trend persistence
    # EMA smoothing reduces noise compared to raw returns
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)

    # 3. Price-Volume Correlation
    # Measures conviction in trends; high correlation indicates sustainable moves
    price_ret = adj_c / adj_c.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, vol, 30)

    # 4. Composite Signal Construction
    # Combining P-V correlation with liquidity-aware momentum and VWAP pressure
    # Subtracting pressure captures mean-reversion in liquidity shocks
    raw_alpha = (vw_ret * (1.0 + pv_corr)) - pressure

    # 5. Smoothing and Normalization
    # EMA(20) balances responsiveness with order execution (turnover costs)
    smoothed = EMA(raw_alpha, span=20)

    # Return ZSCORE combined with RANK to ensure cross-sectional cross-sectional stability
    # and bound the factor impact on the beta-neutral book
    return RANK(ZSCORE(smoothed))