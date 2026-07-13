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
    LOG,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, returns, volume, and turnover series (all wide frames)
    vwap = panel["vwap"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Estimate 120-day rolling beta to remove systematic market portfolio exposure
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # 3. Compute pure idiosyncratic residual returns and project into cumulative price space
    # Shift beta by 1 day to prevent lookahead of current beta on current returns
    beta_shifted = SHIFT(beta, 1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 4. Construct a scale-invariant Turnover Surge factor to capture active participation
    long_to_ma = TS_MEAN(turnover, 120)
    to_ratio = turnover / long_to_ma.where(long_to_ma > 0)
    to_surge_rank = TS_RANK(to_ratio, 60)

    # 5. Measure overnight opening pressure normalized by prior close to remove nominal price bias
    prior_close = SHIFT(close_price, 1)
    overnight_gap = (open_price - prior_close) / prior_close.where(prior_close > 0)
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    # 6. Measure late-day VWAP pressure to confirm buying/selling dominance
    vwap_pressure = (close_price - vwap) / vwap.where(vwap > 0)
    smoothed_pressure = TS_MEAN(vwap_pressure, 21)
    pressure_rank = RANK(smoothed_pressure)

    # 7. Implement Parkinson range volatility shrinkage to de-emphasize high-vol lottery names
    hl_ratio = high / low.where(low > 0)
    range_vol = LOG(hl_ratio)
    smoothed_vol = TS_MEAN(range_vol, 21)
    vol_rank = RANK(smoothed_vol)
    # Shrinks highly volatile stocks toward the median (inactive) rank
    vol_scale = 1.2 - vol_rank

    # 8. Accumulate multi-horizon trend deviations with linear decay weight attribution
    blend = None
    horizons = (60, 90, 120, 180, 250)
    weights = (1.0, 0.8, 0.6, 0.4, 0.2)
    total_weight = sum(weights)

    for lag, weight in zip(horizons, weights):
        # Deviation of idiosyncratic price path from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # Unify trend deviation, scale-invariant turnover surge, overnight gap direction,
        # late-day buying pressure, and Parkinson volatility scaling.
        conditioned_signal = trend_dev * to_surge_rank * gap_direction * (1.0 + pressure_rank) * vol_scale

        # Rank cross-sectionally for scale stability
        sig_rank = RANK(conditioned_signal)

        # Weighted blend across horizons to focus on recent regime transitions
        weighted_rank = sig_rank * weight
        blend = weighted_rank if blend is None else blend + weighted_rank

    avg_signal_rank = blend / total_weight

    # 9. Apply 45-day EMA to smooth the final signal and suppress turnover
    smoothed_factor = EMA(avg_signal_rank, 45)

    # 10. Final cross-sectional ranking output
    return RANK(smoothed_factor)