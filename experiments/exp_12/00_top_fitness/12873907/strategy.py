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
    # We unstack the required daily panel data into wide (begin x secid) DataFrames.
    # This prevents cross-sectional leakage and aligns all time series.
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    
    # We retrieve the market index return. Since it is identical across securities,
    # we take the first value per bar to form a clean 1D time-series.
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # We compute VWAP daily returns as the foundation for the beta-residualized price path.
    # VWAP returns are smoother and more representative of executable institutional prices.
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # We estimate a 120-day rolling beta to isolate stock-specific idiosyncratic movements
    # from systematic market fluctuations.
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # We shift beta by 1 day to ensure that today's residual return only uses historical beta estimates,
    # strictly preventing look-ahead bias.
    beta_shifted = SHIFT(beta, 1)
    
    # We reindex the market return to match the exact dates of our stock returns.
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    
    # We subtract the systematic market component to produce pure idiosyncratic (residual) returns.
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # We cumulate the residual returns to construct a synthetic idiosyncratic price path,
    # which acts as the basis for our multi-horizon trend indicators.
    resid_price = resid_ret.cumsum()

    # We measure institutional participation using scale-invariant turnover (volume / shares outstanding).
    # This avoids nominal share volume biases and scales consistently across different market caps.
    long_turnover_ma = TS_MEAN(turnover, 120)
    
    # We divide current turnover by its 120-day average to define a relative turnover surge ratio.
    turnover_ratio = turnover / long_turnover_ma.where(long_turnover_ma > 0)
    
    # We rank the turnover ratio over a 60-day window to map surges into a uniform [0, 1] range,
    # mitigating the impact of extreme outliers.
    vol_surge_rank = TS_RANK(turnover_ratio, 60)

    # We calculate the overnight opening gap as a percentage of the prior close price.
    # This eliminates nominal price scaling issues across securities.
    prior_close = SHIFT(close_price, 1)
    overnight_gap = (open_price - prior_close) / prior_close.where(prior_close > 0)
    
    # We smooth the percentage gaps over 21 days to extract a stable directional signal
    # that reflects persistent opening imbalances.
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    # We blend multi-horizon trend deviations to capture regime transitions across different speeds.
    # Shorter horizons are slightly prioritized via decaying linear weights.
    blend = None
    horizons = (60, 90, 120, 180, 250)
    weights = (1.0, 0.8, 0.6, 0.4, 0.2)
    total_weight = sum(weights)

    for lag, weight in zip(horizons, weights):
        # We calculate the deviation of the idiosyncratic price path from its rolling average.
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # We condition the trend direction by the volume surge rank and overnight gap direction.
        # This reinforces trend signals that are confirmed by institutional flow and opening pressure.
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction

        # We transform the signal to a cross-sectional rank to ensure scale stability and robustness.
        sig_rank = RANK(conditioned_signal)

        # We accumulate the weighted rank across horizons.
        weighted_rank = sig_rank * weight
        blend = weighted_rank if blend is None else blend + weighted_rank

    # We compute the average rank signal across all blended horizons.
    avg_signal_rank = blend / total_weight

    # We apply a 45-day EMA to smooth the final ranking. This strikes an optimal balance:
    # it significantly suppresses trade turnover (retaining high net PnL) without oversmoothing the alpha.
    smoothed_factor = EMA(avg_signal_rank, 45)

    # We return the final cross-sectional ranking to drive the long-short portfolio.
    return RANK(smoothed_factor)