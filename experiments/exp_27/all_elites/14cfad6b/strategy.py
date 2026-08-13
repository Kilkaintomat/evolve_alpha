from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core panels for microstructure indicators
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate Parkinson volatility proxy as a microstructure range metric (H/L spread)
    # This captures volatility more robustly than standard return stdev
    range_vol = (high / low - 1.0).rolling(20, min_periods=10).mean()
    
    # Ratio of turnover to range volatility captures liquidity-sensitive price moves
    # High turnover relative to range often indicates institutional absorption
    raw_signal = turnover / (range_vol + 1e-6)
    
    # Cross-sectional ranking to standardize and remove outliers
    ranked_signal = RANK(raw_signal)
    
    # Residualize against the market to ensure the signal is beta-neutral
    # This aligns the factor with the beta-neutral book construction requirements
    beta = REGBETA(ranked_signal, mkt_ret, 252)
    residual_signal = ranked_signal - (beta.shift(1) * mkt_ret)
    
    # Final cross-sectional normalization ensures balanced long-short bets
    return ZSCORE(residual_signal)