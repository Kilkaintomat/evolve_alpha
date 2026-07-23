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
    # Using 60-bar and 20-bar DECAYLINEAR for slower and faster components, adjusted for stability.
    long_decay_resid = DECAYLINEAR(resid, 60)
    short_decay_resid = DECAYLINEAR(resid, 20)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_ranked = RANK(residual_momentum)

    # --- Volatility Factor Component ---
    # Raw high, low, and close prices
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    close = panel["close"].unstack("secid")
    # Calculate Parkinson's range volatility normalized by close price over a 5-day window.
    # This aims to capture short-term price fluctuation relative to the security's value.
    volatility_factor = TS_MEAN((high - low) / close, 5)
    # Rank normalize the volatility factor cross-sectionally.
    volatility_factor_ranked = RANK(volatility_factor)

    # --- Combined Factor ---
    # Introduce weights for each component. These can be tuned in future mutations.
    weight_volume_surge = 1/3
    weight_residual_momentum = 1/3
    weight_volatility = 1/3

    # Combine the normalized volume surge, residual momentum, and volatility components.
    # This blending aims to create a more robust single factor, leveraging three distinct alpha sources.
    combined_factor = (
        volume_surge_ranked * weight_volume_surge
        + residual_momentum_ranked * weight_residual_momentum
        + volatility_factor_ranked * weight_volatility
    )

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)