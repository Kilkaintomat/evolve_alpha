from __future__ import annotations

import pandas as pd

from helper import (
    EMA,
    RANK,
    REGBETA,
    SHIFT,
    SIGN,
    TS_MEAN,
    TS_RANK,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, returns, turnover, and market return series
    vwap = panel["vwap"].unstack("secid")
    # Use scale-invariant turnover instead of raw share volume to capture participation
    turnover = panel["turnover"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Estimate 120-day rolling beta using VWAP returns for smooth, executable beta estimates
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # 3. Compute pure idiosyncratic residual returns and project to cumulative price space
    # Shift beta by 1 day to prevent lookahead of current beta on current returns
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 4. Construct a long-term normalized Turnover Surge factor
    # Turnover rank over 120 days captures active institutional participation regimes
    long_turnover_ma = TS_MEAN(turnover, 120)
    turnover_ratio = turnover / long_turnover_ma.where(long_turnover_ma > 0)
    turnover_surge_rank = TS_RANK(turnover_ratio, 60)

    # 5. Measure overnight opening pressure signed by 21-day smoothed percentage gaps
    # We divide by prior close to ensure scale invariance cross-sectionally
    prior_close = SHIFT(close_price, 1)
    overnight_gap_pct = (open_price - prior_close) / prior_close.where(prior_close > 0)
    smoothed_gap = TS_MEAN(overnight_gap_pct, 21)
    gap_direction = SIGN(smoothed_gap)

    # 6. Accumulate multi-horizon trend deviations with linear decay weight attribution
    # Shorter horizons are prioritized slightly higher, while preserving slow turnover characteristics
    blend = None
    horizons = (60, 90, 120, 180, 250)
    weights = (1.0, 0.8, 0.6, 0.4, 0.2)
    total_weight = sum(weights)

    for lag, weight in zip(horizons, weights):
        # Deviation of idiosyncratic price path from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # Unify trend deviation, scale-invariant turnover surge, and opening gap direction
        conditioned_signal = trend_dev * turnover_surge_rank * gap_direction

        # Rank cross-sectionally for scale stability
        sig_rank = RANK(conditioned_signal)

        # Weighted blend across horizons to focus on recent regime transitions
        weighted_rank = sig_rank * weight
        blend = weighted_rank if blend is None else blend + weighted_rank

    avg_signal_rank = blend / total_weight

    # 7. Apply 50-day EMA to smooth the final signal and suppress turnover
    # Marginally shorter than parent's 60-day EMA to reduce lag and boost RankICIR
    smoothed_factor = EMA(avg_signal_rank, 50)

    # 8. Final cross-sectional ranking output
    return RANK(smoothed_factor)