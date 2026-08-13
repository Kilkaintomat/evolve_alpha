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

    # 1. Beta-Residual Estimation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Institutional Drift: VWAP divergence with stability damping
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 3. Structural Momentum: 252-bar DECAYLINEAR for long-term consistency
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Lead-lag: Use residual returns to capture specific idiosyncratic diffusion
    lead_lag = resid_ret * mkt.shift(1)

    # 5. Volatility-Term Structure: Parkinson range contrast for regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = parkinson.rolling(20).mean()
    vol_long = parkinson.rolling(120).mean()
    vol_term_structure = vol_short / (vol_long + 1e-6)
    
    # 6. Amihud-based liquidity scaling
    amihud = resid_ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(60).median())

    # 7. Macro-Regime Filter: FX volatility scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-4)

    # 8. Composite signal generation
    # Momentum dominates, lead-lag provides mid-term, vwap provides micro-reversion
    raw_signal = (momentum + 0.2 * lead_lag - 0.1 * vwap_divergence) * regime_adj
    
    # 9. Final scaling and filtering: Apply volatility-term structure and liquidity
    scaled_signal = raw_signal / (vol_term_structure + 1e-6) * liq_adj
    
    # 10. ZSCORE for robust ranking across the liquid universe
    return ZSCORE(scaled_signal)