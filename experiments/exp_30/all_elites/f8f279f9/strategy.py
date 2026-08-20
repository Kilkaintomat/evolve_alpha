from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: Capture price dislocation vs VWAP
    # This measures intraday pressure; high deviation from VWAP signals mean reversion
    pressure = (close / (vwap + 1e-9)) - 1

    # 2. Overnight Gap: Capture structural price jumps
    # Normalize by previous close to get percentage return
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / (prev_close + 1e-6)

    # 3. Volume-Conditioning: Filter noise by identifying abnormal trading intensity
    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    
    # 4. Mechanism: Combined reversal signal scaled by volume-based liquidity
    # We bet against both the pressure and the gap, penalizing the signal when volume is abnormally high
    raw_signal = -1.0 * (pressure + gap) / (1.0 + volume_ratio)

    # 5. Signal Smoothing: Use a 90-bar DECAYLINEAR to improve persistence
    # This balances responsiveness with the 1.0-bar decay horizon, reducing turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 6. Normalize via ZSCORE for cross-sectional ranking
    # Ensures stable portfolio construction in the constrained 50-stock long-only universe
    return ZSCORE(smoothed_signal)