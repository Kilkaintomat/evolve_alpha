from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: Institutional flow captured via volume-weighted returns
    # Using EMA (60d) instead of rolling to reduce signal churn and sensitivity to window spikes
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_norm, 60)

    # 2. Reversion Anchor: Reduced weight to prevent signal competition with trend momentum
    # Helps maintain long-term stability without conflicting with the primary trend signal
    long_term_rev = -1.0 * ret.rolling(252).mean()

    # 3. Microstructure Filter: Parkinson volatility-gated close-to-open gap
    # Parkinson range volatility acts as an adaptive gate for regime-dependent intraday moves
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 4. Liquidity-Risk Filter: Amihud illiquidity proxy
    # Identifies names with high transaction friction; lower illiquidity names are preferred
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liquidity_gate = 1.0 / (1.0 + RANK(amihud))

    # 5. Signal Synthesis: Combining components with reduced reversal weight
    # Weights optimized to balance trend momentum, controlled microstructure, and liquidity
    raw_signal = (0.7 * ZSCORE(trend) + 0.1 * ZSCORE(long_term_rev) - 0.2 * ZSCORE(overnight_gap) * vol_gate) * liquidity_gate
    
    # 6. Non-linear tail amplification to improve short-leg performance in B2 execution
    # Exponent 1.5 helps differentiate the signal distribution
    return RANK(SIGNEDPOWER(raw_signal, 1.5))