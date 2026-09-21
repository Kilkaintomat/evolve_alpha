"""Public model protocol and explicit registry; no model logic in CPCV mathematics.

Inputs: isolated FoldData. Outputs: frozen predictions and JSON diagnostics.
Contract: AGENT_PLAN.md CPCV amendment. New methods register a versioned factory.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, Mapping, Callable
import pandas as pd
import numpy as np


@dataclass
class FoldData:
    features: pd.DataFrame
    target: pd.Series | None = None
    # Cache belongs exclusively to THIS fold object and is never shared with test.
    cache: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        idx = self.features.index
        if not isinstance(idx, pd.MultiIndex) or idx.nlevels != 2 or idx.has_duplicates:
            raise ValueError('FoldData requires unique panel rows')
        if not idx.is_monotonic_increasing or self.features.columns.has_duplicates:
            raise ValueError('FoldData axes must be canonical')
        if (pd.DatetimeIndex(idx.get_level_values(0)) >= '2025-01-01').any():
            raise ValueError('holdout 2025+ forbidden')
        if self.target is not None and not self.target.index.equals(idx):
            raise ValueError('target and features must have identical index')

    def subset(self, positions, *, prediction=False) -> FoldData:
        return FoldData(self.features.iloc[positions].copy(), None if prediction else
                        self.target.iloc[positions].copy() if self.target is not None else None)


class FittedCPCVMethod(Protocol):
    def predict(self, test: FoldData) -> pd.DataFrame: ...
    def diagnostics(self) -> Mapping[str, object]: ...


class CPCVMethod(Protocol):
    name: str
    def fit(self, train: FoldData, *, seed: int) -> FittedCPCVMethod: ...
    # Optional: ``prepare(train, test)`` fills the per-fold caches that every
    # configuration of this method shares.  A parallel runner calls it once per
    # split before forking; a method without it simply computes inside each fit.


REGISTRY: dict[str, tuple[str, Callable[..., CPCVMethod]]] = {}


def register(name: str, factory: Callable[..., CPCVMethod], *, version: str) -> None:
    if not name.isidentifier() or not version or name in REGISTRY:
        raise ValueError('method name must be unique; explicit version required')
    REGISTRY[name] = (version, factory)


def create(name: str, **kwargs) -> CPCVMethod:
    if name not in REGISTRY:
        raise ValueError(f'unknown CPCV method {name!r}; registered: {sorted(REGISTRY)}')
    method = REGISTRY[name][1](**kwargs)
    if method.name != name:
        raise ValueError('factory method name mismatch')
    return method


def validate_predictions(frame: pd.DataFrame, index: pd.MultiIndex) -> None:
    if not isinstance(frame, pd.DataFrame) or list(frame.columns) != ['score']:
        raise ValueError('predictions must have exactly one score column')
    if not frame.index.equals(index):
        raise ValueError('adapter changed dates or universe')
    if frame.score.dtype != np.float64 or not np.isfinite(frame.score).all():
        raise ValueError('scores must be finite float64')
