"""GTJA #190: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT, LOG
from seed_pools.ops import COUNT, SUMIF


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(10)
    return LOG((COUNT(c / pc - 1 > (c / SHIFT(c, 190)) ** (1 / 20) - 1, 200) - 1) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 190)) ** (1 / 20) - 1)) ** 2, c / pc - 1 < (c / SHIFT(c, 190)) ** (1 / 20) - 1, 200) / (COUNT(c / pc - 1 < (c / SHIFT(c, 190)) ** (1 / 20) - 1, 200) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 190)) ** (1 / 20) - 1)) ** 2, c / pc - 1 > (c / SHIFT(c, 190)) ** (1 / 20) - 1, 200)))
