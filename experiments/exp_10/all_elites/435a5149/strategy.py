from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, EMA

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
        # Tunable window lengths for short and long term averages for volume surge.
        # This addresses the 'window_length_tuning' insight.
        self.short_window = optuna_helper.suggest_int("short_window", 3, 15) # Tunable short window for DECAYLINEAR, narrowed range to focus on recent activity
        self.long_window = optuna_helper.suggest_int("long_window", 30, 90) # Tunable long window for EMA, to provide a smoothed baseline

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        vol = panel["volume"].unstack("secid")          # дневные объёмы в штуках

        # Calculate the short-term average volume using DECAYLINEAR to emphasize recent activity.
        # This captures the 'transient volume shock' more effectively than a simple mean.
        short_avg_vol = DECAYLINEAR(vol, self.short_window)

        # Calculate the long-term average volume using EMA as a baseline, addressing 'averaging_method_variation' insight.
        # EMA provides a smoother, decay-weighted average which might better represent sustained trends.
        long_avg_vol = EMA(vol, self.long_window)

        # The surge is the ratio of short-term (recent, decayed) volume to long-term (baseline) volume.
        # This identifies periods where recent volume is unusually high compared to its historical average.
        # Added a small epsilon to the denominator to prevent division by zero, ensuring robustness.
        surge = short_avg_vol / long_avg_vol.where(long_avg_vol != 0, 1e-6)

        # Rank the surge values cross-sectionally. Higher surge (more attention) should rank higher.
        # This aligns with the hypothesis that high abnormal volume predicts appreciation.
        return RANK(surge)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)