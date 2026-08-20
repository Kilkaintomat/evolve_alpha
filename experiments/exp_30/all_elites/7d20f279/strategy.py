from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, LOG, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate microstructure noise via Parkinson volatility (log-range)
    # This captures price instability which often precedes mean reversion
    vol_proxy = (LOG(high / (low + 1e-9)))**2
    
    # Lead-lag mechanism: interaction between local returns and market returns
    # Captures beta-residual idiosyncratic risk cross-sectionally
    beta = REGBETA(ret, mkt_ret, 60)
    residual_ret = ret - beta.shift(1) * mkt_ret
    market_interaction = residual_ret * mkt_ret.rolling(5).mean()
    
    # Combined signal: liquidity-weighted microstructure signal
    # Using volume to dampen noise in low-liquidity assets
    raw_signal = (vol_proxy * market_interaction) / (vol.rolling(20).median() + 1e-9)
    
    # Smooth with DECAYLINEAR (45 bars) to reduce execution turnover
    # 45-bar window balances recency and stability as per lineage insights
    smoothed_signal = DECAYLINEAR(raw_signal, 45)
    
    # Final cross-sectional ranking to normalize signal across the universe
    # ZSCORE ensures robust relative tail-ranking for the book
    return ZSCORE(smoothed_signal)