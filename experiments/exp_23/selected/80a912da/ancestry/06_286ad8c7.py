from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Price pressure proxy using VWAP deviation
    # Measures the distance of price to VWAP, capturing short-term liquidity imbalances.
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Market Interaction: Sensitivity to prior market moves
    # Captures lead-lag effects relative to systematic noise.
    market_lag = mkt.shift(1)
    signal = vwap_spread * market_lag

    # 3. Volatility Normalization: Parkinson-range volatility
    # Scales the signal by intraday range volatility to dampen noise during erratic regimes.
    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
    parkinson_vol = (parkinson_var + 1e-9)**0.5
    scaled_signal = signal / parkinson_vol

    # 4. Idiosyncratic Alpha Extraction: Horizon-matched Residualization
    # Using a 60-bar REGBETA window to remove beta exposure, ensuring the factor captures
    # idiosyncratic alpha that adapts faster to regime shifts than a 252-bar window.
    beta = REGBETA(ret, mkt, 60)
    resid_signal = scaled_signal - beta.shift(1) * mkt

    # 5. Adaptive Smoothing: 30-bar EMA
    # Reduced from 60 to 30 to improve responsiveness and reduce rank persistence;
    # this targets better alignment with recent price action.
    smoothed = EMA(resid_signal, 30)

    # 6. Final Ranking: Cross-sectional ZSCORE
    # Ensures uniform exposure across the universe, providing stability for the book.
    return ZSCORE(smoothed)