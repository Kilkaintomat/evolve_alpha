from __future__ import annotations

import pandas as pd
import numpy as np
import random # Import random for broader parameter exploration

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, CORR, LOG, DELTA # Import CORR for the new price-volume component, LOG for R-squared, DELTA for macro factors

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
        # New tunable parameter for power transformation of volume surge, consistent with illiquidity momentum's power transform.
        self.VOL_SURGE_POWER = optuna_helper.suggest_float("vol_surge_power", 0.5, 2.0)

        # Tunable window for beta calculation. Adopted from Parent 2.
        # Expanded range to address 'beta_calculation_window' insight.
        # Expanded the upper bound for beta_window to explore longer-term market dependency.
        self.beta_window = optuna_helper.suggest_int("beta_window", 30, 150) # Tunable window for calculating beta, addressing 'parameter_tuning' insight.

        # Tunable decay lengths for residual momentum components. Adopted from Parent 2.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 40, 70) # Decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 10, 25) # Decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum. Adopted from Parent 2.
        # These are now tunable to capture dynamic illiquidity behaviors.
        # Expanded the upper bound for long window to explore even longer-term illiquidity trends.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 200) # Tunable long window for illiquidity momentum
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
        # Expanded the upper bound for R_SQUARED_WINDOW to capture broader trend qualities.
        self.R_SQUARED_WINDOW = optuna_helper.suggest_int("r_squared_window", 20, 180) # Tunable window for R-squared trend quality, expanded upper bound
        self.R_SQUARED_DECAY = optuna_helper.suggest_int("r_squared_decay", 5, 30) # Tunable decay for R-squared momentum
        self.R_SQUARED_WEIGHT = optuna_helper.suggest_float("r_squared_weight", 0.05, 1.0) # Tunable weight for R-squared factor, with expanded upper bound

        # New tunable weight for the interaction term between residual momentum and volume surge.
        self.RESID_VOL_INTERACTION_WEIGHT = optuna_helper.suggest_float("resid_vol_interaction_weight", 0.0, 2.0) # Tunable weight for the residual momentum and volume surge interaction, expanded range
        
        # Tunable parameters for macro factors (reintroduced for combined factor)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 15) # Tunable lag for USDRUB returns

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 60) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 15) # Tunable lag for Brent oil returns

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 10, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 7) # Tunable lag for RUONIA returns

        # New tunable weight for macro interaction with illiquidity momentum
        self.MACRO_ILLIQ_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_illiq_interaction_weight", 0.0, 0.5) # Tunable weight for macro interaction on illiquidity momentum


    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking ----
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        value = panel["value"].unstack("secid") # Daily turnover in rubles
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)
        adj_close = panel["adj_close"].unstack("secid") # Adjusted close prices for R-squared
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate

        # --- Volume Surge Component --- 
        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Apply power transformation to volume surge, similar to illiquidity momentum, for non-linear scaling.
        volume_surge = volume_surge.apply(lambda x: x**self.VOL_SURGE_POWER)
        # Fill NaN for volume surge ratio using median to improve robustness, consistent with imputation strategy.
        volume_surge = volume_surge.fillna(volume_surge.median()) 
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
        MIN_IQR = 1e-6  # Minimum Interquartile Range to prevent division by zero or extreme scaling. Adjusted for slightly more sensitivity.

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

        # --- Macro Factor Calculation ---
        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW).ffill().fillna(0)

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__.
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW).ffill().fillna(0)

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__.
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW).ffill().fillna(0)

        # Introduce macro factor influence into illiquidity momentum (macro_conditioning, new_mechanism_exploration)
        # Z-score macro trends to normalize their impact.
        z_usdrub = ZSCORE(usdrub_trend)
        z_brent = ZSCORE(brent_trend)
        z_ruonia = ZSCORE(ruonia_trend) # Z-score RUONIA trend

        # Conditional adjustment for illiquidity momentum based on macro trends, now including RUONIA.
        # The factor is scaled by an interaction term to reflect macro regime impact.
        # Added RUONIA to the macro adjustment for a more comprehensive macro conditioning.
        macro_adjusted_illiq_mom = illiq_mom * (1 + self.MACRO_ILLIQ_INTERACTION_WEIGHT * (z_usdrub + z_brent + z_ruonia) / 3)

        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        # Use the macro-adjusted illiquidity momentum for z-scoring.
        illiq_mom_zscore = ZSCORE(macro_adjusted_illiq_mom)

        # --- Price-Volume Correlation Component --- 
        # Calculate rolling correlation between returns and volume, addressing 'new_mechanism_search' insight.
        price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), self.PRICE_VOL_CORR_WINDOW)
        price_vol_corr_zscore = ZSCORE(price_vol_corr)
        # Fill NaN for correlation component before combining using median, for robustness, based on 'robustness_improvement' insight.
        price_vol_corr_zscore = price_vol_corr_zscore.fillna(price_vol_corr_zscore.median()) 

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

        # --- New Interaction Term: Residual Momentum and Volume Surge --- 
        # This captures combined effects where momentum is amplified by trading activity.
        resid_vol_interaction = residual_momentum_zscore * volume_surge_zscore

        # --- Combined Factor --- 
        # Collect all factors and their corresponding weights for alpha_blend.
        # Z-scoring is now handled within alpha_blend after weighting the individual components.
        factors_to_blend = [
            volume_surge_zscore,
            residual_momentum_zscore,
            illiq_mom_zscore,
            price_vol_corr_zscore,
            r_squared_momentum_factor,
            resid_vol_interaction # Include the new interaction term
        ]
        # Using tunable weights for combining the components.
        weights = [
            self.VOL_SURGE_WEIGHT,
            self.RESID_MOM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.PRICE_VOL_CORR_WEIGHT,
            self.R_SQUARED_WEIGHT,
            self.RESID_VOL_INTERACTION_WEIGHT # Weight for the new interaction term
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        # The `alpha_blend` function now performs Z-scoring on the weighted sum before ranking.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)