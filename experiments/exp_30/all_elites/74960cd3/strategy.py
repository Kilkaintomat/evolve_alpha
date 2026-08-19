from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    op = panel['open'].unstack('secid')
    prev_c = SHIFT(panel['close'].unstack('secid'), 1)

    # Idiosyncratic return: beta-residualized to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Overnight gap signal: captures sentiment persistence from previous close to today's open
    overnight_gap = (op / (prev_c + 1e-9)) - 1

    # Amihud liquidity measure: use rolling median to reduce noise in liquidity scaling
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)

    # Reversal anomaly: Combine res_ret with overnight gap (negated for mean-reversion)
    # We prioritize mean-reversion on idiosyncratic trends
    raw_signal = (-res_ret - overnight_gap) * liquidity_scaler

    # Faster smoothing (10-bar EMA) to improve responsiveness and reduce signal decay
    smoothed_alpha = EMA(raw_signal, 10)

    # Final cross-sectional ranking for robust tail-signal book construction
    return ZSCORE(smoothed_alpha)