from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Beta-residual returns to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Microstructure component: price divergence from VWAP
    # This captures intraday mean-reversion signals relative to the day's average cost
    price_vwap_div = (close / (vwap + 1e-9)) - 1

    # Volatility component: range-based volatility (high/low proxy)
    # Normalizes signal strength based on the day's realized range
    range_vol = (high / (low + 1e-9)) - 1
    
    # Combining reversal signals with idiosyncratic return momentum
    # Using a shorter 5-bar decay to capture faster microstructure alpha
    # rather than the long-lagged 20-bar trend
    signal = - (price_vwap_div * 0.7) + (res_ret * 0.3)
    
    # Scaling by inverse volatility to prioritize high-conviction moves
    # while avoiding noise in low-volatility periods
    scaled_signal = signal / (range_vol.rolling(10).mean() + 1e-9)

    # Final smoothing with shorter EMA to improve decay horizon and reduce churn
    # compared to the original 20-bar SMA/EMA combination
    alpha = EMA(scaled_signal, 5)

    # ZSCORE returns the cross-sectional ranking
    return ZSCORE(alpha)