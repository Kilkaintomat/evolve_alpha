from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_vol = vol.mean(axis=1)

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    # Using a 20-bar rolling mean for volume normalization
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with multi-horizon ensemble interaction
    # Blend of 60-bar and 126-bar momentum to capture different persistency regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    mom_126 = DECAYLINEAR(resid_ret, 126)
    momentum = 0.6 * mom_60 + 0.4 * mom_126
    
    # 3. Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
    # Captures structural liquidity risk factor
    liq_beta = TS_CORR(vol, mkt_vol, 126)
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))

    # 4. Microstructure and Abnormal Turnover
    # Capture microstructure noise faster with 8-bar EMA
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 5. Consolidated Regime Modulator with non-linear bounds
    # Bounded impact of vol spikes to prevent signal dropout
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + np.minimum(DECAYLINEAR(parkinson, 60) * 10, 5.0))

    # 6. Combined Signal integration
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)

    # 7. Final adaptive smoothing using 12-bar EMA for better turnover control
    # Higher smoothing window reduces turnover penalty while maintaining alpha
    return RANK(EMA(raw_signal * vol_gate, 12))