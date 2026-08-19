from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG, TS_STD, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate liquidity pressure proxy (VWAP vs price)
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)

    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()

    # Beta-residualization: compute trailing 250-bar beta to isolate stock-specific alpha
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret

    # Intraday microstructure signal: volatility-normalized overnight gap reversal
    gap = (op / SHIFT(c, 1)) - 1
    gap_std = TS_STD(gap, 20) + 1e-6
    norm_overnight_gap = gap / gap_std

    # Macro sensitivity bias: modulate signal based on recent FX trend
    macro_bias = SIGN(DELTA(usdrub, 20))

    # Combine idiosyncratic reversal with gap-reversal, scaled by liquidity and noise
    # Use a longer window for the idiosyncratic reversal component for stability
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - norm_overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    raw_signal = raw_signal * macro_bias

    # Apply DECAYLINEAR(200) to significantly reduce churn and stabilize long-only ranking
    smoothed_signal = DECAYLINEAR(raw_signal, 200)

    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)