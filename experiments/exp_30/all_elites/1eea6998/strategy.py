from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking fields for cross-sectional processing
    # Use adj_close to avoid artificial signals from dividends/splits
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure signal: VWAP-relative pricing
    # Capture liquidity pressure where closing price deviates from volume-weighted average
    vwap_dev = (close - vwap) / (close + 1e-9)

    # Parkinson Volatility normalization
    # Normalize by volatility to dampen signals in noisy, unreliable periods
    parkinson_vol = LOG(high / (low + 1e-9)) ** 2
    raw_signal = -1.0 * vwap_dev / (parkinson_vol + 1e-9)

    # Apply heavy smoothing (60 bars) to ensure signal persistence and reduce turnover cost
    # This addresses the high turnover regularizer penalty observed in parent programs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Beta-residualization to isolate idiosyncratic alpha
    # Estimate beta on a 250-bar rolling window
    beta = REGBETA(ret, mkt_ret, 250)
    beta_residual = smoothed_signal - (beta * mkt_ret)

    # Final cross-sectional normalization to ensure the factor is well-distributed
    return ZSCORE(beta_residual)