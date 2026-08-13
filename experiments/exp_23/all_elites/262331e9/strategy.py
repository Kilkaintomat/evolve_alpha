from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz Spread Proxy
    # Measures intraday bid-ask spread to capture liquidity risk premium
    spread = np.log(high / (low + 1e-6))
    liq_spread = DECAYLINEAR(spread, 180)

    # 2. Volume-Price Interplay: VWAP-Close divergence
    # Captures intraday reversal behavior; ZSCORE to normalize impact
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = -ZSCORE(vwap_div)

    # 3. Overnight Gap Reversal mechanism
    # Captures mean-reversion of overnight price jumps, increasing signal diversity
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    gap_signal = -ZSCORE(gap)

    # 4. Rank-based Liquidity Shock Component
    # Replaced volatile quotient with rank difference to identify sudden liquidity drains
    short_vol = val.rolling(5).mean()
    long_vol = val.rolling(60).mean()
    liq_shock = RANK(short_vol) - RANK(long_vol)

    # 5. Macro-Conditioned Regime Tilt
    # Interaction with RUONIA trend to capture regime-dependent behavior
    ruonia_trend = ruonia - ruonia.shift(20)

    # 6. Composite Alpha Construction
    # Beta-neutralization of the momentum component to improve pure alpha capture
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid_ret, 60)

    # Additive weighting to reduce signal volatility and improve t-stat
    raw_signal = 0.3 * vwap_signal + 0.2 * RANK(-liq_spread) + 0.2 * gap_signal + 0.3 * (mom * RANK(ruonia_trend))
    
    # Apply liquidty shock and smooth final signal to curb turnover
    final_signal = DECAYLINEAR(raw_signal * RANK(liq_shock), 10)

    # 7. Final Ranking
    # Ensures the factor remains stable for the long-only book simulator by normalizing cross-section
    return RANK(final_signal)