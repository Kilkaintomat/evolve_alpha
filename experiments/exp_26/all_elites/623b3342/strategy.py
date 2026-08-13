from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Improved overnight vs Intraday decomposition
    # Uses log returns for additive properties and clip for robustness against fat tails
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    # Capture VWAP pressure as an additional microstructure indicator
    vwap_pressure = (close / vwap.clip(1e-9, None)) - 1.0
    
    # 2. Trend Momentum: Vol-adjusted trend persistence
    # Use 20-day window to remain responsive to short-term trends
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Dynamic Liquidity Interaction: Amihud shock transformation
    # Identifies liquidity-stressed periods to manage the alpha signal
    amihud = ret.abs() / (turnover + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_tilt = -RANK(norm_amihud) # Tilt away from high-impact liquidity shocks

    # 4. Volatility Scaling: Suppression of high-volatility regimes
    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))

    # 5. Synthesis: Combined alpha signal
    # Apply additive interaction to maintain alpha-depth through liquidity regimes
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.2 * ZSCORE(vwap_pressure)) * vol_gate + 0.1 * ZSCORE(liquidity_tilt)

    # 6. Smoothing: Faster 10-day EMA to improve recency-weighted metrics
    # Optimization for information horizon vs signal churning
    return RANK(EMA(raw_signal, 10))