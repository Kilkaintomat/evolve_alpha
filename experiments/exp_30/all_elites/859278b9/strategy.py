from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide frames for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # Compute 250-bar beta for idiosyncratic return isolation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # Microstructure signals: overnight gap and VWAP-price divergence
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / (v + 1e-9)) - 1

    # Abnormal volume to condition signal strength on institutional intensity
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # Parkinson Volatility as a noise-reduction scaler (60-day lookback)
    parkinson_vol = (hi / (lo + 1e-9)).rolling(60).mean()
    vol_scaler = 1.0 / (parkinson_vol + 1e-9)

    # Composite alpha: combine residual momentum with microstructure signals, scaled by volume and volatility
    # Using negative signs for mean-reversion components as identified in successful strategies
    raw_alpha = (resi_ret - 0.5 * overnight_ret - 0.5 * intraday_pressure) * abnormal_vol * vol_scaler

    # Smoothing with 45-bar DECAYLINEAR to lower turnover and improve recency-weighted fitness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 45)

    # Rank-based cross-sectional normalization ensures robust, centered portfolio weights
    return ZSCORE(smoothed_alpha)