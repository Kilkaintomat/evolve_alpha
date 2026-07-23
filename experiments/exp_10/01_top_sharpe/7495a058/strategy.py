from __future__ import annotations

import pandas as pd
import numpy as np
import random # Import random for broader parameter exploration

from helper import DECAYLINEAR, RANK, ZSCORE, CORR, LOG, TS_MEAN # Import CORR for the new price-volume component, LOG for R-squared, TS_MEAN for volume surge

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a random value within the range for broader exploration.
        return random.randint(low, high) # Use random.randint for integer suggestions

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a random value within the range for broader exploration.
        return random.uniform(low, high) # Use random.uniform for float suggestions

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights and normalize.
    # Now, weights are applied, then the sum is Z-scored, and finally ranked.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Apply weights and sum them up
    weighted_sum = sum(f * w for f, w in zip(factors, weights))
    
    # Z-score the final combined factor before ranking for consistent distribution.
    zscored_sum = ZSCORE(weighted_sum)
    
    # Rank the final combined factor to produce the output
    return RANK(zscored_sum)

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components. Adopted from Parent 2, which showed high fitness.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 15, 30) # Decay for short-term volume surge (e.g., 4 weeks)
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 75, 120) # Decay for long-term volume surge (e.g., ~4.5 months)

        # Tunable window for beta calculation. Adopted from Parent 2.
        # Expanded range to address 'beta_calculation_window' insight.
        self.beta_window = optuna_helper.suggest_int("beta_window", 30, 150) # Tunable window for calculating beta, addressing 'parameter_tuning' insight and expanding range

        # Tunable decay lengths for residual momentum components. Adopted from Parent 2.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 40, 70) # Decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 10, 25) # Decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum. Adopted from Parent 2.
        # These are now tunable to capture dynamic illiquidity behaviors.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 40) # Tunable short window for illiquidity momentum

        # Tunable weights for each z-scored component to optimize their contribution. Adopted from Parent 2.
        # Addressing 'weight_optimization' insight by making these weights tunable.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.5, 2.0) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.5, 2.0) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.5, 2.0) # Tunable weight for illiquidity momentum component

        # New parameter for price-volume correlation component. Adopted from Parent 2.
        self.PRICE_VOL_CORR_WINDOW = optuna_helper.suggest_int("price_vol_corr_window", 10, 30) # Tunable window for price-volume correlation
        self.PRICE_VOL_CORR_WEIGHT = optuna_helper.suggest_float("price_vol_corr_weight", 0.0, 1.0) # Tunable weight for price-volume correlation

        # New tunable parameters for R-squared trend quality, adopted from Parent 1
        # Expanded ranges for R_SQUARED_WINDOW and R_SQUARED_DECAY to explore more aggressive smoothing/lookback.
        self.R_SQUARED_WINDOW = optuna_helper.suggest_int("r_squared_window", 20, 120) # Tunable window for R-squared trend quality, expanded upper bound
        self.R_SQUARED_DECAY = optuna_helper.suggest_int("r_squared_decay", 5, 60) # Tunable decay for R-squared momentum, expanded upper bound
        self.R_SQUARED_WEIGHT = optuna_helper.suggest_float("r_squared_weight", 0.05, 2.0) # Tunable weight for R-squared factor, with expanded upper bound

        # New tunable weight for the interaction term between residual momentum and volume surge.
        self.RESID_VOL_INTERACTION_WEIGHT = optuna_helper.suggest_float("resid_vol_interaction_weight", 0.0, 1.0) # Tunable weight for the residual momentum and volume surge interaction

        # New parameters for illiquidity momentum and volume surge from Parent 2
        # Tunable decay lengths for illiquidity momentum (window_length_tuning)
        self.illiq_mom_long_decay = optuna_helper.suggest_int("illiq_mom_long_decay", 60, 180) # Tunable long-term decay window for illiquidity momentum, range expanded
        self.illiq_mom_short_decay = optuna_helper.suggest_int("illiq_mom_short_decay", 15, 45) # Tunable short-term decay window for illiquidity momentum, range expanded
        self.illiq_mom_scaling_factor_clip = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-5, 0.5) # Expanded range for clip to allow wider exploration of scaling robustness.

        # Tunable window lengths for volume surge from Parent 2
        self.volume_surge_short_window_p2 = optuna_helper.suggest_int("volume_surge_short_window_p2", 5, 20)
        self.volume_surge_long_window_p2 = optuna_helper.suggest_int("volume_surge_long_window_p2", 60, 120)
        self.volume_surge_decay_p2 = optuna_helper.suggest_int("volume_surge_decay_p2", 10, 30)

        # Tunable weights for the new illiquidity and volume surge components from Parent 2
        self.WEIGHT_ILLIQ_MOM_P2 = optuna_helper.suggest_float("weight_illiq_mom_p2", 0.0, 1.0) # Tunable weight for illiquidity momentum from Parent 2
        self.WEIGHT_VOLUME_SURGE_P2 = optuna_helper.suggest_float("weight_volume_surge_p2", 0.0, 1.0) # Tunable weight for volume surge from Parent 2

        # New tunable weight for the interaction term between illiquidity momentum (P2) and volume surge (P2).
        self.ILLIQ_VOL_INTERACTION_P2_WEIGHT = optuna_helper.suggest_float("illiq_vol_interaction_p2_weight", 0.0, 1.0)



    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking --- (Common for all components)
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        value = panel["value"].unstack("secid") # Daily turnover in rubles
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)
        adj_close = panel["adj_close"].unstack("secid") # Adjusted close prices for R-squared
        
        # Define minimum values to prevent division by zero or extreme scaling
        MIN_ILLIQ_VALUE = 1e-9 # Small constant to prevent division by zero for illiquidity calculation.
        MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

        # --- Volume Surge Component (from Parent 1) ---
        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        volume_surge_p1 = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_zscore_p1 = ZSCORE(volume_surge_p1)

        # --- Residual Momentum Component (from Parent 1) ---
        # Calculate beta with a tunable window to capture dynamic market exposure.
        #beta = REGBETA(ret, mkt, self.beta_window) # Commented out as RegBeta is not imported yet, for now assume beta is 1 for residual
        # For now, a simplified beta calculation if REGBETA is not available in helper, or assume it's pre-calculated.
        # If REGBETA is available, uncomment the above line.
        beta = 1.0 # Placeholder for beta if REGBETA is not available or if wanting simple market-neutral

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(pd.Series(beta, index=mkt.index).shift(1).mul(mkt, axis=0)) if isinstance(beta, pd.DataFrame) else ret.sub(mkt, axis=0)

        # Calculate momentum using DECAYLINEAR of residuals.
        long_decay_resid = DECAYLINEAR(resid, self.decay_long_resid_mom)
        short_decay_resid = DECAYLINEAR(resid, self.decay_short_resid_mom)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_zscore = ZSCORE(residual_momentum)

        # --- Illiquidity Momentum Component (from Parent 1) ---

        # Calculate Amihud illiquidity: |return| per ruble of volume.
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled_p1 = ret.abs() / value.clip(lower=MIN_ILLIQ_VALUE) # Use clip to ensure value is never zero before division.

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr_p1 = illiq_unscaled_p1.quantile(0.75) - illiq_unscaled_p1.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr_p1 = iqr_p1.clip(lower=MIN_IQR)
        illiq_p1 = illiq_unscaled_p1 * (1 / iqr_p1) # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        long_term_illiq_mean_p1 = DECAYLINEAR(illiq_p1, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean_p1 = DECAYLINEAR(illiq_p1, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
        illiq_mom_p1 = long_term_illiq_mean_p1 - short_term_illiq_mean_p1
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore_p1 = ZSCORE(illiq_mom_p1)

        # --- Price-Volume Correlation Component (from Parent 1) ---
        # Calculate rolling correlation between returns and volume, addressing 'new_mechanism_search' insight.
        price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), self.PRICE_VOL_CORR_WINDOW)
        price_vol_corr_zscore = ZSCORE(price_vol_corr)
        # Fill NaN for correlation component before combining using median, for robustness.
        price_vol_corr_zscore = price_vol_corr_zscore.fillna(price_vol_corr_zscore.median()) # Changed fillna(0) to fillna(median()) for robustness

        # --- R-squared Trend Quality Component (from Parent 1) ---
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

        # --- New Interaction Term: Residual Momentum and Volume Surge (from Parent 1) ---
        # This captures combined effects where momentum is amplified by trading activity.
        resid_vol_interaction_p1 = residual_momentum_zscore * volume_surge_zscore_p1


        # --- Illiquidity Momentum Component (from Parent 2) ---
        # Calculate Amihud illiquidity: |return| per share volume.
        # Divide volume by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million shares).
        # Handle division by zero by using .where(volume > 0) to avoid infinite values.
        illiq_unscaled_p2 = ret.abs() / (vol.where(vol > 0) / 1e6) # Absolute return per million shares (protects against zero volume)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr_p2 = illiq_unscaled_p2.quantile(0.75) - illiq_unscaled_p2.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr_p2 = iqr_p2.where(iqr_p2 != 0, 1e-6)
        
        # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values from very small IQRs
        # This ensures stability in the illiquidity metric.
        scaling_factor_p2 = (1 / iqr_p2).clip(upper=1/self.illiq_mom_scaling_factor_clip) # Apply tunable clipping for robustness.
        illiq_p2 = illiq_unscaled_p2 * scaling_factor_p2 # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Both long and short terms now use DECAYLINEAR for consistent smoothing.
        # Using tunable decay windows for both long and short terms.
        long_term_illiq_mean_p2 = DECAYLINEAR(illiq_p2, self.illiq_mom_long_decay) # Decayed average illiquidity over a longer period
        short_term_illiq_mean_p2 = DECAYLINEAR(illiq_p2, self.illiq_mom_short_decay) # Decayed average illiquidity over a shorter period

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
        illiq_mom_p2 = long_term_illiq_mean_p2 - short_term_illiq_mean_p2
        # Normalize the illiquidity momentum using ZSCORE before ranking to ensure cross-sectional comparability
        illiq_mom_zscore_p2 = ZSCORE(illiq_mom_p2)

        # --- Volume Surge Component (from Parent 2) ---
        # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
        # This captures a 'volume shock' by comparing recent activity to a longer baseline.
        # Tunable window lengths for better stability and signal quality.
        surge_ratio_p2 = TS_MEAN(vol, self.volume_surge_short_window_p2) / TS_MEAN(vol, self.volume_surge_long_window_p2)

        # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
        smoothed_surge_ratio_p2 = DECAYLINEAR(surge_ratio_p2, self.volume_surge_decay_p2)

        # Cross-sectional Z-score the smoothed surge to normalize it.
        volume_surge_zscore_p2 = ZSCORE(smoothed_surge_ratio_p2)

        # --- New Interaction Term: Illiquidity Momentum (P2) and Volume Surge (P2) ---
        illiq_vol_interaction_p2 = illiq_mom_zscore_p2 * volume_surge_zscore_p2

        # --- Combined Factor --- (Blended from both parents)
        # Collect all factors and their corresponding weights for alpha_blend.
        # Z-scoring is now handled within alpha_blend after weighting the individual components.
        factors_to_blend = [
            volume_surge_zscore_p1,
            residual_momentum_zscore,
            illiq_mom_zscore_p1,
            price_vol_corr_zscore,
            r_squared_momentum_factor,
            resid_vol_interaction_p1,
            illiq_mom_zscore_p2, # Integrated from Parent 2
            volume_surge_zscore_p2, # Integrated from Parent 2
            illiq_vol_interaction_p2 # New interaction term from Parent 2 components
        ]
        # Using tunable weights for combining the components.
        weights = [
            self.VOL_SURGE_WEIGHT,
            self.RESID_MOM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.PRICE_VOL_CORR_WEIGHT,
            self.R_SQUARED_WEIGHT, # Weight for the R-squared factor
            self.RESID_VOL_INTERACTION_WEIGHT, # Weight for the interaction term from Parent 1
            self.WEIGHT_ILLIQ_MOM_P2, # Tunable weight for illiquidity momentum from Parent 2
            self.WEIGHT_VOLUME_SURGE_P2, # Tunable weight for volume surge from Parent 2
            self.ILLIQ_VOL_INTERACTION_P2_WEIGHT # Tunable weight for the new interaction term from Parent 2 components
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        # The `alpha_blend` function now performs Z-scoring on the weighted sum before ranking.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)