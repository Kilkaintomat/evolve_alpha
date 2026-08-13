from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, LOG, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and macro context for the signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Parkinson Volatility: capture intraday dispersion (high/low range)
    # Using 10-bar window to improve responsiveness to intraday volatility regimes
    parkinson_vol = (LOG(h) - LOG(l))**2
    vol_smooth = EMA(parkinson_vol, 10)
    
    # 2. Intraday Momentum: captures short-term price direction
    # Using 10-day window for faster decay horizon
    momentum = ret.rolling(10).mean()
    
    # 3. Macro-Conditioning: Interaction with USDRUB FX
    # Capture sensitivity to currency regimes which acts as a diversifier
    fx_trend = (usdrub - SHIFT(usdrub, 10)) / (SHIFT(usdrub, 10) + 1e-9)
    
    # 4. Composite Signal: Momentum adjusted by Parkinson Volatility and FX Trend
    # Penalizing high volatility names relative to momentum strength
    # Using ZSCORE to normalize cross-sectionally before ranking
    vol_adj_mom = momentum / (vol_smooth + 1e-9)
    raw_alpha = ZSCORE(vol_adj_mom) * (1 + fx_trend)
    
    # 5. Liquidity Scaling: Log-turnover to prefer liquid, consistent names
    # LOG(v) prevents high-volume noise from dominating the signal
    liq_adj = LOG(v.rolling(10).mean() + 1e-6)
    
    # Integrate signals: combine momentum-volatility-FX with liquidity
    final_signal = raw_alpha * ZSCORE(liq_adj)
    
    # Return RANK to ensure cross-sectional consistency and alignment with book construction
    return RANK(final_signal)