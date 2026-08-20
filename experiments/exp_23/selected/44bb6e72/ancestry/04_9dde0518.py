from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence to capture institutional drift
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility log-squared range
    # Using 60-bar window for stability to avoid over-reaction to short-term noise
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(60).mean())
    
    # 3. Residual Momentum: Stable structural momentum (120-bar EMA)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Lead-lag effect: Capture information diffusion via cross-correlation with market
    # This acts as a signal of relative strength against the lagged market move
    lead_lag = ret * mkt.shift(1)

    # 5. Macro-Regime Filter: Adjust for FX volatility (60-bar)
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Amihud-style illiquidity measure: 120-bar window for higher stability
    # Reduces turnover by filtering out transient microstructure noise
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(120).median())

    # 7. Integrate signal components
    # Composite logic: Momentum + VWAP mean-reversion + Lead-Lag signal
    raw_signal = (momentum - 0.2 * vwap_divergence + 0.3 * lead_lag) * regime_adj
    
    # 8. Apply liquidity filter and volatility normalization
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    # 9. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)