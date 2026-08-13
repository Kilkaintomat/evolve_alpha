from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core datasets and align columns
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Volatility-Adjusted Momentum: 60-day EMA of returns scaled by rolling volatility
    # Extended lookback window (60) reduces signal churn and turnover penalty
    vol_adj = TS_STD(ret, 20)
    mom = EMA(ret / (vol_adj + 1e-9), 60)

    # 2. Overnight Gap: Sentiment based on overnight news
    # Normalizing by volatility ensures the gap signal is comparable to intraday returns
    gap = (o - c_lag) / (c_lag + 1e-9)
    gap_scaled = ZSCORE(gap / (vol_adj + 1e-9))

    # 3. Regime Conditioning: USDRUB trend influence
    # Multiplicative filter captures regime-specific shifts to improve consistency
    usd_trend = (usd - SHIFT(usd, 20)) > 0
    regime_filter = (usd_trend.astype(int) * 2 - 1)

    # 4. Composite Synthesis: Blend momentum with overnight gap behavior
    # ZSCORE forces normalization to ensure identical exposure sizing across names
    raw_factor = 0.7 * ZSCORE(mom) + 0.3 * gap_scaled

    # 5. Final Cross-Sectional Ranking
    # Multiply by regime filter to adjust for macro sensitivity
    return ZSCORE(raw_factor * regime_filter)