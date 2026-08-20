from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: price, volume, and macro FX indicator
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence
    # Captures liquidity imbalance pressure; ZSCORE normalizes cross-sectionally
    micro = ZSCORE((v - c) / c)
    
    # 2. Volatility-adjusted Momentum
    # Normalizing return by rolling volatility captures risk-adjusted drift
    vol_adj = r.rolling(20).mean() / (TS_STD(r, 20) + 1e-6)
    mom = ZSCORE(vol_adj)
    
    # 3. Macro-regime filter (USDRUB trend)
    # If the FX trend is positive, we flip the signal to act as a hedge during currency-driven stress
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    regime_mult = (fx_trend > 0).astype(int) * 2 - 1
    
    # 4. Amihud-based Liquidity Penalty
    # Penalizes stocks with high price impact; volume is a proxy for liquidity
    # Higher turnover relative to EMA(vol) indicates better liquidity.
    liq_factor = vol / (EMA(vol, 60) + 1e-6)
    
    # 5. Composite signal construction
    # Combining microstructure flow and momentum, modulated by macro-trend and liquidity conviction
    raw_signal = (0.5 * micro + 0.5 * mom) * regime_mult * liq_factor
    
    # 6. Smooth to reduce signal turnover regularizer penalty
    # EMA-20 provides a balance between responsiveness and stability
    smoothed = EMA(raw_signal, 20)
    
    # 7. Final cross-sectional rank
    return RANK(smoothed)