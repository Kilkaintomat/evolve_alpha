from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for slow, persistent institutional conviction
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap: Capture session information imbalance, smoothed to reduce noise
    overnight_gap = EMA((open_p / close.shift(1)) - 1.0, 20)

    # 3. Dynamic Macro-Regime Filter: Measure stock beta to USDRUB and modulate by macro trend
    # This targets names that react specifically to FX shocks rather than relying on a global gate
    beta_usdrub = REGBETA(ret, usdrub.pct_change(1), 60)
    usdrub_trend = usdrub.diff(60).rolling(60).mean()
    macro_gate = beta_usdrub * np.sign(usdrub_trend)

    # 4. Liquidity Gate: Use Amihud (abs(ret)/value) to filter microstructure-challenged names
    # This is more precise than Parkinson range for capturing liquidity-driven alpha persistence
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 5. Signal Synthesis: Localized ZSCORE using 20-day rolling window for volatility adaptation
    # Applying local normalization improves robustness to regime shifts (Martin_recency)
    def rolling_zscore(x, window=20):
        return (x - x.rolling(window).mean()) / (x.rolling(window).std() + 1e-9)

    raw_signal = (0.5 * rolling_zscore(trend) + 0.3 * rolling_zscore(overnight_gap) + 0.2 * macro_gate) * liq_penalty

    # 6. Rank output for beta-neutral execution book execution stability
    return RANK(raw_signal)