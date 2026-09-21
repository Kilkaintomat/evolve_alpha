"""Тесты хранилища прогона S9: атомы, отпечатки, locks и сборка таблиц.

Ни один тест не считает кластеризацию, RankIC или книгу: проверяется только слой
хранения. Реальные вычисления запускает пользователь (AGENT_PLAN.md §2.11).
"""
from __future__ import annotations

import json
import os

import pandas as pd
import pytest

from clasters import formats, grid, paths, run_store


RUN_ID = "20260904T101500Z__cfg0123abcd"
OTHER_RUN_ID = "20260904T111500Z__cfg0123abcd"
FINGERPRINT = "a" * 64
OTHER_FINGERPRINT = "b" * 64


@pytest.fixture()
def runs_root(research_tmp_dir, monkeypatch):
    """Перенаправить artifacts/runs в каталог теста внутри clasters_research/."""
    root = paths.ensure_dir(research_tmp_dir / "runs")
    monkeypatch.setattr(paths, "RUNS_DIR", root)
    return root


def _rankic_frame(cfg, *, run_id: str, algorithm: str, representative: str, k: int,
                  mean_rankic: float) -> pd.DataFrame:
    row = {column: None for column in formats.columns(cfg, "rankic_metrics")}
    row.update({
        "run_id": run_id, "config_id": grid.config_id(algorithm, representative, k),
        "algorithm": algorithm, "representative": representative, "k": k,
        "mean_rankic": mean_rankic, "n_bars_rankic": 508,
        "composite_score_sha256": "c" * 64, "membership_path": "", "rankic_daily_path": "",
        "state": run_store.RANKIC_COMPLETE, "status": "PASS", "na_reason": "",
    })
    return pd.DataFrame([row], columns=formats.columns(cfg, "rankic_metrics"))


def _publish_cell(cfg, layout, *, k: int, representative: str, mean_rankic: float = 0.01,
                  fingerprint: str = FINGERPRINT) -> str:
    name = run_store.atom_name(run_store.CELL_KIND, algorithm=layout.algorithm, k=k,
                               representative=representative)
    with run_store.new_atom(layout, name) as draft:
        draft.write_parquet(cfg, "rankic_metrics", _rankic_frame(
            cfg, run_id=layout.run_id, algorithm=layout.algorithm,
            representative=representative, k=k, mean_rankic=mean_rankic,
        ))
        draft.publish(run_store.atom_payload(
            kind=run_store.CELL_KIND, run_id=layout.run_id, algorithm=layout.algorithm,
            k=k, representative=representative, state=run_store.RANKIC_COMPLETE,
            status="PASS", na_reason="", inputs_fingerprint_sha=fingerprint,
        ))
    return name


# ---------------------------------------------------------------------------
# имена, отпечатки, раскладка
# ---------------------------------------------------------------------------

