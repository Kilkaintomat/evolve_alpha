from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure component: VWAP-Close divergence
    # Measures intraday pressure; prevents style crowding by pure momentum.
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Beta-neutralization: Remove market exposure to improve B2 book consistency
    # Estimates trailing 30-day beta to market and subtracts the beta-residual.
    beta = REGBETA(ret, mkt_ret, 30)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Volume-Weighted Momentum: Incorporate volume to confirm trends
    # Uses EMA to smooth the signal and reduce turnover noise.
    vol_mom = EMA(beta_neutral_ret * volume, 20) / (EMA(volume, 20) + 1e-9)

    # 4. Integrate price-pressure with volume-weighted momentum
    # Combining these elements creates a signal that captures both microstructure
    # frictions and trend-following behavior.
    raw_signal = vol_mom - pressure

    # 5. Final adaptive normalization
    # ZSCORE ensures the factor is cross-sectionally stable, preventing
    # drift in signal distribution, improving rank_ic stability.
    return ZSCORE(EMA(raw_signal, 10))