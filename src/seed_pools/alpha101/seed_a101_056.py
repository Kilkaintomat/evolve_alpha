"""Alpha#56 (Kakushadze 2016): inapplicable-missing-field (market cap).

Formula: (0 - (1 * (rank((sum(returns, 10) / sum(sum(returns, 2), 3))) * rank((returns * cap))))).
Data: none — this formula needs market cap, absent from the MOEX panel; the harness records it as inapplicable-missing-field, not an execution error.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Требуется рыночная капитализация (cap), которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.
    return panel["close"].unstack("secid") * float("nan")
