from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility (60-day EMA)
    # Captures intraday price variance with lower noise than raw returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Amihud liquidity proxy (60-day EMA)
    # Measures cost of trading relative to liquidity
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Captures gap mean-reversion
    # Helps capture initial session price discovery alpha
    gap_signal = -1.0 * (o / cp - 1.0)

    # 4. Microstructure Alpha: Combine risk and liquidity
    # Liquidity risk premium: assets that are expensive to trade relative to their volatility
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # 5. Macro-regime: 60-day relative strength vs market
    # Replaced sluggish 252-bar trend with a more responsive 60-bar signal
    price_ma = c.rolling(60).mean()
    rel_strength = np.sign(c / price_ma - 1.0)

    # 6. Integrated Alpha Construction
    # Combine microstructure risk with directional regime tilt and overnight reversal
    raw_alpha = (micro_signal * rel_strength) + (ZSCORE(gap_signal) * 0.5)

    # 7. Standardize and return for stable cross-sectional ranking
    return ZSCORE(raw_alpha)