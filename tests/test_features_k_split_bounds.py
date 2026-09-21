"""R-1 / R-3: the `research/features_k/scripts/*` window bounds must come from the
canon, not half from the canon and half from module-local literals.

R-1 (`phase2_lib.py`): `PanelBundle` builds `train_mask` from `TRAIN_END` and
`val_mask` from `VAL_START`/`VAL_END`. When `TRAIN_END` is the env-driven canonical
constant and `VAL_START`/`VAL_END` are module-local literals, setting
`ALPHA_TRAIN_END` or `ALPHA_VAL_END` moves one boundary and silently leaves the
other where it was -- a gap (or an overlap) opens inside a single `PanelBundle`.

R-3 (`precheck_turnover.py`): the file imports `SIM_START` and then immediately
re-declares the same date as a local `FIT_START` literal, and repeats `TRAIN_START`
inline twice more. Unlike R-1 this one cannot drift on an env override -- both
`TRAIN_START` and `SIM_START` are unconditional literals in the canon
(`splits.py:55,81`), no `_date()` wrapper -- so the fence here is against the copies
coming back, not against a moving number.

Every probe runs in a subprocess with a scrubbed `ALPHA_*` environment. That is
deliberate: importing `phase2_lib` sets `ALPHA_PARTITION`/`ALPHA_PANEL_DIR` at
import time, and `foundation.splits` reads its env vars at import time too, so an
in-process check would either pollute the shared session (cf. the module reloads
in tests/test_splits_env.py) or be unable to exercise the env override at all.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]

_PROBE = """
import json, sys
sys.path.insert(0, "research/features_k/scripts")
import phase2_lib as L
import foundation.splits as S
print(json.dumps({
    "lib_train_end": str(L.TRAIN_END),
    "lib_val_start": str(L.VAL_START),
    "lib_val_end": str(L.VAL_END),
    "canon_train_end": str(S.TRAIN_END),
    "canon_val_start": str(S.VAL_START),
    "canon_val_end": str(S.VAL_END),
    "same_train_end": L.TRAIN_END is S.TRAIN_END,
    "same_val_start": L.VAL_START is S.VAL_START,
    "same_val_end": L.VAL_END is S.VAL_END,
}))
"""


_PRECHECK_PROBE = """
import json, sys
sys.path.insert(0, "research/features_k/scripts")
import precheck_turnover as P
import foundation.splits as S
print(json.dumps({
    "fit_start": str(P.FIT_START),
    "canon_sim_start": str(S.SIM_START),
    "canon_train_start": str(S.TRAIN_START),
    "same_fit_start": P.FIT_START is S.SIM_START,
    "same_train_start": getattr(P, "TRAIN_START", None) is S.TRAIN_START,
}))
"""


def _run(source: str, what: str, **overrides: str) -> dict:
    """Import a features_k module in a clean subprocess and report its bounds."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("ALPHA_")}
    env.update(overrides)
    proc = subprocess.run([sys.executable, "-c", source], cwd=ROOT, env=env,
                          capture_output=True, text=True)
    if proc.returncode != 0:
        pytest.fail(f"{what} probe failed ({proc.returncode}):\n{proc.stderr}")
    return json.loads(proc.stdout)


def _probe(**overrides: str) -> dict:
    """Import phase2_lib in a clean subprocess and report its window bounds."""
    return _run(_PROBE, "phase2_lib", **overrides)


def _precheck_probe(**overrides: str) -> dict:
    """Import precheck_turnover in a clean subprocess and report its bounds."""
    return _run(_PRECHECK_PROBE, "precheck_turnover", **overrides)


def test_default_bounds_are_the_published_windows():
    """The fix must not move a single published number: defaults stay 2023-01-01..2024-12-31."""
    p = _probe()
    assert p["lib_val_start"] == str(pd.Timestamp("2023-01-01"))
    assert p["lib_val_end"] == str(pd.Timestamp("2024-12-31"))
    assert p["lib_train_end"] == str(pd.Timestamp("2022-12-31"))


def test_all_three_bounds_come_from_the_canon():
    """Identity, not equality: a local literal that happens to match is still a shadow."""
    p = _probe()
    assert p["same_train_end"], "TRAIN_END is not the foundation.splits object"
    assert p["same_val_start"], "VAL_START is a local literal, not foundation.splits.VAL_START"
    assert p["same_val_end"], "VAL_END is a local literal, not foundation.splits.VAL_END"


