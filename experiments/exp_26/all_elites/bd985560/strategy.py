from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack indicators for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_v = panel['value'].groupby('begin').sum().rolling(20).mean() # Market turnover as macro liquidity proxy

    # 1. Microstructure: Overnight gap for short-term sentiment
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: Divergence between close and VWAP
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Liquidity-Beta Filter: Correlation of volume to market-wide turnover
    # Helps isolate stocks sensitive to systemic microstructure shocks
    liq_beta = CORR(v, mkt_v.reindex(c.index, axis=0), 20)
    
    # 4. Composite: Combine gap and intraday pressure with liquidity sensitivity
    # Weight gap higher as it is a pure microstructure signal
    raw_alpha = (gap * 0.6 + intraday * 0.4) * (1 + liq_beta)
    
    # 5. Smoothing: Increased span to 40 to satisfy turnover constraints
    smoothed = EMA(raw_alpha, 40)
    
    # 6. Volatility-normalized rank penalty to force stability
    # Dividing by TS_STD makes the penalty adaptive to regime-specific volatility
    z_signal = ZSCORE(smoothed)
    signal_diff = z_signal - SHIFT(z_signal, 1)
    vol_adj_penalty = signal_diff / (TS_STD(z_signal, 20) + 1e-9)
    
    # Final signal constrained by adaptive turnover penalty
    return z_signal - 0.3 * RANK(vol_adj_penalty)