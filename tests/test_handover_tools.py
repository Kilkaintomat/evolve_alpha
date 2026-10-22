"""Инструменты передачи команде: конфиг прогона и пул дообучения.

scripts/run_config.py превращает configs/run.yaml в строки для лончера; опечатка в ключе обязана
падать, а не молча возвращать умолчание. scripts/build_seed_pool_from_exp.py собирает пул из альф
прошлого прогона и пишет происхождение в index.json, по которому лончер и стадия 2 узнают, что
прогон это дообучение.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


rc = _load("run_config")
bsp = _load("build_seed_pool_from_exp")


class TestRunConfig:
    def test_repo_config_renders(self):
        lines = rc.render(yaml.safe_load((ROOT / "configs" / "run.yaml").read_text()))
        keys = {ln.split("=", 1)[0] for ln in lines}
        assert {"EPOCHS", "PANEL_DIR", "FIT_EXCLUDE", "ALPHA_TK_FEE_BPS", "INIT_TOP"} <= keys
        assert "INIT_FROM" not in keys          # пусто = не задавать: по умолчанию дообучения нет

    def test_unknown_key_fails(self):
        with pytest.raises(SystemExit):
            rc.render({"evolution": {"epoch": 3}})

    def test_empty_and_bool(self):
        out = rc.render({"evolution": {"init_from": 909, "turnover_penalty": ""},
                         "redis": {"keep_after_run": True}})
        assert out == ["INIT_FROM=909", "KEEP_REDIS=1"]


def _fake_exp(root: Path, exp: int, n: int) -> Path:
    d = root / f"exp_{exp}"
    for i in range(n):
        e = d / "all_elites" / f"{i:08x}"
        e.mkdir(parents=True)
        (e / "strategy.py").write_text(f"def entrypoint(panel):\n    return panel  # {i}\n")
        (e / "metrics.json").write_text(json.dumps({"fitness": float(i), "is_valid": 1.0}))
        (e / "metadata.json").write_text(json.dumps({"source": "mutation"}))
    bad = d / "all_elites" / "deadbeef"
    bad.mkdir()
    (bad / "strategy.py").write_text("x = 1\n")
    (bad / "metrics.json").write_text(json.dumps({"fitness": 99.0, "is_valid": 0.0}))
    (d / "run_meta.json").write_text(json.dumps({
        "fitness": "f2_ic", "seed_pool": "alpha_448", "panel_dir": "data/panel_iss_last",
        "fit_exclude": {"spec": "2014-06-30:2014-09-07", "embargo_bars": 2}}))
    (d / "exp_meta.json").write_text(json.dumps({"programs_stored": 1234}))
    (d / "selection_no_cluster.json").write_text(json.dumps({"admitted": ["00000001", "00000003"]}))
    return d


class TestSeedPoolFromExp:
    @pytest.fixture
    def env(self, tmp_path, monkeypatch):
        monkeypatch.setattr(bsp, "EXPERIMENTS", tmp_path / "experiments")
        monkeypatch.setattr(bsp, "POOLS", tmp_path / "pools")
        _fake_exp(tmp_path / "experiments", 5, 6)
        return tmp_path

    def test_top_by_fitness_skips_invalid(self, env):
        out = bsp.build(5, "warm_t", "fitness", 3, False)
        idx = json.loads((out / "index.json").read_text())
        assert idx["count"] == 3 and len(idx["files"]) == 3
        assert [c["fitness"] for c in idx["provenance"]["chosen"]] == [5.0, 4.0, 3.0]  # невалидная 99 не взята
        p = idx["provenance"]
        assert p["parent_exp"] == 5 and p["parent_programs_stored"] == 1234
        assert p["parent_fit_exclude"] == "2014-06-30:2014-09-07" and p["parent_fit_exclude_embargo"] == 2
        assert p["selection_saw"] == "train"
        assert all((out / f).is_file() for f in idx["files"])

    def test_by_stage2(self, env):
        idx = json.loads((bsp.build(5, "warm_s", "stage2", 50, False) / "index.json").read_text())
        assert sorted(c["id"] for c in idx["provenance"]["chosen"]) == ["00000001", "00000003"]
        assert idx["provenance"]["selection_saw"] == "stage2_window"

    def test_existing_pool_needs_force(self, env):
        bsp.build(5, "warm_x", "fitness", 2, False)
        with pytest.raises(SystemExit):
            bsp.build(5, "warm_x", "fitness", 2, False)
        assert json.loads((bsp.build(5, "warm_x", "fitness", 4, True) / "index.json").read_text())["count"] == 4
