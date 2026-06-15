"""Evaluation-mode selector — single canonical mode.

The project supports exactly one evaluation contour: Paris-style rolling
walk-forward over the full visible research dataframe under the prefix-only
apply contract. Academic train/val/test freeze is no longer supported.

This module is kept as a thin shim so older callers that read
`ALPHA_PAIRS_EVAL_MODE`, import `PARIS_FULL_WF`, or call `get_eval_mode()`
continue to import and behave correctly.
"""
from __future__ import annotations

import os

PARIS_FULL_WF = "paris_full_wf"

# Single-entry set kept for back-compat — any value of ALPHA_PAIRS_EVAL_MODE
# other than the canonical one is silently normalized.
VALID_EVAL_MODES = frozenset({PARIS_FULL_WF})


def get_eval_mode() -> str:
    """Return the active evaluation mode — always `paris_full_wf`.

    The environment variable `ALPHA_PAIRS_EVAL_MODE` is read for telemetry
    but no longer routes behavior; freeze mode has been removed from the
    engine.
    """
    raw = os.environ.get("ALPHA_PAIRS_EVAL_MODE", PARIS_FULL_WF).strip().lower()
    if raw and raw != PARIS_FULL_WF:
        # Don't crash — just silently normalize. Older subprocess envelopes
        # might still set 'academic'; we honor the new contour anyway.
        pass
    return PARIS_FULL_WF


def is_paris_full_wf() -> bool:
    """Always True — the only supported contour."""
    return True
