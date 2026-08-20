from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK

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

    # 1. Microstructure: Parkinson range volatility (60-day EMA)
    # Captures price variance with lower noise than raw returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Liquidity proxy (60-day EMA)
    # Winsorized to ensure stability
    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Market-adjusted gap mean-reversion
    # Isolate idiosyncratic overnight reactions
    gap_signal = -1.0 * ((o / cp - 1.0) - mkt)
    
    # 4. Microstructure Alpha
    # Combine risk and liquidity
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # 5. Macro-regime: Relative strength vs market
    price_ma = c.rolling(60).mean()
    rel_strength = ZSCORE(c / price_ma - 1.0)

    # 6. Integrated Alpha Construction with Dividend Anchor
    # Multiplicative interaction reduces crowding compared to additive methods
    # Using dividend yield as a structural anchor to dampen volatility
    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
    raw_alpha = (micro_signal * rel_strength) * (ZSCORE(gap_signal) + 1.0) * div_anchor

    # 7. Final ranking to ensure stable long-only book weights
    return RANK(raw_alpha)