from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition
    # Capturing overnight sentiment vs intraday mean reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Corwin-Schultz spread proxy adjusted for turnover friction
    # Higher friction for lower turnover names to capture true execution cost
    spread_raw = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_raw / (turnover + 1e-9)

    # 3. Residual Momentum with liquidity-beta interaction
    # Dampening momentum during liquidity stress (proxy: turnover volatility)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(resid_ret, turnover.rolling(20).std(), 60)
    momentum_adj = momentum * (1.0 - liq_beta.clip(0, 0.5))

    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
    # Smoothing the participation gate for stability
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Combined Signal
    # Balancing momentum, spread friction, and gap-alpha
    raw_signal = (RANK(momentum_adj) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing (EMA window reduced to 3 for better responsiveness) and cross-sectional normalization
    return RANK(EMA(raw_signal * regime_gate, 3))