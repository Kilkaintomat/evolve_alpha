from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure signal: VWAP pressure
    # Deviation of close price from daily VWAP captures mean reversion or execution slippage
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0

    # 2. Macro-conditional tilt: FX sensitivity
    # Regress returns on daily USDRUB changes over a 60-day window to capture currency-beta risk
    fx_diff = usdrub - SHIFT(usdrub, 1)
    fx_beta = REGBETA(ret, fx_diff, 60)

    # 3. Composite Signal: Interacting intraday microstructure with macro-regime beta
    # This captures stocks whose microstructure noise is amplified by FX sensitivity
    composite = vwap_pressure * fx_beta

    # 4. Smoothing: DECAYLINEAR (60) to preserve trend while minimizing high-freq churn
    # This keeps factor turnover low (autocorr ~ 0.9) to optimize the turnover regularizer
    smoothed = DECAYLINEAR(composite, 60)

    # 5. Residualization: Remove standard market-beta influence to ensure net PnL is from stock-specific alpha
    # Consistent with the objective of measuring idiosyncratic performance
    beta = REGBETA(ret, mkt_ret, 250)
    factor = smoothed - (beta * mkt_ret)

    # 6. Rank normalization: Standardizing output for the cross-sectional ranking
    return ZSCORE(factor)