"""Alpha#100 (Kakushadze 2016): inapplicable-missing-field (industry classification).

Formula: (0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - low) - (high - close)) / (high - low)) * volume)), IndClass.subindustry), IndClass.subindustry))) - scale(indneutralize((correlation(close, rank(adv20), 5) - rank(ts_argmin(close, 30))), IndClass.subindustry))) * (volume / adv20)))).
Data: none — this formula needs industry classification, absent from the MOEX panel; the harness records it as inapplicable-missing-field, not an execution error.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Требуется отраслевая классификация (industry/sector/subindustry), которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.
    return panel["close"].unstack("secid") * float("nan")
