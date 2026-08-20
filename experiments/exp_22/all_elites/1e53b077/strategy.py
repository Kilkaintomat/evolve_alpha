from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core inputs for microstructure and price-volume
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity friction, which often predicts mean-reversion
    spread = (np.log(h / lo))**2
    spread_ma = EMA(spread, 10)
    
    # Liquidity pressure: volume normalized by recent mean growth
    # Identifying surges in demand/supply relative to 20-day trend
    v_norm = v / (TS_MEAN(v, 20) + 1e-6)
    vol_growth = DELTA(LOG(v_norm), 2)
    
    # Price momentum: intraday return pressure
    price_press = (c - panel['open'].unstack('secid')) / panel['open'].unstack('secid')
    
    # Combine microstructure friction with volume surges and price moves
    # Using RANK to cross-sectionally normalize and reduce outlier impact
    # We flip the correlation to play the mean-reversion anomaly observed in high-spread/high-vol regimes
    raw_signal = -1.0 * TS_CORR(RANK(spread_ma), RANK(vol_growth * price_press), 10)
    
    # DECAYLINEAR smoothing with an increased window (15) to reduce excessive turnover
    # observed in the parent with 5-bar decay, balancing signal reactivity with cost efficiency
    return DECAYLINEAR(raw_signal, 15)