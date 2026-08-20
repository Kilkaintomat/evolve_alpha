from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpacking core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 60-day decaying vol-adjusted return
    # Using ZSCORE for better cross-sectional stability
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Liquidity Shock: Amihud sensitivity to funding stress
    # Captured as a return/liquidity ratio to identify distressed order flow
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: VWAP pressure
    # Captures institutional order-flow execution bias
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Regime-Adaptive Volatility Gate: Parkinson proxy
    # ZSCORE conversion filters abnormal volatility more effectively than static ranking
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))

    # 5. Overnight Momentum: Gap signal gated by 60-day range
    # Reduces noise by measuring gap relative to recent price amplitude
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_rel = gap / (TS_MEAN((high - low).abs(), 60) + 1e-9)

    # 6. Synthesis: Blended components with EMA(8) smoothing
    # Lowering smoothing (EMA 8) improves signal recency and Martin ratio consistency
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(liq_shock) + 0.2 * ZSCORE(pressure) + 0.2 * ZSCORE(gap_rel)) * vol_gate

    # Final cross-sectional RANK to maintain stationarity and B2-projection compatibility
    return RANK(EMA(raw_signal, 8))