from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    ret = adj_c.pct_change(fill_method=None)

    # Beta-neutralize returns to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Calculate VWAP-to-Close liquidity pressure
    # This captures whether the stock ends the day stronger or weaker than its average trade price
    pressure = (c - vwap) / vwap

    # Combine the residual return with the pressure metric to identify volume-liquidity anomalies
    # The interaction captures price-volume divergence
    signal = resid_ret * pressure

    # Apply DECAYLINEAR to smooth the factor and reduce excessive daily turnover
    # This stabilizes the ranking and minimizes the turnover penalty component of fitness
    smoothed_signal = DECAYLINEAR(signal, 50)

    # Return the cross-sectional rank of the smoothed signal
    return RANK(smoothed_signal)