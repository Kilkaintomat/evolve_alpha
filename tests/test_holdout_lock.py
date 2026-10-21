"""Single-use 2024+ holdout lock (foundation.holdout_lock, fixed 2026-07-23).

The marker used to be written by run_stage3 but never read, so a second champion
pass silently re-opened the deferred sample and overwrote test_metrics.json. These
tests pin the enforced gate: assert_unlockable refuses a second open, and
require_unlocked refuses a post-hoc read before the pipeline opened it.
"""
from __future__ import annotations

import pytest

import foundation.holdout_lock as hl


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(hl, "_EXPERIMENTS", tmp_path)
    return tmp_path


def test_flag_path_shape(sandbox):
    p = hl.unlock_flag_path(42)
    assert str(p).endswith("exp_42/test/UNLOCKED_ONCE.flag")


def test_starts_locked_then_marks(sandbox):
    assert hl.is_unlocked(7) is False
    hl.assert_unlockable(7)  # first open is allowed
    hl.mark_unlocked(7)
    assert hl.is_unlocked(7) is True


def test_second_open_refused(sandbox):
    hl.mark_unlocked(7)
    with pytest.raises(SystemExit):
        hl.assert_unlockable(7)


def test_require_unlocked_gates_posthoc_reads(sandbox):
    with pytest.raises(SystemExit):
        hl.require_unlocked(7)  # diagnostics cannot read before the pipeline opened it
    hl.mark_unlocked(7)
    hl.require_unlocked(7)  # now allowed


def test_marks_are_per_experiment(sandbox):
    hl.mark_unlocked(11)
    assert hl.is_unlocked(11) is True
    assert hl.is_unlocked(12) is False
    hl.assert_unlockable(12)  # a different exp is still unlockable


def test_mark_unlocked_is_atomic_second_claim_refused(sandbox):
    # closes the TOCTOU: even if two runs both pass assert_unlockable, only one
    # mark_unlocked wins; the loser aborts before it can open the test panel.
    hl.mark_unlocked(7)
    with pytest.raises(SystemExit):
        hl.mark_unlocked(7)


def test_sanction_holdout_open_fails_closed(monkeypatch):
    monkeypatch.delenv("ALPHA_HOLDOUT_OK", raising=False)
    with pytest.raises(SystemExit):
        hl.sanction_holdout_open("run_baselines")
    for ok in ("1", "true", "YES"):
        monkeypatch.setenv("ALPHA_HOLDOUT_OK", ok)
        hl.sanction_holdout_open("run_baselines")   # sanctioned, no raise
    monkeypatch.setenv("ALPHA_HOLDOUT_OK", "0")
    with pytest.raises(SystemExit):
        hl.sanction_holdout_open("run_baselines")
