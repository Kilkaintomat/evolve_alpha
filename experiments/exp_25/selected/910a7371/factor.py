from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson range volatility: captures intraday microstructure spread
    # This replaces momentum with a measure of liquidity-driven volatility friction
    range_vol = (high - low) / (close + 1e-9)
    
    # Isolate idiosyncratic liquidity-beta using a 60-bar rolling residualization
    # This removes market influence, focusing on stock-specific alpha
    beta_vol = REGBETA(range_vol, mkt_ret, 60)
    resid_vol = range_vol - beta_vol.shift(1) * mkt_ret

    # Interact the residual liquidity risk with raw turnover conviction
    # Liquid stocks with high residual range-spreads are targeted for mean-reversion
    raw_signal = resid_vol * RANK(turnover)

    # Apply DECAYLINEAR to smooth the signal and optimize turnover against costs
    # A 30-bar window balances signal responsiveness with the 10x turnover goal
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # Rank and ZSCORE for cross-sectional alignment in the long-only book
    # This maintains a rank-invariant signal distribution
    return RANK(ZSCORE(smoothed_signal))