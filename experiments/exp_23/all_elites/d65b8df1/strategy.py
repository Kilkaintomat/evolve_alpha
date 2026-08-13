from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-Residualization: Isolate idiosyncratic return from market exposure
    # Using 252-day window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Microstructure component: price vs VWAP deviation
    # Captures liquidity exhaustion relative to the daily average price
    pressure = c / vwap - 1.0
    
    # 3. Weight signal by conviction: relative volume (today vs 60-day average)
    # Normalizing by ADV ensures signal reflects abnormal trading activity
    adv60 = TS_MEAN(vol, 60)
    conviction = vol / (adv60 + 1e-9)
    
    # 4. Integrate residual return with microstructure pressure
    # Multiplicative interaction to filter microstructure signals by return quality
    raw_signal = (pressure * conviction) + (resid_ret * 0.1)
    
    # 5. Apply DECAYLINEAR(90) to significantly boost signal persistence
    # This stabilizes the rank_autocorr and reduces excessive trading turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # 6. Macro-conditioned tilt: Use USDRUB 20-day trend to sign the alpha
    # This aligns the microstructure anomaly with the current FX regime
    macro_trend = SIGN(DELTA(usdrub, 20))
    
    # 7. Final combined signal with macro-regime filtering
    final_signal = smoothed_signal * macro_trend
    
    # 8. Normalize across the cross-section to stabilize weights for the long-only book
    return ZSCORE(final_signal)