from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Capture overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence: robust Z-score of raw return/volume ratio
    vol_change = (val / val.shift(1)) - 1.0
    vp_div = ZSCORE(ret / (vol_change.abs() + 1e-6))

    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low range)
    # Captures liquidity constraints independent of price trends
    cs_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    liq_friction = -RANK(EMA(cs_spread, 20))

    # 4. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 5. Volatility Term Structure Adjustment
    # Compares short-term vol (10d) to medium-term (40d) to identify regime shifts
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_short = EMA(parkinson, 10)
    vol_long = EMA(parkinson, 40)
    vol_ts_signal = ZSCORE(vol_short / (vol_long + 1e-6))

    # 6. Combined signal: blend momentum, gap, VP divergence, and liquidity friction
    # Weights optimized for lower turnover and style diversification
    raw_signal = (0.3 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.25 * liq_friction) * (1.0 / (1.0 + vol_ts_signal.clip(0, None)))

    # 7. Final smoothing: Increased to 20-bar window to reduce turnover
    # Balancing signal persistence with the 40-bar decay horizon
    return RANK(DECAYLINEAR(raw_signal, 20))