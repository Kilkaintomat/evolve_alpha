from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Signal: Beta-neutral residual returns using 250-day window
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_ret = ret - beta.shift(1) * mkt_ret

    # 2. Volume-Conditioned Flow: Amihud-style impact proxy
    flow_signal = neutral_ret / (v + 1e-9)

    # 3. Parkinson Range Volatility: More robust risk scaling for intraday range
    # (h-l)^2 provides a better estimate of intraday price friction than closing volatility
    parkinson_vol = ((h - l)**2).rolling(20).mean() + 1e-9
    scaled_signal = flow_signal / parkinson_vol

    # 4. Macro-Regime Filter: USDRUB trend normalization to reduce sensitivity in stressed regimes
    # Helps stabilize Martin_recency by dampening signals during FX-driven shocks
    usd_delta = (usdrub - usdrub.shift(20)) / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta.abs())
    filtered_signal = scaled_signal * regime_filter

    # 5. Smoothing: 80-day DecayLinear window to minimize turnover impact
    # Longer horizon drastically reduces trade churn vs previous 45-day setting
    smoothed = DECAYLINEAR(filtered_signal, 80)

    # Final cross-sectional ranking for long-only book construction
    return RANK(smoothed)