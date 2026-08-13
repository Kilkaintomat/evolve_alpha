from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence smoothed to filter noise
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
    
    # 2. Residual Momentum: Idiosyncratic component with long-horizon decay
    # Using 252-day decay for persistence and lower churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 3. Enhanced Macro-tilt: Combine USDRUB and BRENT regime indicators
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = DECAYLINEAR(brent / brent.shift(1) - 1.0, 60)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 4. Integrate momentum and microstructure
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 5. Continuous Liquidity Weighting: Replace binary filter with sigmoid-based weight
    # Using rank-based median to ensure liquidity alignment
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_rank = RANK(amihud)
    liq_weight = 1.0 / (1.0 + np.exp(10 * (liq_rank - 0.5)))
    
    # 6. Final Signal Construction: Scale by liquidity and ZSCORE
    # Using EMA for smoothing to further reduce rank-churn
    final_signal = EMA(raw_signal * liq_weight, 5)
    return ZSCORE(final_signal)