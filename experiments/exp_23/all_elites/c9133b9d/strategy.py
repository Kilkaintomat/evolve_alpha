from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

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

    # 1. Microstructure: Corwin-Schultz spread estimator
    # Captures bid-ask spread proxies; higher spread indicates lower liquidity
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Amihud Illiquidity: Adjust for liquidity risk premium
    # Target names with stable, liquid return profiles
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = 1.0 / (1.0 + amihud.rolling(20).median() * 1000)

    # 3. Residual Momentum: 90-day trend to improve responsiveness
    # Shortening window to address Martin ratio degradation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Macro-Regime Filter: FX volatility scaling
    # Tanh bounds the regime multiplier, reducing sensitivity to extreme FX shocks
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 5. Composite Signal construction
    # Integrate momentum with liquidity adjustments and microstructure friction
    raw_signal = (momentum - 0.2 * spread) * regime_adj * liq_adj
    
    # 6. Final ranking with cross-sectional RANK to stabilize book construction
    # Using pure RANK avoids ZSCORE outlier sensitivity and improves signal churn control
    return RANK(EMA(raw_signal, 10))