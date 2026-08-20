from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and trend analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    # Use Amihud-like proxy: daily return magnitude relative to ruble volume
    # A low turnover relative to return indicates liquidity strain
    illiquidity = (ret.abs() / (val + 1e-6))
    # Normalize by trailing 20-day volatility to manage risk-adjusted signal magnitude
    # This prevents high-vol stocks from dominating the ranking excessively
    vol_norm = TS_STD(ret, 20)
    # Compute raw signal as a product of momentum-like trend and inverse liquidity
    # Trend is captured via 20-day mean of returns, liquidity is captured via illiquidity
    trend = TS_MEAN(ret, 20)
    raw_alpha = trend * illiquidity / (vol_norm + 1e-9)
    # Apply cross-sectional Z-score to stabilize ranking across the universe
    # This mitigates impacts of outliers in the cross-section
    z_alpha = ZSCORE(raw_alpha)
    # Apply EMA smoothing to reduce rank autocorrelation and annual signal churn
    # This addresses excessive inertia and improves fitness by reducing turnover_reg
    return EMA(z_alpha, 10)