from __future__ import annotations

import pandas as pd
import numpy as np

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, CORR, LOG # Import CORR for the new price-volume component, LOG for R-squared

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "beta_window": # Default beta window based on common practice
            return 63
        if name == "decay_short_vol_surge": # Default for short vol surge window, from Parent 2
            return 20
        if name == "decay_long_vol_surge": # Default for long vol surge window, from Parent 2
            return 90
        if name == "decay_long_resid_mom": # Default for long residual momentum window, from Parent 2
            return 55
        if name == "decay_short_resid_mom": # Default for short residual momentum window, from Parent 2
            return 18
        if name == "illiq_mom_long_window": # Default for long illiquidity momentum window, with expanded range for exploration
            return 125 # Original default
        if name == "illiq_mom_short_window": # Default for short illiquidity momentum window, with expanded range for exploration
            return 30 # Original default
        if name == "price_vol_corr_window": # Default for price-vol correlation window, from Parent 2
            return 20
        if name == "r_squared_window": # Default for new R-squared window, prioritizing lower bound for initial exploration
            return low
        if name == "r_squared_decay": # Default for new R-squared decay, prioritizing lower bound for initial exploration
            return low
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight": # Default for volume surge weight, from Parent 2
            return 1.2
        if name == "resid_mom_weight": # Default for residual momentum weight, from Parent 2
            return 1.1
        if name == "illiq_mom_weight": # Default for illiquidity momentum weight, from Parent 2
            return 0.9
        if name == "price_vol_corr_weight": # Default for price-vol correlation weight, from Parent 2
            return 0.5
        if name == "r_squared_weight": # Default for new R-squared weight, from Parent 1, with expanded range
            return (low + high) / 2.0
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights. 
    # It now directly sums weighted factors without immediate Z-scoring or ranking.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Apply weights and sum them up
    weighted_sum = sum(f * w for f, w in zip(factors, weights))
    
    # Return the weighted sum, caller will handle final ZSCORE and RANK.
    return weighted_sum

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components. Adopted from Parent 2, which showed high fitness.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        # Expanded search range for `decay_short_vol_surge` and `decay_long_vol_surge` to address 'parameter_tuning' insight.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 10, 40) # Decay for short-term volume surge (e.g., 4 weeks)
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 60, 150) # Decay for long-term volume surge (e.g., ~4.5 months)

        # Tunable window for beta calculation. Adopted from Parent 2.
        # Expanded search range for `beta_window` to address 'parameter_tuning' insight.
        self.beta_window = optuna_helper.suggest_int("beta_window", 30, 100) # Tunable window for calculating beta, addressing 'parameter_tuning' insight.

        # Tunable decay lengths for residual momentum components. Adopted from Parent 2.
        # Expanded search range for `decay_long_resid_mom` and `decay_short_resid_mom` to address 'parameter_tuning' insight.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 30, 80) # Decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 5, 30) # Decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum. Adopted from Parent 2.
        # These are now tunable to capture dynamic illiquidity behaviors.
        # Expanded search range for `ILLIQ_MOM_LONG_WINDOW` and `ILLIQ_MOM_SHORT_WINDOW` to address 'parameter_range_expansion' insight.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 70, 200) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 10, 60) # Tunable short window for illiquidity momentum

        # Tunable weights for each z-scored component to optimize their contribution. Adopted from Parent 2.
        # Addressing 'weight_initialization' insight by making these weights tunable with wider ranges.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.2, 2.5) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.2, 2.5) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.2, 2.5) # Tunable weight for illiquidity momentum component

        # New parameter for price-volume correlation component. Adopted from Parent 2.
        # Expanded search range for `PRICE_VOL_CORR_WINDOW` to address 'parameter_tuning' insight.
        self.PRICE_VOL_CORR_WINDOW = optuna_helper.suggest_int("price_vol_corr_window", 5, 40) # Tunable window for price-volume correlation
        # Expanded search range for `PRICE_VOL_CORR_WEIGHT` to address 'weight_initialization' insight.
        self.PRICE_VOL_CORR_WEIGHT = optuna_helper.suggest_float("price_vol_corr_weight", 0.0, 1.5) # Tunable weight for price-volume correlation

        # New tunable parameters for R-squared trend quality, adopted from Parent 1
        # Expanded search range for `R_SQUARED_WINDOW` and `R_SQUARED_DECAY` to address 'new_mechanism_search' and 'parameter_tuning' insights.
        self.R_SQUARED_WINDOW = optuna_helper.suggest_int("r_squared_window", 15, 100) # Tunable window for R-squared trend quality
        self.R_SQUARED_DECAY = optuna_helper.suggest_int("r_squared_decay", 3, 40) # Tunable decay for R-squared momentum
        # Expanded search range for `R_SQUARED_WEIGHT` to address 'weight_initialization' insight.
        self.R_SQUARED_WEIGHT = optuna_helper.suggest_float("r_squared_weight", 0.0, 2.0) # Tunable weight for R-squared factor

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking ---
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        value = panel["value"].unstack("secid") # Daily turnover in rubles
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)
        adj_close = panel["adj_close"].unstack("secid") # Adjusted close prices for R-squared

        # --- Volume Surge Component ---
        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_zscore = ZSCORE(volume_surge)

        # --- Residual Momentum Component ---
        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.beta_window)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        long_decay_resid = DECAYLINEAR(resid, self.decay_long_resid_mom)
        short_decay_resid = DECAYLINEAR(resid, self.decay_short_resid_mom)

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
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Price-Volume Correlation Component ---
        # Calculate rolling correlation between returns and volume, addressing 'new_mechanism_search' insight.
        price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), self.PRICE_VOL_CORR_WINDOW)
        price_vol_corr_zscore = ZSCORE(price_vol_corr)
        # Fill NaN for correlation component before combining using 0, addressing 'fillna_strategy' insight.
        price_vol_corr_zscore = price_vol_corr_zscore.fillna(0)

        # --- R-squared Trend Quality Component --- (incorporated from Parent 1)
        def r_squared_rolling(series):
            # Helper function to calculate R-squared for a given series
            if len(series.dropna()) < 2: # Need at least 2 points for a line
                return np.nan
            
            # Ensure there's variance in the series to calculate R-squared meaningfully
            if series.std() == 0: # If all values are the same, there's no linear trend fit, R^2 is 0
                return 0.0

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
            # Avoid division by zero if ss_total is 0 or extremely small. Return 0.0 for no linear relationship.
            if ss_total == 0: # Addressed 'r_squared_calculation' insight by returning 0.0 for flat series
                return 0.0 # No linear relationship if all values are the same
            return 1 - (ss_residual / ss_total)

        log_adj_close = LOG(adj_close)
        # Apply the rolling R-squared calculation to the log-adjusted close price.
        # This captures the goodness of fit of a linear trend to the log-price path.
        r_squared_trend = log_adj_close.rolling(window=self.R_SQUARED_WINDOW).apply(r_squared_rolling, raw=False)
        
        # Apply DECAYLINEAR to smooth the R-squared trend, creating a momentum-like signal from trend quality.
        r_squared_momentum = DECAYLINEAR(r_squared_trend, self.R_SQUARED_DECAY)
        r_squared_momentum_factor = ZSCORE(r_squared_momentum)

        # --- Combined Factor ---
        # Collect all Z-scored factors and their corresponding weights for alpha_blend.
        # The alpha_blend function now sums these weighted, already Z-scored factors.
        factors_to_blend = [
            volume_surge_zscore, # Z-scored volume surge
            residual_momentum_zscore, # Z-scored residual momentum
            illiq_mom_zscore, # Z-scored illiquidity momentum
            price_vol_corr_zscore, # Z-scored price-volume correlation
            r_squared_momentum_factor # Z-scored R-squared trend quality factor
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOL_SURGE_WEIGHT,
            self.RESID_MOM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.PRICE_VOL_CORR_WEIGHT,
            self.R_SQUARED_WEIGHT # Weight for the new R-squared factor, with expanded search range
        ]

        # Use the alpha_blend helper function to combine factors by summation.
        combined_factor_sum = alpha_blend(factors_to_blend, weights)

        # Finally, Z-score and RANK the combined factor to produce the output signal.
        # This addresses 'factor_blending_method' insight by z-scoring the final sum before ranking.
        return RANK(ZSCORE(combined_factor_sum))

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)