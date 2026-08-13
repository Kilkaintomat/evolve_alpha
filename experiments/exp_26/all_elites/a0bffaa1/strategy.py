from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_STD, TS_RANK, TS_CORR, SIGN

def get_parkinson_vol(high, low, window=60):
    # Calculate Parkinson volatility to gauge idiosyncratic risk without overnight gaps
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Momentum and Reversal Decomposition
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Conviction-based Trend
    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)

    # 3. Consistency Filter
    # Only trade when 60-day return signs are consistent to improve Martin ratio
    consistency = TS_SUM(np.sign(ret), 60).abs() / 60.0

    # 4. Liquidity and Volatility Scaling
    # Use non-linear inverse standard deviation for Parkinson volatility gate
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_STD(p_vol, 20) * 100)
    liq_tilt = 1.0 / (1.0 + RANK(v / EMA(v, 60)))

    # 5. Signal Synthesis and Smoothing
    # Increased smoothing window to 90 to lower turnover_reg
    signal = DECAYLINEAR(raw_mom * liq_tilt * vol_gate * consistency, 90)
    
    # 6. Beta-neutralization
    # Weighted regression window for robust risk factor estimation
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # Return ZSCORE to ensure stable cross-sectional ranking
    return ZSCORE(neutral_alpha)