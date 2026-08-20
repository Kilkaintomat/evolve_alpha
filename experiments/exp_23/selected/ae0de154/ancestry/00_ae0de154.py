from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data into (time x secid) structure
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Parkinson Range volatility as a liquidity-friction proxy
    # Captured over a 20-day window to smooth structural liquidity suppression
    parkinson = np.log(high / low.replace(0, 1e-8))**2
    liq_friction = parkinson.rolling(20).mean()
    
    # 2. Residual Momentum with Trend Quality filtering
    # Using R-squared (RSQUARE_T) to prioritize high-conviction trends over drift
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
    trend_quality = RSQUARE_T(close, 60)
    momentum_signal = DECAYLINEAR(adj_momentum * trend_quality, 180)

    # 3. Overnight Return (Gap) as complementary alpha component
    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
    
    # 4. Amihud Shock as relative liquidity impact indicator
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = amihud / amihud.rolling(60).mean()
    
    # 5. Composite Alpha Mechanism: All components mapped to RANK space
    # Ensuring cross-sectional stationarity by ranking each sub-component before combination
    raw_signal = RANK(momentum_signal) - 0.4 * RANK(liq_friction) - 0.2 * RANK(amihud_shock) + 0.4 * RANK(overnight_ret)
    
    # 6. Final smoothing (EMA 25): Reducing high-frequency noise while maintaining signal horizon
    smoothed_signal = EMA(raw_signal, 25)
    
    # Return final ZSCORE for consistent long-only book interface
    return ZSCORE(smoothed_signal)