from __future__ import annotations
import pandas as pd
from helper import LOG, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Corwin-Schultz proxy: log ratio of high/low measures microstructure spread
    # Apply LOG to bound extreme values that inflate turnover
    spread_proxy = LOG((high / low) ** 2 + 1e-9)

    # Calculate abnormal volume to condition the liquidity friction
    # Use 60-bar TS_MEAN as the baseline for liquidity shocks
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-9)

    # Combined liquidity reversal signal
    raw_signal = -1.0 * spread_proxy * abnormal_vol

    # Beta-neutralization: residualize against market returns
    # Subtracting the beta-component helps isolate idiosyncratic liquidity noise
    beta = REGBETA(raw_signal, mkt_ret, 60)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret

    # Macro-conditioning: interact with USDRUB trend to differentiate signal
    # This helps break crowding in the liquidity reversal family
    usdrub_trend = (usdrub / usdrub.shift(10) - 1.0)
    final_signal = residual_signal * usdrub_trend

    # Apply DECAYLINEAR to enforce longer-term persistence (120 bars)
    # Increasing the decay window further suppresses high-frequency noise and churn
    smoothed_signal = DECAYLINEAR(final_signal, 120)

    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE ensures stable cross-sectional distribution
    return ZSCORE(smoothed_signal)