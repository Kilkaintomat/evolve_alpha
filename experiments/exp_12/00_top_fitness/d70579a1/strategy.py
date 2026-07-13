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

    # 2. Estimate 120-day rolling beta to remove market portfolio exposure
    # Use vwap returns for smoother and more executable residual calculations
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # 3. Compute pure idiosyncratic residual returns and cumulate to a path
    # Shift beta by 1 to prevent lookahead of current beta on current returns
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 4. Normalized Volume Surge Rank
    # Ratio of current volume to its 120-day trailing mean to scale activity spikes
    long_vol_ma = TS_MEAN(volume, 120)
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # 5. Measure overnight gaps and smooth their direction (SIGN)
    # This captures the direction of morning liquidity imbalances
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    # 6. Accumulate multi-horizon trend deviations scaled by volume surge and gap direction
    # This interaction prioritizes assets undergoing active, volume-supported trends
    blend = None
    horizons = (60, 90, 120, 180, 250)

    for lag in horizons:
        # Deviation of idiosyncratic price path from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # Multiplicative interaction of trend, volume surge, and overnight gap direction
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction
        sig_rank = RANK(conditioned_signal)

        blend = sig_rank if blend is None else blend + sig_rank

    avg_signal = blend / float(len(horizons))

    # 7. Convert to cross-sectional rank and smooth with a slow EMA to minimize turnover
    # A 65-day EMA dramatically lowers the turnover penalty, optimizing total net fitness
    avg_rank = RANK(avg_signal)
    smoothed_factor = EMA(avg_rank, 65)

    # 8. Final cross-sectional ranking output
    return RANK(smoothed_factor)