from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked data for cross-sectional calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Microstructure pressure: divergence from vwap
    pressure = (close / vwap) - 1.0
    
    # Residualize pressure to neutralize market beta influence
    # Using a 250-bar lookback for robust beta estimation
    beta_pressure = REGBETA(pressure, mkt_ret, 250)
    resid_pressure = pressure - beta_pressure.shift(1) * mkt_ret

    # Liquidity proxy: normalized turnover to measure shock interest
    # ZSCORE ensures comparability across the cross-section
    avg_turnover = turnover.rolling(60).mean()
    liquidity = ZSCORE(turnover / (avg_turnover + 1e-9))

    # Interact residual pressure with liquidity to capture idiosyncratic exhausted momentum
    # This interaction targets the microstructure anomaly while avoiding pure momentum correlation
    raw_signal = resid_pressure * liquidity

    # Smooth with an extended decay window to prioritize persistent signals
    # Window of 65 bars reduces turnover to meet the maintenance target (~10x)
    smoothed_signal = DECAYLINEAR(raw_signal, 65)

    # Rank final smoothed signal for long-only book construction
    # This approach maintains coverage while providing a robust ranking
    return RANK(smoothed_signal)