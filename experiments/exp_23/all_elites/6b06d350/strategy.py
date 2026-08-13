from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread Proxy (smoothed to reduce noise)
    # Measures intraday bid-ask spread to capture liquidity risk premium
    spread = np.log(high / (low + 1e-6))
    liq_spread = DECAYLINEAR(spread, 180)

    # 2. Volume-Price Interplay: VWAP-Close divergence
    # Captures intraday reversal behavior; smoother window to reduce turnover
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = -ZSCORE(vwap_div)

    # 3. Overnight Gap Reversal mechanism (new inclusion)
    # Captures mean-reversion of overnight price jumps, increasing signal diversity
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    gap_signal = -ZSCORE(gap)

    # 4. Liquidity Shock Component
    # Ratio of short-term (5-day) to long-term (60-day) turnover to identify sudden drains
    short_vol = val.rolling(5).mean()
    long_vol = val.rolling(60).mean()
    liq_shock = short_vol / (long_vol + 1e-6)

    # 5. Composite Alpha Construction (using additive weighting)
    # Replaced multiplicative product with additive weights to reduce signal volatility
    # Adjusted by liquidity persistence (252-day decay) to favor high-conviction names
    turnover_adj = DECAYLINEAR(val / val.rolling(60).median(), 252)
    
    # Weight factors to balance microstructure edge with gap-reversion
    raw_signal = 0.4 * vwap_signal + 0.3 * RANK(-liq_spread) + 0.3 * gap_signal
    
    # Final filter: Scale by liquidity persistence and shock intensity
    final_signal = raw_signal * RANK(turnover_adj) * RANK(liq_shock)

    # 6. Final Ranking
    # Ensures the factor remains stable for the long-only book simulator by normalizing cross-section
    return RANK(final_signal)