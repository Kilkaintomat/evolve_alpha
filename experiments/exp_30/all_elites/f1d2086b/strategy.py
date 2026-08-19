from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price, volume, and market data
    # Using unstack to convert (begin, secid) to (begin x secid) wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Microstructure proxy: VWAP/Close divergence captures potential institutional
    # accumulation/distribution pressure. A ratio > 1 suggests upward pressure.
    micro_signal = (vwap / close) - 1.0
    
    # Liquidity conditioning: scale signal by relative volume to isolate high-conviction events.
    # Using 60-bar rolling mean for ADV to ensure stability.
    adv60 = TS_MEAN(volume, 60)
    rel_volume = volume / (adv60 + 1e-9)
    
    # Combine: signal is magnified when trading volume is higher than recent history.
    # This filters out low-volume noise which often lacks predictive alpha.
    liquidity_conditioned_signal = micro_signal * rel_volume
    
    # Apply DECAYLINEAR smoothing to reduce churn and enforce persistence.
    # 40-bar decay window to balance responsiveness and turnover costs.
    # DECAYLINEAR is preferred over EMA to lower signal turnover and improve RankICIR.
    smoothed_factor = DECAYLINEAR(liquidity_conditioned_signal, 40)
    
    return smoothed_factor