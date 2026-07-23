from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack panel data into wide (begin x secid) frames for daily cross-sectional computations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate beta-neutralized idiosyncratic returns (63 bars) to remove IMOEX exposure
    # This forces the signal to capture company-specific momentum rather than market beta
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Compute signed liquidity shock as (volume - EMA_vol) / TS_STD(volume)
    # This captures abnormal liquidity surges standardized by local volatility,
    # providing a robust signal for trend persistence across different volatility regimes
    ema_vol = EMA(vol, 63)
    vol_std = TS_STD(vol, 63)
    liq_shock = (vol - ema_vol) / (vol_std + 1e-12)
    
    # Construct the final factor as the interaction between idiosyncratic return and liquidity shock
    # This prioritizes trends supported by meaningful liquidity, reducing noise-driven signals
    raw_signal = resid_ret * liq_shock
    
    # Final EMA pass (90 days) to ensure rank stability and keep signal turnover under the penalty threshold
    # Longer smoothing window (90 days) is chosen to align with the fitness constraints for slow, stable rankings
    return EMA(raw_signal, 90)