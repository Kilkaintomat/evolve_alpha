from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to construct liquidity-based signals
    # Using adj_close for return calculations and turnover for liquidity
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid').abs()
    turnover = panel['turnover'].unstack('secid')

    # 1. Compute the Amihud Illiquidity Ratio (rolling 126-day mean)
    # Amihud ratio = |Return| / Turnover. This measures the price impact of trading volume.
    # A higher ratio indicates lower liquidity and higher potential risk premium.
    amihud = ret / (turnover + 1e-9)
    amihud_smoothed = amihud.rolling(126, min_periods=60).mean()

    # 2. Add volume-price divergence using 60-bar decay
    # This captures long-term structural trends in trading activity relative to volatility.
    # DECAYLINEAR ensures the signal is smoothed and persists longer, reducing churn.
    vol_signal = DECAYLINEAR(turnover, 60)

    # 3. Combine liquidity anomaly with smoothed volume trends
    # Use SIGNEDPOWER to robustly scale the signal without amplifying extreme outliers.
    # This interaction prioritizes illiquid stocks with consistent volume-trend patterns.
    raw_alpha = SIGNEDPOWER(amihud_smoothed, 0.5) * SIGNEDPOWER(vol_signal, 0.5)

    # 4. Final cross-sectional ranking
    # Ranking ensures a neutral distribution and stable turnover profile across the cross-section.
    return RANK(raw_alpha)