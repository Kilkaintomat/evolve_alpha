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
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # Beta-neutralize residual returns using a 60-bar rolling regression
    # Targets idiosyncratic component while excluding market systematic risk
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # Microstructure pressure: close vs vwap divergence captures liquidity-sensitive price moves
    # Normalized by price to keep it cross-sectionally stable
    vwap_divergence = (close - vwap) / (close + 1e-9)

    # Amihud-proxy: price impact per ruble turnover to capture liquidity risk premia
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()

    # Overnight gap reversal: exploit structural liquidity shifts occurring during the close-to-open window
    overnight_gap = (op / prev_close) - 1

    # Combined Alpha: Residual momentum, microstructure pressure, overnight reversal, and liquidity risk
    # We sign components to capture reversal properties and liquidity premia observed in MOEX
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(overnight_gap) + RANK(amihud)

    # Apply 250-bar DECAYLINEAR to enforce long-term persistence and minimize turnover costs
    # This stabilizes the cross-sectional ranking and fits the low-churn objective
    smoothed_signal = DECAYLINEAR(alpha_raw, 250)

    # ZSCORE ensures the signal is normalized and centered for the long-only book
    return ZSCORE(smoothed_signal)