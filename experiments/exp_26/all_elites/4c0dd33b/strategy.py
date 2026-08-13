from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, LOG, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Decomposition: Overnight gap and intraday drift
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Lead-lag: Correlation of stock return with lagged market return
    # Captures asymmetric response to market-wide information
    mkt_lag = mkt.shift(1)
    lead_lag = CORR(ret, mkt_lag, 20)
    
    # 3. Microstructure: Volume conviction and non-linear Amihud liquidity
    conviction = CORR(intraday, v, 60)
    # Direct non-linear scaling of Amihud to preserve signal intensity
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + amihud.clip(0, 10))
    
    # 4. Signal Synthesis
    raw_signal = (intraday - overnight + lead_lag) * conviction * liq_factor
    
    # 5. Macro-Regime Gate: Filter based on 20d FX trend
    # Avoids signals when FX volatility is extreme
    fx_trend = usdrub.pct_change(1).rolling(20).mean()
    fx_gate = 1.0 - TS_RANK(fx_trend.abs(), 60)
    
    # 6. Persistence Smoothing and Beta-Neutralization
    # Extended lookback on DECAYLINEAR to improve persistence
    smoothed_signal = DECAYLINEAR(raw_signal * fx_gate, 252)
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Local Volatility Control
    # Parkinson range for idiosyncratic risk-weighting
    parkinson = (LOG(h / l))**2
    local_vol = parkinson.rolling(20).mean().pow(0.5)
    final_signal = neutral_signal / (local_vol + 1e-6)

    # Final cross-sectional normalization for stable B2 projection
    return ZSCORE(final_signal)