from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, CORR # Import CORR for the new price-volume component

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "beta_window": # Default beta window based on common practice
            return 63
        # Expanded ranges for decay windows to allow broader exploration
        if name == "decay_short_vol_surge": return 25
        if name == "decay_long_vol_surge": return 90
        if name == "decay_long_resid_mom": return 50
        if name == "decay_short_resid_mom": return 15
        if name == "price_vol_corr_window": return 20
        if name == "overnight_intraday_short_decay": return 10
        if name == "overnight_intraday_long_decay": return 30
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "vol_surge_weight": # Bias volume surge weight slightly higher
            return 1.2
        if name == "resid_mom_weight": # Bias residual momentum weight slightly higher
            return 1.1
        if name == "illiq_mom_weight": # Bias illiquidity momentum weight slightly higher
            return 0.9
        if name == "price_vol_corr_weight": # Default for new weight
            return 0.5
        if name == "overnight_intraday_weight": # Default for the new component
            return 0.7
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components. Expanded ranges for broader exploration.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 10, 40) # Expanded decay for short-term volume surge
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 60, 150) # Expanded decay for long-term volume surge

        # Tunable window for beta calculation
        self.beta_window = optuna_helper.suggest_int("beta_window", 40, 90) # Tunable window for calculating beta, addressing 'parameter_tuning' insight.

        # Tunable decay lengths for residual momentum components. Expanded ranges for broader exploration.
        self.decay_long_resid_mom = optuna_helper.suggest_int("decay_long_resid_mom", 30, 90) # Expanded decay for long-term residual momentum
        self.decay_short_resid_mom = optuna_helper.suggest_int("decay_short_resid_mom", 5, 30) # Expanded decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum
        # These are now tunable to capture dynamic illiquidity behaviors.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 40) # Tunable short window for illiquidity momentum

        # Tunable weights for each z-scored component to optimize their contribution.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.5, 2.0) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.5, 2.0) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.5, 2.0) # Tunable weight for illiquidity momentum component

        # New parameter for price-volume correlation component, addressing 'new_mechanism_search' insight
        self.PRICE_VOL_CORR_WINDOW = optuna_helper.suggest_int("price_vol_corr_window", 10, 30) # Tunable window for price-volume correlation
        self.PRICE_VOL_CORR_WEIGHT = optuna_helper.suggest_float("price_vol_corr_weight", 0.0, 1.0) # Tunable weight for price-volume correlation

        # New parameters for overnight vs. intraday momentum component
        self.OVERNIGHT_INTRADAY_SHORT_DECAY = optuna_helper.suggest_int("overnight_intraday_short_decay", 5, 20) # Short decay for overnight/intraday momentum
        self.OVERNIGHT_INTRADAY_LONG_DECAY = optuna_helper.suggest_int("overnight_intraday_long_decay", 20, 60) # Long decay for overnight/intraday momentum
        self.OVERNIGHT_INTRADAY_WEIGHT = optuna_helper.suggest_float("overnight_intraday_weight", 0.0, 1.5) # Weight for the new component

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Unstacking ---
        close = panel["close"].unstack("secid") # Raw close price
        open_price = panel["open"].unstack("secid") # Raw open price
        adj_close = panel["adj_close"].unstack("secid") # Adjusted close for returns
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

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr = iqr.clip(lower=MIN_IQR)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Price-Volume Correlation Component ---
        # Calculate rolling correlation between returns and volume, addressing 'new_mechanism_search' insight.
        # This captures how price movements relate to trading activity, which can indicate trend strength or reversals.
        price_vol_corr = CORR(ret.fillna(0), vol.fillna(0), self.PRICE_VOL_CORR_WINDOW)
        # Refined NaN handling for price_vol_corr_zscore by imputing with median instead of zero.
        price_vol_corr_zscore = ZSCORE(price_vol_corr.fillna(price_vol_corr.median()))

        # --- Overnight vs. Intraday Momentum Component (New) ---
        # Calculate overnight return (close of previous day to open of current day)
        overnight_ret = open_price / adj_close.shift(1) - 1
        # Calculate intraday return (open to close of current day)
        intraday_ret = close / open_price - 1

        # Smooth overnight and intraday returns using DECAYLINEAR
        # This helps capture the persistent dynamics of each return type.
        smoothed_overnight = DECAYLINEAR(overnight_ret.fillna(0), self.OVERNIGHT_INTRADAY_SHORT_DECAY)
        smoothed_intraday = DECAYLINEAR(intraday_ret.fillna(0), self.OVERNIGHT_INTRADAY_SHORT_DECAY)

        # Create a momentum signal based on the difference between short-term and long-term smoothed overnight returns
        # And similarly for intraday returns.
        overnight_momentum = DECAYLINEAR(smoothed_overnight, self.OVERNIGHT_INTRADAY_SHORT_DECAY) -\
                             DECAYLINEAR(smoothed_overnight, self.OVERNIGHT_INTRADAY_LONG_DECAY)
        intraday_momentum = DECAYLINEAR(smoothed_intraday, self.OVERNIGHT_INTRADAY_SHORT_DECAY) -\
                            DECAYLINEAR(smoothed_intraday, self.OVERNIGHT_INTRADAY_LONG_DECAY)

        # Combine overnight and intraday momentum, and Z-score normalize.
        overnight_intraday_momentum_zscore = ZSCORE(overnight_momentum + intraday_momentum)

        # --- Combined Factor ---
        # Combine the normalized volume surge, residual momentum, illiquidity momentum, price-volume correlation, and overnight/intraday momentum components.
        # Weights are now tunable to allow for optimization of their relative importance.
        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                          (self.RESID_MOM_WEIGHT * residual_momentum_zscore) + \
                          (self.ILLIQ_MOM_WEIGHT * illiq_mom_zscore) + \
                          (self.PRICE_VOL_CORR_WEIGHT * price_vol_corr_zscore) + \
                          (self.OVERNIGHT_INTRADAY_WEIGHT * overnight_intraday_momentum_zscore.fillna(0)) # Fill NaNs for the new component before combining

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)