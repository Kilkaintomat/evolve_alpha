from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Captured as a return shift to isolate pre-market alpha
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Microstructure friction estimation using Corwin-Schultz proxy
    # Short 5-day window for reactivity to liquidity stress
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(5).mean()

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Use 60-day range-based volatility to dampen noise in trending assets
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    # Use 20-day turnover ratio to identify institutional momentum entry
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Adaptive Regime Filter: Fast 10-day mask to filter market turbulence
    # tanh transforms the Z-score to a [-1, 1] range representing market conviction
    mkt_vol = TS_STD(mkt_ret, 10) + 1e-9
    mkt_z = (mkt_ret.rolling(10).mean() / mkt_vol).clip(-2, 2)
    regime_mask = np.tanh(mkt_z)

    # 6. Signal Synthesis: Increased decay to 250 bars to minimize turnover costs
    raw_signal = (0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap)
    smoothed_signal = DECAYLINEAR(raw_signal, 250) * regime_mask
    
    # 7. Volatility adjustment: Final cross-sectional normalization
    # Helps ensure the long-only book holds the most stable top-ranked names
    return RANK(smoothed_signal)