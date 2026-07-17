"""GTJA #190: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT, LOG
from seed_pools.ops import COUNT, SUMIF


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(1)
    return LOG((COUNT(c / pc - 1 > (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) - 1) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 19)) ** (1 / 20) - 1)) ** 2, c / pc - 1 < (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) / (COUNT(c / pc - 1 < (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 19)) ** (1 / 20) - 1)) ** 2, c / pc - 1 > (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20)))
