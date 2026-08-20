from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map necessary inputs to local variables for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Improved Gap Alpha with volume-relative filtering
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(ovn_ret * rel_vol)

    # 2. Residual Momentum with stronger liquidity-beta penalty
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid, 60)
    # Suppress crowding by penalizing high-liquidity beta sensitivity
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    mom = mom * (1.0 - 0.5 * RANK(RANK(liq_beta)))

    # 3. Macro/Micro Regime modulation using non-linear activation
    # Use Parkinson volatility with logistic dampening for smoothness
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = EMA(parkinson, 60)
    # Sigmoid function for continuous, stable regime gating
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 4. Lead-lag interaction: focus on idiosyncratic market sensitivity
    lagged_mkt_beta = REGBETA(resid, mkt.shift(1), 60)
    
    # 5. Composite Signal Construction
    # Simplify mix to highlight the strongest predictive components
    raw_signal = (RANK(mom) * 0.6) + (gap_alpha * 0.3) + (RANK(lagged_mkt_beta) * 0.1)
    
    # 6. Apply regime dampening and return the final rank
    # EMA(5) provides sufficient smoothing without excessive lag
    return RANK(EMA(raw_signal * regime_gate, 5))