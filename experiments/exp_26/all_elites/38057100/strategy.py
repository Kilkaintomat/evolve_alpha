from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 120-day decay to capture institutional conviction with low churn
    # Using volume-weighted returns improves signal persistence
    vol_conv = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 120)

    # 2. Overnight Gap: Captures distinct alpha not present in daily closing returns
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Provides a mean-reverting anchor to momentum signals
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Volatility-Liquidity Gate: Non-linear penalty for high-vol/low-liq regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 5. Signal Synthesis: Combining components with non-linear tail amplification
    # The SIGNEDPOWER transform amplifies the signal tails to improve short-leg performance
    raw_signal = (0.6 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) + 0.1 * ZSCORE(overnight_gap)) * vol_liq_gate
    raw_signal = SIGNEDPOWER(raw_signal, 1.5)

    # 6. Final Ranking
    return RANK(raw_signal)