from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_CORR

def get_parkinson_vol(high, low, window=63):
    """Parkinson Volatility uses high/low ranges to estimate price volatility; window reduced to 63 to improve regime alignment."""
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorised operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)

    # 2. Volume-trend correlation: Identify conviction-driven moves
    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)

    # 3. Liquidity conditioning using median Amihud ratio
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Long-window decay smoothing 
    signal = DECAYLINEAR(raw_mom * liq_tilt, 120)

    # 5. Beta-neutralization using shorter 20-day regression to reduce lag
    beta = REGBETA(ret, mkt, 20)
    neutral_alpha = signal - (beta.shift(1) * mkt)

    # 6. Macro-regime filter: Use Brent oil 60-day trend as a global risk indicator
    # This helps modulate exposure when the external macro environment is unfavorable
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_filter = np.sign(brent_trend)

    # 7. Volatility-relative scaling
    p_vol = get_parkinson_vol(h, l, 63)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 63))
    
    # Final alpha: Combine idiosyncratic signal with macro regime and vol scaling
    final_alpha = neutral_alpha * vol_gate * macro_filter

    return ZSCORE(final_alpha)