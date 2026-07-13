from __future__ import annotations

import pandas as pd

from helper import (
    EMA,
    RANK,
    REGBETA,
    TS_RANK,
    TS_MEAN,
    SHIFT,
    DECAYLINEAR,
    SIGN
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series from the multi-indexed wide panel
    # Using correct capitalizations/keys as detailed in instructions
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid") # physical turnover ratio (vol / shares outstanding)
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Beta-residualize the VWAP returns to isolate idiosyncratic trend movements
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    # Estimate rolling 250-day beta to remove market-wide moves cleanly
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    # Calculate pure idiosyncratic residual returns and build a stationary price path
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 3. Calculate stable overnight pricing pressure gaps
    prev_close = SHIFT(close_price, 1)
    overnight_gap = open_price / prev_close.where(prev_close > 0) - 1.0
    # Smooth overnight gap over 21 days for directional stability
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    # 4. Physical liquidity filter based on stable turnover ratio
    # Trailing 120-day rank of physical turnover to capture liquidity regimes cleanly
    turnover_rank = TS_RANK(turnover, 120)

    # 5. Blend trend deviations over multiple horizons using linear decay weights
    blend = None
    horizons = (60, 90, 120, 180, 250)
    total_weight = 0.0

    for i, lag in enumerate(horizons):
        # Calculate deviation of residual cumulative price from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # Condition residual trend on both physical turnover regimes and overnight gaps
        conditioned_signal = trend_dev * turnover_rank * gap_direction
        
        # Assign linear decay-like weights to horizons to emphasize shorter/medium-term trends
        weight = float(len(horizons) - i)
        weighted_signal = RANK(conditioned_signal) * weight
        
        if blend is None:
            blend = weighted_signal
        else:
            blend = blend + weighted_signal
        total_weight += weight

    # Average of weighted signals
    avg_signal = blend / total_weight

    # 6. Smooth the final rank with a 60-day EMA to dramatically lower turnover
    smoothed_factor = EMA(RANK(avg_signal), 60)

    # Clean cross-sectional ranking output
    return RANK(smoothed_factor)