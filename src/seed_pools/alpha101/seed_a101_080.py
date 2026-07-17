"""Alpha#80 (Kakushadze 2016): inapplicable-missing-field (industry classification).

Formula: ((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.868128))), IndClass.industry), 4.04545)))^Ts_Rank(correlation(high, adv10, 5.11456), 5.53756)) * -1).
Data: none — this formula needs industry classification, absent from the MOEX panel; the harness records it as inapplicable-missing-field, not an execution error.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Требуется отраслевая классификация (industry/sector/subindustry), которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.
    return panel["close"].unstack("secid") * float("nan")
