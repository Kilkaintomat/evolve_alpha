from __future__ import annotations

import importlib.util
from pathlib import Path

from clasters import config as config_mod, formats


def _run_module(research_root: Path):
    spec = importlib.util.spec_from_file_location("clasters_run_s7", research_root / "run.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rankic_first_contract_is_frozen(cfg):
    assert cfg["execution_scope"]["mode"] == "rankic_first"
    assert "rankic_complete" in cfg["execution_scope"]["cell_states"]
    assert cfg["book"]["stage"] == "S8"
    assert cfg["book"]["status"] == "deferred"
    assert cfg["execution_scope"]["enabled_main_algorithms"] == [
        "average", "spectral", "kmeans", "gmm",
    ]
    assert cfg["composite"]["structure_window"] == "FIT_only"


def test_rankic_table_has_no_deferred_b2_fields(cfg):
    columns = set(cfg["tables"]["rankic_metrics"]["columns"])
    assert "rankic_metrics" in formats.TABLES
    assert not columns & {"net_pnl", "sharpe", "calmar", "n_bars_book", "book_daily_path"}


def test_second_published_anchor_is_specific_atom(cfg):
    anchor = cfg["reference_controls"]["exp33_icir_k30"]
    assert anchor["control_id"] == "exp33_icir_K30"
    assert anchor["atom_id"] == "equal_rank__icir_K30"
    assert anchor["gate"] == "blocking"


def test_config_and_schema_validate(cfg):
    assert config_mod.validate_config(cfg) == []


def test_parity_cli_exposes_both_published_controls(research_root):
    run = _run_module(research_root)
    parser = run.build_parser(config_mod.load()["axes"])
    for control in ("base_K347_equal_rank", "exp33_icir_K30"):
        args = parser.parse_args(["parity-rankic", "--control", control])
        assert args.command == "parity-rankic"
        assert args.control == control


def test_all_new_source_files_live_inside_research_root(research_root):
    for name in ("s7.py", "s7_context.py", "s7_representatives.py",
                 "s7_composite.py", "s7_rankic.py"):
        path = (research_root / "src" / "clasters" / name).resolve()
        assert path.is_relative_to(research_root.resolve())
        assert path.is_file()

