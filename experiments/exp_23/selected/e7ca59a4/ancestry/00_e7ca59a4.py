from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Momentum (120-day): Persistent trend following to reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 2. Liquidity-Adjusted Price Pressure (LAPP): Capture institutional flow decay
    # Divergence from VWAP is normalized by 60-day turnover to dampen noisy price action
    price_pressure = (close / (vwap + 1e-6)) - 1.0
    lapp = price_pressure * RANK(val.rolling(60).mean())

    # 3. Macro-Regime Filter: Dual-source shocks (FX + Brent) for stability
    # Capture sensitivity to both domestic currency and commodity cycles
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    brent_ret = (brent / brent.shift(1)) - 1.0
    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
    regime_adj = 1.0 / (combined_vol + 1e-6)

    # 4. Composite Signal: Momentum balance vs Microstructure
    # Use momentum for trend and lapp for mean-reversion, scaled by macro-regime stability
    raw_signal = (momentum - 0.4 * lapp) * regime_adj

    # 5. Final Cross-Sectional Ranking
    # Z-score ensures stability across the cross-section
    return ZSCORE(raw_signal)