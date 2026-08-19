from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Idiosyncratic return calculation using 250-bar trailing beta
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret

    # Volatility normalization: 60-bar Parkinson volatility to scale momentum intensity
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)

    # Momentum factor: 60-bar trend to capture structural persistence
    momentum = EMA(res_ret, 60) * vol_scaler

    # Microstructure: Overnight gap reversal, normalized by volume turnover to weight by liquidity
    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
    liquidity_weight = 1.0 / (turnover.rolling(60).median() + 1e-9)
    gap_reversal = -overnight_gap * liquidity_weight

    # Combine momentum and gap reversal with ZSCORE for stability
    combined_raw = ZSCORE(momentum) + ZSCORE(gap_reversal)

    # Final smoothing with 40-bar DECAYLINEAR to ensure signal stability and reduce turnover
    smoothed_alpha = DECAYLINEAR(combined_raw, 40)

    # Return final ZSCORE ranking
    return ZSCORE(smoothed_alpha)