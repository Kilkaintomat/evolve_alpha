from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap component: Captures intraday-to-overnight information diffusion
    # Using a 5-day EMA to smooth out idiosyncratic gap noise
    gap = (close / open_p) - 1.0
    gap_signal = EMA(gap, 5)

    # 2. Residual Momentum: Shortened window to 40 days to match IC decay horizon
    # Ensures the signal reacts to trend shifts within the effective life of the information
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 3. Liquidity-weighted momentum: Uses volume to validate the strength of recent trends
    # Replaces the noisy negative-weighted mean-reversion component
    liq_weight = RANK(val.rolling(20).mean())
    vol_mom = momentum * liq_weight

    # 4. Composite Alpha Construction
    # Combines momentum strength with the overnight gap signal
    raw_signal = vol_mom + 0.5 * gap_signal

    # 5. Final cross-sectional ranking
    # RANK ensures stability for the long-only book, neutralizing outliers
    return RANK(raw_signal)