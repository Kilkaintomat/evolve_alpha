from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate VWAP pressure (close vs vwap)
    # This signals micro-trend exhaustion or institutional flow
    vwap_pressure = (close - vwap) / (vwap + 1e-12)
    
    # Use EMA to keep the signal 'slow and smooth' for low turnover (63 bars is ~3 months)
    # EMA is preferred over simple SMA for smoother rank transitions
    smoothed_signal = EMA(vwap_pressure, 63)
    
    # Beta-residualize against IMOEX to focus on idiosyncratic stock alphas
    # REGBETA captures the sensitivity to the market
    beta = REGBETA(ret, mkt_ret, 63)
    residual_alpha = smoothed_signal - (beta * mkt_ret)
    
    # Return the wide signal matrix
    return residual_alpha