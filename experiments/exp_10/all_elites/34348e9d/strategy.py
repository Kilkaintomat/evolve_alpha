from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge: short-term mean volume vs long-term mean volume
    # This captures a burst of unusually high volume, indicating attention.
    # Adjusted window lengths (10 and 60) for volume surge to explore better optimization.
    volume_surge = TS_MEAN(vol, 10) / TS_MEAN(vol, 60)
    # Rank normalize the volume surge cross-sectionally to make it comparable
    # Using ZSCORE instead of RANK to explore alternative normalizations for robustness.
    volume_surge_ranked = ZSCORE(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with an adjusted 60-bar window to capture dynamic market exposure.
    # This explores a potentially more stable beta estimation by making it more responsive.
    beta = REGBETA(ret, mkt, 60)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using DECAYLINEAR of residuals.
    # This explores a different time-decay weighting scheme for the residual momentum.
    # Using 60-bar and 20-bar DECAYLINEAR for slower and faster components, wider spread than before.
    long_decay_resid = DECAYLINEAR(resid, 60)
    short_decay_resid = DECAYLINEAR(resid, 20)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_ranked = RANK(residual_momentum)

    # --- Overnight Momentum Component ---
    # Calculate overnight return: (open price / previous day's adjusted close) - 1
    # This captures the price movement between market close and next day's open.
    open_prices = panel["open"].unstack("secid")
    adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
    overnight_ret = open_prices.div(adj_close_shifted) - 1

    # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal.
    # A 20-bar window is used to capture recent overnight price trends.
    overnight_momentum = DECAYLINEAR(overnight_ret, 20)
    overnight_momentum_ranked = RANK(overnight_momentum)

    # --- Illiquidity Momentum Component (re-introduced with adjusted window for exploration) ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily turnover in rubles
    value = panel["value"].unstack("secid")

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Flag to explore different scaling methods for illiquidity
    USE_STD_SCALING_FOR_ILLIQUIDITY = False # Set to True to use standard deviation for scaling

    if USE_STD_SCALING_FOR_ILLIQUIDITY:
        # Scale illiquidity by the inverse of its rolling standard deviation
        # This explores an alternative adaptive scaling method for robustness.
        std_dev = TS_STD(illiq_unscaled, 60)
        # Ensure std_dev is not zero to prevent division by zero, use a small epsilon if it is.
        std_dev = std_dev.where(std_dev != 0, 1e-6)
        illiq = illiq_unscaled * (1 / std_dev)
    else:
        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Adjusting window lengths to (120, 60) for a more responsive signal.
    long_term_illiq_mean = TS_MEAN(illiq, 120)
    short_term_illiq_mean = DECAYLINEAR(illiq, 60)

    # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    illiq_mom_ranked = RANK(illiq_mom)

    # --- Combined Factor ---
    # Combine the normalized components with weighted sum.
    # This blend aims to create a more robust single factor, leveraging distinct alpha sources.
    # Weights are initially set to be equal to explore a balanced contribution from each component.
    combined_factor = (
        0.25 * volume_surge_ranked
        + 0.25 * residual_momentum_ranked
        + 0.25 * overnight_momentum_ranked
        + 0.25 * illiq_mom_ranked
    )

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)