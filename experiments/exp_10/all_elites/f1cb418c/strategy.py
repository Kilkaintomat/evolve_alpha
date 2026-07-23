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
    # Using 40-bar and 10-bar DECAYLINEAR for slower and faster components.
    long_decay_resid = DECAYLINEAR(resid, 40)
    short_decay_resid = DECAYLINEAR(resid, 10)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = RANK(residual_momentum)

    # --- Combined Factor ---
    # Combine the normalized volume surge and residual momentum components.
    # This blending aims to create a more robust single factor, leveraging two distinct alpha sources.
    # The weights are currently equal, but could be tuned or made adaptive in future mutations.
    combined_factor = volume_surge_ranked + residual_momentum_zscore

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)