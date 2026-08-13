from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz proxy: micro-friction via spread estimator
    # Captured to improve microstructure cost estimation
    log_hl = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(log_hl, 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # 4. Price-Volume Imbalance: VWAP pressure
    # Captures intraday microstructure inefficiencies
    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 5. Continuous Amihud Liquidity Gate with decay smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal with microstructure and momentum components
    # Increased weights on stable alpha sources
    raw_signal = (RANK(momentum) * liq_gate) - 0.1 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.15 * RANK(price_imb)

    # 7. Volatility Regime adjustment: Parkinson range vol
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: 20-day linear decay to reduce turnover penalty
    # Using DECAYLINEAR instead of EMA to favor persistence
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))