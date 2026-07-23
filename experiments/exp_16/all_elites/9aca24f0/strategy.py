from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: returns, market, turnover, and Brent macro for regime conditioning
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Brent price to capture macro-regime shifts

    # 1. Beta-neutral idiosyncratic return (63-bar window)
    # Reduces sensitivity to market-wide momentum clusters
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Normalize by current volatility to account for risk-of-asset
    vol = TS_STD(resid_ret, 63)
    
    # 3. Use turnover as a proxy for liquidity-driven conviction
    # Using turnover (volume/shares) avoids sensitivity to company size
    turnover_norm = turnover / EMA(turnover, 90)
    
    # 4. Define raw signal as idiosyncratic intensity
    raw_signal = (resid_ret * turnover_norm) / (vol + 1e-12)
    
    # 5. Macro-regime tilt: scale by Brent trend to reduce exposure in non-favorable regimes
    # Using 90-day Brent change as a simple proxy for commodity-led market regimes
    brent_trend = (brent - SHIFT(brent, 90)) / (SHIFT(brent, 90) + 1e-12)
    factor = raw_signal * (1.0 + brent_trend)

    # 6. Smooth signal over 90 bars to satisfy turnover constraints (<10x)
    # This provides the necessary persistence and rank-autocorrelation
    return ZSCORE(EMA(factor, 90))