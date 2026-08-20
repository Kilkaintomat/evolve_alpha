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
    turnover = panel['turnover'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # 1. Residual momentum: target idiosyncratic returns to strip beta exposure
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure pressure: close vs vwap divergence normalized by price
    vwap_divergence = (close - vwap) / (close + 1e-9)

    # 3. Overnight gap reversal: exploit microstructure shifts at the open
    overnight_gap = (op / prev_close) - 1

    # 4. Normalize components via ZSCORE before combination to prevent scale imbalances
    # This ensures that residual momentum, pressure, and gaps contribute equally to the ranking
    alpha_raw = ZSCORE(resi_ret) - ZSCORE(vwap_divergence) - ZSCORE(overnight_gap)

    # 5. Liquidity-weighted scaling: penalize alpha in low-liquidity regimes using turnover-based proxy
    # This helps prioritize assets with more robust price formation
    scaled_alpha = alpha_raw * RANK(turnover)

    # 6. Apply 250-bar DECAYLINEAR to enforce long-term persistence and minimize turnover costs
    # A longer window is chosen specifically to lower signal churn (turnover_reg reduction)
    smoothed_signal = DECAYLINEAR(scaled_alpha, 250)

    # Final cross-sectional ranking ensures stability and long-only feasibility
    return ZSCORE(smoothed_signal)