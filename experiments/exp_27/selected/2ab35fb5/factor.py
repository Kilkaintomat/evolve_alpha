from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Parkinson Range Volatility for robust intraday noise normalization
    log_range = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
    vwap_pressure = (close / vwap - 1) / vol_adj
    
    # 2. Overnight Gap: microstructure friction at market open
    # Normalize by std to focus on anomalous moves
    raw_gap = (open_p / SHIFT(close, 1)) - 1
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)
    
    # 3. Microstructure: Amihud liquidity measure
    # Captures price impact per unit of volume; higher values imply lower liquidity
    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    
    # 4. Lottery Penalty: subtract max daily return over 20 days
    # Discourages high-beta, speculative junk stocks
    lottery = TS_MAX(ret, 20)
    
    # 5. Combined Signal with Liquidity Filtering
    # Interaction of pressure, gap, and liquidity, penalized by potential for high-beta lottery
    raw_signal = (vwap_pressure + gap) / (1 + amihud + 1e-6) - 0.5 * lottery
    
    # 6. Responsive Smoothing
    # 15-bar window balances responsiveness with signal stability
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # 7. Final ranking ensures stability for Beta-Neutral projection
    return ZSCORE(RANK(smoothed))