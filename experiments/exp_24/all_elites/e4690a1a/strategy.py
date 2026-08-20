from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, TS_MEAN, TS_MAX, TS_MIN, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional calculation
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Abnormal volume: liquidity spikes identify institutional flow
    # Using 30-day mean to capture institutional shifts quicker than 60-day
    avg_vol = TS_MEAN(v, 30)
    abnormal_vol = ZSCORE(v / (avg_vol + 1e-9))

    # 2. Microstructure friction: relative Amihud proxy
    # Measures price impact per unit of turnover to filter for quality liquidity
    # Avoids stocks with high price volatility relative to liquidity
    amihud = ZSCORE(abs(ret) / (turnover + 1e-9))

    # 3. Price-Volume correlation (60-day)
    # Captures persistent liquidity-driven price pressure
    pv_corr = ZSCORE(TS_CORR(RANK(ret), RANK(v), 60))

    # 4. Parkinson volatility to exclude noisy instruments
    # Using 20-day range-based volatility proxy
    parkinson_vol = (TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9))
    vol_weight = ZSCORE(1.0 / (parkinson_vol + 1e-9))

    # 5. Combined Signal: Multiplicative factors standardizing to ZSCORE
    # Combining microstructure friction, liquidity, and volume-flow metrics
    # Multiplied factors are Z-scored to ensure contribution symmetry
    raw_signal = abnormal_vol * pv_corr * vol_weight / (amihud + 1e-9)

    # 6. Smoothing: Use 10-day EMA to improve reactivity
    # Replaces slower decay functions to lower factor_autocorr_raw below 0.9
    smoothed_signal = EMA(raw_signal, span=10)

    # 7. Output: Rank ensures stable long-only book formation
    return RANK(smoothed_signal)