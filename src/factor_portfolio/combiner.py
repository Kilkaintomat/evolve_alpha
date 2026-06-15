"""Combiner: the only learnable model in the pipeline, and only at Stage 3.

Maps the orthogonal factor pool to one composite residual-return score per stock. Start
with a rolling IC-weighted linear blend (weights re-estimated each step, no fixation), then
upgrade to LightGBM with fixed hyperparameters, shrunk for small N (num_leaves <= 15). DL is
out of the current scope. The combiner sits behind a fixed interface (factors to score), so
swapping the model never touches the evolution and it never enters the fitness. The mode
comes from foundation.eval_protocol.EVAL_PROTOCOL.combiner.
"""
from __future__ import annotations

import pandas as pd


class Combiner:
    """Fixed interface from a factor matrix to a per-stock score.

    Implementations: rolling_linear (IC-weighted, start) and lightgbm (fixed, shrunk).
    """

    def fit(self, factors: pd.DataFrame, target: pd.Series) -> "Combiner":
        """Fit on the train split; eval_protocol decides rolling refit or fixed fit."""
        raise NotImplementedError

    def predict(self, factors: pd.DataFrame) -> pd.Series:
        """Return one composite score per stock per bar."""
        raise NotImplementedError


def ic_weighted_blend(factors: pd.DataFrame, icir_by_factor: dict[str, float]) -> pd.Series:
    """Rolling start: composite = sum_k (ICIR_k * z_k) / sum_k ICIR_k, weights re-estimated."""
    raise NotImplementedError("z-score each factor cross-sectionally, weight by ICIR, sum")
