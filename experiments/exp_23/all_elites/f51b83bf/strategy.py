from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map inputs to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Beta-Residualized Return: Isolate idiosyncratic movement from market beta
    # Using 252-day lookback for stable structural risk estimate
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure Pressure: Close vs VWAP ratio
    # Detects liquidity exhaustion at the end of the day
    pressure = (c / vwap) - 1.0

    # 3. Combine Alpha Signals: Pressure + Residual Return
    # Pressure captures short-term reversal, residue captures persistent alpha
    raw_signal = pressure + resid_ret

    # 4. Liquidity-Weighting: Scale by turnover to focus on liquid, actionable names
    # Use EMA to dampen noise in turnover series
    liq_weighted = raw_signal * EMA(turnover, 20)

    # 5. Volatility Scaling: Normalize by 252-day trailing vol to avoid noise-heavy regimes
    # Long window prevents over-reaction to short-term spikes
    vol_scale = TS_STD(ret, 252)
    scaled_signal = liq_weighted / (vol_scale + 1e-9)

    # 6. Final Smoothing and Cross-sectional Ranking
    # Rank ensures distribution stability across the 50-name pool
    final_signal = EMA(scaled_signal, 10)
    return ZSCORE(RANK(final_signal))