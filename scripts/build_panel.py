"""Build the cross-sectional 5-minute MOEX panel from data/raw into data/panel.

Reads per-name 5-minute bars (MOEX ISS, board TQBR) plus per-name dividend and split files,
adjusts open through close, joins IMOEX, MCFTRR, USDRUB, and RUONIA, computes log returns,
aligns all names to a common session grid (main 10:00-18:45 plus evening, MSK), and writes
partitioned parquet indexed by (begin, secid) with train, val, test boundaries. Halt gaps
stay NaN in features (no forward-fill). Realized forward returns are not written.
"""
from __future__ import annotations

from pathlib import Path

RAW_DIR = Path("data/raw")
PANEL_DIR = Path("data/panel")


def main() -> None:
    """Assemble and write data/panel/{train,val,test}.parquet indexed by (begin, secid)."""
    raise NotImplementedError(
        "load 5-min bars, adjust for splits and dividends, align sessions, join exogenous "
        "series, partition by time, and write parquet"
    )


if __name__ == "__main__":
    main()
