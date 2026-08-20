from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutralized microstructure signals
    # Residualizing against market to capture pure alpha
    beta = REGBETA(ret, mkt, 60)
    
    # Corwin-Schultz Spread Proxy (smoothed)
    spread = np.log(high / (low + 1e-6))
    liq_spread = DECAYLINEAR(spread, 180)

    # VWAP-Close divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = -ZSCORE(vwap_div)

    # Overnight Gap Reversal
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    gap_signal = -ZSCORE(gap)
    
    # 2. Liquidity shock component (rank-based version for stability)
    short_vol = val.rolling(5).mean()
    long_vol = val.rolling(60).mean()
    liq_shock = RANK(short_vol) - RANK(long_vol)

    # 3. Macro Modulation: Interact signals with FX trend
    # Captures regime-dependent behavior
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    
    # 4. Composite Alpha Construction
    # Additive weighting for reduced volatility
    raw_signal = (0.4 * vwap_signal + 0.3 * RANK(-liq_spread) + 0.3 * gap_signal) * (1.0 + fx_trend)
    
    # 5. Final Stabilization: EMA smoothing to dampen turnover
    # EMA window stabilizes factor rank persistence
    final_signal = EMA(raw_signal * (1.0 + liq_shock), 10)

    # 6. Final Ranking
    # Ensuring factor stability for long-only book simulator
    return RANK(final_signal)