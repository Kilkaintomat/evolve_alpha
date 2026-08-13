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

    # 1. Component Alpha: Overnight vs Intraday Gap, scaled cross-sectionally
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Relative Volume Shock vs Price-VWAP imbalance
    # Use relative volume (current/median-20) to capture localized liquidity shocks
    rel_val = val / (val.rolling(20).median() + 1e-6)
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_val)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator (RANKed to normalize impacts)
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalty
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est

    # 7. Regime gating: Parkinson proxy with logistic damping to prevent abrupt signal drops
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Logistic damping (sigmoid) provides a smooth, non-discontinuous penalty for high volatility
    regime_gate = 1.0 / (1.0 + np.exp(3.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 8. Final scaling: 5-bar EMA for reactivity, result is RANK-normalized to stabilize turnover
    return RANK(EMA(raw_signal * regime_gate, 5))