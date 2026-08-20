from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Overnight Gap
    # Use USDRUB trend to condition gap sign, capturing currency-linked risk shifts
    usd_trend = EMA(usdrub.pct_change(20), span=60)
    gap = (open_p / close.shift(1) - 1) * np.sign(usd_trend)

    # 2. Amihud-style Liquidity/Illiquidity Proxy
    # Captures price impact per unit of ruble turnover; acts as a structural signal
    amihud = abs(ret) / (val + 1e-9)
    liquidity_signal = -RANK(amihud.rolling(20).mean())

    # 3. Short-term Reversion
    # Captures exhaustion via 5-day return rank
    reversion = -RANK(TS_RANK(ret, 5))

    # 4. Volatility-Adjusted Institutional Flow
    # Price-volume correlation helps identify flow-backed trends
    flow = RANK(CORR(ret, val, 30))

    # 5. EMA-based Liquidity Gating
    # Scaling by EMA volume reduces sensitivity to daily micro-shocks
    vol_ema = EMA(vol, span=60)
    rel_vol = vol / (vol_ema + 1e-9)

    # 6. Composite Signal: Combine diverse drivers
    # Additive blend of microstructure, momentum, and macro-conditioned gap
    raw_signal = (gap + liquidity_signal + reversion + flow) * rel_vol

    # 7. Temporal Decay: Increased smoothing to reduce turnover costs
    # EMA decay provides signal persistence consistent with T+1 execution
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional ranking
    return RANK(smoothed)