from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence with smoother rank-based volume scaling
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val.rolling(20).mean())

    # 2. Amihud Shock: Use longer windows (20/120) to capture structural liquidity shifts
    amihud = (ret.abs() / (val + 1e-6))
    amihud_short = amihud.rolling(20).median()
    amihud_long = amihud.rolling(120).median()
    amihud_shock = amihud_short / (amihud_long + 1e-6)

    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    # Use a longer-term vol_regime (120) to ensure stability during market stress
    vol_regime = TS_MEAN(parkinson, 120)

    # 4. Residual Trend Component: Longer momentum decay (252) to emphasize structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Composite Signal Construction: Balance long-term momentum with structural microstructure
    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
    
    # 6. Scaling: Normalize by vol_regime to ensure signal quality across volatility regimes
    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
    
    # 7. Liquidity Filter: Smoother cross-sectional participation using 60-bar median turnover
    # Less aggressive filter than sigmoid to ensure coverage and reduce turnover
    liq_score = RANK(val.rolling(60).median())
    final_signal = scaled_signal * (liq_score > 0.05)

    # Final cross-sectional normalization provides the stable ranking needed for the long-only book
    return ZSCORE(final_signal)