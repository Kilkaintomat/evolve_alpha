from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Corwin-Schultz Spread Proxy: Microstructure-based risk/liquidity scaling
    # Ratio of log range squares to estimate bid-ask spread; robust for alpha scaling
    log_hl = (np.log(high / (low + 1e-6)))**2
    cs_spread = log_hl.rolling(20).mean() / 4.0
    
    # 2. Residual Momentum: Isolate idiosyncratic component with longer decay for stability
    # Extended 250d window reduces churn and improves long-term signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 3. Dividend Yield Growth: Fundamental anchor to replace volatile momentum-only signals
    # Use rank change in yield to capture structural improvements in valuation
    div_trend = RANK(div_yield.rolling(60).mean())

    # 4. Brent Macro-Tilt: Integrate oil-price trend to condition signal strength
    # Brent-price momentum provides a structural macro-tilt applicable to the MOEX energy-heavy index
    brent_trend = (brent / brent.shift(60) - 1.0)
    macro_weight = (brent_trend > 0).astype(float) * 2.0 - 1.0

    # 5. Composite signal synthesis
    # Combining momentum, dividend trends, and macro exposure scaled by liquidity risk
    raw_signal = (momentum + 0.3 * div_trend) * macro_weight
    scaled_signal = raw_signal / (np.sqrt(cs_spread) + 1e-6)

    # 6. Final normalization for cross-sectional consistency
    # Standardize result ensure stable ranking across the 50-name pool
    return RANK(ZSCORE(scaled_signal))