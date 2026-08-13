from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro-Regime Indicator (Tanh normalization for stability)
    # Captured as a target scaling factor instead of binary addition
    usd_delta = usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9)
    oil_delta = brent.diff(126) / (brent.rolling(126).std() + 1e-9)
    macro_regime = np.tanh(usd_delta + oil_delta)

    # 2. Responsive Beta-neutral momentum
    # Shortened window to 63 days for better signal decay alignment
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Used to penalize fragmentation; positive ranking implies friction-reversal
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Institutional Accumulation: Volume trends
    vol_trend = RANK(vol / TS_MEAN(vol, 126))

    # 5. Composite signal construction with macro multiplicative mask
    # Multiplicative regime adjustment reduces signal noise compared to addition
    raw_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + 0.2 * macro_regime)

    # 6. Final signal smoothing with DECAYLINEAR for turnover reduction
    # Balances signal responsiveness with rank stability
    return RANK(DECAYLINEAR(raw_signal, 20))