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
    
    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum: Use 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Dynamic Liquidity Gate: Amihud relative to 252-day rolling percentile
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Use rank as dynamic threshold to adapt to market liquidity regimes
    liq_threshold = amihud_rel.rolling(252).apply(lambda x: np.percentile(x, 50), raw=True)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 4. Liquidity-Beta Interaction: Capture regime-dependent alpha
    liq_beta = REGBETA(amihud, mkt, 60)
    
    # 5. Combined Signal: Balance momentum, gap drift, and liquidity-beta interaction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(liq_beta)

    # 6. Parkinson Regime adjustment: Volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing and cross-sectional normalization: Increased reactivity (EMA 3)
    return RANK(EMA(raw_signal * regime_gate, 3))