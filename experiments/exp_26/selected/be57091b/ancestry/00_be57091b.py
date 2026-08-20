from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, EMA, SHIFT, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Use 252-day reg for robust beta stripping
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Cross-sectional Lead-Lag (Mechanism: Microstructure Friction)
    # Correlate stock return with the lagged market return to capture lead-lag effects
    # We use a 20-day window to maintain responsiveness
    mkt_lag = SHIFT(mkt_ret, 1)
    lead_lag = (res_ret.rolling(20).corr(mkt_lag))
    
    # 3. Macro Regime Filter (Continuous)
    # Use FX trend to modulate signal amplitude
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    regime = np.tanh(fx_trend * 5)

    # 4. Liquidity-weighted conviction (Value based)
    # Use rolling median of value to establish a robust turnover baseline
    rel_value = value / (value.rolling(60).median() + 1e-9)

    # 5. Volatility Scaling
    # Dampen signal weights proportional to idiosyncratic volatility
    vol_scale = 1.0 / (TS_STD(res_ret, 20) + 1e-9)

    # 6. Combined Alpha Mechanism
    # Merge momentum, lead-lag, and macro-conditioning
    # Scaled by liquidity and inverse volatility for risk-adjusted performance
    raw_signal = (res_ret.rolling(20).mean() + 0.3 * lead_lag) * regime * ZSCORE(rel_value) * ZSCORE(vol_scale)

    # 7. Smoothing and Final Ranking
    # EMA span reduced to 20 to improve decay horizon and speed
    smoothed = EMA(raw_signal, span=20)
    return RANK(smoothed)