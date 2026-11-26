import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import finale_evidence as evidence


def test_seed_family_is_independent_and_empty_admission_is_cash(tmp_path):
    seed = tmp_path / "initial_seeds"
    seed.mkdir()
    paths = {
        "a": "def entrypoint(x): return x\n",
        "b": "def entrypoint(x): return -x\n",
    }
    archive = []
    for name, code in paths.items():
        (seed / (name + ".py")).write_text(code)
        archive.append(
            dict(
                id=name + "_archived",
                code=code,
                source="seed",
                metrics={"sharpe": 1, "is_valid": 1},
            )
        )
    archive.append(dict(id="child", code=paths["a"], source="evolved", metrics={}))
    (tmp_path / "stage2_report.json").write_text(
        json.dumps({"admitted": ["child", "a_archived"]})
    )

    def stage(argv, out_dir, archive):
        candidates, stats = archive
        assert argv == ["--gates", "ensemble"]
        assert [c["id"] for c in candidates] == ["a", "b"]
        assert stats["programs_stored"] == 2
        (out_dir / "stage2_report.json").write_text(
            json.dumps({"admitted": [], "gates": "ensemble"})
        )

    evidence.seed_admission(
        tmp_path, ["--gates", "ensemble"], stage, archive, "ensemble"
    )
    dates = pd.date_range("2020-01-01", periods=2)
    mask = pd.DataFrame(True, index=dates, columns=["A", "B"])
    groups, scores = evidence.seed_controls(
        tmp_path, mask, dates[0], lambda code: np.array([[1.0, -1.0]] * 2)
    )
    assert groups == {"initial_pool": ["a", "b"], "initial_pool_admitted": []}
    assert scores["initial_pool_admitted"].isna().all().all()
    assert list(scores["initial_pool"].iloc[0]) == [1.0, -1.0]
    (seed / "a.py").write_text(paths["a"] + "# changed")
    with pytest.raises(ValueError, match="differ"):
        evidence.seed_controls(tmp_path, mask, dates[0], lambda _: None)


def test_window_diagnostics_uses_own_starting_capital_and_benchmark():
    idx = pd.date_range("2020-01-01", periods=2)
    sample = pd.DataFrame({"r": [-0.10, 0.20], "tau": [0.1, 0.3]}, index=idx)
    m = evidence.window_diagnostics(
        sample, pd.Series([0.01, 0.01], index=idx), 1000.0, 2
    )
    assert m["P&L, ₽"] == pytest.approx(100.0)
    assert m["Оборот, ₽"] == pytest.approx(400.0)
    assert m["Ulcer Index, % NAV"] == pytest.approx(10 / np.sqrt(2))
    assert m["Martin ratio"] == pytest.approx(0.08 / (0.1 / np.sqrt(2)))


def test_blend_objective_uses_exact_observed_window():
    days = pd.date_range("2020-01-01", periods=5)
    signal = pd.DataFrame({"A": range(5), "B": [np.nan] * 4 + [1.0]}, index=days)
    index = signal.stack().index.set_names(["begin", "secid"])
    panel = pd.DataFrame({"ret": 0.0}, index=index)

    class Evaluator:
        @staticmethod
        def validate(prefix, values, *, readout_start, strict):
            assert prefix.index.get_level_values("begin").max() == days[3]
            assert values.index.equals(days[:4])
            assert list(values.columns) == ["A"]
            assert readout_start == days[1]
            assert strict
            return {"fitness": 0.0, "is_valid": 1}

    assert evidence.blend_fitness(Evaluator, signal, panel, days[1:4]) == 0.0
    assert evidence.blend_fitness(Evaluator, signal, panel, days[[1, 3]]) is None
