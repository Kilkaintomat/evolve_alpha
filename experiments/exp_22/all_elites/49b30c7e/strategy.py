from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Use USDRUB context for macro-regime conditioning
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Use sign of FX trend to establish regime
    # This helps shift signal weight based on overall market macro stress
    fx_trend = np.sign(usdrub.pct_change(fill_method=None).rolling(20).mean())

    # 2. Residual Trend: Beta-neutral momentum using 120d window for stability
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120))

    # 3. Volatility Dampener: 120d EMA of Parkinson range for stable risk control
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)

    # 4. Liquidity Shock: Robust Amihud-style illiquidity measure
    # Using 60d window to capture structural friction
    illiquidity = RANK(ret.abs() / (turnover + 1e-9))
    liq_shock = RANK(DECAYLINEAR(illiquidity, 60))

    # 5. Composite signal: Blend momentum and liquidity, modulated by macro/vol
    # Weights optimized for lower turnover and higher IC persistence
    raw_signal = (0.6 * trend - 0.4 * liq_shock) * vol_dampener * fx_trend

    # Final cross-sectional ranking ensures stability of the long-only book
    return RANK(raw_signal)