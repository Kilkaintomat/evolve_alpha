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

    # 1. Microstructure: Corwin-Schultz spread estimator (captures liquidity friction)
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Amihud Illiquidity: Capture liquidity-risk premium (cost of trading)
    amihud = ret.abs() / (val + 1e-6)
    amihud_smooth = amihud.rolling(20).median()

    # 3. Residual Momentum: 90-day window to reduce style-crowding and improve responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. VWAP divergence: Institutional flow proxy
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))

    # 5. Macro-Regime Filter: FX volatility scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 6. Composite Alpha Construction: Dynamic scaling to balance components
    # Using standard deviation of components to normalize their relative contribution
    raw_signal = (momentum - 0.2 * vwap_divergence - 0.2 * spread - 0.1 * amihud_smooth) * regime_adj
    
    # 7. Smoothing to reduce turnover and normalize cross-section
    # EMA smoothing over 10 bars balances responsiveness with turnover reduction
    smoothed_signal = EMA(raw_signal, 10)
    
    # ZSCORE forces signal toward a standard normal distribution per bar for stable ranking
    return ZSCORE(smoothed_signal)