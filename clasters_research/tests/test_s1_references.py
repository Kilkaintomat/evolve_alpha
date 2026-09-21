"""Сверка замороженных ссылок config.json с артефактами exp33 и exp_22.

Назначение: убедиться, что контроли, окна, книга и список факторов в конфигурации
            совпадают с тем, что реально лежит в репозитории.
Входы:      CSV и JSON из experiments/exp33_feature_pruning и experiments/exp_22.
Выходы:     результаты pytest; parquet не читается, расчётов нет.
План:       clasters_research/AGENT_PLAN.md, §5 (контроли) и §7.3 (сессия S1).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from clasters import paths

REL_TOL = 1e-15


def _input(cfg: dict, key: str) -> Path:
    """Путь входного файла из config.inputs; отсутствующий вход даёт skip."""
    path = paths.REPO_ROOT / cfg["inputs"][key]
    if not path.exists():
        pytest.skip(f"нет входа {key}: {paths.rel(path)}")
    return path


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _close(got: float, want: float, *, rel: float = REL_TOL) -> bool:
    scale = max(abs(want), 1.0)
    return abs(got - want) <= rel * scale


class TestLibrary:
    def test_factor_stats_has_347_unique_fids(self, cfg):
        rows = _rows(_input(cfg, "factor_stats"))
        fids = [row["fid"] for row in rows]
        assert len(fids) == cfg["inputs"]["expected_n_factors"] == 347
        assert len(set(fids)) == len(fids)

    def test_factor_stats_carries_representative_inputs(self, cfg):
        rows = _rows(_input(cfg, "factor_stats"))
        assert cfg["representatives"]["best_fit"]["column"] in rows[0]
        assert cfg["composite"]["sign"]["column"] in rows[0]
        signs = {float(row[cfg["composite"]["sign"]["column"]]) for row in rows}
        assert signs <= {1.0, -1.0}

    def test_wides_match_factor_stats(self, cfg):
        fids = {row["fid"] for row in _rows(_input(cfg, "factor_stats"))}
        checksums = json.loads(_input(cfg, "wides_checksums").read_text(encoding="utf-8"))
        assert set(checksums) == fids
        wides_dir = _input(cfg, "wides_dir")
        assert {p.stem for p in wides_dir.glob("*.parquet")} == fids

    def test_library_dir_matches(self, cfg):
        fids = {row["fid"] for row in _rows(_input(cfg, "factor_stats"))}
        library = _input(cfg, "library_dir")
        present = {d.name for d in library.iterdir() if (d / "factor.py").is_file()}
        assert present == fids


class TestWindowsAndBook:
    def test_reliability_matches_config(self, cfg):
        reliability = json.loads(_input(cfg, "reliability").read_text(encoding="utf-8"))
        control = cfg["reference_controls"]["fit_reliability"]
        assert reliability["fit_window"] == [cfg["windows"]["fit"]["start"],
                                             cfg["windows"]["fit"]["end"]]
        assert reliability["fit_bars"] == control["fit_bars"] == \
            cfg["windows"]["fit"]["expected_bars"]
        assert reliability["fit_dates_sha256"] == control["fit_dates_sha256"] == \
            cfg["windows"]["fit"]["dates_sha256"]
        assert reliability["val_rankic_bars"] == control["val_rankic_bars"] == \
            cfg["windows"]["val"]["expected_rankic_bars"]

    def test_arms_book_matches_config(self, cfg):
        arms = json.loads(_input(cfg, "exp33_arms").read_text(encoding="utf-8"))
        book = arms["book"]
        assert book["name"] == cfg["book"]["name"]
        assert book["top_k"] == cfg["book"]["top_k"]
        assert book["n_drop"] == cfg["book"]["n_drop"]
        assert book["fee_bps"] == cfg["book"]["fee_bps"]
        assert _close(cfg["book"]["fee_per_side"], book["fee_bps"] / 1e4)
        assert book["window"] == cfg["book"]["sim_window"]
        assert arms["fit_window"] == [cfg["windows"]["fit"]["start"],
                                      cfg["windows"]["fit"]["end"]]

    def test_k_levels_come_from_exp33(self, cfg):
        reliability = json.loads(_input(cfg, "reliability").read_text(encoding="utf-8"))
        published = {int(k) for k in reliability["jaccard_topk_halves"]["icir"]}
        assert set(cfg["axes"]["k"]) <= published

    def test_panel_partition_files_exist(self, cfg):
        panel = _input(cfg, "panel_dir")
        assert (panel / "train.parquet").is_file()
        assert (panel / "val.parquet").is_file()

    def test_holdout_boundary_is_after_val(self, cfg):
        meta = json.loads(_input(cfg, "library_run_meta").read_text(encoding="utf-8"))
        first_test_bar = meta["panel"]["parts"]["test"]["first_bar"]
        assert first_test_bar >= cfg["windows"]["forbidden"]["test_holdout_from"]
        assert first_test_bar > cfg["windows"]["val"]["end"]

    def test_alpha_bootstrap_source_has_constants(self, cfg):
        meta = json.loads(_input(cfg, "library_run_meta").read_text(encoding="utf-8"))
        alpha_keys = [k for k in meta.get("constants", {}) if k.startswith("ALPHA_")]
        assert alpha_keys, "run_meta.json без ALPHA_* констант: контракт окружения сломан"


class TestStrongUniverse:
    """Дизайн B: на вход кластеризации идёт strong, и он обязан лежать внутри base."""

    def _strong_ids(self, cfg) -> set[str]:
        directory = _input(cfg, "strong_universe_dir")
        return {p.name for p in directory.iterdir()
                if p.is_dir() and len(p.name) == 8 and all(c in "0123456789abcdef"
                                                           for c in p.name)}

    def test_strong_has_exactly_263_ids(self, cfg):
        ids = self._strong_ids(cfg)
        assert len(ids) == cfg["inputs"]["expected_n_strong"] == 263

    def test_strong_is_subset_of_base(self, cfg):
        """Единственная вложенность, которую требует дизайн B: base 347 ⊃ strong 263."""
        base = {row["fid"] for row in _rows(_input(cfg, "factor_stats"))}
        assert len(base) == cfg["inputs"]["expected_n_factors"] == 347
        strong = self._strong_ids(cfg)
        assert strong <= base, sorted(strong - base)[:5]

    def test_every_strong_factor_has_a_wide(self, cfg):
        wides = {p.stem for p in _input(cfg, "wides_dir").glob("*.parquet")}
        assert self._strong_ids(cfg) <= wides

    def test_strong_report_agrees_with_dossiers(self, cfg):
        """Два независимых источника strong обязаны давать один и тот же состав."""
        report = json.loads(_input(cfg, "strong_universe_report").read_text(encoding="utf-8"))
        admitted = report.get("admitted")
        if not isinstance(admitted, list):
            pytest.skip("stage2_report_strong.json без списка admitted")
        assert len(admitted) == len(set(admitted)) == cfg["inputs"]["expected_n_strong"]
        assert set(admitted) == self._strong_ids(cfg)


class TestReferenceControls:
    def test_full_k347_structure(self, cfg):
        control = cfg["reference_controls"]["full_k347_structure"]
        rows = _rows(_input(cfg, "set_structure"))
        published = next(row for row in rows if row["set_id"] == control["set_id"])
        for field in ("mean_abs_corr", "p90_abs_corr", "max_abs_corr", "effective_rank"):
            assert _close(float(published[field]), control[field]), field

    def test_equal_rank_control(self, cfg):
        control = cfg["reference_controls"]["equal_rank_full_k347"]
        metrics = paths.REPO_ROOT / control["metrics"]
        if not metrics.exists():
            pytest.skip(f"нет {paths.rel(metrics)}")
        rows = _rows(metrics)
        published = next(row for row in rows if row["atom_id"] == control["column"])
        for field in ("mean_rankic", "rankic_ir", "net_pnl", "sharpe", "calmar",
                      "max_drawdown"):
            assert _close(float(published[field]), control[field]), field
        assert int(published["n_bars_book"]) == control["n_bars_book"]
        assert int(published["n_bars_rankic"]) == control["n_bars_rankic"]

    def test_control_artifacts_exist(self, cfg):
        control = cfg["reference_controls"]["equal_rank_full_k347"]
        for key in ("scores", "rankic_daily"):
            path = paths.REPO_ROOT / control[key]
            assert path.exists(), paths.rel(path)

    def test_external_null_available(self, cfg):
        """Нуль обязан реально существовать на каждом вычисляемом K (решение Q7)."""
        null = cfg["controls"]["external_null"]
        path = paths.REPO_ROOT / cfg["inputs"]["exp33_random_null"]
        if not path.exists():
            pytest.skip(f"нет {paths.rel(path)}")
        rows = _rows(path)
        randoms = [row for row in rows if row[null["rule_column"]] == null["rule_value"]]
        assert randoms, f"внешний нуль exp33 пуст в {paths.rel(path)}"
        assert all(row["set_id"].startswith(null["rule_prefix"]) for row in randoms)

        by_k: dict[int, int] = {}
        for row in randoms:
            by_k[int(row[null["k_column"]])] = by_k.get(int(row[null["k_column"]]), 0) + 1
        for k in cfg["axes"]["k"]:
            assert by_k.get(k, 0) >= null["seeds_per_k"], (
                f"на K={k} внешнего нуля нет или сидов меньше {null['seeds_per_k']}: "
                f"{by_k.get(k, 0)}")

    def test_external_null_missing_exactly_at_identity_level(self, cfg):
        """random_K263 не существует и не пересчитывается — в ячейку идёт NA."""
        null = cfg["controls"]["external_null"]
        path = paths.REPO_ROOT / cfg["inputs"]["exp33_random_null"]
        if not path.exists():
            pytest.skip(f"нет {paths.rel(path)}")
        ks = {int(row[null["k_column"]]) for row in _rows(path)
              if row[null["rule_column"]] == null["rule_value"]}
        assert cfg["axes"]["k_identity"] not in ks
        assert set(null["k_without_external_null"]) == {cfg["axes"]["k_identity"]}

    def test_icir_grid_is_not_the_random_null(self, cfg):
        """z3_grid — сетка icir; перепутанный путь обязан падать, а не молчать."""
        null = cfg["controls"]["external_null"]
        path = paths.REPO_ROOT / cfg["inputs"]["exp33_icir_grid"]
        if not path.exists():
            pytest.skip(f"нет {paths.rel(path)}")
        rules = {row[null["rule_column"]] for row in _rows(path)}
        assert null["rule_value"] not in rules
        assert cfg["inputs"]["exp33_icir_grid"] != cfg["inputs"]["exp33_random_null"]
