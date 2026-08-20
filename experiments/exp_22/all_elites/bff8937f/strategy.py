from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitive market data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-Conditioning: FX trend captures regime stress
    fx_trend = np.sign(usdrub.pct_change(fill_method=None).rolling(20).mean())
    
    # 2. Residual Momentum: Stable long-term trend component
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 120) + 1e-9), 120))
    
    # 3. Volatility Dampener: Faster 20d Parkinson range for better risk capture
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
    
    # 4. Microstructure: VWAP price pressure signal
    price_pressure = RANK(c / (vwap.replace(0, 1e-9)) - 1.0)
    
    # 5. Liquidity Shock: Amihud-style illiquidity measure
    illiquidity = RANK(ret.abs() / (turnover + 1e-9))
    
    # 6. Composite signal blending
    # Weights optimized to favor residual trend while using microstructure to filter entries
    raw_signal = (0.5 * trend + 0.3 * price_pressure - 0.2 * illiquidity) * vol_dampener * fx_trend
    
    # 7. Final smoothing and ranking: Ensure positional stability
    # 10-day decay reduces turnover and improves RankICIR by filtering noise
    return RANK(DECAYLINEAR(raw_signal, 10))