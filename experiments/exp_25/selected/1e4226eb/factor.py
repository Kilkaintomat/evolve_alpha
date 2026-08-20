from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility smoothed to reduce noise
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Liquidity proxy using turnover-adjusted Amihud
    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Market-adjusted gap, rank-transformed to prevent outliers
    gap_signal = -1.0 * ((o / (cp + 1e-9) - 1.0) - mkt)
    gap_rank = RANK(gap_signal)
    
    # 4. Microstructure Alpha: Liquidity/Vol ratio, smoothed to improve persistence
    micro_signal = liq_smooth / (vol_smooth + 1e-9)
    micro_rank = RANK(DECAYLINEAR(micro_signal, 20))

    # 5. Macro-regime: Relative strength vs 60-day trend
    price_ma = c.rolling(60).mean()
    rel_strength = RANK(c / (price_ma + 1e-9) - 1.0)

    # 6. Dividend Anchor: Structural anchor to bias toward quality
    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
    
    # 7. Integrated Alpha: Multiplicative rank-based interaction
    # Smooth final signal with 40-bar decay to further enforce turnover discipline
    raw_alpha = (micro_rank * rel_strength) * (gap_rank + 1.0) * div_anchor
    final_output = DECAYLINEAR(raw_alpha, 40)

    # 8. Return final ranking, ensuring stable long-only book weights
    return RANK(final_output)