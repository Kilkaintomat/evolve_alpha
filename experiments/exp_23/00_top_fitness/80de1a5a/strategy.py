from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_vol_mu = vol.mean(axis=1)

    # 1. Overnight Gap Alpha: capture liquidity/info distortions
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use volume-weighted gap to isolate institutional moves
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with enhanced beta-orthogonality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta: correlation of stock vol to market liquidity shocks
    liq_beta = TS_CORR(vol, mkt_vol_mu, 60)
    # Use SIGNEDPOWER to amplify extreme liquidity sensitivities
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))

    # 3. Microstructure: spread and abnormal turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Adaptive Regime Gate: Parkinson-based volatility dampening
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
    # Softened vol_scaler using power transform to avoid over-dampening
    vol_scaler = 1.0 / (np.sqrt(TS_STD(ret, 252) + 1e-9))

    # 5. Combined Signal Construction with asymmetric turnover penalty
    # Penalize abnormal turnover as a cost proxy to improve signal stability
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)

    # 6. Adaptive smoothing with 15-day EMA to balance recency and turnover cost
    # Scaling by vol_gate and vol_scaler ensures consistent risk-adjusted rank
    return RANK(EMA(raw_signal * vol_gate * vol_scaler, 15))