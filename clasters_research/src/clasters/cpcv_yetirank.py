"""Optional CatBoost/YetiRank combiner for the CPCV clustering experiment.

This module is deliberately separate from ``cpcv_adapters``: the published
equal-rank / IC-blend runs must remain reproducible without CatBoost installed.
The second-machine launcher imports and registers this module explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import numpy as np
import pandas as pd

from .cpcv_adapters import ClusterMethod, blend_inputs, prepare_train, wide_features
from .cpcv_methods import FoldData, register


# Frozen, deliberately small model.  There is no tuning on CPCV test fragments:
# changing this dictionary requires a new run id, because it is copied into the
# in-memory config and therefore into the run fingerprint.
YETIRANK_PARAMS = {
    "loss_function": "YetiRank",
    "iterations": 200,
    "depth": 4,
    "learning_rate": 0.05,
    "l2_leaf_reg": 5.0,
    "random_strength": 1.0,
    "allow_writing_files": False,
}

# CPU threads are a runtime setting, not a model parameter: CatBoost CPU training
# gives bit-identical predictions for thread_count 1/4/8 (checked 2026-09-06 on the
# YetiRank shape used here), so the thread count is kept out of the run fingerprint.
MAX_AUTO_THREADS = 8


def thread_count() -> int:
    """Threads for one fit: the machine divided by the fits running beside it.

    ``YETIRANK_THREADS`` pins an explicit number.  Left at ``auto`` the count falls
    out of how many atoms the runner computes in parallel, so a serial split still
    uses the whole machine and a wide split does not oversubscribe it.
    """
    raw = os.environ.get("YETIRANK_THREADS", "auto").strip().lower()
    if raw in ("", "auto"):
        lanes = os.environ.get("CPCV_PARALLEL_LANES", "1").strip()
        lanes = int(lanes) if lanes.isdigit() and int(lanes) > 0 else 1
        return max(1, min(MAX_AUTO_THREADS, (os.cpu_count() or 1) // lanes))
    value = int(raw)
    if value < 1:
        raise ValueError("YETIRANK_THREADS must be a positive integer or 'auto'")
    return value


def _relevance(target: pd.Series) -> np.ndarray:
    """Continuous within-day percentile relevance for CatBoost ranking."""
    dates = target.index.get_level_values("begin")
    return (target.groupby(dates).rank(pct=True, method="average")
            .fillna(0.5).to_numpy(dtype=np.float64))


def _groups(index: pd.MultiIndex) -> np.ndarray:
    """Contiguous integer group id: exactly one group for each decision bar."""
    dates = index.get_level_values("begin")
    return pd.factorize(dates, sort=True)[0].astype(np.int64, copy=False)


@dataclass
class FittedYetiRank:
    membership: pd.DataFrame
    representative: str
    model: object
    state: dict

    def predict(self, test: FoldData) -> pd.DataFrame:
        x = blend_inputs(wide_features(test), self.membership, self.representative)
        x = x.reindex(test.features.index).fillna(0.0)
        scores = np.asarray(self.model.predict(x.to_numpy(dtype=np.float64)), dtype=np.float64)
        return pd.DataFrame({"score": scores}, index=test.features.index, dtype=np.float64)

    def diagnostics(self) -> dict:
        return self.state


class YetiRank(ClusterMethod):
    """One CatBoost ranker over the K cluster outputs, fit independently per split."""

    name = "yetirank"

    def fit(self, train: FoldData, *, seed: int) -> FittedYetiRank:
        try:
            from catboost import CatBoostRanker, Pool
        except ImportError as exc:  # clear failure before any partial CPCV output
            raise RuntimeError(
                "YetiRank requires catboost==1.2.10; install "
                "clasters_research/requirements-yetirank.txt"
            ) from exc

        membership, state = self.common(train, seed)
        x = blend_inputs(prepare_train(train)["wides"], membership,
                         self.cell["representative"])
        x = x.reindex(train.features.index).fillna(0.0)
        y = train.target.reindex(x.index).fillna(0.0)
        params = {**YETIRANK_PARAMS, "random_seed": int(seed)}
        threads = thread_count()
        model = CatBoostRanker(verbose=False, thread_count=threads, **params)
        model.fit(Pool(x.to_numpy(dtype=np.float64), label=_relevance(y),
                       group_id=_groups(x.index)), verbose=False)
        state.update(
            method=self.name,
            model_params=params,
            thread_count=threads,
            grouping="CatBoost group_id: one decision bar",
            relevance="continuous within-bar percentile rank of train target",
            train_rows=int(len(x)),
            train_groups=int(len(pd.unique(x.index.get_level_values("begin")))),
            feature_columns=list(x.columns),
            tuning="none; frozen parameters only, no CPCV test fragment used for tuning",
        )
        return FittedYetiRank(membership, self.cell["representative"], model, state)


def register_yetirank() -> None:
    """Register once, without changing the default no-CatBoost CPCV registry."""
    from .cpcv_methods import REGISTRY
    if "yetirank" not in REGISTRY:
        register("yetirank", YetiRank, version="1-catboost-1.2.10")
