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
    # Using a 20-bar window for responsiveness to recent volatility clustering
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(20).mean())
    
    # 3. Residual Momentum: EMA to balance responsiveness and persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: FX volatility adjustment
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Improved Illiquidity measure: 60-day EMA to reduce turnover churn
    # Replaces the reactive 20-day median measure
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-EMA(amihud, 60))

    # 6. Lead-Lag Interaction: Capture information delay using lagged market returns
    # Exploits the tendency for stock returns to follow market-level dynamics with a lag
    lead_lag = ret * mkt.shift(1)
    
    # 7. Integrate signals: Combine momentum, vwap drift, and lead-lag, scaled by macro and liquidity
    # The additive combination avoids over-amplification of noise
    raw_signal = (momentum - 0.2 * vwap_divergence + 0.1 * lead_lag) * regime_adj
    
    # 8. Apply liquidity filter and volatility normalization
    # Rank-based normalization forces the factor to favor stable risk-adjusted assets
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    # 9. Final ZSCORE for robust ranking across the liquidity-screened universe
    return ZSCORE(scaled_signal)