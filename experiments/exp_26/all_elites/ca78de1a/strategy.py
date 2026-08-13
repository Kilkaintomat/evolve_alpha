from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, RANK, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorised cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    close_lag = panel['close'].unstack('secid').shift(1)
    
    # 1. Price-Volume Correlation: microstructure proxy for conviction
    # Measures alignment between price performance and trading activity
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 20) # Aligned with ic_decay_horizon
    
    # 2. Overnight Gap Factor: captures intraday versus overnight microstructure behavior
    overnight_gap = (open_px / close_lag.replace(0, np.nan)) - 1.0
    gap_signal = -1.0 * EMA(overnight_gap, 20) # Reversal signal smoothed to reduce noise
    
    # 3. Volatility-Adjusted Momentum
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
    
    # 4. Amihud Illiquidity: capture friction costs, cross-sectionally ranked
    # Using RANK instead of raw value multiplier to prevent noise amplification
    amihud = RANK((ret.abs() / (value + 1e-9)).rolling(60).median())
    
    # 5. Macro Regime Filter (USDRUB momentum gate)
    # Logic: gate signal intensity by the sign of the 20-day FX trend
    macro_gate = SIGN(DELTA(usdrub, 20))
    
    # 6. Composite Factor Synthesis
    # Combine price-volume correlation, gap reversal, vol-momentum, and liquidity rank
    # Interaction with macro_gate filters signal directionality during regime shifts
    raw_factor = (ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom)) * amihud * macro_gate
    
    # Return the decayed final signal to minimize turnover and maximize consistency
    # EMA(20) provides a balance between responsiveness and stability
    return ZSCORE(EMA(raw_factor, 20))