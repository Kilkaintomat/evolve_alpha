from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-Regime Filter: Track USDRUB trend to condition the signal
    # Using a 20-day return to identify currency instability regime
    usdrub_ret = usdrub.pct_change(20)
    regime_filter = np.sign(usdrub_ret)
    
    # 2. Institutional Flow: Return-Volume correlation (15-day window for reactivity)
    # Captures persistent institutional interest rather than noise
    flow = CORR(ret, vol, 15)
    
    # 3. Microstructure: Parkinson Volatility provides robust intraday dispersion
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 4. Amihud Liquidity Impact: Replaces crude abnormal volume
    # Captures price impact per unit of volume to refine institutional intensity
    amihud = (ret.abs()) / (value + 1e6)
    amihud_score = RANK(amihud)
    
    # 5. Composite Signal: Flow interaction modulated by Amihud and volatility
    # Capturing liquidity-constrained price impact events
    raw_signal = (flow * amihud_score) / vol_adj
    
    # 6. Temporal Decay: Shortened to 25 bars to reduce autocorrelation
    # This increases signal sensitivity to incoming residual returns
    smoothed = EMA(raw_signal, span=25)
    
    # 7. Final cross-sectional ranking conditioned by macro-regime
    # Final rank is flipped based on USDRUB regime for broad-market macro exposure
    final_rank = RANK(smoothed) * regime_filter
    
    return final_rank