from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Residualized Return for beta-neutral alignment
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: Multi-window correlation
    # Captured as a weighted combination to balance structural trends and noise
    flow_short = CORR(resid_ret, val, 60)
    flow_long = CORR(resid_ret, val, 120)
    flow = flow_short + 0.5 * flow_long
    
    # 3. Macro-Regime Filter: Sign of USDRUB trend (60-bar)
    # Improves the signal consistency in different FX regimes
    usdrub_trend = np.sign(usdrub - usdrub.shift(60))
    
    # 4. Microstructure: Gap vs Drift decomposition
    # Distinct alpha sources managed additively to reduce non-linear sensitivity
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    noise_decomp = ZSCORE(overnight_gap) + ZSCORE(intraday_drift)
    
    # 5. Liquidity Shock Signal: Amihud-style proxy
    # ZSCORE ensures shocks are relative to current universe liquidity
    amihud = val / (ret.abs() + 1e-9)
    liquidity_shock = ZSCORE(amihud.rolling(20).mean())
    
    # 6. Composite Alpha Mechanism: Additive interaction modulated by macro trend
    # Additive structure prevents extreme outlier concentration common in multiplicative models
    raw_signal = (flow + noise_decomp + liquidity_shock) * usdrub_trend
    
    # 7. Temporal Smoothing: 40-bar EMA to improve decay horizon
    # Optimized to balance ic_decay_horizon_raw with turnover regularizer penalty
    smoothed = EMA(raw_signal, 40)
    
    # 8. Final Cross-Sectional Ranking
    # Output ranking enforces cross-sectional consistency for the beta-neutral book
    return ZSCORE(RANK(smoothed))