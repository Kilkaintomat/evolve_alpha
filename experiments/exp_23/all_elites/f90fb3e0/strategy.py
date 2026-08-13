from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features and transform to wide format for cross-sectional alignment
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Rolling ZSCORE of VWAP divergence to normalize cross-sectionally
    # Targets short-term mean reversion around the volume-weighted price
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div)

    # 2. Volatility: Use EMA to dampen Parkinson range noise to prevent extreme signal flips
    # Parkinson range provides a more robust estimator than simple return volatility
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_smooth = EMA(park, 60)

    # 3. Residual Momentum: Idiosyncratic trend using a 60-day window for higher responsiveness
    # Shorter window (down from 252) captures recent alpha shifts and improves IC decay horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Liquidity Penalty: Amihud-based cost filter
    # Scale by cross-sectional relative liquidity to ensure signal validity
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 5. Integrated Alpha Construction
    # Combining momentum and microstructure divergence, scaled by inverse volatility and liquidity
    # This interaction prioritizes liquid names with strong idiosyncratic trends
    raw_signal = (momentum - 0.5 * vwap_signal) * liq_penalty
    final_signal = raw_signal / (np.sqrt(vol_smooth) + 1e-6)

    # 6. Final normalization to cross-sectional ranks for stable long-only book management
    # Using RANK ensures the factor is well-behaved as a cross-sectional signal
    return RANK(final_signal)