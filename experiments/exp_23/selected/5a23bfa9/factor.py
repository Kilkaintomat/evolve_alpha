from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_val = val.mean(axis=1)
    
    # 1. Overnight Gap Alpha: Distinguish between information gaps and liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = val.div(val.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Use SIGNEDPOWER to amplify momentum signals at the tails, improving RankIC
    momentum = momentum.apply(lambda x: np.sign(x) * (np.abs(x) ** 1.2))

    # 3. Microstructure: Improved spread and Abnormal Turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
    
    # 4. New: Liquidity-Beta (Correlation of stock turnover to Mkt turnover shocks)
    # Captures systemic liquidity sensitivity to diversify style
    liq_beta = TS_CORR(val, mkt_val, 60)

    # 5. Consolidated Regime Modulator with Non-Linear Thresholding
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Apply a non-linear cap to the vol_gate to maintain signal integrity during stress
    vol_raw = parkinson.rolling(60).mean()
    vol_gate = 1.0 / (1.0 + np.clip(vol_raw * 50, 0, 5))

    # 6. Combined Signal with Liquidity-Beta Diversification
    # Balancing momentum (0.4) and microstructure/gaps (0.3/0.3)
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * abnormal_turnover + 0.2 * RANK(liq_beta)

    # 7. Adaptive smoothing: Reduced EMA window to 5 to improve recency-weighted performance
    return RANK(EMA(raw_signal * vol_gate, 5))