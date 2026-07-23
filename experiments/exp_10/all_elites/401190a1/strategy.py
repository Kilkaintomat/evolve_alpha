from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for volume surge to better capture market-specific anomalies.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 5, 20) # Short window for capturing recent volume spikes.
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 30, 90) # Long window for establishing a baseline volume.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.4) # Tunable weight for the volume surge component.

        # Tunable window length for beta calculation to adapt to market volatility.
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80) # Window for calculating beta.
        self.RESID_MOM_LONG_DECAY = optuna_helper.suggest_int("resid_mom_long_decay", 50, 90) # Long decay window for residual momentum.
        self.RESID_MOM_SHORT_DECAY = optuna_helper.suggest_int("resid_mom_short_decay", 15, 30) # Short decay window for residual momentum.
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.2, 0.5) # Tunable weight for the residual momentum component.

        # Tunable window for overnight momentum to capture short-term trends effectively.
        self.OVERNIGHT_MOM_WINDOW = optuna_helper.suggest_int("overnight_mom_window", 10, 30) # Window for overnight momentum.
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_momentum_weight", 0.1, 0.3) # Tunable weight for overnight momentum.

        # Tunable window lengths for illiquidity momentum for responsiveness.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Long window for illiquidity momentum.
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 50, 70) # Short window for illiquidity momentum.
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.4) # Tunable weight for illiquidity momentum.

        # Tunable minimum IQR value for robust scaling, preventing division by zero with small IQR.
        self.MIN_IQR_VALUE = optuna_helper.suggest_float("min_iqr_value", 1e-7, 1e-5, step=1e-7) # Minimum value for IQR to prevent division by zero.

    def alpha_blend(self, factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
        # Helper function to blend multiple factors with given weights and normalize.
        # First RANK each factor, then apply weights, and finally rank the combination.
        if not factors or sum(weights) == 0:
            return pd.DataFrame() # Return empty if no factors or zero total weight

        # Rank normalize each factor cross-sectionally before blending.
        # This ensures all components are on a consistent rank-based scale.
        normalized_factors = [RANK(f) for f in factors]

        # Apply weights and sum them up
        weighted_sum = sum(nf * w for nf, w in zip(normalized_factors, weights))

        # Rank the final combined factor for the ultimate cross-sectional signal.
        return RANK(weighted_sum)

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")
        # Calculate volume surge: short-term mean volume vs long-term mean volume.
        # Tunable window lengths are used here.
        short_term_volume = TS_MEAN(vol, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = TS_MEAN(vol, self.VOL_SURGE_LONG_WINDOW)

        # Calculate raw volume surge ratio.
        volume_surge_raw = short_term_volume / long_term_volume.where(long_term_volume != 0, self.MIN_IQR_VALUE) # Use MIN_IQR_VALUE for robustness.

        # Dynamically scale volume surge by the inverse of its interquartile range (IQR).
        # This mirrors the beneficial scaling method used for illiquidity, improving comparability.
        iqr_vol_surge = volume_surge_raw.quantile(0.75) - volume_surge_raw.quantile(0.25)
        iqr_vol_surge = iqr_vol_surge.where(iqr_vol_surge != 0, self.MIN_IQR_VALUE) # Use MIN_IQR_VALUE for robustness.
        volume_surge_factor = volume_surge_raw * (1 / iqr_vol_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals, with tunable windows.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_DECAY)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_DECAY)

        # The residual momentum is a ratio of slow and fast smoothed residual components.
        # Using .where to explicitly handle division by zero for robustness.
        residual_momentum_factor = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, self.MIN_IQR_VALUE)

        # --- Overnight Momentum Component ---
        # Calculate overnight return: (open price / previous day's adjusted close) - 1
        # This captures the price movement between market close and next day's open.
        open_prices = panel["open"].unstack("secid")
        adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1

        # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal, with a tunable window.
        overnight_momentum_factor = DECAYLINEAR(overnight_ret, self.OVERNIGHT_MOM_WINDOW)

        # --- Illiquidity Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, self.MIN_IQR_VALUE)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Tunable window lengths are used here, and DECAYLINEAR for consistency.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom_factor = long_term_illiq_mean - short_term_illiq_mean

        # --- Combined Factor ---
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOL_SURGE_WEIGHT,
            self.RESID_MOM_WEIGHT,
            self.OVERNIGHT_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = self.alpha_blend(factors_to_blend, weights)

        return combined_factor

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)