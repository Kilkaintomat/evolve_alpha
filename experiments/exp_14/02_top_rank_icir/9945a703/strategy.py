from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, and macro fields
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Re-estimate the robust Betting-Against-Beta signal (63-bar quarterly window)
    # Low-beta stocks consistently outperform on a risk-adjusted basis in MOEX
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Calculate stabilized overnight gap
    # Overnight gap captures international context and domestic opening sentiment
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-5)

    # 4. Calculate stabilized intraday pressure using 21-day rolling volatility
    # This replacement of (high - low) prevents extreme near-zero division spikes
    vol_21 = TS_STD(c, 21) + 1e-5
    intraday_press = (c - o) / vol_21

    # 5. Build high-conviction liquidity conditioning from turnover surge
    # Comparing short-term (10-day) to medium-term (63-day) turnover
    turnover_surge = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 63) + 1e-5)
    norm_surge = ZSCORE(turnover_surge)

    # 6. Synthesize the price pressure, conditioned by transaction conviction
    # We weight the intraday pressure with the normalized volume surge
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_press) * ZSCORE(norm_surge)

    # 7. Form the multi-factor signal interaction
    # Multiplicative interaction amplifies high-conviction low-beta setups
    combined_signal = ZSCORE(low_beta_rank) * ZSCORE(price_pressure)

    # 8. Smooth with a longer DECAYLINEAR window (60 bars) to control portfolio churn
    # Slower signals preserve edge and prevent erosion via T+2 execution drag
    smoothed_signal = DECAYLINEAR(combined_signal, 60)

    # 9. Return cross-sectional rank
    return RANK(smoothed_signal)