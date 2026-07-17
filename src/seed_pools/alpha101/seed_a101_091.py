"""Alpha#91 (Kakushadze 2016): inapplicable-missing-field (industry classification).

Formula: ((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, IndClass.industry), volume, 9.74928), 16.398), 3.83219), 4.8667) - rank(decay_linear(correlation(vwap, adv30, 4.01303), 2.6809))) * -1).
Data: none — this formula needs industry classification, absent from the MOEX panel; the harness records it as inapplicable-missing-field, not an execution error.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Требуется отраслевая классификация (industry/sector/subindustry), которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.
    return panel["close"].unstack("secid") * float("nan")
