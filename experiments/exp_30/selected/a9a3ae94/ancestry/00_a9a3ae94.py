from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # Captures price dislocation during non-trading hours
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Normalize volume for abnormal institutional intensity
    # 60-bar window provides a stable baseline for liquidity events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    
    # Distance-to-high component: captures medium-term momentum/reversal anchor
    # This helps break reliance on noisy overnight gaps alone
    dist_to_high = close / TS_MAX(high, 252).replace(0, 1e-6)

    # Mechanism: Combine gap reversal with trend-relative momentum
    # We bet against the gap, modulated by liquidity, and add a trend anchor
    raw_signal = -1.0 * gap / (1.0 + volume_ratio) + 0.5 * dist_to_high

    # Smooth with an expanded 120-bar DECAYLINEAR window
    # This addresses high signal turnover (parent turnover was 230+)
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Return ZSCORE to provide a stable, cross-sectionally ranked signal
    return ZSCORE(smoothed_signal)