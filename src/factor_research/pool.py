"""Factor library: correlation-gated admission to an orthogonal pool.

A factor enters the library after it clears the hard gates (rank_ic > 0, IC t-stat >= 2,
IC-fold stability) and shows |corr| below CORR_GATE with every already-admitted factor.
Admission is greedy by descending RankIC. No LLM here, no boosting here: this stage only
selects and de-duplicates. HLZ_TSTAT is the stricter multiple-testing level (Harvey, Liu,
Zhu), reported with DSR and PBO for anti-overfit control.
"""
from __future__ import annotations

import pandas as pd

CORR_GATE = 0.70    # our orthogonality threshold (stricter than QuantaAlpha near-dup 0.99)
TSTAT_GATE = 2.0    # Stage-2 admission hard gate
HLZ_TSTAT = 3.0     # multiple-testing level (Harvey, Liu, Zhu), anti-overfit


def admit(factor_values: pd.DataFrame, scores: dict[str, float]) -> list[str]:
    """Return admitted factor ids: greedy by RankIC, dropping any with |corr| >= CORR_GATE."""
    raise NotImplementedError("sort by RankIC, add a factor only if its max |corr| with the pool < 0.70")
