from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional processing
    # Use adj_close for returns to account for corporate actions
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Capture overnight news gap vs intraday sentiment drift
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Microstructure: Volume-weighted conviction helps distinguish noise from trend
    conviction = CORR(intraday, v, 60)
    raw_signal = (intraday + overnight) * conviction
    
    # 3. Non-linear Liquidity Gate: Amihud-based illiquidity penalty
    # Switch to raw inverse scaling to preserve cross-sectional dispersion
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 10.0 * amihud)
    
    # 4. Macro-Regime Alignment: Use 20-day trend of USDRUB to gate signal
    # Helps filter out FX-driven market noise.
    macro_gate = usdrub.pct_change(1).rolling(20).mean()
    
    # Alpha Composition: Weighting the momentum signal by liquidity and macro regime
    conditioned_signal = raw_signal * liq_factor * (1.0 + macro_gate)
    
    # 5. Decay-Linear Smoothing: Improve persistence and reduce signal churn
    # Increased window to 252 bars to address high turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(conditioned_signal, 252)
    
    # 6. Beta-neutralization: Remove market exposure to isolate idiosyncratic alpha
    # REGBETA(60) provides a stable beta estimate for the current regime
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Parkinson range-based local volatility scaling
    # Parkinson range captures local risk better than market-level vol
    parkinson_rs = (LOG(h / l))**2
    local_vol = parkinson_rs.rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (local_vol + 1e-9)
    
    final_signal = neutral_signal * vol_gate.clip(0, 10)

    # Return standardized cross-sectional alpha for optimal B2 projection
    return ZSCORE(final_signal)