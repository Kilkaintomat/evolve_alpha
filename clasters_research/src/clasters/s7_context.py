"""One read-only S7 data context shared by every K and representative."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from . import data, paths
from .s7_composite import prepare_centered_ranks
from .s7_rankic import shared_block_indices
from .s7_representatives import validate_factor_stats


@dataclass(frozen=True)
class S7Context:
    """All reusable S7 inputs; no clustering result and no B2 state lives here."""

    universe: data.Universe
    windows: data.Windows
    factor_stats: pd.DataFrame
    centered_ranks: dict[str, pd.DataFrame]
    target: pd.DataFrame
    block_indices: np.ndarray

    @property
    def signs(self) -> dict[str, float]:
        return dict(zip(self.factor_stats["fid"], self.factor_stats["sign_fit"], strict=True))


def read_factor_stats(cfg: dict[str, Any], *, required_fids: Sequence[str] | None = None
                      ) -> pd.DataFrame:
    """Read the immutable CSV once and enforce the exact 347-row FIT contract."""
    frame = pd.read_csv(paths.repo_input(cfg["inputs"]["factor_stats"]))
    return validate_factor_stats(
        frame, expected_n=int(cfg["inputs"]["expected_n_factors"]),
        required_fids=required_fids,
    )


def build_target(cfg: dict[str, Any], windows: data.Windows) -> pd.DataFrame:
    """Build exactly ``ic_target(..., beta_window_bars=250).shift(-2)``."""
    from foundation.market_series import ic_target  # heavy imports are user-command only
    from foundation.panel_loader import load_panel

    panel = load_panel(cfg["inputs"]["panel_partition"])
    ret = panel["ret"].unstack("secid")
    beta_window = int(cfg["book"]["beta_window_bars"])
    if beta_window != 250:
        raise data.DataContractError(f"S7 beta_window_bars={beta_window}, expected 250")
    target = ic_target(ret, panel, beta_window_bars=beta_window).shift(-2)
    return target.reindex(index=windows.all_dates, columns=windows.columns)


def prepare_s7_context(cfg: dict[str, Any], *,
                       fids: Sequence[str] | None = None,
                       verify_wide_files: bool = True,
                       target_builder: Callable[[dict[str, Any], data.Windows], pd.DataFrame] | None = None,
                       progress: Callable[[str], None] | None = None) -> S7Context:
    """Load/rank every requested archived wide once, ready for all S7 cells.

    The default universe is strong=263.  A caller may explicitly request base=347
    for the blocking parity control; it remains a benchmark, never clustering input.
    """
    emit = progress or (lambda _message: None)
    universe = data.load_universe(
        cfg, verify_wide_files=verify_wide_files, progress=emit,
    )
    selected = tuple(sorted(map(str, fids))) if fids is not None else universe.strong_fids
    allowed = set(universe.base_fids)
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= allowed:
        raise data.DataContractError("S7 fids must be a unique non-empty subset of base=347")

    wides_dir = paths.repo_input(cfg["inputs"]["wides_dir"])
    first = data.read_wide(wides_dir / f"{universe.base_fids[0]}.parquet")
    windows = data.derive_windows(first.index, first.columns, cfg)
    expected_columns = int(cfg["composite"]["score_grid"]["columns"])
    if len(windows.columns) != expected_columns:
        raise data.DataContractError(
            f"S7 score grid has {len(windows.columns)} secids instead of {expected_columns}"
        )
    wides: dict[str, pd.DataFrame] = {}
    for position, fid in enumerate(selected, 1):
        wide = first if fid == universe.base_fids[0] else data.read_wide(
            wides_dir / f"{fid}.parquet"
        )
        if not wide.index.equals(windows.all_dates) or not wide.columns.equals(windows.columns):
            raise data.DataContractError(f"{fid}: axes differ from the canonical S7 grid")
        wides[fid] = wide
        if position % 25 == 0 or position == len(selected):
            emit(f"S7 archived wides: {position}/{len(selected)}")
    ranks = prepare_centered_ranks(wides, selected)
    del wides

    stats = read_factor_stats(cfg, required_fids=selected)
    target = (target_builder or build_target)(cfg, windows)
    if not isinstance(target, pd.DataFrame):
        raise data.DataContractError("S7 target builder did not return a DataFrame")
    target = target.reindex(index=windows.all_dates, columns=windows.columns)
    boot = cfg["bootstrap"]["rankic_ci"]
    indices = shared_block_indices(
        len(windows.val_rankic_dates), block=int(boot["block_bars"]),
        n_boot=int(boot["n_boot"]), seed=int(boot["seed"]),
    )
    return S7Context(
        universe=universe, windows=windows, factor_stats=stats,
        centered_ranks=ranks, target=target, block_indices=indices,
    )
