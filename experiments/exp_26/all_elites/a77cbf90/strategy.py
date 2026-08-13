from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract wide-format market and security data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Idiosyncratic return: Remove beta to ensure beta-neutrality
    # Use 252-day trailing beta estimation with 1-day lag to avoid lookahead
    beta = REGBETA(ret, mkt_ret, 252)
    idio_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Microstructure: Overnight vs Intraday gap
    # Captures mean reversion in short-term liquidity, orthogonal to pure momentum
    overnight_gap = (o / c.shift(1)) - 1
    intraday_gap = (c / o) - 1
    micro_signal = intraday_gap - overnight_gap

    # 3. Liquidity pressure: Volume-price trend correlation
    # Uses 60-day window to identify stocks where volume supports the price trend
    vol_ma = EMA(vol, 60)
    rel_vol = vol / (vol_ma + 1e-9)

    # 4. Path quality: Volatility normalization
    # Parkinson range provides a robust proxy for intraday range volatility
    parkinson_range = (np.log(h / (l + 1e-9)))**2
    vol_norm = parkinson_range.rolling(252).mean().pow(0.5)

    # 5. Composite signal synthesis
    # Multi-component interaction: idio_ret provides trend, rel_vol adds conviction,
    # micro_signal exploits microstructure, and vol_norm prevents volatility-driven noise
    raw_signal = (idio_ret * rel_vol * micro_signal) / (vol_norm + 1e-9)

    # 6. Smoothing
    # Apply 10-day EMA to lower turnover and meet the turnover regularizer target
    return EMA(raw_signal, 10)