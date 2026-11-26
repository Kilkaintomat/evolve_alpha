"""Draft interface; choose a domain contract before implementing a candidate.

The caller must supply only observations available at the decision time.
This stub provides no data validation, evaluation, execution or isolation.
"""

from collections.abc import Mapping, Sequence


def compute(
    observations: Sequence[Mapping[str, object]],
    parameters: Mapping[str, object],
) -> Sequence[Mapping[str, object]]:
    """Implement the input/output semantics documented in hypothesis.md."""
    raise NotImplementedError("Define and test the candidate contract before running")
