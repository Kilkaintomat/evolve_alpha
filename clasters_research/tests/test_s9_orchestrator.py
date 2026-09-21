"""Тесты оркестратора S9: диспетчер, атомы, resume, прерывание и CLI.

Тяжёлые входы подменяются фейками, поэтому тесты не читают архивные вайды, не
строят S7Context и не считают RankIC. Настоящие вычисления запускает только
пользователь (AGENT_PLAN.md §2.11). Реальными здесь остаются: диспетчер методов,
кластеризация синтетической геометрии, метрики S6, membership, слой атомов и
сборка таблиц — то есть ровно то, что добавила сессия S9.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from clasters import config as config_mod
from clasters import formats, grid, orchestrator, partitions, paths, run_store, s7, s7_rankic
from clasters import manifest as manifest_mod

N_POINTS = 200
SMALL_K = 5


def _load_run_module():
    """Загрузить clasters_research/run.py как модуль (это не пакет)."""
    spec = importlib.util.spec_from_file_location("clasters_run_s9", paths.RUN_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _geometry_manifest(cache_key: str) -> dict[str, Any]:
    """Паспорт кэша S2 ровно в тех полях, которые читает build_run_manifest."""
    return {
        "status": "PASS",
        "cache_key": cache_key,
        "arrays_path": f"clasters_research/artifacts/cache/geometry__{cache_key}.npz",
        "inputs": {"wides_manifest_sha256": "a" * 64, "n_strong_factors": N_POINTS,
                   "strong_fids_sha256": "b" * 64, "library_fingerprint": "c" * 64},
        "windows": {
            "fit": {"start": "2014-01-03", "end": "2022-12-29", "n_bars": 2247,
                    "dates_sha256": "d" * 64},
            "val": {"start": "2023-01-03", "end": "2024-12-27", "n_book_bars": 510,
                    "n_rankic_bars": 508},
            "no_overlap": True,
        },
        "geometry": {"corr_finite": True, "corr_diag_max_abs_delta": 0.0,
                     "embedding_dim": 40, "embedding_kept_fraction": 1.0,
                     "embedding_negative_mass_fraction": 0.0,
                     "embedding_row_norm_min": 0.5, "embedding_row_norm_max": 1.0},
        "checks": [{"name": "corr_symmetry", "status": "PASS", "observed": 0.0,
                    "expected": 1e-12}],
    }


def _synthetic_geometry(cache_key: str) -> orchestrator.GeometryBundle:
    """Невырожденная геометрия на 200 факторах: без ничьих и без чтения данных."""
    rng = np.random.default_rng(20260904)
    fids = tuple(f"{index:08x}" for index in range(N_POINTS))
    observations = rng.normal(size=(N_POINTS, 60))
    corr = np.asarray(np.corrcoef(observations), dtype=np.float64)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    d_abs = np.asarray(1.0 - np.abs(corr), dtype=np.float64)
    np.fill_diagonal(d_abs, 0.0)
    k_abs = np.asarray(np.square(corr), dtype=np.float64)
    eigenvalues, eigenvectors = np.linalg.eigh(k_abs)
    order = np.argsort(eigenvalues, kind="stable")[::-1]
    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]
    keep = eigenvalues > eigenvalues[0] * N_POINTS * np.finfo(np.float64).eps
    embedding = np.asarray(
        eigenvectors[:, keep] * np.sqrt(np.clip(eigenvalues[keep], 0.0, None))[None, :],
        dtype=np.float64,
    )
    return orchestrator.GeometryBundle(
        cache_key=cache_key, arrays_sha256="1" * 64, fids=fids,
        arrays={"d_abs": d_abs, "k_abs": k_abs, "embedding": embedding},
        manifest=_geometry_manifest(cache_key),
    )


def _fake_cell(algorithm: str, k: int, representative: str) -> s7.S7CellResult:
    """Готовый S7CellResult без композита и без обращения к архивным вайдам."""
    config_id = grid.config_id(algorithm, representative, int(k))
    dates = pd.date_range("2023-01-03", periods=4, freq="D")
    daily = pd.DataFrame({
        "config_id": [config_id] * 4, "begin": dates,
        "rankic": [0.01, 0.02, -0.01, 0.03], "n_names": [70, 71, 72, 73],
    })
    rankic = s7_rankic.RankICResult(
        daily=daily, mean_rankic=0.0125, rankic_ir=0.7, pos_rankic_days=0.75,
        n_bars_rankic=4, rankic_ci_lo=-0.01, rankic_ci_hi=0.03, status="PASS",
        na_reason="",
    )
    return s7.S7CellResult(
        config_id=config_id, algorithm=str(algorithm), k=int(k),
        representative=str(representative), score=pd.DataFrame(),
        composite_score_sha256="e" * 64,
        structural_metrics={"effective_rank": 3.25, "mean_abs_offdiag_corr": 0.11,
                            "p90_abs_offdiag_corr": 0.22},
        rankic=rankic, state=run_store.RANKIC_COMPLETE,
    )


@dataclass
class Recorder:
    """Что и сколько раз вызвал оркестратор."""

    partition_calls: list[tuple[str, int]] = field(default_factory=list)
    replica_calls: list[tuple[str, int]] = field(default_factory=list)
    cell_calls: list[tuple[str, int, str]] = field(default_factory=list)
    context_calls: int = 0
    results: dict[tuple[str, int], Any] = field(default_factory=dict)
    interrupt_at_k: int | None = None
    blocked: bool = False

    def reset(self) -> None:
        self.partition_calls.clear()
        self.replica_calls.clear()
        self.cell_calls.clear()
        self.context_calls = 0


@dataclass
class Harness:
    """Всё, что нужно тесту, чтобы запустить оркестратор без реальных данных."""

    cfg: dict[str, Any]
    geometry: orchestrator.GeometryBundle
    recorder: Recorder
    runs_root: Path
    monkeypatch: Any

    def run(self, **kwargs) -> orchestrator.RunOutcome:
        return orchestrator.run_algorithm(self.cfg, **kwargs)

    def layout(self, run_id: str, algorithm: str = "average") -> run_store.RunLayout:
        return run_store.layout(run_id, algorithm)

    def set_geometry(self, bundle: orchestrator.GeometryBundle) -> None:
        self.geometry = bundle
        self.monkeypatch.setattr(orchestrator, "load_geometry", lambda cfg: bundle)


@pytest.fixture()
def harness(cfg, research_tmp_dir, monkeypatch) -> Harness:
    """Оркестратор с фейковыми кэшами, контекстом S7 и реальным слоем атомов."""
    runs_root = paths.ensure_dir(research_tmp_dir / "runs")
    monkeypatch.setattr(paths, "RUNS_DIR", runs_root)

    moment = {"value": datetime(2026, 9, 4, 10, 15, 0, tzinfo=timezone.utc)}

    def clock() -> datetime:
        moment["value"] += timedelta(seconds=1)
        return moment["value"]

    monkeypatch.setattr(manifest_mod, "utc_now", clock)

    geometry = _synthetic_geometry("0" * 24)
    ari = orchestrator.AriBundle(
        cache_key="2" * 24, arrays_sha256="3" * 64,
        corr_boot=np.zeros((int(cfg["bootstrap"]["ari_data"]["n_repeat"]), 2, 2)),
        manifest={"status": "PASS", "arrays": {"path": "clasters_research/artifacts/"
                                                       "cache/ari_data_geometry.npz"}},
    )
    stats = pd.DataFrame({
        "fid": list(geometry.fids),
        "sign_fit": [1.0 if index % 2 == 0 else -1.0 for index in range(N_POINTS)],
        "abs_icir": [0.1 + index / 1000.0 for index in range(N_POINTS)],
    })
    recorder = Recorder()
    real_fit = orchestrator.fit_full_partition

    def fit(cfg_, *, algorithm, k, fids, geometry):  # noqa: ANN001
        if recorder.interrupt_at_k is not None and int(k) >= recorder.interrupt_at_k:
            raise KeyboardInterrupt
        recorder.partition_calls.append((str(algorithm), int(k)))
        if recorder.blocked:
            labels = np.zeros(len(fids), dtype=np.int64)
            run = partitions.PartitionRun(seed=None, labels=labels, objective=1.0,
                                          medoids=(), converged=True, n_iter=1,
                                          diagnostics={})
            result = partitions.PartitionResult(
                algorithm=str(algorithm), k=int(k), fids=tuple(fids),
                labels_canonical=None, canonical_run_index=None, runs=(run,),
                status="BLOCKED", na_reason="empty_cluster",
            )
        else:
            result = real_fit(cfg_, algorithm=algorithm, k=k, fids=fids,
                              geometry=geometry)
        recorder.results[(str(algorithm), int(k))] = result
        return result

    def replica(cfg_, *, algorithm, k, fids, corr):  # noqa: ANN001
        recorder.replica_calls.append((str(algorithm), int(k)))
        return recorder.results[(str(algorithm), int(k))]

    def context(cfg_, fids, progress=None):  # noqa: ANN001
        recorder.context_calls += 1
        return "s7-context"

    def cell(context_, membership, *, algorithm, k, representative):  # noqa: ANN001
        assert isinstance(membership, pd.DataFrame) and not membership.empty
        recorder.cell_calls.append((str(algorithm), int(k), str(representative)))
        return _fake_cell(algorithm, k, representative)

    monkeypatch.setattr(orchestrator, "validate_environment", lambda cfg_: None)
    monkeypatch.setattr(orchestrator, "load_geometry", lambda cfg_: geometry)
    monkeypatch.setattr(orchestrator, "load_ari_replicas", lambda cfg_, g: ari)
    monkeypatch.setattr(orchestrator, "load_factor_stats", lambda cfg_, fids: stats)
    monkeypatch.setattr(orchestrator, "fit_full_partition", fit)
    monkeypatch.setattr(orchestrator, "fit_replica", replica)
    monkeypatch.setattr(orchestrator, "build_context", context)
    monkeypatch.setattr(orchestrator, "evaluate_cell", cell)
    return Harness(cfg=cfg, geometry=geometry, recorder=recorder, runs_root=runs_root,
                   monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------
# область действия и диспетчер
# ---------------------------------------------------------------------------

class TestScope:
    def test_enabled_algorithms_pass(self, cfg):
        for algorithm in cfg["execution_scope"]["enabled_main_algorithms"]:
            assert orchestrator.resolve_scope(cfg, algorithm) == algorithm

    def test_kmedoids_is_rejected_as_deferred(self, cfg):
        with pytest.raises(orchestrator.ScopeError, match="algorithm_deferred"):
            orchestrator.resolve_scope(cfg, "kmedoids")

    def test_discovery_algorithms_are_rejected(self, cfg):
        for algorithm in grid.DISCOVERY_ALGORITHMS:
            with pytest.raises(orchestrator.ScopeError, match="discovery_disabled"):
                orchestrator.resolve_scope(cfg, algorithm)

    def test_discovery_track_stays_closed(self, cfg):
        with pytest.raises(orchestrator.ScopeError, match="discovery_disabled"):
            orchestrator.check_discovery_enabled(cfg)

    def test_dispatcher_uses_the_input_declared_in_config(self, cfg):
        assert set(orchestrator.INPUT_ARRAY) == {
            cfg["methods"][name]["input"]
            for name in cfg["execution_scope"]["enabled_main_algorithms"]
        }


# ---------------------------------------------------------------------------
# один прогон одного алгоритма
# ---------------------------------------------------------------------------

class TestSingleCellRun:
    def test_one_cell_run_produces_one_partition_and_one_cell(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        rec = harness.recorder
        assert outcome.status in ("PASS", "WARN")
        assert outcome.planned == ("average__medoid__K5",)
        assert outcome.rankic_complete == ("average__medoid__K5",)
        assert outcome.pending == () and outcome.blocked == ()
        assert rec.partition_calls == [("average", SMALL_K)]
        assert rec.cell_calls == [("average", SMALL_K, "medoid")]
        assert len(rec.replica_calls) == int(
            harness.cfg["bootstrap"]["ari_data"]["n_repeat"])

    def test_no_other_algorithm_is_ever_touched(self, harness):
        harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        assert {call[0] for call in harness.recorder.partition_calls} == {"average"}
        assert {call[0] for call in harness.recorder.replica_calls} == {"average"}
        assert {call[0] for call in harness.recorder.cell_calls} == {"average"}
        for other in ("kmeans", "gmm", "spectral", "kmedoids"):
            assert not (harness.runs_root / other).exists()

    def test_partition_is_computed_once_for_three_representatives(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K)
        assert len(outcome.planned) == 3
        assert harness.recorder.partition_calls == [("average", SMALL_K)]
        assert len(harness.recorder.cell_calls) == 3
        assert harness.recorder.context_calls == 1

    def test_every_frozen_run_file_is_written(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K)
        layout = harness.layout(outcome.run_id)
        assert set(outcome.files) == {
            "partition_runs", "partition_labels", "partition_metrics", "ari_repeats",
            "cluster_membership", "rankic_metrics", "rankic_daily",
        }
        table = pd.read_csv(layout.root / "rankic_metrics.csv")
        assert list(table.columns) == formats.columns(harness.cfg, "rankic_metrics")
        assert sorted(table["representative"]) == ["best_fit", "cluster_mean", "medoid"]
        membership = pd.read_parquet(layout.root / "cluster_membership.parquet")
        assert membership["cluster_id"].nunique() == SMALL_K
        assert len(membership) == N_POINTS

    def test_manifest_and_checks_report_are_valid(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        layout = harness.layout(outcome.run_id)
        payload = json.loads(layout.manifest.read_text(encoding="utf-8"))
        assert config_mod.validate_manifest(payload) == []
        assert payload["stage"] == "complete"
        assert payload["mode"] == "run"
        assert payload["s9"]["status"] in ("PASS", "WARN")
        assert payload["s9"]["atoms"]["partition"] == ["partition__average__K5"]
        report = json.loads(layout.checks.read_text(encoding="utf-8"))
        assert {item["name"] for item in report["checks"]} <= set(harness.cfg["checks"])
        assert layout.log.is_file()

    def test_user_gates_are_named_and_not_silently_claimed(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        gates = json.loads(
            harness.layout(outcome.run_id).manifest.read_text(encoding="utf-8")
        )["s9"]["gates"]
        by_name = {gate["name"]: gate for gate in gates}
        assert by_name["geometry_cache"]["kind"] == "machine"
        assert by_name["ari_data_cache"]["kind"] == "machine"
        # parity-rankic ничего не пишет, поэтому машинно его подтвердить нельзя
        assert by_name["parity_rankic"]["kind"] == "user"
        assert by_name["unit_tests_s6_s7"]["kind"] == "user"

    def test_everything_written_stays_inside_research_root(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        layout = harness.layout(outcome.run_id)
        written = [path for path in layout.root.rglob("*") if path.is_file()]
        assert written
        for path in written:
            assert path.resolve().is_relative_to(paths.RESEARCH_ROOT)
        for value in outcome.files.values():
            assert value.startswith("clasters_research/")


# ---------------------------------------------------------------------------
# resume, force и прерывание
# ---------------------------------------------------------------------------

class TestResume:
    def test_repeat_reuses_ready_atoms_and_the_same_run_id(self, harness):
        first = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        harness.recorder.reset()
        second = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        assert second.run_id == first.run_id
        assert second.resumed is True
        assert harness.recorder.partition_calls == []
        assert harness.recorder.cell_calls == []
        assert second.reused_partitions == ("partition__average__K5",)
        assert second.reused_cells == ("cell__average__medoid__K5",)
        assert second.rankic_complete == ("average__medoid__K5",)

    def test_interrupted_run_resumes_without_recomputing_ready_atoms(self, harness):
        harness.recorder.interrupt_at_k = 15
        first = harness.run(algorithm="average")
        assert first.status == "INTERRUPTED"
        assert harness.recorder.partition_calls == [("average", SMALL_K)]
        assert len(first.rankic_complete) == 3
        assert len(first.pending) == 15

        harness.recorder.reset()
        harness.recorder.interrupt_at_k = 30
        second = harness.run(algorithm="average")
        assert second.run_id == first.run_id
        assert second.status == "INTERRUPTED"
        assert harness.recorder.partition_calls == [("average", 15)]
        assert len(second.rankic_complete) == 6
        assert second.reused_partitions == ("partition__average__K5",)

    def test_a_new_input_fingerprint_blocks_resume(self, harness):
        first = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        harness.set_geometry(replace(harness.geometry, arrays_sha256="9" * 64))
        harness.recorder.reset()
        second = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        assert second.status == "BLOCKED"
        assert second.reason == "fingerprint_mismatch"
        assert second.run_id == first.run_id
        assert harness.recorder.partition_calls == []

    def test_force_always_starts_a_new_run(self, harness):
        first = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        harness.recorder.reset()
        second = harness.run(algorithm="average", k=SMALL_K, representative="medoid",
                             force=True)
        assert second.run_id != first.run_id
        assert second.resumed is False
        assert harness.recorder.partition_calls == [("average", SMALL_K)]

    def test_a_narrower_selection_is_a_different_run(self, harness):
        wide = harness.run(algorithm="average", k=SMALL_K)
        narrow = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        assert narrow.run_id != wide.run_id

    def test_held_lock_blocks_a_second_process(self, harness):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        layout = harness.layout(outcome.run_id)
        handle = run_store.acquire_lock(layout, command="другой процесс")
        try:
            with pytest.raises(run_store.LockHeldError, match="lock_held"):
                harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        finally:
            run_store.release_lock(handle)


# ---------------------------------------------------------------------------
# отказы
# ---------------------------------------------------------------------------

class TestFailures:
    def test_failure_before_publish_leaves_no_ready_atom(self, harness):
        def boom(**kwargs):
            raise RuntimeError("сбой между расчётом и публикацией")

        harness.monkeypatch.setattr(orchestrator, "build_membership", boom)
        with pytest.raises(RuntimeError, match="сбой между расчётом"):
            harness.run(algorithm="average", k=SMALL_K, representative="medoid")

        run_ids = [path.name for path in harness.runs_root.iterdir() if path.is_dir()]
        assert len(run_ids) == 1
        layout = harness.layout(run_ids[0])
        assert not run_store.atom_dir(layout, "partition__average__K5").exists()
        assert not [item for item in layout.atoms.iterdir()
                    if item.name.startswith(run_store.TMP_PREFIX)]
        assert not layout.lock.exists()
        payload = json.loads(layout.manifest.read_text(encoding="utf-8"))
        assert payload["s9"]["status"] == "BLOCKED"
        assert "сбой между расчётом" in payload["s9"]["last_error"]

    def test_blocked_partition_never_calls_s7(self, harness):
        harness.recorder.blocked = True
        outcome = harness.run(algorithm="average", k=SMALL_K)
        assert harness.recorder.cell_calls == []
        assert harness.recorder.context_calls == 0
        assert outcome.status == "BLOCKED"
        assert len(outcome.blocked) == 3 and outcome.rankic_complete == ()
        table = pd.read_csv(harness.layout(outcome.run_id).root / "rankic_metrics.csv")
        assert table["status"].tolist() == ["BLOCKED"] * 3
        assert set(table["na_reason"]) == {"empty_cluster"}
        assert set(table["na_reason"]) <= set(harness.cfg["metrics"]["na_reasons"])

    def test_selection_without_cells_is_refused(self, harness):
        with pytest.raises(orchestrator.OrchestratorError, match="не даёт клеток"):
            harness.run(algorithm="average", k=263)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

class TestCli:
    def test_run_and_status_are_implemented(self):
        run_module = _load_run_module()
        assert set(run_module.NOT_IMPLEMENTED) == {"report"}

    def test_dry_run_filters_give_18_3_and_1_cells(self, capsys):
        run_module = _load_run_module()
        for args, expected in (
            (["run", "--algorithm", "average", "--dry-run"], 18),
            (["run", "--algorithm", "average", "--k", "5", "--dry-run"], 3),
            (["run", "--algorithm", "average", "--k", "5", "--representative",
              "medoid", "--dry-run"], 1),
        ):
            assert run_module.main(args) == 0
            assert f"клеток к расчёту: {expected}" in capsys.readouterr().out

    def test_single_cell_dry_run_writes_nothing(self, capsys):
        run_module = _load_run_module()
        before = sorted(path.name for path in paths.RESEARCH_ROOT.iterdir())
        assert run_module.main(["run", "--algorithm", "average", "--k", "5",
                                "--representative", "medoid", "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert "average__medoid__K5" in out
        assert "не посчитано и не записано" in out
        assert sorted(path.name for path in paths.RESEARCH_ROOT.iterdir()) == before

    def test_kmedoids_is_refused_before_any_computation(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["run", "--algorithm", "kmedoids"]) == 5
        assert run_module.main(["run", "--algorithm", "kmedoids", "--dry-run"]) == 5
        assert "algorithm_deferred" in capsys.readouterr().err

    def test_discover_is_blocked(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["discover", "--algorithm", "hdbscan"]) == 5
        assert "discovery_disabled" in capsys.readouterr().err

    def test_discover_dry_run_warns_that_the_track_is_off(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["discover", "--algorithm", "hdbscan", "--dry-run"]) == 0
        assert "discovery_disabled" in capsys.readouterr().out

    def test_report_is_still_the_s11_task(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["report", "--available"]) == 2
        assert "S11" in capsys.readouterr().out

    def test_status_prints_the_run_it_finds(self, harness, capsys):
        outcome = harness.run(algorithm="average", k=SMALL_K, representative="medoid")
        run_module = _load_run_module()
        assert run_module.main(["status", "--algorithm", "average"]) == 0
        out = capsys.readouterr().out
        assert outcome.run_id in out
        assert "rankic_complete=1" in out

    def test_status_without_runs_says_so(self, harness, capsys):
        run_module = _load_run_module()
        assert run_module.main(["status", "--algorithm", "average"]) == 0
        assert "прогонов нет" in capsys.readouterr().out


def test_deferred_commands_do_not_import_computation_modules():
    """`discover` и отложенный kmedoids не тянут numpy, pandas и sklearn."""
    script = (
        "import json, sys;"
        "sys.path.insert(0, sys.argv[1]);"
        "import importlib.util;"
        "spec = importlib.util.spec_from_file_location('cli', sys.argv[2]);"
        "module = importlib.util.module_from_spec(spec);"
        "spec.loader.exec_module(module);"
        "codes = [module.main(['discover', '--algorithm', 'hdbscan']),"
        "         module.main(['run', '--algorithm', 'kmedoids'])];"
        "print(json.dumps({'codes': codes,"
        "                  'heavy': sorted({'numpy', 'pandas', 'sklearn', 'scipy'}"
        "                                  & set(sys.modules))}))"
    )
    done = subprocess.run(
        [sys.executable, "-c", script, str(paths.SRC_DIR), str(paths.RUN_PY)],
        capture_output=True, text=True, check=False, cwd=str(paths.REPO_ROOT),
    )
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["codes"] == [5, 5]
    assert payload["heavy"] == []
