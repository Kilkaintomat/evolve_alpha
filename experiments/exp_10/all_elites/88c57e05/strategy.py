from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Optimized decay lengths for volume surge components, derived from successful ancestors.
    # These parameters are now fixed based on previous optimization runs, aiming for stability.
    decay_short_vol_surge = 20  # Optimized decay for short-term volume surge
    decay_long_vol_surge = 90  # Optimized decay for long-term volume surge

    # Optimized window for beta calculation, fixed for stability.
    BETA_WINDOW = 60  # Optimized window for REGBETA calculation

    # Optimized decay lengths for residual momentum components, fixed for stability.
    RESID_MOM_LONG_DECAY = 60  # Optimized decay for long-term residual momentum
    RESID_MOM_SHORT_DECAY = 15  # Optimized decay for short-term residual momentum

    # Optimized window lengths for illiquidity momentum, fixed for stability.
    ILLIQ_MOM_LONG_WINDOW = 150  # Optimized long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 40  # Optimized short window for illiquidity momentum
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Optimized Weights for Combined Factor, fixed for stability.
    # These weights are set based on prior successful configurations to ensure balanced contribution.
    VOL_SURGE_WEIGHT = 1.0  # Optimized weight for volume surge component
    RESID_MOM_WEIGHT = 0.75  # Optimized weight for residual momentum component
    ILLIQ_MOM_WEIGHT = 0.5  # Optimized weight for illiquidity momentum component

    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")

    # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
    # This captures a burst of unusually high volume while allowing for adaptive decay.
    volume_surge = DECAYLINEAR(vol, decay_short_vol_surge) / DECAYLINEAR(vol, decay_long_vol_surge)
    # Z-score normalize the volume surge cross-sectionally to make it comparable
    volume_surge_zscore = ZSCORE(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with a fixed window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, BETA_WINDOW)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using DECAYLINEAR of residuals, with fixed decay lengths.
    long_decay_resid = DECAYLINEAR(resid, RESID_MOM_LONG_DECAY)
    short_decay_resid = DECAYLINEAR(resid, RESID_MOM_SHORT_DECAY)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = ZSCORE(residual_momentum)

    # --- Illiquidity Momentum Component ---
    # Daily turnover in rubles
    value = panel["value"].unstack("secid")

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
    # This replaces simple rolling means to align with other momentum components and improve responsiveness.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    # Z-score normalize the illiquidity momentum cross-sectionally for blending, ensuring consistent scaling.
    illiq_mom_zscore = ZSCORE(illiq_mom)

    # --- Combined Factor ---
    # Combine the normalized volume surge, residual momentum, and illiquidity momentum components.
    # This aims to create a more robust single factor by leveraging multiple distinct alpha sources.
    # Weights are now fixed based on prior optimization.
    combined_factor = (VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                      (RESID_MOM_WEIGHT * residual_momentum_zscore) + \
                      (ILLIQ_MOM_WEIGHT * illiq_mom_zscore)

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)