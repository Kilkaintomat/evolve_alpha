from __future__ import annotations

import pandas as pd
import numpy as np

from helper import DECAYLINEAR, RANK, REGBETA, TS_CORR, ZSCORE, LOG

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "r_squared_window":  # Default for new R-squared window
            return (low + high) // 2
        if name == "r_squared_decay":  # Default for new R-squared decay
            return (low + high) // 2
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "r_squared_weight":  # Default for new R-squared weight
            return (low + high) / 2.0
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
        # Tunable decay lengths for volume surge components. (window_length_optimization)
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 10, 40) # Tunable decay for short-term volume surge, expanded range
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 50, 150) # Tunable decay for long-term volume surge, expanded range

        # Tunable window for beta calculation
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 30, 100) # Tunable window for REGBETA calculation, expanded range

        # Tunable decay lengths for residual momentum components.
        self.RESID_MOM_LONG_DECAY = optuna_helper.suggest_int("resid_mom_long_decay", 40, 80) # Tunable decay for long-term residual momentum, refined range
        self.RESID_MOM_SHORT_DECAY = optuna_helper.suggest_int("resid_mom_short_decay", 10, 30) # Tunable decay for short-term residual momentum, refined range

        # Tunable window lengths for illiquidity momentum
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 80, 180) # Tunable long window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 15, 50) # Tunable short window for illiquidity momentum, expanded range
        
        # Tunable window for price-volume correlation
        self.PV_CORR_WINDOW = optuna_helper.suggest_int("pv_corr_window", 10, 50) # Tunable window for price-volume correlation, new mechanism
        self.PV_MOM_DECAY = optuna_helper.suggest_int("pv_mom_decay", 5, 30) # Tunable decay for price-volume momentum

        # Tunable window for overnight momentum decay
        self.OVERNIGHT_MOM_DECAY = optuna_helper.suggest_int("overnight_mom_decay", 10, 40) # Tunable decay for overnight momentum, addresses fixed window insight

        # Tunable minimum Interquartile Range to prevent division by zero or extreme scaling
        self.MIN_IQR = optuna_helper.suggest_float("min_iqr_threshold", 1e-7, 1e-3) # Tunable MIN_IQR threshold, adjusted range

        # New tunable parameters for R-squared trend quality (new_mechanism_exploration)
        self.R_SQUARED_WINDOW = optuna_helper.suggest_int("r_squared_window", 20, 90) # Tunable window for R-squared trend quality
        self.R_SQUARED_DECAY = optuna_helper.suggest_int("r_squared_decay", 5, 30) # Tunable decay for R-squared momentum
        self.R_SQUARED_WEIGHT = optuna_helper.suggest_float("r_squared_weight", 0.05, 0.5) # Tunable weight for R-squared factor

        # Tunable Weights for Combined Factor (component_weighting)
        # Introducing tunable weights for each z-scored component to optimize their contribution.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.2, 1.5) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.2, 1.5) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.2, 1.5) # Tunable weight for illiquidity momentum component
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_mom_weight", 0.1, 1.0) # Tunable weight for overnight momentum component
        self.PV_CORR_MOM_WEIGHT = optuna_helper.suggest_float("pv_corr_mom_weight", 0.1, 1.0) # Tunable weight for price-volume correlation momentum component, new mechanism

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component --- (window_length_optimization)
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")

        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        # This captures a burst of unusually high volume while allowing for adaptive decay.
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_factor = ZSCORE(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Ensure market return is aligned by time index

        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0)) # Ensure market return is broadcast correctly

        # Calculate momentum using DECAYLINEAR of residuals, with tunable decay lengths.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_DECAY)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_DECAY)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_factor = ZSCORE(residual_momentum)

        # --- Overnight Momentum Component --- (normalization_consistency)
        # Calculate overnight return: (open price / previous day's adjusted close) - 1
        # This captures the price movement between market close and next day's open.
        open_prices = panel["open"].unstack("secid")
        adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1

        # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal.
        # The window is now tunable to optimize performance.
        overnight_momentum = DECAYLINEAR(overnight_ret, self.OVERNIGHT_MOM_DECAY)
        # Z-score normalize for consistency with other factors before blending.
        overnight_momentum_factor = ZSCORE(overnight_momentum)

        # --- Illiquidity Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid") # Recalculate ret as it's needed here. pandas handles this efficiently.
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by clipping value to a minimum to prevent inf values.
        illiq_unscaled = ret.abs() / value.clip(lower=1e-9) # Ensure value is never zero for division

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr = iqr.clip(lower=self.MIN_IQR) # Use tunable MIN_IQR
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_factor = ZSCORE(illiq_mom)

        # --- Price-Volume Correlation Momentum Component --- (new_mechanism_exploration)
        # Calculate daily price change
        price_change = panel["adj_close"].unstack("secid").diff()
        
        # Daily volume in shares
        volume_daily = panel["volume"].unstack("secid")

        # Calculate time-series correlation between price change and volume
        pv_corr = TS_CORR(price_change, volume_daily, self.PV_CORR_WINDOW)

        # Apply DECAYLINEAR to the correlation to get momentum
        pv_corr_momentum = DECAYLINEAR(pv_corr, self.PV_MOM_DECAY)
        pv_corr_momentum_factor = ZSCORE(pv_corr_momentum)

        # --- R-squared Trend Quality Component --- (new_mechanism_exploration)
        adj_close = panel["adj_close"].unstack("secid")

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

        # --- Combined Factor --- (factor_interaction_discovery)
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor,
            pv_corr_momentum_factor,
            r_squared_momentum_factor # Include the new R-squared trend quality factor
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOL_SURGE_WEIGHT,
            self.RESID_MOM_WEIGHT,
            self.OVERNIGHT_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.PV_CORR_MOM_WEIGHT,
            self.R_SQUARED_WEIGHT # Weight for the new R-squared factor
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        # The `alpha_blend` function now takes care of Z-scoring individual factors and then ranking the sum.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)