from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "decay_short_vol_surge":
            return 20
        if name == "decay_long_vol_surge":
            return 90
        if name == "decay_long_resid_mom":
            return 50
        if name == "decay_short_resid_mom":
            return 20
        if name == "illiq_mom_long_window":
            return 120
        if name == "illiq_mom_short_window":
            return 30
        if name == "beta_window": # Default for the new tunable beta window
            return 60
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight":
            return 0.33 # Default to equal weight initially for demonstration
        if name == "resid_mom_weight":
            return 0.33 # Default to equal weight initially for demonstration
        if name == "illiq_mom_weight":
            return 0.33 # Default to equal weight initially for demonstration

        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")

    # Tunable decay lengths for volume surge components.
    # These parameters allow the model to adapt the responsiveness of the volume surge signal.
    # Converted to tunable based on 'parameter_tuning' insight.
    decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 15, 30) # Tunable decay for short-term volume surge
    decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 70, 100)   # Tunable decay for long-term volume surge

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

    # Tunable window for beta calculation, addressing 'beta_window_variation' insight.
    BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 90)
    # Calculate beta with a tunable window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, BETA_WINDOW)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Tunable decay lengths for residual momentum components.
    # Converted to tunable based on 'parameter_tuning' insight.
    decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 40, 60)  # Tunable decay for long-term residual momentum
    decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 15, 25) # Tunable decay for short-term residual momentum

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
    # Converted to tunable based on 'parameter_tuning' insight.
    ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 140)  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 25, 40)  # Tunable short window for illiquidity momentum
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    # Z-score normalize the illiquidity momentum cross-sectionally for blending.
    illiq_mom_zscore = ZSCORE(illiq_mom)

    # --- Tunable Weights for Combined Factor ---
    # Introducing tunable weights for each z-scored component to optimize their contribution.
    # These are now tunable based on 'component_weighting' insight.
    VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.0, 1.0)       # Tunable weight for volume surge component
    RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.0, 1.0)       # Tunable weight for residual momentum component
    ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.0, 1.0)       # Tunable weight for illiquidity momentum component

    # --- Combined Factor ---
    # Combine the normalized volume surge, residual momentum, and illiquidity momentum components.
    # This aims to create a more robust single factor by leveraging multiple distinct alpha sources.
    # Weights are now tunable to allow for optimization of their relative importance.
    combined_factor = (VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                      (RESID_MOM_WEIGHT * residual_momentum_zscore) + \
                      (ILLIQ_MOM_WEIGHT * illiq_mom_zscore)

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)