from __future__ import annotations
import pandas as pd
from helper import RANK, LOG, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # Calculate intraday VWAP pressure: (Close / VWAP - 1) captures intraday accumulation
    vwap_pressure = (c / vw) - 1

    # Calculate overnight gap: (Open / Previous Close - 1) captures overnight sentiment
    # Use shift(1) to avoid look-ahead bias
    overnight_gap = (o / c_prev) - 1

    # Parkinsons volatility: (ln(High/Low))^2 / (4*ln(2)) represents intraday volatility
    # Added epsilon 1e-6 to prevent zero-division in low-volatility regimes
    parkinson_vol = (LOG(h / l) ** 2) / (4 * 0.693)
    vol_adj = 1.0 / (parkinson_vol + 1e-6)

    # Non-linear relative turnover baseline using a 60-day rolling median
    # Applying LOG to suppress extreme liquidity spikes that inflate signal noise
    med_turnover = vol.rolling(60).median()
    rel_turnover = LOG(1.0 + (vol / (med_turnover + 1e-6)))

    # Synthesis of signals: combine intraday pressure and overnight gaps
    # Scale by volatility-inverse and relative churn
    raw_signal = (vwap_pressure + overnight_gap) * vol_adj * rel_turnover

    # Decay window of 42 (two-thirds of quarterly) provides stability while responding to regime shifts
    # Prevents autocorrelated churn observed in parent models
    factor = raw_signal.rolling(42).mean()

    # Final ranking across the cross-section to ensure beta-neutral robustness
    return RANK(factor)