class TestNamesAndFingerprints:
    def test_atom_names_round_trip(self):
        partition = run_store.atom_name(run_store.PARTITION_KIND, algorithm="average", k=30)
        cell = run_store.atom_name(run_store.CELL_KIND, algorithm="average", k=30,
                                   representative="medoid")
        assert partition == "partition__average__K30"
        assert cell == "cell__average__medoid__K30"
        assert run_store.parse_atom_name(partition) == {
            "kind": "partition", "algorithm": "average", "representative": None, "k": 30,
        }
        assert run_store.parse_atom_name(cell) == {
            "kind": "cell", "algorithm": "average", "representative": "medoid", "k": 30,
        }

    def test_partition_atom_rejects_representative(self):
        with pytest.raises(run_store.RunStoreError):
            run_store.atom_name(run_store.PARTITION_KIND, algorithm="average", k=30,
                                representative="medoid")

    def test_cell_states_of_atoms_are_declared_in_config(self, cfg):
        declared = set(cfg["execution_scope"]["cell_states"])
        assert {run_store.RANKIC_COMPLETE, run_store.BLOCKED} <= declared
        # состояние разбиения — не состояние клетки и в этот список не входит
        assert run_store.PARTITION_COMPLETE not in declared

    def test_inputs_fingerprint_reacts_to_every_field(self):
        base = dict(config_sha256="0" * 64, geometry_cache_key="k1",
                    geometry_sha256="1" * 64, ari_cache_key="k2", ari_sha256="2" * 64,
                    library_fingerprint="3" * 64, strong_fids_sha256="4" * 64,
                    fit_dates_sha256="5" * 64)
        reference = run_store.inputs_fingerprint(**base)
        assert reference == run_store.inputs_fingerprint(**base)
        for field in base:
            changed = dict(base)
            changed[field] = "changed"
            assert run_store.inputs_fingerprint(**changed) != reference

    def test_selection_fingerprint_ignores_order_but_not_content(self):
        first = run_store.selection_fingerprint("average", ["b", "a"])
        assert first == run_store.selection_fingerprint("average", ["a", "b"])
        assert first != run_store.selection_fingerprint("average", ["a"])
        assert first != run_store.selection_fingerprint("kmeans", ["a", "b"])

    def test_layout_rejects_malformed_run_id(self, runs_root):
        with pytest.raises(run_store.RunStoreError):
            run_store.layout("not-a-run-id", "average")

    def test_every_layout_path_stays_inside_research_root(self, runs_root):
        layout = run_store.layout(RUN_ID, "average")
        for path in (layout.root, layout.atoms, layout.manifest, layout.checks,
                     layout.log, layout.lock):
            assert path.resolve().is_relative_to(paths.RESEARCH_ROOT)


# ---------------------------------------------------------------------------
# публикация и проверка атомов
# ---------------------------------------------------------------------------

