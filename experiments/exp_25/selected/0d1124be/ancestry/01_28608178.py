from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, RANK, REGBETA, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate beta-residual returns to isolate idiosyncratic skill
    # 252-day window for stability
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta * mkt_ret.shift(1)

    # Quantify pricing pressure: deviation of close from VWAP
    # This microstructure signal captures mean reversion
    price_pressure = (vwap - c) / (c + 1e-9)

    # Regime-aware component: identify stocks with high sensitivity to market moves
    # Using CORR over 60 days to capture idiosyncratic market beta relationship
    regime_filter = CORR(ret, mkt_ret, 60)

    # Combine the anomaly (pressure) with residual return and regime filter
    # ZSCORE ensures each component contributes equally to the signal
    raw_signal = ZSCORE(price_pressure) + ZSCORE(res_ret) + ZSCORE(regime_filter)

    # Extended EMA (60) to reduce turnover and transaction costs
    # This addresses the rigid turnover issue identified in previous generations
    smoothed_signal = EMA(raw_signal, 60)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed_signal)