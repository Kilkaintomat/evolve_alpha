from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_STD, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data for price momentum and volume pressure analysis
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    # Compute 30-day price momentum signal
    dc = c - SHIFT(c, 1)
    momentum = TS_SUM(GREATER(dc, 0.0), 30) / (TS_SUM(dc.abs(), 30) + 1e-12)
    # Volume-pressure adjustment: favor momentum where turnover is relatively high
    v_pressure = RANK(v)
    # Macro-conditioning: scale by inverse USDRUB volatility to dampen exposure during high-FX-vol regimes
    fx_vol = TS_STD(fx, 60)
    macro_adj = 1.0 / (fx_vol + 1e-6)
    # Combine into a composite factor: momentum conditioned by volume interaction and macro-volatility
    # The interaction between momentum and volume filter differentiates the signal from pure price-clones
    return RANK(momentum * v_pressure * macro_adj)