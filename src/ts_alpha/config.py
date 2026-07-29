"""Configuration for the ts_alpha contour.

All windows are in bars of the daily panel. The embargo equals
EVAL_PROTOCOL.boundary_skip_bars: a label at bar t uses ret_{t+2}, so the
last two bars before any evaluation block are dropped from training.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from foundation.eval_protocol import EVAL_PROTOCOL


@dataclass(frozen=True)
class TSAlphaConfig:
    # features
    pool: str = "alpha_448"
    n_features: int = 100
    coverage_min: float = 0.5

    # walk-forward geometry (calendar-quarter trade blocks)
    train_bars: int = 504
    min_train_bars: int = 250
    inner_val_bars: int = 63
    embargo: int = EVAL_PROTOCOL.boundary_skip_bars  # = 2
    first_trade_quarter: str = "2014Q1"

    # tuning (FIT partition only)
    n_trials: int = 30
    tune_first_quarter: str = "2019Q1"
    tune_last_quarter: str = "2022Q4"
    min_tune_folds: int = 4

    # execution
    fee: float = 3e-4
    div_credit: float = 0.87
    sigma_window: int = 63
    pt_mults: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0)
    sl_mults: tuple[float, ...] = (0.75, 1.5, 2.25, 3.0)
    mhp_grid: tuple[int, ...] = (1, 3, 5, 10)

    # portfolio
    top_n_per_side: int = 10
    calib_quarters: int = 6
    beta_max: float = 1.0
    beta_window_bars: int = 250

    seed: int = 20260729


@dataclass(frozen=True)
class RunPaths:
    root: Path

    @property
    def features(self) -> Path:
        return self.root / "features"

    @property
    def ranking(self) -> Path:
        return self.root / "ranking"

    @property
    def tuning(self) -> Path:
        return self.root / "tuning"

    @property
    def walkforward(self) -> Path:
        return self.root / "walkforward"

    @property
    def backtest(self) -> Path:
        return self.root / "backtest"

    @property
    def portfolio(self) -> Path:
        return self.root / "portfolio"

    @property
    def figs(self) -> Path:
        return self.root / "figs"

    def mkdirs(self) -> None:
        for p in (self.root, self.features, self.ranking, self.tuning,
                  self.walkforward, self.backtest, self.portfolio, self.figs):
            p.mkdir(parents=True, exist_ok=True)


DEFAULT_CONFIG = TSAlphaConfig()
