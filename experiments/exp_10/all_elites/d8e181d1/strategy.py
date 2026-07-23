from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, TS_STD, CORR # Import TS_STD and CORR

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "beta_window": # Default beta window based on common practice
            return 63
        if name == "decay_short_vol_surge": # Default for short vol surge window, from Parent 1
            return 20
        if name == "decay_long_vol_surge": # Default for long vol surge window, from Parent 1
            return 90
        if name == "decay_long_resid_mom": # Default for long residual momentum window, from Parent 1
            return 55
        if name == "decay_short_resid_mom": # Default for short residual momentum window, from Parent 1
            return 18
        if name == "illiq_mom_long_window": # Default for long illiquidity momentum window, from Parent 1
            return 125
        if name == "illiq_mom_short_window": # Default for short illiquidity momentum window, from Parent 1
            return 30
        if name == "price_vol_corr_window": # Default for price-vol correlation window, from Parent 1
            return 20
        if name == "illiq_scaling_std_window": # Default for illiquidity scaling window
            return 60
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight": # Default for volume surge weight, from Parent 1
            return 1.2
        if name == "resid_mom_weight": # Default for residual momentum weight, from Parent 1
            return 1.1
        if name == "illiq_mom_weight": # Default for illiquidity momentum weight, from Parent 1
            return 0.9
        if name == "price_vol_corr_weight": # Default for price-vol correlation weight, from Parent 1
            return 0.5
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components. Adopted from Parent 1, which showed high fitness.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 15, 30) # Decay for short-term volume surge (e.g., 4 weeks)
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 75, 120) # Decay for long-term volume surge (e.g., ~4.5 months)

        # Tunable window for beta calculation. Addresses 'parameter_tuning' insight.
        self.beta_window = optuna_helper.suggest_int("beta_window", 40, 90) # Tunable window for calculating beta

        # Tunable decay lengths for residual momentum components. Adopted from Parent 1.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 40, 70) # Decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 10, 25) # Decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum. Adopted from Parent 1.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 40) # Tunable short window for illiquidity momentum
        self.ILLIQ_SCALING_STD_WINDOW = optuna_helper.suggest_int("illiq_scaling_std_window", 40, 90) # Tunable window for illiquidity scaling standard deviation

        # Tunable weights for each z-scored component to optimize their contribution. Addresses 'weight_optimization' insight.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.5, 2.0) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.5, 2.0) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.5, 2.0) # Tunable weight for illiquidity momentum component

        # Tunable window for price-volume correlation component. Adopted from Parent 1.
        self.PRICE_VOL_CORR_WINDOW = optuna_helper.suggest_int("price_vol_corr_window", 10, 30) # Tunable window for price-volume correlation
        self.PRICE_VOL_CORR_WEIGHT = optuna_helper.suggest_float("price_vol_corr_weight", 0.0, 1.0) # Tunable weight for price-volume correlation

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking ---
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        value = panel["value"].unstack("secid") # Daily turnover in rubles
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)

        # --- Volume Surge Component ---
        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_zscore = ZSCORE(volume_surge)

        # --- Residual Momentum Component ---
        # Calculate beta with a tunable window to capture dynamic market exposure. Addresses 'parameter_tuning' insight.
        beta = REGBETA(ret, mkt, self.beta_window)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        long_decay_resid = DECAYLINEAR(resid, self.decay_long_resid_mom)
        short_decay_resid = DECAYLINEAR(resid, self.decay_short_resid_mom)

        # The residual momentum is the ratio of slow and fast smoothed residual components.
        # Replaced difference with ratio to explore different signal characteristics, addressing 'momentum_component_difference'.
        # Handle division by zero more robustly, addressing 'ad_hoc_epsilon_in_division'.
        residual_momentum = long_decay_resid / short_decay_resid.mask(short_decay_resid.abs() < 1e-6, 1e-6) # Use mask to replace near-zero with small constant

        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_zscore = ZSCORE(residual_momentum)

        # --- Illiquidity Momentum Component ---
        MIN_VALUE_THRESHOLD = 1e-6 # Minimum value for turnover to prevent division by zero for illiquidity

        # Calculate Amihud illiquidity: |return| per ruble of volume.
        # Handle division by zero by using .where(value > MIN_VALUE_THRESHOLD).
        illiq_unscaled = ret.abs() / value.where(value > MIN_VALUE_THRESHOLD, MIN_VALUE_THRESHOLD)

        # Dynamically scale illiquidity by the inverse of its rolling standard deviation (TS_STD).
        # This makes the illiquidity metric more comparable across different periods and securities.
        # Adopted TS_STD for robustness, replacing IQR scaling from Parent 1, addressing 'illiquidity_scaling'.
        std_dev = TS_STD(illiq_unscaled, self.ILLIQ_SCALING_STD_WINDOW)
        # Ensure std_dev is not zero or extremely small to prevent division by zero or excessive scaling.
        std_dev = std_dev.mask(std_dev.abs() < 1e-6, 1e-6)
        illiq = illiq_unscaled * (1 / std_dev) # Scale illiquidity by 1/std_dev for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the ratio, indicating if illiquidity is increasing (positive) or decreasing (negative).
        # Using ratio instead of difference to explore new characteristics.
        illiq_mom = long_term_illiq_mean / short_term_illiq_mean.mask(short_term_illiq_mean.abs() < 1e-6, 1e-6)
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Price-Volume Correlation Component ---
        # Calculate rolling correlation between returns and volume.
        price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), self.PRICE_VOL_CORR_WINDOW)
        price_vol_corr_zscore = ZSCORE(price_vol_corr)
        # Fill NaN for correlation component before combining using median, addressing 'fragile' insight from Parent 1.
        price_vol_corr_zscore = price_vol_corr_zscore.fillna(price_vol_corr_zscore.median())

        # --- Combined Factor ---
        # Combine the normalized volume surge, residual momentum, illiquidity momentum, and price-volume correlation components.
        # Weights are now tunable to allow for optimization of their relative importance, addressing 'weight_optimization' insight.
        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                          (self.RESID_MOM_WEIGHT * residual_momentum_zscore) + \
                          (self.ILLIQ_MOM_WEIGHT * illiq_mom_zscore) + \
                          (self.PRICE_VOL_CORR_WEIGHT * price_vol_corr_zscore)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)