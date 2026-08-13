from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, RANK, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure Friction: Corwin-Schultz spread estimator
    # Uses high/low ratios to proxy transaction costs more stably than Amihud
    l2 = LOG(high / low)**2
    beta = EMA(l2.rolling(2).max(), 252)
    gamma = EMA((LOG(high.rolling(2).max() / low.rolling(2).min()))**2, 252)
    # Compute spread based on established structural liquidity formula
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = RANK(spread.clip(0, spread.rolling(60).quantile(0.95)))

    # 2. Intraday Mean Reversion: Close vs VWAP pressure
    # Captured as a return divergence; normalized by ZSCORE for cross-sectional stability
    pressure = ZSCORE((close / (vwap + 1e-9)) - 1.0)

    # 3. Macro Regime Filter: Directional USDRUB trend
    # Uses direction of currency change to modulate signal exposure
    usr_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_mod = RANK(usr_trend) 

    # 4. Volatility Scaling: Inverse volatility dampening
    # Reduces exposure to high-variance names that churn the portfolio
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)

    # 5. Composite Alpha Synthesis
    # Combining pressure-reversion and liquidity-friction with directional macro regime
    raw_signal = (-1 * pressure) * spread_signal * regime_mod * vol_scaling

    # Final cross-sectional output: rank ensures stability of the beta-neutral book
    return ZSCORE(raw_signal)