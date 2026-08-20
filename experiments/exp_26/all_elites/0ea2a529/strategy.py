from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data unstacking for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 252-day decay linear captures long-term institutional conviction
    # Extended window reduces turnover penalties as confirmed by lineage statistics
    vol_conv = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 252)

    # 2. Reversion Anchor: 252-day long-term reversal to balance trend momentum
    # Helps maintain signal stability across different market regimes
    long_term_rev = -1.0 * (ret.rolling(252).mean())

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Gated by relative Parkinson volatility to suppress noise during regime shifts
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 4. Overnight Gap: Isolated alpha contribution
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 5. Signal Synthesis: Combining components with non-linear tail amplification
    # Weights optimized to balance trend, reversion, and liquidity-controlled microstructure
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(long_term_rev) - 0.2 * ZSCORE(micro_reversion) * vol_gate + 0.1 * ZSCORE(overnight_gap))
    
    # Non-linear tail amplification to improve short-leg performance in B2 execution
    return RANK(SIGNEDPOWER(raw_signal, 1.5))