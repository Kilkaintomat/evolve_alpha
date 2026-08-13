from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_STD, TS_CORR

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatilty calculation to estimate idiosyncratic price risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure lead-lag: Correlate returns with market liquidity shocks
    # Captures flow-based price impact instead of pure sign-reversals
    liq_shock = TS_CORR(ret, v.rolling(20).std(), 20)
    
    # 2. Decomposition: Overnight vs Intraday
    # Measures bias persistence rather than simple mean-reversion
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    raw_mom = (overnight + intraday) * liq_shock

    # 3. Liquidity conditioning: EMA-smoothed ADV tilt
    # Reduces sensitivity to volume spikes while maintaining liquidity risk exposure
    adv_ratio = v / EMA(v, 60)
    liq_tilt = 1.0 / (1.0 + RANK(adv_ratio))

    # 4. Signal smoothing: Extended window (120d) to control turnover
    # Higher smoothing minimizes whipsaw in volatile regimes
    signal = DECAYLINEAR(raw_mom * liq_tilt, 120)

    # 5. Beta-neutralization with balanced (20/120) regression
    # Using a blended window reduces sensitivity to short-term noise in beta estimates
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    neutral_alpha = signal - (0.5 * beta_short.shift(1) + 0.5 * beta_long.shift(1)) * mkt

    # 6. Volatility scaling: Non-linear inverse scaling for robustness
    # Prevents signal suppression while effectively dampening outliers
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (TS_STD(p_vol, 20) + 1e-9)
    final_alpha = neutral_alpha * vol_gate

    return ZSCORE(final_alpha)