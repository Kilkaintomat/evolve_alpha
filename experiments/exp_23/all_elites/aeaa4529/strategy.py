from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with longer-window decay to reduce noise
    # Using 252 days to capture institutional conviction rather than transient noise
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
    # Normalized volatility ensures we do not over-weight high-vol regimes
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 60)
    vol_long = DECAYLINEAR(park, 252)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Aligned windows to 252 days to ensure macro-momentum consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
    # Longer decay (252) reduces signal turnover churn
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 252)

    # 5. Integrated Alpha Construction
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Smooth non-linear squashing using tanh instead of rigid clip-and-standardize
    # This preserves rank sensitivity while bounding the impact of extreme outliers
    return RANK(np.tanh(final_signal))