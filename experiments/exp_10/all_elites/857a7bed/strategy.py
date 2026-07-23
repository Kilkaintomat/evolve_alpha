from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, TS_STD, CORR

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "decay_short_vol_surge": # Default for short vol surge window
            return 15
        if name == "decay_long_vol_surge": # Default for long vol surge window
            return 75
        if name == "beta_window": # Default beta window based on common practice
            return 63
        if name == "decay_long_resid_mom": # Default for long residual momentum window
            return 40
        if name == "decay_short_resid_mom": # Default for short residual momentum window
            return 10
        if name == "illiq_mom_long_window": # Default for long illiquidity momentum window
            return 120
        if name == "illiq_mom_short_window": # Default for short illiquidity momentum window
            return 60
        if name == "min_iqr": # Default for minimum IQR to prevent division by zero
            return 1e-5
        if name == "price_vol_corr_window": # Default for price-vol correlation window
            return 20
        if name == "overnight_mom_decay": # Default for overnight momentum decay window
            return 20
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight": # Default for volume surge weight
            return 0.30
        if name == "resid_mom_weight": # Default for residual momentum weight
            return 0.30
        if name == "overnight_mom_weight": # Default for overnight momentum weight
            return 0.15 # Adjusted default weight for overnight momentum
        if name == "illiq_mom_weight": # Default for illiquidity momentum weight
            return 0.20
        if name == "price_vol_corr_weight": # Default for price-vol correlation weight
            return 0.15 # Adjusted default weight for price-vol correlation
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components, addressing 'decay_window_tuning' insight.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 10, 30) # Decay for short-term volume surge (e.g., 4 weeks)
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 50, 100) # Decay for long-term volume surge (e.g., ~4.5 months)

        # Tunable window for beta calculation, addressing 'parameter_tuning' insight.
        self.beta_window = optuna_helper.suggest_int("beta_window", 30, 120) # Tunable window for calculating beta, expanded range

        # Tunable decay lengths for residual momentum components, addressing 'decay_window_tuning' insight.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 40, 70) # Decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 15, 30) # Decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum, addressing 'decay_window_tuning' insight.
        # These are now tunable to capture dynamic illiquidity behaviors.
        self.illiq_mom_long_window = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.illiq_mom_short_window = optuna_helper.suggest_int("illiq_mom_short_window", 20, 40) # Tunable short window for illiquidity momentum
        self.min_iqr = optuna_helper.suggest_float("min_iqr", 1e-6, 1e-4) # Tunable minimum IQR to prevent division by zero, addressing 'ad_hoc_epsilon_in_division' and 'illiquidity_scaling' insights.

        # Tunable window for price-volume correlation component.
        self.price_vol_corr_window = optuna_helper.suggest_int("price_vol_corr_window", 10, 30) # Tunable window for price-volume correlation

        # Tunable decay window for overnight momentum.
        self.overnight_mom_decay = optuna_helper.suggest_int("overnight_mom_decay", 10, 30) # Tunable decay for overnight momentum, addressing 'overnight_momentum_window' insight.

        # Tunable weights for each z-scored component to optimize their contribution, addressing 'component_weighting' insight.
        self.vol_surge_weight = optuna_helper.suggest_float("vol_surge_weight", 0.0, 1.0) # Tunable weight for volume surge component
        self.resid_mom_weight = optuna_helper.suggest_float("resid_mom_weight", 0.0, 1.0) # Tunable weight for residual momentum component
        self.overnight_mom_weight = optuna_helper.suggest_float("overnight_mom_weight", 0.0, 1.0) # Tunable weight for overnight momentum component
        self.illiq_mom_weight = optuna_helper.suggest_float("illiq_mom_weight", 0.0, 1.0) # Tunable weight for illiquidity momentum component
        self.price_vol_corr_weight = optuna_helper.suggest_float("price_vol_corr_weight", 0.0, 0.5) # Tunable weight for price-volume correlation component

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking --- 
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        value = panel["value"].unstack("secid") # Daily turnover in rubles
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX (market return)

        # --- Volume Surge Component ---
        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume, using tunable windows.
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable.
        volume_surge_zscore = ZSCORE(volume_surge)

        # --- Residual Momentum Component ---
        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.beta_window)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals with tunable decay lengths.
        long_decay_resid = DECAYLINEAR(resid, self.decay_long_resid_mom)
        short_decay_resid = DECAYLINEAR(resid, self.decay_short_resid_mom)

        # The residual momentum is a ratio of slow and fast smoothed residual components.
        # Removed hardcoded epsilon, relying on DECAYLINEAR's smoothing and the nature of market data to avoid exact zero denominators.
        residual_momentum = long_decay_resid / short_decay_resid
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_zscore = ZSCORE(residual_momentum)

        # --- Overnight Momentum Component ---
        # Calculate overnight return: (open price / previous day's adjusted close) - 1
        open_prices = panel["open"].unstack("secid")
        adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1

        # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal, with a tunable window.
        overnight_momentum = DECAYLINEAR(overnight_ret, self.overnight_mom_decay) # Using tunable decay window
        overnight_momentum_zscore = ZSCORE(overnight_momentum)

        # --- Illiquidity Momentum Component ---
        # Calculate Amihud illiquidity: |return| per ruble of volume.
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR). 'illiquidity_scaling'
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling, using tunable min_iqr.
        iqr = iqr.clip(lower=self.min_iqr)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages with tunable windows.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.illiq_mom_long_window)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.illiq_mom_short_window)

        # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Price-Volume Correlation Component (New) ---
        # Calculate daily price change using adj_close.diff()
        adj_close = panel["adj_close"].unstack("secid")
        price_change = adj_close.diff()
        
        # Daily volume in shares
        volume_daily = panel["volume"].unstack("secid")

        # Calculate rolling correlation between price change and volume, addressing 'new_mechanism_search' insight.
        # Removed fillna(0) from ret and vol for CORR input to avoid artificial correlation.
        price_vol_corr = CORR(price_change, volume_daily, self.price_vol_corr_window)
        price_vol_corr_zscore = ZSCORE(price_vol_corr)
        # Fill NaN for correlation component before combining using mean, addressing 'fragile' insight.
        price_vol_corr_zscore = price_vol_corr_zscore.fillna(price_vol_corr_zscore.mean())

        # --- Combined Factor ---
        # Combine the normalized components with tunable weights, addressing 'component_weighting' insight.
        combined_factor = (self.vol_surge_weight * volume_surge_zscore) + \
                          (self.resid_mom_weight * residual_momentum_zscore) + \
                          (self.overnight_mom_weight * overnight_momentum_zscore) + \
                          (self.illiq_mom_weight * illiq_mom_zscore) + \
                          (self.price_vol_corr_weight * price_vol_corr_zscore)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)