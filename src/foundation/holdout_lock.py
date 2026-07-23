"""One-time TEST (2024+) holdout unlock: a persistent, enforced single-use lock.

The deferred 2024+ sample must be opened at most once per experiment, otherwise a
run can peek at it repeatedly and launder several looks into one "final" number
(ТЗ п.2 / п.8). The marker lives on disk
(``experiments/exp_<N>/test/UNLOCKED_ONCE.flag``) so the discipline survives
process restarts. Enforcement is centralized here so every test-opening path (the
stage-3 champion pass and the post-hoc diagnostics) shares one gate instead of
each writing a breadcrumb nobody reads -- the defect fixed on 2026-07-23, when the
marker was written by run_stage3 but never checked, leaving a second unlock (and a
silent overwrite of test_metrics.json) unprevented.
"""
from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_EXPERIMENTS = _ROOT / "experiments"


def unlock_flag_path(exp) -> Path:
    """On-disk marker that exp_<exp> has already opened the 2024+ holdout."""
    return _EXPERIMENTS / f"exp_{exp}" / "test" / "UNLOCKED_ONCE.flag"


def is_unlocked(exp) -> bool:
    """True once the 2024+ holdout has been opened for this experiment."""
    return unlock_flag_path(exp).exists()


def assert_unlockable(exp) -> None:
    """Refuse a second holdout open. Raise if the marker already exists.

    Call this BEFORE setting ``ALPHA_PARTITION=test`` / loading the test panel, so
    a re-run aborts without touching the deferred sample or clobbering its metrics.
    """
    flag = unlock_flag_path(exp)
    if flag.exists():
        raise SystemExit(
            f"holdout already unlocked for exp_{exp} ({flag}); the 2024+ deferred "
            f"sample is single-use. Re-run with --skip-holdout for a research-only "
            f"look, or delete the marker deliberately to re-open."
        )


def mark_unlocked(exp, note: str = "") -> Path:
    """Create the single-use marker (call right before opening the test panel)."""
    flag = unlock_flag_path(exp)
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text(note or f"exp_{exp} holdout (2024+) unlocked once\n")
    return flag


def require_unlocked(exp) -> None:
    """Post-hoc guard: the test sample may be read only after the pipeline opened it.

    Diagnostics and result figures consume the 2024+ sample after the stage-3
    champion pass has legitimately unlocked it once; they must not be the first (or
    an independent, untracked) opener.
    """
    if not is_unlocked(exp):
        raise SystemExit(
            f"holdout not yet unlocked for exp_{exp}; run the stage-3 champion pass "
            f"(without --skip-holdout) once before reading the 2024+ sample."
        )
