from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary data fields
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure Friction: Corwin-Schultz spread proxy (high/low ratio)
    # Provides a measure of liquidity friction/spread, which is less crowded than price-volume distance.
    # Using a 5-day rolling window to capture current microstructure shifts.
    h_l_ratio = (h / l).rolling(5).mean()
    spread = (h_l_ratio - 1) / 1.0
    
    # 2. Mean Reversion Signal: Deviation of price from volume-weighted typical price (TP)
    # TP captures the average price level, while volume weighting filters noise.
    tp = (h + l + c) / 3
    vw_tp = TS_MEAN(tp * v, 20) / (TS_MEAN(v, 20) + 1e-9)
    rev_signal = (tp - vw_tp) / (tp + 1e-9)
    
    # 3. Combine microstructure and mean reversion, normalizing for stability.
    # We utilize volatility (20-day) to scale the combined signal.
    vol = TS_STD(panel['ret'].unstack('secid'), 20) + 1e-9
    combined = (rev_signal - spread) / vol
    
    # 4. Persistence Control: Apply DECAYLINEAR to lower turnover.
    # 40-bar decay window balances information lag with cost reduction.
    smoothed = DECAYLINEAR(combined, 40)
    
    # 5. Final RANK to keep the signal stationary and cross-sectionally stable.
    return RANK(smoothed)