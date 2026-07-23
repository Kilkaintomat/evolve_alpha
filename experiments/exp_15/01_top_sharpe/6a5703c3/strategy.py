from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic path-quality calculation
    # Use residualized returns to isolate stock-specific behavior and measure trend consistency (R^2)
    beta = REGBETA(ret, mkt_ret, 30) # Shorten beta window to 30 for higher responsiveness
    resid_ret = ret - beta.shift(1) * mkt_ret
    cum_resid = resid_ret.cumsum()
    # RSQUARE_T identifies smooth, quality trends, replacing volatile microstructure features
    trend_quality = RSQUARE_T(cum_resid, 60)

    # 2. Refined macro-regime conditioning
    # Z-scored trend intensity provides a continuous bias for the signal
    macro_trend = ZSCORE(usdrub.rolling(20).mean().diff(5))

    # 3. Liquidity control
    # Use turnover normalization to dampen the impact of illiquid, noisy names
    liq_scalar = ZSCORE(tr.rolling(60).mean())

    # 4. Signal integration and stabilization
    # Combining trend consistency with macro-regime and liquidity controls
    raw_signal = trend_quality * macro_trend * (1.0 - liq_scalar.clip(0, 1))
    
    # Apply heavy smoothing to enforce structural persistence and lower turnover
    # 250-day window is the target for slow, survivor-style rank autocorrelation
    smoothed_signal = DECAYLINEAR(raw_signal.fillna(0), 250)

    # Return final ranking as the alpha factor
    return RANK(smoothed_signal)