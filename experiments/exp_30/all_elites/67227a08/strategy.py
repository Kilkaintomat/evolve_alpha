from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, SIGN, DELTA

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
    turnover = panel['turnover'].unstack('secid')
    ruonia = panel['ruonia']  # Scalar series (same for all names)

    # 1. Macro-regime bias: multiply signal by SIGN of interest rate trend
    # This adjusts the factor's sensitivity to rate environments
    macro_bias = SIGN(DELTA(ruonia, 20)).unstack('secid')

    # 2. Liquidity pressure proxy with dynamic normalization
    # Normalizing turnover by its own 60-bar mean to highlight abnormal volume
    vwap = val / (vol + 1e-9)
    liquidity_pressure = (vwap / (adj_c + 1e-9)) * (turnover / turnover.rolling(60).mean())

    # 3. Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()

    # 4. Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret

    # 5. Intraday microstructure signal: overnight gap reversal
    overnight_gap = (op / SHIFT(c, 1)) - 1

    # 6. Combined signal with macro bias and liquidity/volatility dampening
    # Using rolling(60).min() as a robust idiosyncratic reversal target
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6)) * macro_bias

    # 7. Apply 150-bar DECAYLINEAR to enforce persistence and reduce churn
    smoothed_signal = DECAYLINEAR(raw_signal, 150)

    # 8. Cross-sectional ranking for stable, long-only book execution
    return ZSCORE(smoothed_signal)