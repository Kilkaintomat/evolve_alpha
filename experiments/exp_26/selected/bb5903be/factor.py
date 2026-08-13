from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    # Use sign-based conflict detection to identify mean-reversion candidates
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Volume-trend correlation: Identify conviction-driven moves
    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)

    # 3. Refined Liquidity conditioning using EMA-smoothed volume-to-ADV
    # Increased smoothing to 90 bars to lower turnover
    adv_ratio = v / EMA(v, 90)
    liq_tilt = 1.0 / (1.0 + RANK(adv_ratio))

    # 4. Signal smoothing (90-bar window to reduce turnover_reg)
    # Increased window to dampen high-frequency noise
    signal = DECAYLINEAR(raw_mom * liq_tilt, 90)
    
    # 5. Beta-neutralization using weighted regression window
    # Use 60-day window for more stable beta estimates than 20-day
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = 0.5 * beta_short + 0.5 * beta_long
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Non-linear volatility scaling
    # Replaced Parkinson ranking with a robust inverse volatility penalty
    # to suppress signals during unstable high-volatility regimes
    v_penalty = 1.0 / (TS_STD(ret, 20) + 1e-9)
    final_alpha = neutral_alpha * v_penalty
    
    # Final cross-sectional output ensures consistent ranking across the universe
    return ZSCORE(final_alpha)