from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary raw series for microstructure and residual analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutralize returns: isolate idiosyncratic skill (REGBETA on 252 bars)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Capture intraday execution drift and VWAP deviation as microstructure anomalies
    # Intraday drift captures institutional execution pressure
    intraday_drift = (c / o) - 1.0
    # VWAP dev measures price pressure relative to the average effective price
    vwap_dev = (c / (vwap + 1e-9)) - 1.0

    # 3. Liquidity/Volume Conviction: Use a rolling rank of volume relative to historic median
    # This prevents volume spikes from disproportionately biasing the signal
    v_conviction = RANK(v / TS_MEAN(v, 60))

    # 4. Integrate micro-anomalies with idiosyncratic return and liquidity weighting
    # Goal: identify stocks with strong idiosyncratic price pressure supported by volume
    raw_signal = (RANK(-vwap_dev) + RANK(intraday_drift) + RANK(idiosyncratic_ret)) * v_conviction

    # 5. Apply a 10-bar decay to balance responsiveness and signal stability
    # 10 bars provides enough smoothing to avoid excessive churning while staying agile
    final_factor = DECAYLINEAR(raw_signal, 10)

    # Return final ranking as factor
    return RANK(final_factor)