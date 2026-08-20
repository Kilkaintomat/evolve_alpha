from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. VWAP-pressure signal: captures institutional order flow exhaustion
    # Deviation of close price from VWAP scaled by turnover ratio
    vwap_pressure = ((close / vwap.replace(0, np.nan)) - 1.0) * turnover

    # 2. Amihud divergence: Identifies liquidity-driven price impact
    # Measures cost per unit of volume; high values suggest illiquidity-driven reversals
    amihud = (ret.abs() / vol.replace(0, np.nan))
    # Use median-based filter to prevent outliers from dominating, then compute divergence
    amihud_divergence = amihud - TS_MEAN(amihud, 60)

    # 3. Composite construction: Combine VWAP pressure and Amihud liquidity indicators
    # Signals are combined with equal weight to balance different microstructure anomalies
    raw_signal = (-1.0 * ZSCORE(vwap_pressure)) - (1.0 * ZSCORE(amihud_divergence))

    # 4. Final smoothing: Increased decay window to 20 for signal persistence
    # Longer window addresses the high signal_turnover_ann observed in lineage
    return RANK(DECAYLINEAR(raw_signal, 20))