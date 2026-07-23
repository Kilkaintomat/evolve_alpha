from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge: short-term mean volume vs long-term mean volume
    # This captures a burst of unusually high volume, indicating attention.
    # Adjusted window lengths (10 and 60) for volume surge to explore better optimization.
    volume_surge = TS_MEAN(vol, 10) / TS_MEAN(vol, 60)
    # Rank normalize the volume surge cross-sectionally to make it comparable
    # Using RANK instead of ZSCORE to explore alternative normalizations for robustness.
    volume_surge_ranked = RANK(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with an adjusted 90-bar window to capture dynamic market exposure.
    # This window length explores a potentially more stable beta estimation.
    beta = REGBETA(ret, mkt, 90)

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

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    illiq = illiq_unscaled * (1 / iqr)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using 252-day (annual) and 30-day (monthly) windows, adjusted for potential better responsiveness.
    long_term_illiq_mean = TS_MEAN(illiq, 252)
    short_term_illiq_mean = DECAYLINEAR(illiq, 30) # Adjusted window from 21 to 30 for smoother trend capture.
    
    # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    illiq_mom_ranked = RANK(illiq_mom)

    # --- Combined Factor ---
    # Combine the normalized components with weighted sum.
    # This blend aims to create a more robust single factor, leveraging distinct alpha sources.
    # Weights are chosen to balance the contributions of each component.
    combined_factor = (
        0.2 * volume_surge_ranked +
        0.3 * residual_momentum_ranked +
        0.2 * overnight_momentum_ranked +
        0.3 * illiq_mom_ranked
    )

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)