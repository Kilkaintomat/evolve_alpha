from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")

    # Tunable decay lengths for volume surge components.
    # These parameters allow the model to adapt the responsiveness of the volume surge signal.
    decay_short_vol_surge = 10  # Decay for short-term volume surge (e.g., 2 weeks)
    decay_long_vol_surge = 60   # Decay for long-term volume surge (e.g., 3 months)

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

    # Calculate beta with a 63-bar window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, 63)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Tunable decay lengths for residual momentum components.
    decay_long_resid_mom = 40  # Decay for long-term residual momentum
    decay_short_resid_mom = 10 # Decay for short-term residual momentum

    # Calculate momentum using DECAYLINEAR of residuals.
    long_decay_resid = DECAYLINEAR(resid, decay_long_resid_mom)
    short_decay_resid = DECAYLINEAR(resid, decay_short_resid_mom)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = ZSCORE(residual_momentum)

    # --- Illiquidity Momentum Component ---
    # Daily turnover in rubles
    value = panel["value"].unstack("secid")

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) and blend with ranked version.
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq_scaled_by_iqr = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization
    illiq_ranked = RANK(illiq_unscaled)
    # Blend IQR-scaled illiquidity with its rank to capture both absolute and relative illiquidity.
    illiq = (illiq_scaled_by_iqr + illiq_ranked) / 2

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    # Z-score normalize the illiquidity momentum cross-sectionally for blending.
    illiq_mom_zscore = ZSCORE(illiq_mom)

    # --- Close to VWAP Component (New non-momentum mechanism) ---
    # Compare closing price to intraday Volume-Weighted Average Price (VWAP)
    close_prices = panel["close"].unstack("secid")
    vwap_prices = panel["vwap"].unstack("secid")
    # Calculate the ratio, smoothed with DECAYLINEAR over a 5-bar window
    # A short window ensures responsiveness to recent intraday price action.
    close_to_vwap = DECAYLINEAR(close_prices / vwap_prices, 5)
    # Z-score normalize cross-sectionally for blending.
    close_to_vwap_zscore = ZSCORE(close_to_vwap)

    # --- Combined Factor ---
    # Tunable weights for combining the normalized components.
    # These allow the model to learn the optimal contribution of each alpha source.
    weight_volume_surge = 0.35 # Weight for volume surge component
    weight_residual_momentum = 0.35 # Weight for residual momentum component
    weight_illiq_mom = 0.20 # Weight for illiquidity momentum component
    weight_close_to_vwap = 0.10 # Weight for close to VWAP component (new non-momentum)

    # Combine the normalized components using tunable weights.
    # This aims to create a more robust single factor by leveraging multiple distinct alpha sources.
    combined_factor = (
        weight_volume_surge * volume_surge_zscore +
        weight_residual_momentum * residual_momentum_zscore +
        weight_illiq_mom * illiq_mom_zscore +
        weight_close_to_vwap * close_to_vwap_zscore
    )

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)