class TestAtoms:
    def test_published_atom_is_ready_and_readable(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = _publish_cell(cfg, layout, k=5, representative="medoid")
        state = run_store.atom_state(layout, name, inputs_sha=FINGERPRINT)
        assert state["ready"] is True
        assert state["atom"]["state"] == run_store.RANKIC_COMPLETE
        assert state["atom"]["config_id"] == "average__medoid__K5"
        frame = run_store.read_atom_frame(layout, name, "rankic_metrics")
        assert list(frame.columns) == formats.columns(cfg, "rankic_metrics")

    def test_atom_with_foreign_fingerprint_is_not_ready(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = _publish_cell(cfg, layout, k=5, representative="medoid")
        state = run_store.atom_state(layout, name, inputs_sha=OTHER_FINGERPRINT)
        assert state["ready"] is False
        assert state["reason"] == "fingerprint_mismatch"

    def test_damaged_file_makes_the_atom_not_ready(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = _publish_cell(cfg, layout, k=5, representative="medoid")
        target = run_store.atom_dir(layout, name) / "rankic_metrics.parquet"
        target.write_bytes(b"broken")
        state = run_store.atom_state(layout, name, inputs_sha=FINGERPRINT)
        assert state["ready"] is False
        assert state["reason"].startswith("sha256_mismatch")

    def test_missing_file_makes_the_atom_not_ready(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = _publish_cell(cfg, layout, k=5, representative="medoid")
        (run_store.atom_dir(layout, name) / "rankic_metrics.parquet").unlink()
        assert run_store.atom_state(layout, name, inputs_sha=FINGERPRINT)["reason"] \
            .startswith("file_missing")

    def test_unreadable_atom_json_is_not_ready(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = _publish_cell(cfg, layout, k=5, representative="medoid")
        (run_store.atom_dir(layout, name) / "atom.json").write_text("{", encoding="utf-8")
        assert run_store.atom_state(layout, name)["reason"] == "unreadable_atom_json"

    def test_aborted_draft_publishes_nothing(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        name = run_store.atom_name(run_store.CELL_KIND, algorithm="average", k=5,
                                   representative="medoid")
        with pytest.raises(RuntimeError, match="сбой до публикации"):
            with run_store.new_atom(layout, name) as draft:
                draft.write_parquet(cfg, "rankic_metrics", _rankic_frame(
                    cfg, run_id=RUN_ID, algorithm="average", representative="medoid",
                    k=5, mean_rankic=0.0,
                ))
                raise RuntimeError("сбой до публикации")
        assert not run_store.atom_dir(layout, name).exists()
        assert not [item for item in layout.atoms.iterdir()
                    if item.name.startswith(run_store.TMP_PREFIX)]

    def test_ready_atoms_are_ordered_and_filtered(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _publish_cell(cfg, layout, k=15, representative="medoid")
        _publish_cell(cfg, layout, k=5, representative="best_fit")
        names = [item["name"] for item in
                 run_store.ready_atoms(layout, inputs_sha=FINGERPRINT)]
        assert names == ["cell__average__best_fit__K5", "cell__average__medoid__K15"]
        assert run_store.ready_atoms(layout, inputs_sha=FINGERPRINT,
                                     kind=run_store.PARTITION_KIND) == []


# ---------------------------------------------------------------------------
# сборка таблиц
# ---------------------------------------------------------------------------

class TestAssembly:
    def test_tables_are_rebuilt_from_atoms_only(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _publish_cell(cfg, layout, k=15, representative="medoid", mean_rankic=0.02)
        _publish_cell(cfg, layout, k=5, representative="medoid", mean_rankic=0.01)
        written = run_store.assemble(cfg, layout, inputs_sha=FINGERPRINT)
        assert set(written) == {"rankic_metrics"}
        table = pd.read_csv(written["rankic_metrics"])
        assert list(table.columns) == formats.columns(cfg, "rankic_metrics")
        assert table["k"].tolist() == [5, 15]
        assert written["rankic_metrics"].resolve().is_relative_to(paths.RESEARCH_ROOT)

    def test_atom_with_foreign_fingerprint_is_left_out(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _publish_cell(cfg, layout, k=5, representative="medoid")
        _publish_cell(cfg, layout, k=15, representative="medoid",
                      fingerprint=OTHER_FINGERPRINT)
        table = pd.read_csv(run_store.assemble(
            cfg, layout, inputs_sha=FINGERPRINT)["rankic_metrics"])
        assert table["k"].tolist() == [5]

    def test_assembly_without_atoms_writes_nothing(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        assert run_store.assemble(cfg, layout, inputs_sha=FINGERPRINT) == {}


# ---------------------------------------------------------------------------
# locks
# ---------------------------------------------------------------------------

class TestLocks:
    def test_second_process_of_the_same_algorithm_is_blocked(self, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        handle = run_store.acquire_lock(layout, command="run --algorithm average")
        with pytest.raises(run_store.LockHeldError, match="lock_held"):
            run_store.acquire_lock(layout, command="run --algorithm average")
        run_store.release_lock(handle)
        again = run_store.acquire_lock(layout, command="run --algorithm average")
        run_store.release_lock(again)

    def test_different_algorithms_run_in_parallel(self, runs_root):
        first = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        second = run_store.ensure_layout(run_store.layout(RUN_ID, "gmm"))
        held = run_store.acquire_lock(first, command="run --algorithm average")
        other = run_store.acquire_lock(second, command="run --algorithm gmm")
        assert held.path != other.path
        run_store.release_lock(held)
        run_store.release_lock(other)

    def test_foreign_lock_is_never_released(self, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        handle = run_store.acquire_lock(layout, command="run --algorithm average")
        foreign = run_store.LockHandle(path=handle.path, token="foreign")
        run_store.release_lock(foreign)
        assert layout.lock.is_file()
        run_store.release_lock(handle)
        assert not layout.lock.is_file()

    def test_stale_lock_is_reported_but_not_removed(self, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        run_store.acquire_lock(layout, command="run --algorithm average")
        info = json.loads(layout.lock.read_text(encoding="utf-8"))
        assert run_store.lock_is_stale(info) is False
        info["pid"] = 2 ** 30  # заведомо больше любого живого pid
        layout.lock.write_text(json.dumps(info), encoding="utf-8")
        assert run_store.lock_is_stale(run_store.read_lock(layout)) is True
        assert layout.lock.is_file()

    def test_lock_of_another_host_is_not_judged(self):
        assert run_store.lock_is_stale({"host": "another-host", "pid": os.getpid()}) is None


# ---------------------------------------------------------------------------
# resume и status
# ---------------------------------------------------------------------------

def _write_manifest(layout, *, selection: str, fingerprint: str, planned: list[str],
                    cfg) -> None:
    payload = {
        "schema_version": cfg["schema_version"], "research_id": cfg["research_id"],
        "run_id": layout.run_id, "stage": "skeleton", "mode": "run",
        "algorithm": layout.algorithm, "created_utc": "2026-09-04T10:15:00Z",
        "cells": {"planned": planned, "done": [], "skipped": []},
        "s9": {"selection_fingerprint": selection, "inputs_fingerprint": fingerprint,
               "status": None, "last_error": None},
    }
    paths.atomic_write_text(layout.manifest,
                            json.dumps(payload, ensure_ascii=False) + "\n")


class TestResumeAndStatus:
    def test_no_compatible_run_asks_for_a_new_one(self, runs_root):
        decision = run_store.find_resumable("average", selection_sha="s",
                                            inputs_sha=FINGERPRINT)
        assert decision.action == "new"
        assert decision.run_id is None

    def test_same_selection_and_inputs_resume(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _write_manifest(layout, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        decision = run_store.find_resumable("average", selection_sha="s",
                                            inputs_sha=FINGERPRINT)
        assert (decision.action, decision.run_id) == ("resume", RUN_ID)

    def test_changed_inputs_block_instead_of_recomputing_silently(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _write_manifest(layout, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        decision = run_store.find_resumable("average", selection_sha="s",
                                            inputs_sha=OTHER_FINGERPRINT)
        assert (decision.action, decision.reason) == ("blocked", "fingerprint_mismatch")

    def test_another_selection_starts_its_own_run(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _write_manifest(layout, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        assert run_store.find_resumable("average", selection_sha="other",
                                        inputs_sha=FINGERPRINT).action == "new"

    def test_newest_run_wins(self, cfg, runs_root):
        old = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        new = run_store.ensure_layout(run_store.layout(OTHER_RUN_ID, "average"))
        _write_manifest(old, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        _write_manifest(new, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        assert run_store.find_resumable(
            "average", selection_sha="s", inputs_sha=FINGERPRINT).run_id == OTHER_RUN_ID

    def test_status_separates_pending_complete_and_blocked(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        planned = ["average__medoid__K5", "average__best_fit__K5",
                   "average__cluster_mean__K5"]
        _write_manifest(layout, selection="s", fingerprint=FINGERPRINT, planned=planned,
                        cfg=cfg)
        _publish_cell(cfg, layout, k=5, representative="medoid")
        name = run_store.atom_name(run_store.CELL_KIND, algorithm="average", k=5,
                                   representative="best_fit")
        with run_store.new_atom(layout, name) as draft:
            draft.publish(run_store.atom_payload(
                kind=run_store.CELL_KIND, run_id=RUN_ID, algorithm="average", k=5,
                representative="best_fit", state=run_store.BLOCKED, status="BLOCKED",
                na_reason="empty_cluster", inputs_fingerprint_sha=FINGERPRINT,
            ))
        status = run_store.run_status(layout, inputs_sha=FINGERPRINT)
        assert status["counts"] == {"planned": 3, "rankic_complete": 1, "blocked": 1,
                                    "pending": 1}
        assert status["cells"]["average__cluster_mean__K5"]["state"] == "pending"
        assert status["cells"]["average__best_fit__K5"]["na_reason"] == "empty_cluster"

    def test_status_report_reads_no_parquet(self, cfg, runs_root, monkeypatch):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        _write_manifest(layout, selection="s", fingerprint=FINGERPRINT,
                        planned=["average__medoid__K5"], cfg=cfg)
        _publish_cell(cfg, layout, k=5, representative="medoid")

        def forbidden(*args, **kwargs):
            raise AssertionError("status обязан читать только манифесты и atom.json")

        monkeypatch.setattr(pd, "read_parquet", forbidden)
        report = run_store.status_report(cfg, algorithm="average")
        assert [run["run_id"] for run in report["runs"]] == [RUN_ID]

    def test_checks_report_rejects_unregistered_check_names(self, cfg, runs_root):
        layout = run_store.ensure_layout(run_store.layout(RUN_ID, "average"))
        with pytest.raises(run_store.RunStoreError, match="незарегистрированные"):
            run_store.write_checks_report(
                cfg, layout, status="PASS",
                checks=[{"name": "invented_check", "status": "PASS"}],
            )
