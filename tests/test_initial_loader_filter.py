"""DirectoryProgramLoader must not ingest package plumbing as candidates.

evolve_alpha points a run contract's ``initial_programs`` at a seed-pool PACKAGE
(``src/seed_pools/alpha_448``, symlinked by scripts/build_run_contract.py). That
directory carries ``__init__.py`` next to the 448 seeds. The loader globbed
``*.py`` unfiltered, so every run loaded 449 programs, and the extra one failed
its DAG with ``ValueError: Function 'entrypoint' not found or not callable``
(observed live on 2026-07-28 as program eb773880 in experiments/logs/exp20_run.log).
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import sys

import pytest

# The venv installs gigaevo editable from the SIBLING repo (evolve_strategies), while a
# run resolves it from this repo because `python src/gigaevo_core/run.py` puts the script
# directory on sys.path[0]. Without this insert the test would import the sibling copy and
# assert against code that never runs here.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

from gigaevo.problems.initial_loaders import DirectoryProgramLoader  # noqa: E402


class _FakeStorage:
    """Minimal stand-in: the loader only awaits storage.add(program)."""

    def __init__(self):
        self.added = []

    async def add(self, program):
        self.added.append(program)


def _pool(tmp_path: Path, names: list[str]) -> Path:
    problem = tmp_path / "contract"
    seeds = problem / "initial_programs"
    seeds.mkdir(parents=True)
    for name in names:
        (seeds / name).write_text("def entrypoint(panel):\n    return panel\n")
    return problem


def _load(problem: Path) -> list[str]:
    storage = _FakeStorage()
    programs = asyncio.run(DirectoryProgramLoader(problem).load(storage))
    assert len(storage.added) == len(programs)
    return sorted(p.metadata["strategy_name"] for p in programs)


class TestDirectoryProgramLoaderFilter:
    def test_dunder_init_is_skipped(self, tmp_path):
        problem = _pool(tmp_path, ["__init__.py", "seed_a101_001.py", "seed_a158_002.py"])
        assert _load(problem) == ["seed_a101_001", "seed_a158_002"]

    def test_every_underscore_prefixed_file_is_skipped(self, tmp_path):
        problem = _pool(tmp_path, ["__init__.py", "__main__.py", "_helpers.py",
                                   "seed_a191_003.py"])
        assert _load(problem) == ["seed_a191_003"]

    def test_ordinary_seeds_still_load(self, tmp_path):
        names = [f"seed_{i:03d}.py" for i in range(5)]
        problem = _pool(tmp_path, names)
        assert _load(problem) == sorted(n[:-3] for n in names)

    def test_missing_directory_returns_empty(self, tmp_path):
        assert _load(tmp_path / "no_such_contract") == []

    def test_count_matches_the_real_alpha_448_pool(self):
        """The shared pool the launcher symlinks: 448 seeds plus one __init__.py."""
        pool = Path(__file__).resolve().parents[1] / "src" / "seed_pools" / "alpha_448"
        if not pool.exists():
            pytest.skip("seed pool alpha_448 not present")
        all_py = list(pool.glob("*.py"))
        seeds = [p for p in all_py if not p.name.startswith("_")]
        assert len(seeds) == 448
        assert len(all_py) - len(seeds) == 1
