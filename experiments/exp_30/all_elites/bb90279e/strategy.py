from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and gap analysis
    adj_c = panel['adj_close'].unstack('secid')
    op = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Microstructure component: VWAP-Close divergence
    # VWAP estimates true execution price; divergence from close signals imbalance
    vwap = val / (vol + 1e-9)
    vwap_divergence = vwap / (adj_c + 1e-9) - 1.0
    
    # Intraday liquidity structure: overnight gap reversal
    # Captures the tendency for overnight shocks to revert during the main session
    overnight_gap = (op / SHIFT(close, 1)) - 1.0
    
    # Combine microstructure signals
    # Using a simple additive model scaled by cross-sectional normalization
    # We flip the sign of the gap to capture mean reversion
    raw_signal = -1.0 * (vwap_divergence + overnight_gap)
    
    # Apply heavy temporal smoothing to reduce turnover
    # 120-bar DECAYLINEAR provides a stable signal that outlasts the daily execution lag
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # Final cross-sectional ZSCORE to enforce uniform weights and neutral market exposure
    # Coverage is preserved by avoiding full-history stats
    return ZSCORE(smoothed_signal)