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
    # 1. Unstack raw price, returns, volume, and value series (all wide frames)
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Estimate 120-day rolling beta to remove systematic market portfolio exposure
    # We use VWAP returns for smoother and more executable residual calculations
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # 3. Compute pure idiosyncratic residual returns and project into cumulative price space
    # Shift beta by 1 day to prevent lookahead of current beta on current returns
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 4. Construct a long-term normalized Volume Surge factor
    # Volume rank over 120 days captures active institutional participation regimes
    long_vol_ma = TS_MEAN(volume, 120)
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # 5. Measure overnight opening pressure signed by 21-day smoothed gaps
    # This filters out high-frequency noise while retaining the direction of opening imbalances
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    smoothed_gap = TS_MEAN(overnight_gap, 21)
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

        # Unify trend deviation, volume surge profile, and opening gap pressure
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction

        # Rank cross-sectionally for scale stability
        sig_rank = RANK(conditioned_signal)

        # Weighted blend across horizons to focus on recent regime transitions
        weighted_rank = sig_rank * weight
        blend = weighted_rank if blend is None else blend + weighted_rank

    avg_signal_rank = blend / total_weight

    # 7. Apply 60-day EMA to smooth the final signal and suppress turnover
    # Slashes trade turnover to maximize net-of-cost recency-weighted RankICIR
    smoothed_factor = EMA(avg_signal_rank, 60)

    # 8. Final cross-sectional ranking output
    return RANK(smoothed_factor)