"""Validator for a candidate factor program: the evolution read-out.

The harness calls entrypoint(panel) per bar to collect the factor matrix F[begin, secid],
residualizes forward returns versus IMOEX, and returns the metric dict that gigaevo
consumes. Primary key is rank_ic. No portfolio, no boosting: each factor is scored standalone.
"""
from __future__ import annotations

from typing import Any

from factor_research.ic_metrics import ic_report


def validate(result: dict[str, Any]) -> dict[str, float]:
    """Score one candidate factor.

    Returns metrics including rank_ic (primary), ic, icir, rank_icir, ic_tstat, ic_decay,
    plus is_valid set by the AST guard and the hard gates.
    """
    raise NotImplementedError(
        f"collect F[begin,secid], residualize forward returns, call {ic_report.__name__}, "
        "apply hard gates (rank_ic>0, ic_tstat>=2, IC-fold stability)"
    )
