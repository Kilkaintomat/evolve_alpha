"""Cross-sectional 5-minute bar panel for the single-stock MOEX universe.

Source: MOEX ISS, board TQBR, 5-minute candles. The harness resamples to the working
horizon (5min, 15min, 1h, 1d) per config, then computes the factor and residual returns
on it. The loader returns a long DataFrame indexed by (begin, secid) with bar columns plus
context. It keeps the partition, test-lock, warmup, and no-forward-fill discipline.
Realized forward returns never reach a candidate.

Sessions: main 10:00-18:45 plus evening, Europe/Moscow. Halt gaps stay NaN in features
(no forward-fill). All names align to a common time grid. Build with scripts/build_panel.py.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from foundation.splits import Partition

_PANEL_DIR = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel"))

# Columns a factor candidate may read. Realized forward returns are never included.
_EXPOSED_COLUMNS: tuple[str, ...] = (
    "open", "high", "low", "close", "volume", "value", "vwap",
    "ret", "imoex", "usdrub", "div_yield", "upside",
)


def _resolve_partition(requested: Partition) -> Partition:
    """Allow the test partition only when ALPHA_PARTITION=test (champion eval).

    Evolution never sets that flag, so reading test during evolution raises
    PermissionError. Mirrors data_loader._resolve_partition.
    """
    allowed = os.environ.get("ALPHA_PARTITION", "train_val")
    if requested in ("test", "train_val_test") and allowed != "test":
        raise PermissionError(
            f"partition {requested!r} is locked during evolution "
            f"(ALPHA_PARTITION={allowed!r}); evaluate the champion in a separate run."
        )
    return requested


def load_panel(partition: Partition = "train_val", *, include_warmup: bool = False) -> pd.DataFrame:
    """Return the universe panel for *partition* as a MultiIndex (begin, secid) frame.

    Columns come from _EXPOSED_COLUMNS. Warmup prepends prior-partition bars so rolling
    operators start hot, without ever exposing future bars.
    """
    _resolve_partition(partition)
    raise NotImplementedError(
        "read data/panel/<partition>.parquet built by scripts/build_panel.py; "
        "resample to the working horizon; apply warmup like data_loader.load_partition"
    )
