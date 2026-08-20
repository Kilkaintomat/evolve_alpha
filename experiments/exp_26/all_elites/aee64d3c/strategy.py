from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, RANK, TS_CORR, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure component: VWAP-Close divergence
    # Captures intraday pressure; prevents style crowding by pure momentum.
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Beta-neutralization: Remove market exposure to improve B2 book consistency
    # Estimates trailing 30-day beta to market and subtracts the residual.
    beta = REGBETA(ret, mkt_ret, 30)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Macro-Tilt: Correlation with USDRUB to capture liquidity-sensitive regimes
    # This differentiates the signal from pure stock-specific beta-residual momentum.
    macro_tilt = TS_CORR(beta_neutral_ret, usdrub.pct_change(), 60)

    # 4. Volume-Weighted Momentum: Incorporate volume to confirm trends
    # Uses EMA to smooth the signal and reduce turnover noise.
    vol_mom = EMA(beta_neutral_ret * volume, 20) / (EMA(volume, 20) + 1e-9)

    # 5. Composite Factor Synthesis
    # Combining microstructure pressure, macro-tilt, and vol-weighted momentum
    raw_signal = vol_mom - pressure + ZSCORE(macro_tilt)

    # 6. Volatility-Scaling and Smoothing
    # Dividing by TS_STD improves consistency across varying market volatility.
    # DECAYLINEAR over 60 days lowers signal churn (turnover_reg).
    vol_scaled = raw_signal / (TS_STD(raw_signal, 60) + 1e-9)
    return DECAYLINEAR(ZSCORE(vol_scaled), 60)