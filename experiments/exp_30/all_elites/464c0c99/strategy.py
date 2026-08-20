from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure and liquidity metrics
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Corwin-Schultz microstructure volatility proxy (log of high/low ratio squared)
    # Captures intraday range volatility which often precedes reversals
    spread_proxy = (LOG(high / low)) ** 2
    
    # Liquidity-adjustment factor: current volume relative to 60-bar median turnover
    # Identifies regimes where volatility might be driven by liquidity shocks
    turnover_median = TS_MEAN(vol, 60)
    liquidity_ratio = vol / (turnover_median + 1e-9)
    
    # Interaction: scale spread proxy by liquidity to isolate liquidity-driven volatility
    # Negative sign bets against high-volatility/low-liquidity reversals (mean reversion)
    raw_factor = -1.0 * spread_proxy * liquidity_ratio
    
    # Use DECAYLINEAR(60) to increase signal persistence and significantly reduce churn
    # This combats the high turnover regularizer penalty observed in Parent 1
    smoothed_factor = DECAYLINEAR(raw_factor, 60)
    
    # Cross-sectional normalization to ensure the ranking is stable and robust
    # ZSCORE forces a standard distribution, improving tail separation for the long-only book
    return ZSCORE(smoothed_factor)