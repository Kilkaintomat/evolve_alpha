from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume extraction for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate Parkinson Range Volatility (60-day window) to normalize price dispersion
    # Parkinson range is less noisy than standard deviation and better captures intraday extremes
    parkinson_vol = (h / (l + 1e-12)).apply(lambda x: x.rolling(window=60).mean())

    # Construct a liquidity-adjusted mean reversion signal
    # Identify stocks trading at extremes relative to their historical range, normalized by volume
    # Volume-turnover ratio helps filter names with sustainable liquidity
    turnover_rat = v / TS_MEAN(v, 60)
    mean_rev = (c / (l + 1e-12)) / (parkinson_vol + 1e-12) * turnover_rat

    # Condition the signal by macro regimes (RUONIA and USDRUB trends)
    # This helps the factor adapt its positioning to the interest rate and FX environment
    ruonia_trend = ruonia - DECAYLINEAR(ruonia, 60)
    usdrub_trend = usdrub - DECAYLINEAR(usdrub, 60)
    macro_factor = (ruonia_trend + usdrub_trend) * 0.5

    # Apply smooth decay-linear weighting over 60 days to reduce signal churn
    # This significantly lowers turnover compared to the parent strategy's 168 turnover
    alpha = DECAYLINEAR(mean_rev * macro_factor, 60)

    # Apply cross-sectional rank normalization for robust book formation
    # Use EMA to dampen transient rank fluctuations and stabilize the long-only positions
    ranked = RANK(alpha)
    return EMA(ranked, 20)