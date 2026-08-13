from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for analysis, focusing on price, volume, and intraday dispersion
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    prev_close = close.shift(1)

    # Microstructure: Measure price vs vwap displacement
    # Using RANK to normalize cross-sectionally, avoiding ZSCORE sensitivity to volume spikes
    vwap_dev = RANK(close - vwap)

    # Liquidity pressure: Abnormal volume normalized to handle scale
    # Use RANK on the volume-to-average ratio to handle outlier days in liquidity
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = RANK(vol / (avg_vol + 1e-9))

    # Overnight gap: Institutional information leakage (Gap/Close)
    # Normalizing with RANK to keep impact predictable within the cross-sectional rank
    gap = RANK((open_p - prev_close) / (prev_close + 1e-9))

    # Combine signals: Microstructure divergence, liquidity pressure, and overnight gaps
    # The components are combined to express a view of momentum and relative value
    # The sign of abnormal_vol is negative as high volume often coincides with liquidity depletion
    raw_signal = vwap_dev - abnormal_vol + gap
    
    # Increase EMA window to 60 days to reduce turnover and stabilize the factor ranking
    # This balances the need for reaction with the requirement to lower turnover costs
    factor = EMA(raw_signal, 60)

    # Final cross-sectional ranking to produce the alpha signal
    return RANK(factor)