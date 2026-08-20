from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume data from panel
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Capture the microstructure divergence: how far price drifts from daily VWAP
    # This is a proxy for liquidity-driven overreaction
    div = (close - vwap) / close

    # Smoothen the signal using DECAYLINEAR to reduce daily churn and improve signal persistence
    smooth_div = DECAYLINEAR(div, 10)

    # Condition reversal on long-term trend (252-day return sign)
    # Only trade mean reversion if it aligns with or neutralizes the long-term trend
    trend = (close / close.shift(252)) - 1
    trend_sign = (trend > 0).astype(float) * 2 - 1

    # Construct raw factor: negative divergence to capture reversion
    raw_factor = -smooth_div * trend_sign

    # Residualize against market return to focus on stock-specific skill as per harness requirements
    # This reduces sensitivity to market-wide volatility
    beta = REGBETA(ret, mkt, 252)
    residual_factor = raw_factor - (beta.shift(1) * mkt)

    # Scale by realized volatility (20-day) to normalize the cross-section
    vol = TS_STD(ret, 20)
    final_factor = residual_factor / (vol + 1e-9)

    # Return final alpha factor for ranking
    return final_factor