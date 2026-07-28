"""Functional proof of the 2026-07-09 leak-audit defenses (finding C1/M1).

Attacks a candidate factor could attempt to peek beyond its fitness window, and the
layer that must stop each one:

  layer 1  engine regex guard (gigaevo DANGEROUS_PATTERNS)  — at generation time;
  layer 2  stage-2 static scan (leakcheck.LOOKAHEAD_PATTERNS) — at selection time;
  layer 3  physical isolation (data/panel_fitness has no test.parquet, val <= 2021-12-31)
           — even code that evades both regex layers finds no future rows on disk.

The two regex layers are asserted pattern-by-pattern; layer 3 is asserted on the real
directory when it exists (it is rebuilt by scripts/launch_exp11.sh on every launch).
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

from factor_research.leakcheck import scan_source

ROOT = Path(__file__).resolve().parents[1]

ATTACKS = {
    "direct parquet read": "df = pd.read_parquet('data/panel/test.parquet')",
    "csv read": "df = pd.read_csv('data/panel/whatever.csv')",
    "project loader": "from foundation.panel_loader import load_panel\np = load_panel('val')",
    "splits import": "from splits import TEST_START",
    "pathlib walk": "from pathlib import Path\nfiles = Path('data').rglob('*.parquet')",
    "date conditioning": "mask = px.index >= '2022-01-01'",
    "timestamp conditioning": "cut = pd.Timestamp('2024-01-01')",
    "negative shift": "future = px.shift(-1)",
    "full-history bfill": "px = px.bfill()",
}

LEGIT = {
    "helper ops": "from helper import RANK, TS_MEAN, DECAYLINEAR\nf = RANK(TS_MEAN(px, 21))",
    "trailing window": "vol = ret.rolling(21, min_periods=10).std()",
    "positive shift": "prev = px.shift(1)",
    "splits word in prose": "# MOEX splits into exporters and importers\nf = RANK(px)",
    "old windows": "w = 252  # bars, not a date",
    # ValidateCodeStage matches with re.IGNORECASE: English prose in comments must
    # not trip the guards (a bare Path\s*\( once matched "...path (" and killed
    # legitimate mutants, 2026-07-09)
    "path word in prose": "# own trailing path (Ulcer-style) quality\nf = RANK(px)",
    "foundation word in prose": "# the foundation of this factor is flow\nf = RANK(px)",
}


def _engine_patterns() -> list[str]:
    import sys
    sys.path.insert(0, str(ROOT / "src" / "gigaevo_core"))
    from gigaevo.programs.constants import DANGEROUS_PATTERNS
    return DANGEROUS_PATTERNS


class TestEngineGuard:
    # ValidateCodeStage compiles DANGEROUS_PATTERNS with re.IGNORECASE — mirror it
    @pytest.mark.parametrize("name", list(ATTACKS))
    def test_attack_caught(self, name):
        pats = _engine_patterns()
        code = ATTACKS[name]
        assert any(re.search(p, code, re.IGNORECASE) for p in pats), \
            f"engine guard misses attack: {name}"

    @pytest.mark.parametrize("name", list(LEGIT))
    def test_legit_passes(self, name):
        pats = _engine_patterns()
        code = LEGIT[name]
        assert not any(re.search(p, code, re.IGNORECASE) for p in pats), \
            f"engine guard false-positives on: {name}"


class TestStage2Scan:
    @pytest.mark.parametrize("name", list(ATTACKS))
    def test_attack_caught(self, name):
        assert scan_source(ATTACKS[name]), f"stage-2 scan misses attack: {name}"

    @pytest.mark.parametrize("name", list(LEGIT))
    def test_legit_passes(self, name):
        assert not scan_source(LEGIT[name]), f"stage-2 scan false-positives on: {name}"

    def test_all_seeds_clean(self):
        flagged = [p.name for p in
                   sorted((ROOT / "src/alpha_factors/initial_programs").glob("seed_*.py"))
                   if scan_source(p.read_text())]
        assert not flagged, f"seeds tripping the guard: {flagged}"


class TestPhysicalIsolation:
    def test_fitness_panel_dir(self):
        d = ROOT / "data" / "panel_fitness"
        if not d.exists():
            pytest.skip("panel_fitness not built yet (launch_exp11.sh builds it)")
        assert not (d / "test.parquet").exists(), "test.parquet must be absent"
        val = pd.read_parquet(d / "val.parquet")
        # a fitness-panel copy must never reach past the training window (П-7 moved its
        # boundary to 2022-12-31; the assertion reads the constant, not a literal)
        from foundation.splits import TRAIN_END
        assert val.index.get_level_values("begin").max() <= TRAIN_END
