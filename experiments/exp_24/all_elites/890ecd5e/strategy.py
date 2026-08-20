from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy
    # Measures structural volatility, higher spread indicates lower liquidity
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 2. Abnormal Volume: Volume relative to 60-day average
    # Targets liquidity-constrained reversals, high volume + high spread = imbalance
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)

    # 3. Macro Regime: 252-day EMA-based market trend
    # Filters signal by long-term market structural cycles to reduce noise
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.sign(mkt_ema_fast - mkt_ema_slow)

    # 4. Constructing raw alpha signal
    # Interaction of liquidity spread and abnormal volume, signed by market regime
    raw_signal = -1.0 * (RANK(cs_spread) * RANK(abnormal_vol)) * regime_filter

    # 5. Volatility Normalization: Parkinson range instead of standard deviation
    # Parkinson range is a more robust estimator for volatility-induced signal noise
    parkinson_vol = (np.log(high / (low + 1e-9)) ** 2).rolling(20).mean() ** 0.5
    vol_norm = raw_signal / (parkinson_vol + 1e-9)

    # 6. Smoothing: Increase smoothing to 60 days to stabilize turnover
    # Higher smoothing is required to maintain rank autocorrelation > 0.9
    final_alpha = DECAYLINEAR(vol_norm, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)