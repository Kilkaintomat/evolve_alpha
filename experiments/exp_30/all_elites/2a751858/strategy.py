from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Isolate idiosyncratic returns using 250-bar beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Capture microstructure pressure using VWAP divergence, normalized by relative volume
    # Cross-sectional ZSCORE ensures no single name dominates the pressure signal
    vol_norm = vol / vol.rolling(60).median()
    pressure = ZSCORE(((c / v) - 1) * vol_norm)

    # Intraday liquidity exhaustion: last-hour volume surge proxy
    # High relative volume often precedes exhaustion of liquidity
    liq_surge = ZSCORE(vol / vol.rolling(20).mean())

    # Overnight gap reversal signal
    gap = ZSCORE((o / SHIFT(c, 1)) - 1)

    # Combine idiosyncratic and microstructure signals, each normalized cross-sectionally
    # The negative sign on residual return targets mean-reversion of idiosyncratic noise
    raw_alpha = -res_ret - gap + pressure - 0.5 * liq_surge

    # Volatility normalization: Parkinson vol Z-scored cross-sectionally 
    # prevents high-volatility assets from inflating the signal denominator
    parkinson_vol = ZSCORE((h / (l + 1e-9)).rolling(60).median())
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)

    # Reduced decay window (60) to improve signal recency and responsiveness
    # while maintaining enough smoothing to manage turnover costs
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)

    # Final cross-sectional ranking
    return ZSCORE(smoothed_alpha)