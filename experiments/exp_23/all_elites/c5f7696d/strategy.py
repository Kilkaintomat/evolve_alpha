from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR, TS_STD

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

    # 1. Overnight Gap Alpha: Distinguish overnight info vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
    liq_beta = TS_CORR(vol, mkt_vol, 60)
    
    # Combine with power-transformed liquidity-beta for tail amplification
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 2.0))

    # 3. Microstructure: Reduced window spread proxy for faster signal reactivity
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator: Volatility gate and 252-bar scaler to improve stability
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
    # Normalize by trailing 252-bar standard deviation to ensure regime-consistent signal magnitude
    vol_scaler = 1.0 / (TS_STD(ret, 252) + 1e-9)

    # 5. Combined Signal Construction
    # Use 0.4 momentum, 0.3 gap, 0.3 turnover, and negative spread penalty
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)

    # 6. Adaptive smoothing: Increased 20-bar EMA to improve stability and reduce turnover costs
    # The vol_scaler acts as a risk-dampener on the resulting signal
    return RANK(EMA(raw_signal * vol_gate * vol_scaler, 20))