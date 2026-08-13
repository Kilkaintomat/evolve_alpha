from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close to account for dividends and splits, ensuring consistent returns
    adj_c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Pressure Alpha: Captures intraday liquidity absorption pressure
    # Divergence between price and volume-weighted average price indicates exhaustion
    vp_pressure = (adj_c / (vw + 1e-9) - 1) * RANK(vol)

    # 2. Macro-Regime Filter: Capture regime-dependent behavior
    # Using rolling trends of Brent and USDRUB to condition the alpha activation
    brent_trend = (brent - TS_MEAN(brent, 60)) / (TS_MEAN(brent, 60) + 1e-9)
    usd_trend = (usdrub - TS_MEAN(usdrub, 60)) / (TS_MEAN(usdrub, 60) + 1e-9)
    macro_gate = (brent_trend + usd_trend) / 2

    # 3. Combine macro-conditioning with price-volume pressure
    # Signal activation only when macro trends are favorable
    raw_signal = vp_pressure * macro_gate

    # 4. Long-horizon smoothing (252 bars) to reduce turnover
    # Align with desired turnover regularizer (annual churn ~10x)
    smoothed = EMA(raw_signal, 252)

    # 5. Final cross-sectional ranking for long-only book stability
    # RANK ensures T+1 stability and fits the long-biased book requirements
    return RANK(smoothed)