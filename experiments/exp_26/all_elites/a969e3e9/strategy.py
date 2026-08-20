from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Multi-horizon momentum via TS_CORR to avoid rigid weights
    # Using rolling correlation of returns vs prior periods identifies trends
    mom20 = TS_CORR(ret, ret.shift(20), 60)
    mom60 = TS_CORR(ret, ret.shift(60), 120)
    momentum = (mom20 + mom60) / 2.0

    # 2. Overnight Gap factor: (Open / Close_prev) - 1
    # Captures informational drift separate from intraday microstructure noise
    prev_c = SHIFT(c, 1)
    overnight_gap = (o / (prev_c + 1e-9)) - 1

    # 3. Amihud-inspired Liquidity Filter: Value / Abs(Return)
    # Lower value/ret ratio indicates higher price impact for given volume
    amihud = val / (ret.abs() + 1e-9)
    liquidity_filter = ZSCORE(amihud.rolling(20).mean())

    # 4. Composite Factor: Momentum + Gap, conditioned by liquidity
    # Liquidity filter helps isolate high-conviction institutional moves
    raw_alpha = (momentum + overnight_gap) * (1 + liquidity_filter)

    # 5. Smoothing: 40-day EMA to lower signal turnover and align with structural regimes
    smoothed = EMA(raw_alpha, span=40)

    # Return the wide factor (begin x secid) for the harness to rank
    return ZSCORE(smoothed)