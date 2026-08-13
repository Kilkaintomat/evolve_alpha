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
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimator (2-day high/low ratio)
    # Captures bid-ask spread proxies; higher spread indicates lower liquidity
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. VWAP divergence: Relative price positioning for institutional flow
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 3. Overnight Gap: Information diffusion between market sessions
    gap = (open_p / close.shift(1)) - 1.0
    
    # 4. Residual Momentum: Long-term trend capture with high persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-Regime Filter: FX volatility scaling with non-linear tanh dampening
    # Tanh bounds the regime multiplier, reducing sensitivity to extreme FX shocks
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 6. Composite Signal construction
    # Integrate momentum with microstructure friction and gap alpha
    raw_signal = (momentum + 0.1 * gap - 0.15 * vwap_divergence - 0.1 * spread) * regime_adj
    
    # 7. Final ranking with heavy smoothing for turnover reduction
    # EMA smoothing over 10 bars significantly reduces signal churn
    smoothed_signal = EMA(raw_signal, 10)
    
    # Cross-sectional normalization for ranking stability
    return ZSCORE(smoothed_signal)