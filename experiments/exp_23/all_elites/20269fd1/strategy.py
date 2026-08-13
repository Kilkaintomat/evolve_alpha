from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack the panel into wide format for cross-sectional operations.
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum (Stable Alpha Core)
    # Use residual returns to ensure market neutrality and persistence.
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 2. Volume-Price Conviction (New Mechanism)
    # Correlation between absolute returns and volume over a 20-bar window detects institutional flow.
    vol_price_corr = CORR(ret.abs(), vol, 20)

    # 3. Liquidity Adjustment
    # Normalize by turnover to prevent trading illiquid assets which drive signal noise.
    avg_val = TS_MEAN(val, 60)
    liq_factor = RANK(avg_val)

    # 4. Adaptive Regime Scaling
    # Use FX changes to dampen the signal when macro uncertainty is high.
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_vol = fx_ret.abs().rolling(60).mean()
    # Sigmoid-like dampening: scale by inverse volatility with a floor to avoid extremes.
    regime_adj = 1.0 / (1.0 + 10.0 * fx_vol)

    # 5. Composite Signal Assembly
    # Combine momentum with Conviction signal, scaled by liquidity and macro stability.
    # Using a 0.5/0.5 blend to balance momentum trend following and conviction flow signals.
    raw_signal = (0.5 * momentum + 0.5 * vol_price_corr) * liq_factor * regime_adj

    # 6. Final normalization
    # Cross-sectional ZSCORE to ensure ranking stability across the liquid universe.
    return ZSCORE(raw_signal)