from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_MEAN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable parameters for window lengths and factor weights
    # These parameters are exposed for evolutionary tuning to find optimal values.
    VOLUME_SURGE_SHORT_WINDOW = 7  # Tunable short window for volume surge mean calculation
    VOLUME_SURGE_LONG_WINDOW = 60  # Tunable long window for volume surge mean calculation
    BETA_WINDOW = 63  # Tunable window for beta calculation to capture market exposure
    RESIDUAL_MOMENTUM_SHORT_EMA_SPAN = 21  # Tunable span for short-term EMA of residuals
    RESIDUAL_MOMENTUM_LONG_EMA_SPAN = 252  # Tunable span for long-term EMA of residuals

    # Tunable weights for combining the two main factor components
    WEIGHT_VOLUME_SURGE = 0.5  # Weight for the volume surge component
    WEIGHT_RESIDUAL_MOMENTUM = 0.5  # Weight for the residual momentum component

    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge: short-term mean volume vs long-term mean volume
    # This captures a burst of unusually high volume, indicating attention. Tunable windows are used.
    volume_surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Z-score normalize the volume surge cross-sectionally to make it comparable
    volume_surge_zscore = ZSCORE(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with a tunable window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, BETA_WINDOW)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using Exponential Moving Averages (EMA) of residuals.
    # EMAs use tunable spans for long-term and short-term components.
    long_ema_resid = resid.ewm(span=RESIDUAL_MOMENTUM_LONG_EMA_SPAN, adjust=False).mean()
    short_ema_resid = resid.ewm(span=RESIDUAL_MOMENTUM_SHORT_EMA_SPAN, adjust=False).mean()

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_ema_resid - short_ema_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = ZSCORE(residual_momentum)

    # --- Combined Factor ---
    # Combine the normalized volume surge and residual momentum components with tunable weights.
    # This allows for optimizing the contribution of each component.
    combined_factor = (volume_surge_zscore * WEIGHT_VOLUME_SURGE) + \
                      (residual_momentum_zscore * WEIGHT_RESIDUAL_MOMENTUM)

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)