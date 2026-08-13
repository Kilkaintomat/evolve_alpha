from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, ZSCORE, RANK, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; performance-oriented access
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    close_prev = panel['close'].unstack('secid').shift(1)
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight Gap Signal
    # Captures overnight liquidity bias; using relative change instead of simple log
    overnight_gap = (open_px / close_prev.replace(0, np.nan)) - 1.0
    gap_signal = ZSCORE(overnight_gap.rolling(10).mean())

    # 2. Microstructure: Price-Volume Conviction
    # Measures alignment between performance and volume; 60d captures structural trend
    pv_corr = ZSCORE(TS_CORR(ret, volume, 60))

    # 3. Momentum: Volatility-adjusted return
    # Normalize returns by 60d volatility to highlight risk-adjusted idiosyncratic outperformance
    mom = (adj_close / adj_close.shift(20)) - 1.0
    vol_adj_mom = ZSCORE(mom / (TS_STD(mom, 60) + 1e-9))

    # 4. Liquidity: Amihud friction filter
    # Use rank to filter the most liquid names for the core alpha signal
    amihud = RANK((ret.abs() / (value + 1e-9)).rolling(60).median())

    # 5. Composite Factor Synthesis
    # Aggregating signals with equal weight for balance; rank-filtering by liquidity to suppress noise
    raw_factor = (gap_signal + pv_corr + vol_adj_mom) * amihud

    # 6. Final adjustment
    # Use EMA(10) for moderate persistence rather than 40 to improve IC decay horizon
    return EMA(raw_factor, 10)