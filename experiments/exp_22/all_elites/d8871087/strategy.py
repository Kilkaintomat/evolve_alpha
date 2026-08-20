from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume metrics for microstructure analysis.
    # Using VWAP and close to capture liquidity-based price pressure.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Calculate intraday liquidity pressure (VWAP vs Close).
    # This signals institutional participation/pressure that standard momentum misses.
    # We add 1e-9 to prevent division by zero.
    liquidity_pressure = (vwap - c) / (c + 1e-9)

    # Calculate directional price change (up vs down) using DecayLinear.
    # DecayLinear improves signal persistence and reduces churn compared to simple mean.
    # We target a 60-bar decay window to match structural market information.
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    
    up_decay = DECAYLINEAR(up_day, 60)
    dn_decay = DECAYLINEAR(dn_day, 60)

    # The final factor combines directionality with liquidity pressure.
    # The liquidity_pressure acts as a refinement layer on the trend estimate.
    # The resulting factor represents a regime-consistent trend-quality signal.
    factor = (up_decay - dn_decay) + liquidity_pressure

    return factor