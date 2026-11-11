"""Structural dedup of factor programs: rename clones, window nudges and archive ids.

Stage 2 runs dedup_codes on the archive before any evaluation, keyed by the archive
program ids. These tests pin the form rules of factor_research.dedup on small programs
and check that the ids pass through the dedup result unchanged.
"""
from __future__ import annotations

from collections import Counter

from factor_research.dedup import (DEFAULT_THRESHOLD, code_similarity, dedup_codes,
                                   signature, similarity)

# Archive program ids are opaque 64-character hex strings. These are arbitrary samples.
ID_BEST = "8111a3955e4aa64d6477f6b6e93dd580bd2c98747f8bae8ad693587e4302952e"
ID_CLONE = "d5f869f09c403131b7522e2c1fedc34ea059ed3450e100cce632b98d0cc92c53"
ID_OTHER = "4b60e4c17e8c4eeaf885457d6bc345df66cc85ea80559e08e92ee2f5ea39e4b1"

MOMENTUM = '''
def entrypoint(panel):
    """One-year momentum, ranked across names."""
    px = panel["close"].unstack("secid")
    mom = px / px.shift(252) - 1.0
    return mom.rank(axis=1, pct=True)
'''

MOMENTUM_RENAMED = '''
def entrypoint(data):
    """Renamed copy with another docstring."""
    prices = data["close"].unstack("secid")
    signal = prices / prices.shift(252) - 1.0
    return signal.rank(axis=1, pct=True)
'''

MOMENTUM_NUDGED = MOMENTUM.replace("shift(252)", "shift(250)")
MOMENTUM_MONTH = MOMENTUM.replace("shift(252)", "shift(21)")
VOLUME_MOMENTUM = MOMENTUM.replace('"close"', '"volume"')

REVERSAL = '''
def entrypoint(panel):
    vol = panel["volume"].unstack("secid")
    ret = panel["close"].unstack("secid").pct_change(5)
    return (-ret * vol.rolling(21).mean()).rank(axis=1, pct=True)
'''


def test_rename_clone_is_dropped_in_favor_of_the_best_score():
    codes = {ID_CLONE: MOMENTUM_RENAMED, ID_OTHER: REVERSAL, ID_BEST: MOMENTUM}
    scores = {ID_CLONE: 0.3, ID_OTHER: 0.8, ID_BEST: 1.5}
    kept, dropped = dedup_codes(codes, scores)
    assert kept == [ID_BEST, ID_OTHER]
    assert dropped == {ID_CLONE: {"dup_of": ID_BEST, "similarity": 1.0}}


def test_ids_pass_through_unchanged():
    codes = {ID_BEST: MOMENTUM, ID_CLONE: MOMENTUM_NUDGED}
    kept, dropped = dedup_codes(codes, {ID_BEST: 2.0, ID_CLONE: 1.0})
    ids = set(kept) | set(dropped) | {rec["dup_of"] for rec in dropped.values()}
    assert ids == {ID_BEST, ID_CLONE}
    assert all(len(i) == 64 and int(i, 16) >= 0 for i in ids)


def test_window_nudge_inside_one_log2_bucket_collides():
    assert code_similarity(MOMENTUM, MOMENTUM_NUDGED) == 1.0
    assert code_similarity(MOMENTUM, MOMENTUM_MONTH) < 1.0


def test_column_names_stay_part_of_the_form():
    assert code_similarity(MOMENTUM, VOLUME_MOMENTUM) < 1.0


def test_different_formula_stays_below_the_threshold():
    assert code_similarity(MOMENTUM, REVERSAL) < DEFAULT_THRESHOLD
    kept, dropped = dedup_codes({ID_BEST: MOMENTUM, ID_OTHER: REVERSAL},
                                {ID_BEST: 1.0, ID_OTHER: 0.5})
    assert kept == [ID_BEST, ID_OTHER] and dropped == {}


def test_unparsable_or_missing_entrypoint_gives_an_empty_signature():
    assert signature("def entrypoint(panel:\n") == Counter()
    assert signature("def other(panel):\n    return panel\n") == Counter()
    assert similarity(Counter(), signature(MOMENTUM)) == 0.0


def test_unscored_program_is_visited_last():
    kept, dropped = dedup_codes({ID_CLONE: MOMENTUM_RENAMED, ID_BEST: MOMENTUM},
                                {ID_BEST: -5.0})
    assert kept == [ID_BEST]
    assert dropped[ID_CLONE]["dup_of"] == ID_BEST
