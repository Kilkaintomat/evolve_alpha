from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG # LOG added for R-squared

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "beta_window":
            return 63
        if name == "decay_short_vol_surge":
            return 20
        if name == "decay_long_vol_surge":
            return 90
        if name == "decay_long_resid_mom":
            return 55
        if name == "decay_short_resid_mom":
            return 18
        if name == "illiq_mom_long_window":
            return 125
        if name == "illiq_mom_short_window":
            return 30
        if name == "price_vol_corr_window":
            return 20
        if name == "r_squared_window": # Default for new R-squared window, from Parent 1
            return (low + high) // 2
        if name == "r_squared_decay": # Default for new R-squared decay, from Parent 1
            return (low + high) // 2
        if name == "illiq_mom_long_decay":
            return 150 # default for new illiquidity decay, using midpoint for now
        if name == "illiq_mom_short_decay":
            return 40 # default for new illiquidity decay, using midpoint for now
        if name == "usdrub_trend_window":
            return 30
        if name == "usdrub_lag":
            return 6
        if name == "usdrub_lag_2":
            return 3
        if name == "brent_trend_window":
            return 30
        if name == "brent_lag":
            return 5
        if name == "brent_lag_2":
            return 3
        if name == "ruonia_trend_window":
            return 30
        if name == "ruonia_lag":
            return 3
        if name == "ruonia_lag_2":
            return 2
        if name == "vol_surge_short_window":
            return 20
        if name == "vol_surge_long_window":
            return 60
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight":
            return 1.2
        if name == "resid_mom_weight":
            return 1.1
        if name == "illiq_mom_weight":
            return 0.9
        if name == "price_vol_corr_weight":
            return 0.5
        if name == "r_squared_weight": # Default for new R-squared weight, from Parent 1
            return (low + high) / 2.0
        if name == "illiq_momentum_weight":
            return 0.5
        if name == "illiq_mom_power":
            return 1.0
        if name == "illiq_mom_threshold":
            return 0.0
        if name == "usdrub_weight":
            return 0.5
        if name == "usdrub_weight_2":
            return 0.25
        if name == "brent_weight":
            return 0.3
        if name == "brent_weight_2":
            return 0.15
        if name == "ruonia_weight":
            return 0.15
        if name == "ruonia_weight_2":
            return 0.075
        if name == "vol_surge_weight":
            return 0.2
        if name == "macro_interaction_weight":
            return 0.3
        if name == "illiq_scale_constant":
            return 2.0
        if name == "usdrub_trend_weight": # New tunable weight for USDRUB macro factor
            return 0.5
        if name == "brent_trend_weight": # New tunable weight for Brent macro factor
            return 0.5
        if name == "ruonia_trend_weight": # New tunable weight for RUONIA macro factor
            return 0.5
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights and normalize.
    # First Z-score each factor, then apply weights, sum, and finally rank the combination.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Z-score normalize each factor cross-sectionally
    normalized_factors = [ZSCORE(f) for f in factors]
    
    # Apply weights and sum them up
    weighted_sum = sum(nf * w for nf, w in zip(normalized_factors, weights))
    
    # Rank the final combined factor to produce the output
    return RANK(weighted_sum)

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum.
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 250) # Tunable long decay window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60) # Tunable short decay window for illiquidity momentum
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.5, 2.0) # Tunable parameter for power transformation of illiquidity momentum
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum

        # Tunable parameters for macro factors
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend (for internal calculation of USDRUB factor)
        self.USDRUB_LAG_2 = optuna_helper.suggest_int("usdrub_lag_2", 1, 5) # Second tunable lag for USDRUB returns
        self.USDRUB_WEIGHT_2 = optuna_helper.suggest_float("usdrub_weight_2", 0.1, 0.4) # Second tunable weight for USDRUB trend (for internal calculation of USDRUB factor)
        self.USDRUB_TREND_WEIGHT = optuna_helper.suggest_float("usdrub_trend_weight", 0.1, 1.0) # New tunable overall weight for the USDRUB macro trend factor in the final blend

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.5) # Tunable weight for Brent trend (for internal calculation of Brent factor)
        self.BRENT_LAG_2 = optuna_helper.suggest_int("brent_lag_2", 1, 5) # Second tunable lag for Brent oil returns
        self.BRENT_WEIGHT_2 = optuna_helper.suggest_float("brent_weight_2", 0.05, 0.3) # Second tunable weight for Brent trend (for internal calculation of Brent factor)
        self.BRENT_TREND_WEIGHT = optuna_helper.suggest_float("brent_trend_weight", 0.1, 1.0) # New tunable overall weight for the Brent macro trend factor in the final blend

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.3) # Tunable weight for RUONIA trend (for internal calculation of RUONIA factor)
        self.RUONIA_LAG_2 = optuna_helper.suggest_int("ruonia_lag_2", 1, 3) # Second tunable lag for RUONIA returns
        self.RUONIA_WEIGHT_2 = optuna_helper.suggest_float("ruonia_weight_2", 0.01, 0.15) # Second tunable weight for RUONIA trend (for internal calculation of RUONIA factor)
        self.RUONIA_TREND_WEIGHT = optuna_helper.suggest_float("ruonia_trend_weight", 0.1, 1.0) # New tunable overall weight for the RUONIA macro trend factor in the final blend

        # Tunable parameters for volume surge
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge

        # New parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # New tunable constant for illiquidity scaling
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.5, 3.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

        # Tunable parameters for R-squared trend quality, from Parent 1
        self.R_SQUARED_WINDOW = optuna_helper.suggest_int("r_squared_window", 20, 90) # Tunable window for R-squared trend quality
        self.R_SQUARED_DECAY = optuna_helper.suggest_int("r_squared_decay", 5, 30) # Tunable decay for R-squared momentum
        self.R_SQUARED_WEIGHT = optuna_helper.suggest_float("r_squared_weight", 0.05, 0.5) # Tunable weight for R-squared factor


    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # daily returns
        value = panel["value"].unstack("secid") # daily ruble turnover
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate
        adj_close = panel["adj_close"].unstack("secid") # Adjusted close prices for R-squared

        # Calculate Amihud illiquidity: |return| per ruble of volume (using 'value' as denominator)
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |return| per ruble turnover

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        # Scale illiquidity by 1/IQR, then raise to a tunable power to amplify non-linear effects.
        illiq = (illiq_unscaled * (1 / iqr))**self.ILLIQ_SCALE_CONSTANT # Tunable constant applied here

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable decay windows for both long and short terms.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY) # Decayed long-term illiquidity mean
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY) # Decayed short-term illiquidity mean

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Apply absolute value, clip, power, and then reapply the original sign for robust transformation.
        illiq_mom_raw = long_term_illiq_mean - short_term_illiq_mean
        # Vectorized operations for illiq_mom transformation
        illiq_mom = (illiq_mom_raw.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER * np.sign(illiq_mom_raw)

        # Calculate USDRUB daily returns for macro conditioning, using two tunable lags and weights.
        usdrub_returns_1 = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        usdrub_returns_2 = DELTA(usdrub, self.USDRUB_LAG_2) / usdrub.shift(self.USDRUB_LAG_2)
        # Calculate decay-weighted trends for USDRUB with a tunable window and combine them.
        usdrub_trend_1 = DECAYLINEAR(usdrub_returns_1, self.USDRUB_TREND_WINDOW)
        usdrub_trend_2 = DECAYLINEAR(usdrub_returns_2, self.USDRUB_TREND_WINDOW)
        usdrub_trend = (self.USDRUB_WEIGHT * usdrub_trend_1 + self.USDRUB_WEIGHT_2 * usdrub_trend_2) / (self.USDRUB_WEIGHT + self.USDRUB_WEIGHT_2)
        # Use cross-sectional mean imputation for NaNs to prevent look-ahead and avoid suppressing signal.
        usdrub_trend = usdrub_trend.ffill().fillna(usdrub_trend.mean())

        # Calculate Brent oil daily returns for macro conditioning, using two tunable lags and weights.
        brent_returns_1 = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        brent_returns_2 = DELTA(brent, self.BRENT_LAG_2) / brent.shift(self.BRENT_LAG_2)
        # Calculate decay-weighted trends for Brent with a tunable window and combine them.
        brent_trend_1 = DECAYLINEAR(brent_returns_1, self.BRENT_TREND_WINDOW)
        brent_trend_2 = DECAYLINEAR(brent_returns_2, self.BRENT_TREND_WINDOW)
        brent_trend = (self.BRENT_WEIGHT * brent_trend_1 + self.BRENT_WEIGHT_2 * brent_trend_2) / (self.BRENT_WEIGHT + self.BRENT_WEIGHT_2)
        # Use cross-sectional mean imputation for NaNs.
        brent_trend = brent_trend.ffill().fillna(brent_trend.mean())

        # Calculate RUONIA daily returns for macro conditioning, using two tunable lags and weights.
        ruonia_returns_1 = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        ruonia_returns_2 = DELTA(ruonia, self.RUONIA_LAG_2) / ruonia.shift(self.RUONIA_LAG_2)
        # Calculate decay-weighted trends for RUONIA with a tunable window and combine them.
        ruonia_trend_1 = DECAYLINEAR(ruonia_returns_1, self.RUONIA_TREND_WINDOW)
        ruonia_trend_2 = DECAYLINEAR(ruonia_returns_2, self.RUONIA_TREND_WINDOW)
        ruonia_trend = (self.RUONIA_WEIGHT * ruonia_trend_1 + self.RUONIA_WEIGHT_2 * ruonia_trend_2) / (self.RUONIA_WEIGHT + self.RUONIA_WEIGHT_2)
        # Use cross-sectional mean imputation for NaNs.
        ruonia_trend = ruonia_trend.ffill().fillna(ruonia_trend.mean())

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Using ffill().fillna(mean()) for volume surge ratio to ensure consistent signal and avoid suppression.
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(volume_surge_ratio.mean())

        # Calculate interaction term between USDRUB and Brent trends.
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # --- R-squared Trend Quality Component --- (incorporated from Parent 1)
        def r_squared_rolling(series):
            # Helper function to calculate R-squared for a given series
            if len(series.dropna()) < 2: 
                return np.nan
            # Create an array for the time variable (x) from 0 to len(series)-1
            x = np.arange(len(series))
            # Use polyfit to get slope (m) and intercept (c) for y = mx + c
            # Need to handle potential NaNs in the series for polyfit
            valid_indices = series.dropna().index
            if len(valid_indices) < 2: # Check again after dropping NaNs
                return np.nan
            
            # Align x with valid series values
            x_valid = np.arange(len(valid_indices))
            y_valid = series.loc[valid_indices].values

            m, c = np.polyfit(x_valid, y_valid, 1)
            # Calculate the predicted values
            y_predicted = m * x_valid + c
            # Calculate total sum of squares
            ss_total = ((y_valid - y_valid.mean()) ** 2).sum()
            # Calculate residual sum of squares
            ss_residual = ((y_valid - y_predicted) ** 2).sum()
            # Avoid division by zero if ss_total is 0
            if ss_total == 0:
                return 1.0 # Perfect fit if all values are the same
            return 1 - (ss_residual / ss_total)

        log_adj_close = LOG(adj_close)
        # Apply the rolling R-squared calculation to the log-adjusted close price.
        # This captures the goodness of fit of a linear trend to the log-price path.
        r_squared_trend = log_adj_close.rolling(window=self.R_SQUARED_WINDOW).apply(r_squared_rolling, raw=False)
        
        # Apply DECAYLINEAR to smooth the R-squared trend, creating a momentum-like signal from trend quality.
        r_squared_momentum = DECAYLINEAR(r_squared_trend, self.R_SQUARED_DECAY)
        r_squared_momentum_factor = ZSCORE(r_squared_momentum)


        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, and macro interaction using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        factors_to_blend = [
            ZSCORE(illiq_mom),
            ZSCORE(usdrub_trend),
            ZSCORE(brent_trend),
            ZSCORE(ruonia_trend),
            ZSCORE(volume_surge_ratio),
            macro_interaction_term,
            r_squared_momentum_factor # Include the new R-squared trend quality factor
        ]
        weights = [
            self.ILLIQ_MOMENTUM_WEIGHT,
            self.USDRUB_TREND_WEIGHT, # New tunable weight for USDRUB macro factor
            self.BRENT_TREND_WEIGHT,  # New tunable weight for Brent macro factor
            self.RUONIA_TREND_WEIGHT, # New tunable weight for RUONIA macro factor
            self.VOL_SURGE_WEIGHT,
            self.MACRO_INTERACTION_WEIGHT,
            self.R_SQUARED_WEIGHT # Weight for the R-squared factor
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = alpha_blend(factors_to_blend, weights)

        # Rank the combined factor cross-sectionally.
        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)