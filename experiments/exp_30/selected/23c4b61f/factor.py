from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    op = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # Beta-neutralize residual returns using a 60-bar rolling regression
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # Microstructure pressure: close vs vwap divergence captures liquidity-sensitive price moves
    # Normalized by price to keep it cross-sectionally stable
    vwap_divergence = (close - vwap) / (close + 1e-9)

    # Overnight gap reversal: exploit structural liquidity shifts occurring during the close-to-open window
    overnight_gap = (op / prev_close) - 1

    # Combined Alpha: Residual momentum, microstructure pressure, and overnight reversal
    # We subtract divergence and gap to capture reversal properties observed in MOEX microstructure
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(overnight_gap)

    # Apply 120-bar DECAYLINEAR to enforce persistence and reduce turnover costs
    # This stabilizes the cross-sectional ranking significantly
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)

    # ZSCORE ensures the signal is normalized and centered for the long-only book
    return ZSCORE(smoothed_signal)