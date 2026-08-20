from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required fields
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutralization to capture idiosyncratic return
    # REGBETA captures the sensitivity to market, then we isolate the residual
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight gap component (Reversion of the jump from close to open)
    # Captures the microstructure tendency for overnight gaps to fill partially
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Intraday VWAP deviation (Price inefficiency relative to volume-weighted average)
    # Captures execution pressure and liquidity-driven price distortion
    vwap_dev = (c - vwap) / (c + 1e-9)

    # Combine the signals: idiosyncratic return trend, gap reversion, and vwap deviation
    # Weights selected to balance momentum persistence and microstructure reversion
    raw_signal = -0.5 * overnight_gap + 0.3 * vwap_dev + 0.2 * res_ret

    # 4. DecayLinear smoothing to reduce turnover
    # 60-bar window provides signal persistence while minimizing the turnover_reg penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return ZSCORE to provide normalized cross-sectional rankings
    return ZSCORE(smoothed_signal)