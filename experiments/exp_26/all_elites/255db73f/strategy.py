from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Combined mechanism: VWAP-pressure (microstructure) + EMA-smoothed Reversal.
    Focuses on beta-neutral performance by conditioning on turnover and VWAP deviation.
    """
    # Extract pricing components
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # VWAP pressure: Deviation of price from volume-weighted benchmark.
    # Indicates if price is pushed away from volume-heavy levels (likely to mean-revert).
    vwap_pressure = (c / vwap - 1.0)
    
    # Normalize pressure across the cross-section to maintain beta-neutrality.
    p1 = RANK(vwap_pressure)
    
    # Signal smoothing: Use EMA to extend information horizon beyond 1 bar.
    # This reduces signal churn (signal_turnover_ann) and increases rank_ic decay.
    p2 = EMA(p1, 20)
    
    # Liquidity conditioning: dampen signal for illiquid tickers to reduce noise.
    # Using turnover (volume/shares) if available, or value as a proxy.
    liq = RANK(val)
    
    # Final factor: Combine pressure signal with liquidity weight.
    # We flip the sign for reversal targeting.
    factor = SCALE(-1.0 * p2 * liq)
    
    return factor