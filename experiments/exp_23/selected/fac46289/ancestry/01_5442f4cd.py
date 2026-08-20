from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Improved overnight-intraday gap alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Macro-Regime adjustment: Factor in external FX/Oil volatility to dampen signals during macro stress
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    macro_gate = 1.0 / (1.0 + fx_vol + oil_vol)

    # 3. Residual Momentum with Liquidity-Beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
    momentum_adj = momentum * liq_beta_interaction

    # 4. Dynamic Sigmoid Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))

    # 5. Composite signal integration
    # Incorporate macro gate into gap alpha and scale momentum by liquidity
    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha * macro_gate))

    # 6. Parkinson regime scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: Increased EMA to 15 bars to stabilize signal and decrease turnover
    return RANK(EMA(raw_signal * regime_gate, 15))