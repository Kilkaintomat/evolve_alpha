"""Unit tests for scripts/build_run_contract.py (the run-contract builder).

Two production incidents this pins down:

  * exp_17/18/19 (2026-07-24) lost 212-259 candidates per run to
    `ImportError: cannot import name 'SIGNEDPOWER'/'RSQUARE_T'/... from 'helper'`. Those
    problem directories symlinked helper.py at src/alpha_factors/helper.py, which does not
    re-export the seed-pool operators the task description tells the LLM to import. The
    built contract appends the re-export block, and test_helper_exposes_pool_ops imports
    the built helper and resolves all 18 of them.
  * src/alpha_factors_tk_ulcer/context.py drifted away from src/alpha_factors/context.py
    (1571 vs 2516 bytes: the snapshot was frozen 2026-07-22, the source was edited
    2026-07-24). Nothing reported it. The builder verifies sha256 of every copy and asserts
    each anchor it depends on by name; the drift tests mangle a source copy and require the
    build to fail.
"""
from __future__ import annotations

import importlib
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import build_run_contract as brc  # noqa: E402

SRC = REPO / "src" / "alpha_factors"
POOLS = REPO / "src" / "seed_pools"
FITNESS_RE = re.compile(r"(?ms)^FITNESS\n(.*?)(?=^Selection later applies)")


def _build(tmp_path: Path, fitness: str = "rank_ic", pool: str = "alpha101",
           ulcer_lambda: float = 12.4, name: str = "contract") -> Path:
    """Build into tmp_path. alpha101 keeps pool traversal cheap; seeds are symlinked
    anyway, so the pool size costs nothing either way."""
    out = tmp_path / name
    brc.build_contract(fitness=fitness, pool=pool, out=out, src=SRC,
                       ulcer_lambda=ulcer_lambda)
    return out


def _src_copy(tmp_path: Path, name: str = "src_copy") -> Path:
    dst = tmp_path / name
    shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns(
        "initial_programs", "__pycache__", "*.pyc"))
    return dst


def _fitness_body(task_description: Path) -> str:
    m = FITNESS_RE.search(task_description.read_text())
    assert m, f"FITNESS section not found in {task_description}"
    return m.group(1)


class TestFitnessProse:
    def test_ricir_body_round_trips(self, tmp_path):
        """--fitness ricir is an identity transform on the FITNESS body of the source."""
        out = _build(tmp_path, fitness="ricir")
        assert _fitness_body(out / "task_description.txt") == \
            _fitness_body(SRC / "task_description.txt")

    def test_tables_carry_exactly_the_valid_fitness_keys(self):
        """Drift in either direction between validate.py and the prose tables fails."""
        valid = brc._valid_fitness(SRC / "validate.py")
        assert set(brc.FITNESS_TEXT) == valid
        assert set(brc.METRICS_FIT) == valid

    @pytest.mark.parametrize("fitness", sorted(brc.FITNESS_TEXT))
    def test_every_fitness_builds(self, tmp_path, fitness):
        out = _build(tmp_path, fitness=fitness, name=f"c_{fitness}")
        body = _fitness_body(out / "task_description.txt")
        assert "{lam}" not in body
        assert json.loads((out / "BUILD_INFO.json").read_text())["fitness"] == fitness

    def test_pool_note_names_the_pool(self, tmp_path):
        out = _build(tmp_path)
        head = (out / "task_description.txt").read_text().split("\n")[:4]
        assert "You start from a pool of 101 published factors (alpha101)." in head[2]

    def test_helpers_line_documents_the_pool_ops(self, tmp_path):
        out = _build(tmp_path)
        t = (out / "task_description.txt").read_text()
        assert "pool ops (same import):" in t
        assert "RSQUARE_T" in t


