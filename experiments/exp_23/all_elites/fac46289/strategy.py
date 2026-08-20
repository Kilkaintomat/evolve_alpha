from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Normalized Overnight vs Intraday Gap
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use ZSCORE to standardize gap signal scale for stable aggregation
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance with relative volume filter
    # Use volume relative to its 20-day mean to capture abnormal flow shocks
    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalty
    # Incorporate spread_est as a rank-based penalty
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * RANK(spread_est)

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Increased EMA to 15 bars to reduce turnover and normalize behavior
    return RANK(EMA(raw_signal * regime_gate, 15))