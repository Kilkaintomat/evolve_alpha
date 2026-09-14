from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, TS_STD, LOG, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; 250 bars captures longer-term regime structure
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use a 250-bar window for stochastic channel to capture broader trend context and reduce churn
    window = 250
    denom = TS_MAX(h, window) - TS_MIN(lo, window) + 1e-12
    stoch = (c - TS_MIN(lo, window)) / denom

    # Log-transform volume ratio for conviction and volatility-adjustment to dampen noise
    rel_vol = LOG(v / (TS_MEAN(v, window) + 1e-12) + 1.0)
    
    # Market neutralization: isolate idiosyncratic returns using a 250-bar rolling beta
    beta = REGBETA(ret, mkt, window)
    resid_ret = ret - beta.shift(1) * mkt
    
    # Scale residual returns by inverse volatility (30-bar) to prioritize stable alpha regimes
    vol_scaler = 1.0 / (TS_STD(ret, 30) + 1e-12)
    scaled_resid = resid_ret * vol_scaler

    # Combine stochastic signal with volume and scaled residual return
    # The multiplicative interaction captures volume-confirmed price momentum
    combined = (stoch * rel_vol) + scaled_resid

    # Apply EMA(10) to smooth the signal, targeting the short information horizon (ic_decay_horizon)
    smoothed = EMA(combined, 10)

    # Final cross-sectional ZSCORE ensures stable distribution for the 50-name portfolio
    return ZSCORE(smoothed)