class TestAssembly:
    def test_initial_programs_is_a_symlink_and_no_seed_is_copied(self, tmp_path):
        out = _build(tmp_path, pool="alpha101")
        link = out / "initial_programs"
        assert link.is_symlink()
        assert link.resolve() == (POOLS / "alpha101").resolve()
        assert not link.readlink().is_absolute()
        copied = [p for p in out.iterdir() if p.is_file() and p.name.startswith("seed_")]
        assert copied == []

    def test_missing_pool_lists_the_available_pools(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            _build(tmp_path, pool="alpha999")
        msg = str(e.value)
        assert "alpha999" in msg and "alpha_448" in msg

    def test_alpha_150_builds_without_an_index_json(self, tmp_path):
        """alpha_150 ships 150 .py files and no index.json (directory-listing fallback)."""
        out = _build(tmp_path, pool="alpha_150")
        assert json.loads((out / "BUILD_INFO.json").read_text())["n_seeds"] == 150

    def test_copies_are_byte_identical_to_the_source(self, tmp_path):
        out = _build(tmp_path)
        for name in ("validate.py", "context.py"):
            assert brc._sha256(out / name) == brc._sha256(SRC / name)

    def test_build_info_records_the_source_hashes(self, tmp_path):
        out = _build(tmp_path, fitness="tk_pnl_ulcer", ulcer_lambda=7.5)
        man = json.loads((out / "BUILD_INFO.json").read_text())
        assert man["pool"] == "alpha101" and man["n_seeds"] == 101
        assert man["ulcer_lambda"] == 7.5
        assert man["sha256"]["validate.py"] == brc._sha256(SRC / "validate.py")
        assert man["sha256"]["ops.py"] == brc._sha256(POOLS / "ops.py")

    def test_helper_exposes_pool_ops(self, tmp_path, monkeypatch):
        """The incident guard: `from helper import SIGNEDPOWER` must resolve."""
        out = _build(tmp_path)
        names = ("helper", "seed_pools", "seed_pools.ops")
        monkeypatch.syspath_prepend(str(out))
        # tests/test_seed_pools.py puts src/alpha_factors on sys.path at collection time
        # and PYTHONPATH=src puts src/seed_pools there; both would shadow the built copies.
        for mod in names:
            sys.modules.pop(mod, None)
        importlib.invalidate_caches()
        try:
            helper = importlib.import_module("helper")
            assert Path(helper.__file__).parent == out
            for op in brc.POOL_OPS:
                assert callable(getattr(helper, op)), op
                assert op in helper.__all__, op
            for op in ("RANK", "TS_MEAN"):
                assert callable(getattr(helper, op)), op
        finally:
            for mod in names:
                sys.modules.pop(mod, None)
            importlib.invalidate_caches()

    def test_embedded_ops_copy(self, tmp_path):
        out = _build(tmp_path)
        assert brc._sha256(out / "seed_pools" / "ops.py") == brc._sha256(POOLS / "ops.py")
        assert (out / "seed_pools" / "__init__.py").is_file()


class TestMetricsCard:
    def test_tk_specs_appended_for_a_tk_fitness(self, tmp_path):
        y = (_build(tmp_path, fitness="tk_pnl_ulcer") / "metrics.yaml").read_text()
        for key in ("tk_martin:", "tk_ulcer:", "tk_cagr:", "tk_turnover_ann:"):
            assert key in y, key
        assert "tk_ruonia_cagr:" not in y  # emitted by validate.py, deliberately unspecified

    def test_non_tk_fitness_leaves_no_tk_key(self, tmp_path):
        y = (_build(tmp_path, fitness="rank_ic") / "metrics.yaml").read_text()
        assert "tk_" not in y

    def test_fitness_description_is_replaced(self, tmp_path):
        y = (_build(tmp_path, fitness="rank_ic") / "metrics.yaml").read_text()
        m = re.search(r'(?m)^  fitness:\n    description: (.*)$', y)
        assert m and "rank_ic" in m.group(1)

    def test_ulcer_lambda_reaches_the_prose(self, tmp_path):
        out = _build(tmp_path, fitness="tk_pnl_ulcer", ulcer_lambda=7.5)
        body = _fitness_body(out / "task_description.txt")
        assert "net_pnl - 7.5 * UlcerIndex" in body
        assert "lambda = 7.5" in body
        assert "12.4" not in body
        assert "lambda=7.5" in (out / "metrics.yaml").read_text()


class TestRebuild:
    def test_rebuild_removes_a_stray_file(self, tmp_path):
        out = _build(tmp_path)
        stray = out / "stale_from_a_previous_run.py"
        stray.write_text("# left over\n")
        _build(tmp_path, fitness="ricir")
        assert not stray.exists()
        assert (out / "BUILD_INFO.json").is_file()
        assert json.loads((out / "BUILD_INFO.json").read_text())["fitness"] == "ricir"

    def test_refuses_to_wipe_a_directory_it_did_not_build(self, tmp_path):
        out = tmp_path / "not_a_contract"
        out.mkdir()
        (out / "important.py").write_text("# hand-written\n")
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="ricir", pool="alpha101", out=out, src=SRC,
                               ulcer_lambda=12.4)
        assert "BUILD_INFO.json" in str(e.value)
        assert (out / "important.py").is_file()

    def test_refuses_to_wipe_the_source(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="ricir", pool="alpha101", out=SRC, src=SRC,
                               ulcer_lambda=12.4)
        assert "refusing to wipe" in str(e.value)
        assert (SRC / "validate.py").is_file()


class TestDriftDetection:
    def test_unknown_fitness_names_the_metric_and_the_valid_set(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            _build(tmp_path, fitness="bogus")
        msg = str(e.value)
        assert "bogus" in msg
        assert "tk_pnl_ulcer" in msg and "ricir" in msg

    def test_missing_valid_fitness_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        v = src / "validate.py"
        v.write_text(v.read_text().replace("_VALID_FITNESS = {", "_FITNESS_SET = {", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="ricir", pool="alpha101", out=tmp_path / "c",
                               src=src, ulcer_lambda=12.4)
        assert "_VALID_FITNESS anchor missing" in str(e.value)

    def test_missing_fitness_section_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        td = src / "task_description.txt"
        td.write_text(td.read_text().replace("\nFITNESS\n", "\nSCORING\n", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="ricir", pool="alpha101", out=tmp_path / "c",
                               src=src, ulcer_lambda=12.4)
        assert "FITNESS anchor missing" in str(e.value)

    def test_missing_helpers_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        td = src / "task_description.txt"
        td.write_text(td.read_text().replace(brc.HELPERS_LINE_OLD, "  elementwise: SIGN\n", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="ricir", pool="alpha101", out=tmp_path / "c",
                               src=src, ulcer_lambda=12.4)
        assert "HELPERS anchor missing" in str(e.value)

    def test_missing_tk_dispatch(self, tmp_path):
        src = _src_copy(tmp_path)
        v = src / "validate.py"
        v.write_text(v.read_text().replace("_tk_card_from_wf", "_tk_card_dropped"))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="tk_martin", pool="alpha101", out=tmp_path / "c",
                               src=src, ulcer_lambda=12.4)
        assert "tk dispatch missing" in str(e.value)

    def test_tk_dispatch_intact_in_the_live_source(self, tmp_path):
        """The same source builds a tk contract, so the assertion above is not vacuous."""
        out = _build(tmp_path, fitness="tk_martin")
        assert "_tk_card_from_wf" in (out / "validate.py").read_text()
