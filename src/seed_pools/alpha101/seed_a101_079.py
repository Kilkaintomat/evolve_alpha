"""Alpha#79 (Kakushadze 2016): inapplicable-missing-field (industry classification).

Formula: (rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(correlation(Ts_Rank(vwap, 3.60973), Ts_Rank(adv150, 9.18637), 14.6644))).
Data: none — this formula needs industry classification, absent from the MOEX panel; the harness records it as inapplicable-missing-field, not an execution error.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Требуется отраслевая классификация (industry/sector/subindustry), которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.
    return panel["close"].unstack("secid") * float("nan")
