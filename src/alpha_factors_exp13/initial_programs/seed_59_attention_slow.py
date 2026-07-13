"""Seed #59 (H. Attention): SLOW high-volume return premium (smoothed #28).

Same visibility mechanism as seed #28 (Gervais-Kaniel-Mingelgrin 2001: a burst of unusual
volume raises attention and the name appreciates over the following WEEKS), but the raw
week-to-quarter surge ratio reshuffles daily (~100x/yr). The premium itself lives on the
multi-week horizon, so here the surge is decay-accumulated over a month: names with a
RECENT SUSTAINED attention shock rank high, one-day spikes wash out. Data: volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vol = panel["volume"].unstack("secid")          # дневные объёмы в штуках
    surge = TS_MEAN(vol, 5) / TS_MEAN(vol, 49)      # всплеск: неделя к двум месяцам
    return RANK(DECAYLINEAR(surge, 10))             # двухнедельное накопление всплеска внимания
