from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    # Use adj_close for path quality indicator
    c = panel['adj_close'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy as a liquidity measure
    # Uses 60-day window to reduce noise compared to 20-day
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Residualization: Isolate idiosyncratic liquidity components
    # REGBETA captures the market-linked liquidity component; we keep the residual
    beta = REGBETA(cs_spread, mkt_ret, 252)
    idiosyncratic_liq = cs_spread - beta * mkt_ret

    # 3. Path Quality: Distance to 252-day high
    # Provides a structural trend component distinct from microstructure
    dist_to_high = (c - TS_MAX(c, 252)) / (TS_MAX(c, 252) + 1e-9)

    # 4. Regime Mapping: Continuous tanh filter
    # Replaces binary sign() with tanh for smooth transitions across cycles
    mkt_trend = EMA(mkt_ret, 60) - EMA(mkt_ret, 252)
    regime_filter = np.tanh(mkt_trend * 10)

    # 5. Composite Alpha Construction
    # Interaction of idiosyncratic liquidity and path-quality, signed by market regime
    raw_signal = -1.0 * (RANK(idiosyncratic_liq) + RANK(dist_to_high)) * regime_filter

    # 6. Smoothing: Increase smoothing to 120 days to ensure low churn
    # Higher smoothing is necessary to keep signal_turnover_ann below 10x
    final_alpha = DECAYLINEAR(raw_signal, 120)

    # Return final cross-sectional rank for long-only book
    return RANK(final_alpha)