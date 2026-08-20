from __future__ import annotations
import pandas as pd
from helper import IMAX, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from unstacked panel
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Factor component 1: Price recency of 20-day high to increase signal decay horizon
    price_recency = IMAX(h, 20) / 20

    # Factor component 2: Microstructure pressure (Close vs VWAP deviation)
    # Weighting by relative turnover (volume/adv60) to distinguish high-conviction moves
    adv60 = TS_MEAN(vol, 60)
    rel_vol = vol / (adv60 + 1e-9)
    pressure = (c / vwap - 1.0) * rel_vol

    # Combine components and apply volatility risk-adjuster to penalize unstable stocks
    vol_damp = TS_STD(ret, 20) + 1e-6
    raw_signal = (price_recency - pressure) / vol_damp

    # Apply macro-regime conditioning: multiply by USDRUB trend to handle regime flips
    # This forces the factor to correlate with prevailing macro-environment strength
    usd_trend = (usd - usd.shift(20)) / (usd.shift(20).abs() + 1e-6)
    raw_signal = raw_signal * usd_trend

    # Apply DECAYLINEAR to stabilize ranking and reduce annual signal turnover
    # This balances responsiveness with the need to keep turnover costs low
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Normalize across the cross-section to stabilize weights for the 10-stock long-only book
    return ZSCORE(smoothed_signal)