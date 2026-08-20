from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, EMA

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
    # We use ZSCORE to ensure price-neutrality across the universe
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = ZSCORE(vwap_div)

    # 2. Volatility: Use EMA to dampen Parkinson range noise to prevent extreme signal flips
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_smooth = EMA(park, 252)

    # 3. Residual Momentum: Idiosyncratic trend using a long 252-day window for stability
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Liquidity Penalty: Amihud-based cost filter
    # Higher recent Amihud indicates higher cost, suppress signal for these names
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 5. Integrated Alpha Construction
    # Combining components with equalized decay and applying liquidity penalty
    # Signals are scaled by smoothed volatility to restrict noise-driven rebalancing
    raw_signal = (momentum - 0.5 * vwap_signal) * liq_penalty
    final_signal = raw_signal / (np.sqrt(vol_smooth) + 1e-6)

    # 6. Final normalization to cross-sectional ranks for stable long-only book management
    return RANK(final_signal)