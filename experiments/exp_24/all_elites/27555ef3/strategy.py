from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Lead-Lag mechanism: Capture information diffusion delays
    # CORR with lagged market return detects stocks that react slowly to market moves
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 2. Liquidity Alpha: Amihud measure to differentiate idiosyncratic risk
    # Penalizes illiquid names which often exhibit higher turnover of returns
    amihud = (ret.abs() / (value + 1e-9))

    # 3. Alpha Construction: Combine lead-lag with liquidity risk normalization
    # A negative weight on liquidity risk prioritizes stable, liquid names
    raw_signal = lead_lag - 0.5 * RANK(amihud.rolling(60).mean())

    # 4. Smoothing: Increased window to 200 to enforce signal persistence
    # Slowing down the signal drastically lowers turnover (target < 100)
    smoothed_alpha = DECAYLINEAR(raw_signal, 200)
    
    # 5. Beta-neutralization: Isolated idiosyncratic alpha
    # Shortened beta window to 120 days to improve sensitivity to recent market regimes
    beta = REGBETA(ret, mkt, 120)
    final_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(final_alpha)