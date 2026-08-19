from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate baseline returns and beta-neutral returns
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret

    # Calculate microstructure components
    overnight_gap = (op / SHIFT(c, 1)) - 1
    vwap = val / (vol + 1e-9)
    liquidity_pressure = (vwap / (adj_c + 1e-9)) - 1

    # Orthogonalize overnight gap against the beta-neutral reversal trend to isolate independent alpha
    # We use a 60-bar window for the regression to keep the signal responsive
    gap_beta = REGBETA(overnight_gap, beta_neutral_ret, 60)
    orthogonal_gap = overnight_gap - (gap_beta.shift(1) * beta_neutral_ret)

    # Combine signals: reversal trend + orthogonalized gap - liquidity pressure
    raw_alpha = beta_neutral_ret.rolling(60).min() + orthogonal_gap - liquidity_pressure

    # Dynamic liquidity scaling: detect abnormal turnover to filter unreliable signal regimes
    relative_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    scaled_alpha = raw_alpha / (relative_turnover + 1e-9)

    # Increase decay window to 250 bars to reduce turnover penalty drastically
    # This forces the factor to be a long-term structural ranker rather than a high-churn trader
    smoothed_signal = DECAYLINEAR(scaled_alpha, 250)

    # Final cross-sectional ranking ensures stability and long-only feasibility
    return ZSCORE(smoothed_signal)