from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for volume-price interplay
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate microstructure indicator: deviation of price from volume-weighted average
    # This captures short-term price pressure relative to liquidity flow
    price_pressure = (close / vwap) - 1

    # Use rank-based abnormal volume to emphasize institutional participation
    abnormal_vol = RANK(vol) / RANK(vol.rolling(20).mean())

    # Combine as a price-volume interplay signal
    raw_signal = price_pressure * abnormal_vol

    # Residualize against market returns to isolate idiosyncratic alpha
    # Beta estimated on 252 bars as per standard market-neutral requirements
    beta = REGBETA(raw_signal, mkt, 252)
    residual_signal = raw_signal - (beta * mkt)

    # Normalize across the cross-section to maintain stable rank dynamics
    norm_signal = ZSCORE(residual_signal)

    # Apply light EMA smoothing to improve signal robustness without excessive persistence
    # 10-bar span chosen to be more responsive than the previous 20-bar volatility clone
    return EMA(norm_signal, 10)