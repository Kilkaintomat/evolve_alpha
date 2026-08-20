from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro Regime: Use longer-window volatility to reduce regime-switch churn
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(120).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by rank of value turnover
    # Identifies price-volume signatures of institutional activity
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (180 days)
    # Slower decay increases signal stability (rank autocorrelation)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Volatility Scaling: Dampen signals during high-instability periods
    # Divide by TS_STD of returns to stabilize risk exposure
    ret_vol = TS_STD(ret, 60)
    vol_scale = 1.0 / (ret_vol + 1e-6)

    # 5. Path Quality: Filter for stocks with stable price evolution
    # Prioritize stocks with lower long-term return volatility
    path_quality = 1.0 - TS_RANK(ret_vol, 120)

    # 6. Composite Alpha Construction
    # Momentum-led signal with microstructure corrections and vol-regime dampening
    raw_signal = (momentum - 0.1 * vwap_signal) * regime_adj * vol_scale * path_quality

    # 7. Final cross-sectional normalization rank
    # RANK ensures we focus on the relative strength of the signal
    return RANK(ZSCORE(raw_signal))