from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_STD, EMA, DELTA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Load adjusted prices and transactional metrics in wide format
    # Using adj_close everywhere to maintain consistency and prevent split-induced distortions
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid").fillna(px)
    turnover = panel["turnover"].unstack("secid").fillna(0.0)
    
    # 2. Medium-term path quality trend component (80 days)
    # Normalizing distance to average by rolling volatility filters out high-noise regimes
    slow_ma = TS_MEAN(px, 80)
    slow_vol = TS_STD(px, 80)
    path_quality = (px - slow_ma) / (slow_vol + 1e-8)
    
    # 3. Volume-weighted price pressure (Close vs. VWAP)
    # Captures institutional buying pressure towards the end of the trading session
    px_pressure = (px - vwap) / vwap.replace(0.0, np.nan)
    px_pressure = px_pressure.fillna(0.0)
    
    # Sign-conditioned volume flow trend over 40 days to capture persistent accumulation/distribution
    signed_flow = SIGN(px_pressure) * turnover
    stable_flow = EMA(signed_flow, 40)
    flow_trend = DELTA(stable_flow, 40)
    
    # 4. Short-term Reversal Anchor (5-day overextension)
    # Used to delay entries during short-term overextended spikes, enhancing execution entry points
    reversal_anchor = DELTA(px, 5) / (TS_STD(px, 5) + 1e-8)
    
    # 5. Additive Combination using Cross-Sectional Zscores
    # This avoids the strict zeroing-out bias of the multiplicative RANK approach
    z_path = ZSCORE(path_quality)
    z_flow = ZSCORE(flow_trend)
    z_rev = ZSCORE(reversal_anchor)
    
    # Score rewards stable trend and volume accumulation while fading short-term overextension
    raw_signal = z_path + z_flow - 0.5 * z_rev
    
    # 6. Smooth the final signal with a slower DECAYLINEAR window (45 days) to control turnover
    # Slowing down the ranking directly preserves the Martin score from transaction fee penalties
    factor = DECAYLINEAR(RANK(raw_signal), 45)
    
    return factor