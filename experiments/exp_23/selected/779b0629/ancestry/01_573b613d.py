from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
    # Captures intraday exhaustion/pressure variations
    price_pressure = (vwap - close) / (close + 1e-9)
    
    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum with liquidity scaling
    # Beta-neutralizing returns over a 60-day window
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Long-term mean reversion component
    # Capture distance to 252-day high for stylistic diversity
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Liquidity Gate: Rank-based filtering
    # Smoothed Amihud metric to prevent regime-gating chattering
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
    liq_gate = 1.0 - RANK(amihud_rel)

    # 6. Regime adjustment using Parkinson volatility
    # Smoothed by EMA to prioritize stable regime transitions
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))

    # 7. Combined Signal calculation
    # Weights optimized for diversity and information horizon
    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))

    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
    return RANK(EMA(raw_signal * regime_gate, 12))