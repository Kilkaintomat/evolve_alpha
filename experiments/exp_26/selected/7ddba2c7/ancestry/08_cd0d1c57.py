from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for institutional persistence
    # Using DECAYLINEAR to emphasize recent but stable conviction
    vol_conv = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 252)

    # 2. Reversal Component: 252-day return reversal for momentum counter-balance
    # Helps capture mean reversion after long-term momentum exhaustion
    reversal = -1.0 * (ret.rolling(252).mean())

    # 3. Overnight Gap: Capturing alpha not present in daily closing returns
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 4. Microstructure Filter: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Volatility-Liquidity Gate: Dynamic adjustment
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 6. Signal Synthesis: Combining momentum, reversal, and gap factors
    # Volatility-adjusted scaling instead of static power transform
    raw_signal = (0.5 * ZSCORE(trend) + 0.2 * ZSCORE(reversal) - 0.2 * ZSCORE(micro_reversion) + 0.1 * ZSCORE(overnight_gap)) * vol_liq_gate
    
    # Scale by inverse realized volatility to dampen unstable regimes
    raw_signal = raw_signal / (1.0 + parkinson)

    # 7. Final Ranking
    return RANK(raw_signal)