from __future__ import annotations

import pandas as pd
import optuna

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame, trial: optuna.Trial | None = None) -> pd.DataFrame:
    # Default values for local testing or when Optuna is not used
    if trial is None:
        beta_window = 90 # Increased default for stability
        decay_short_vol_surge = 20
        decay_long_vol_surge = 90
        decay_long_resid_mom = 55
        decay_short_resid_mom = 18
        illiq_mom_long_window = 125
        illiq_mom_short_window = 30
        vol_surge_weight = 1.2
        resid_mom_weight = 1.1
        illiq_mom_weight = 0.9
        price_vol_corr_window = 20
        price_vol_corr_weight = 0.5
    else:
        # Tunable window for beta calculation to find an optimal lookback period
        beta_window = trial.suggest_int("beta_window", 60, 120) # Wider range for beta window

        # Tunable decay lengths for volume surge components
        decay_short_vol_surge = trial.suggest_int("decay_short_vol_surge", 15, 30)
        decay_long_vol_surge = trial.suggest_int("decay_long_vol_surge", 75, 120)

        # Tunable decay lengths for residual momentum components
        decay_long_resid_mom = trial.suggest_int("decay_long_resid_mom", 40, 70)
        decay_short_resid_mom = trial.suggest_int("decay_short_resid_mom", 10, 25)

        # Tunable window lengths for illiquidity momentum
        illiq_mom_long_window = trial.suggest_int("illiq_mom_long_window", 100, 150)
        illiq_mom_short_window = trial.suggest_int("illiq_mom_short_window", 20, 40)

        # Tunable weights for each z-scored component
        vol_surge_weight = trial.suggest_float("vol_surge_weight", 0.5, 2.0)
        resid_mom_weight = trial.suggest_float("resid_mom_weight", 0.5, 2.0)
        illiq_mom_weight = trial.suggest_float("illiq_mom_weight", 0.5, 2.0)

        # Tunable parameter for price-volume correlation component
        price_vol_corr_window = trial.suggest_int("price_vol_corr_window", 10, 30)
        price_vol_corr_weight = trial.suggest_float("price_vol_corr_weight", 0.0, 1.0)

    # --- Data Unstacking ---
    ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
    vol = panel["volume"].unstack("secid") # Daily volume in shares
    value = panel["value"].unstack("secid") # Daily turnover in rubles
    mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)

    # --- Volume Surge Component ---
    # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
    volume_surge = DECAYLINEAR(vol, decay_short_vol_surge) / DECAYLINEAR(vol, decay_long_vol_surge)
    # Z-score normalize the volume surge cross-sectionally to make it comparable
    volume_surge_zscore = ZSCORE(volume_surge)

    # --- Residual Momentum Component ---
    # Calculate beta with a tunable window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, beta_window)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using DECAYLINEAR of residuals.
    long_decay_resid = DECAYLINEAR(resid, decay_long_resid_mom)
    short_decay_resid = DECAYLINEAR(resid, decay_short_resid_mom)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = ZSCORE(residual_momentum)

    # --- Illiquidity Momentum Component ---
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Calculate Amihud illiquidity: |return| per ruble of volume.
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
    long_term_illiq_mean = DECAYLINEAR(illiq, illiq_mom_long_window)
    short_term_illiq_mean = DECAYLINEAR(illiq, illiq_mom_short_window)

    # The illiquidity momentum is now calculated as a ratio, indicating relative change in illiquidity.
    illiq_mom = (long_term_illiq_mean / short_term_illiq_mean) - 1 # Changed to ratio calculation
    # Z-score normalize the illiquidity momentum cross-sectionally for blending.
    illiq_mom_zscore = ZSCORE(illiq_mom)

    # --- Price-Volume Correlation Component ---
    # Calculate rolling correlation between returns and volume.
    price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), price_vol_corr_window)
    price_vol_corr_zscore = ZSCORE(price_vol_corr)
    # Fill NaN for correlation component using ffill then 0 for robustness.
    price_vol_corr_zscore = price_vol_corr_zscore.ffill().fillna(0) # Changed fillna strategy

    # --- Combined Factor ---
    # Combine the normalized volume surge, residual momentum, illiquidity momentum, and price-volume correlation components.
    combined_factor = (vol_surge_weight * volume_surge_zscore) + \
                      (resid_mom_weight * residual_momentum_zscore) + \
                      (illiq_mom_weight * illiq_mom_zscore) + \
                      (price_vol_corr_weight * price_vol_corr_zscore)

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal.
    return RANK(combined_factor)