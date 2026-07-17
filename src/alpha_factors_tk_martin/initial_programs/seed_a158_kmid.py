"""Alpha158 KMID: candle body, close minus open over open. qlib Alpha158DL.get_feature_config() feature; sign and size of the daily body normalised by the opening level. Data: open, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    c = panel["close"].unstack("secid")   # цены закрытия
    return (c - o) / o  # итоговый признак Alpha158 (wide begin x secid)
