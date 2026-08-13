from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives from panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Parkinson Range Volatility (High/Low) to proxy path efficiency
    # Use a divergence between short and medium windows to detect sudden microstructure stress
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_div = EMA(park, 5) - EMA(park, 60)

    # 2. Amihud Liquidity Factor: Conditioning factor for volume-based signals
    amihud = ret.abs() / val
    amihud_norm = ZSCORE(amihud - TS_MEAN(amihud, 60))

    # 3. Overnight Sentiment: Filtered by relative trading intensity
    # Only trust gaps that occur with above-average volume participation
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    # Use liquidity condition to dampen sentiment in 'junk' regimes
    overnight_sentiment = RANK(gap) * RANK(rel_vol) * (1.0 / (1.0 + amihud_norm.clip(0, 1)))

    # 4. Liquidity Pressure: Price vs VWAP as an indicator of order-book imbalance
    vwap = panel['vwap'].unstack('secid')
    liq_dev = (c / vwap.replace(0, np.nan)) - 1.0

    # 5. Composite signal creation: Combine structural microstructure indicators
    # ZSCORE normalization ensures components are comparable before additive blend
    raw_signal = ZSCORE(-0.8 * vol_div) + ZSCORE(overnight_sentiment) + ZSCORE(-0.5 * liq_dev)
    
    # Normalize by volatility to maintain cross-sectional consistency
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 6. Smoothing with increased window (21d) to suppress high-frequency noise and reduce turnover
    # This balances the need for alpha decay responsiveness with the need for stable ranking
    smoothed_signal = DECAYLINEAR(scaled_signal, 21)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_signal)