def test_val_end_override_reaches_phase2_lib():
    """ALPHA_VAL_END must move the VAL boundary phase2_lib slices on."""
    p = _probe(ALPHA_VAL_END="2024-06-30")
    assert p["canon_val_end"] == str(pd.Timestamp("2024-06-30")), "canon did not honour the override"
    assert p["lib_val_end"] == p["canon_val_end"], (
        f"phase2_lib.VAL_END stuck at {p['lib_val_end']} while the canon moved to "
        f"{p['canon_val_end']}")


def test_val_start_override_reaches_phase2_lib():
    """ALPHA_VAL_START must move the VAL boundary phase2_lib slices on."""
    p = _probe(ALPHA_VAL_START="2023-07-01")
    assert p["canon_val_start"] == str(pd.Timestamp("2023-07-01")), "canon did not honour the override"
    assert p["lib_val_start"] == p["canon_val_start"], (
        f"phase2_lib.VAL_START stuck at {p['lib_val_start']} while the canon moved to "
        f"{p['canon_val_start']}")


def test_shifted_windows_stay_adjacent_inside_one_panel_bundle():
    """The R-1 regression itself: train_mask and val_mask must not drift apart.

    With the whole scheme shifted a year back, `train_mask = dates <= TRAIN_END` and
    `val_mask = (dates >= VAL_START) & (dates <= VAL_END)` have to keep meeting bar to
    bar. Half-canonical bounds leave a twelve-month hole between them.
    """
    p = _probe(ALPHA_TRAIN_END="2021-12-31", ALPHA_VAL_START="2022-01-01",
               ALPHA_VAL_END="2023-12-31")
    train_end = pd.Timestamp(p["lib_train_end"])
    val_start = pd.Timestamp(p["lib_val_start"])
    val_end = pd.Timestamp(p["lib_val_end"])
    assert train_end + pd.Timedelta("1D") == val_start, (
        f"gap inside one PanelBundle: train_mask ends {train_end.date()}, "
        f"val_mask starts {val_start.date()}")
    assert val_start < val_end


# --- R-3: precheck_turnover.py ------------------------------------------------

def test_precheck_turnover_dates_are_the_published_ones():
    """The fix must not move a single published number.

    `FIT_START` is written into the frozen ranking manifest as
    `panel_dates.measurement_start`, and `TRAIN_START` bounds the TRAIN-only
    invariant checks. Both stay where the precheck ran them.
    """
    p = _precheck_probe()
    assert p["fit_start"] == str(pd.Timestamp("2014-01-01"))
    assert p["canon_sim_start"] == str(pd.Timestamp("2014-01-01"))
    assert p["canon_train_start"] == str(pd.Timestamp("2013-01-01"))


def test_precheck_turnover_bounds_come_from_the_canon():
    """Identity, not equality: a local literal that happens to match is still a shadow."""
    p = _precheck_probe()
    assert p["same_fit_start"], (
        "precheck_turnover.FIT_START is a local literal, not foundation.splits.SIM_START")
    assert p["same_train_start"], (
        "precheck_turnover.TRAIN_START is missing or is not foundation.splits.TRAIN_START")


def test_precheck_turnover_keeps_no_inline_boundary_literals():
    """The two `2013-01-01` guards live inside functions, so only the source can fence them.

    They are unreachable as module attributes; the identity probe above cannot see
    them. A re-appearing boundary date in this file is the R-3 regression itself.

    The check is on the bare date, not on any particular wrapper: after the fix the
    file holds no `201x` date at all, so fencing `pd.Timestamp("...")` alone would
    wave through `pd.Timestamp('...')` and a plain `"2013-01-01"`. A hyphenless
    spelling such as `datetime.date(2013, 1, 1)` still slips past -- the identity
    probe above is what covers the module-level constants.
    """
    source = (ROOT / "research" / "features_k" / "scripts" / "precheck_turnover.py").read_text()
    for date in ("2013-01-01", "2014-01-01"):
        assert date not in source, (
            f"the boundary date {date} is written out in precheck_turnover.py; take it from "
            f"foundation.splits (TRAIN_START / SIM_START) instead")
