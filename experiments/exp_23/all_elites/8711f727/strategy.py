from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure Friction: Corwin-Schultz spread proxy (high/low ratio)
    # Provides a cleaner, less noisy liquidity measure compared to Amihud
    spread_proxy = np.log(high / low + 1e-9)
    vol_smooth = EMA(spread_proxy, 60)
    
    # 2. Overnight vs Intraday Alpha Decomposition
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 3. Residual Momentum: 360-day decay for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 4. Adaptive Scale: Normalize by smoothed volatility to reduce churn
    # Use dynamic scaling instead of static constants for better regime adaptation
    vol_dynamic = EMA(spread_proxy, 20) + 1e-3
    
    # 5. Composite signal construction
    # Combining momentum, gap interaction, and microstructure friction
    raw_signal = (momentum + 0.5 * gap_alpha) / vol_dynamic
    
    # 6. Final smoothing: Increased EMA window to 25 to reduce turnover costs
    # Longer smoothing window directly addresses high signal turnover (128.6)
    smoothed_signal = EMA(raw_signal, 25)
    
    # 7. Final cross-sectional normalization for stability
    return ZSCORE(smoothed_signal)