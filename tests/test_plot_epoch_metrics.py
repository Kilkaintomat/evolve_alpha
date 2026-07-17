"""Unit tests for scripts/plot_epoch_metrics.py (Plan 05-07, tool port).

Synthetic data only: a fakeredis program store and tmp-dir archives. Checks the
locked drawing convention inputs: epoch = metadata.iteration, validity filter
(finite fitness above the sentinel and is_valid == 1), sentinel exclusion from
best/mean, string-metric coercion, and the redis-required error for archives
without iteration stamps.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import plot_epoch_metrics as pem  # noqa: E402


def _program(fitness, iteration, *, is_valid=1.0, extra=None, as_str=False):
    metrics = {"fitness": fitness, "is_valid": is_valid,
               "net_pnl": 0.1, "sharpe": 0.5, "calmar": 0.8, "mdd": 0.2,
               "tk_ulcer": 0.05, "tk_martin": 1.5, "rank_ic": 0.02,
               "coverage": 0.9}
    if extra:
        metrics.update(extra)
    if as_str:
        metrics = {k: str(v) for k, v in metrics.items()}
    metadata = {} if iteration is None else {"iteration": iteration}
    return {"id": "x", "metrics": metrics, "metadata": metadata, "state": "done"}


class TestValidity:
    def test_valid_candidate(self):
        assert pem.is_valid_candidate({"fitness": 1.2, "is_valid": 1.0})

    def test_sentinel_fitness_invalid(self):
        assert not pem.is_valid_candidate({"fitness": -10.0, "is_valid": 1.0})

    def test_is_valid_zero_invalid(self):
        assert not pem.is_valid_candidate({"fitness": 1.2, "is_valid": 0.0})

    def test_missing_fitness_invalid(self):
        assert not pem.is_valid_candidate({"is_valid": 1.0})

    def test_string_metrics_coerced(self):
        assert pem.is_valid_candidate({"fitness": "1.2", "is_valid": "1.0"})

    def test_nan_fitness_invalid(self):
        assert not pem.is_valid_candidate({"fitness": float("nan"), "is_valid": 1.0})


class TestEpochOf:
    def test_int(self):
        assert pem._epoch_of({"iteration": 7}) == 7

    def test_float_and_string(self):
        assert pem._epoch_of({"iteration": 7.0}) == 7
        assert pem._epoch_of({"iteration": "7"}) == 7

    def test_missing_is_none(self):
        assert pem._epoch_of({}) is None
        assert pem._epoch_of({"iteration": "seed"}) is None


class TestRedisSource:
    def _client(self):
        import fakeredis
        return fakeredis.FakeRedis(decode_responses=True)

    def test_groups_by_iteration(self):
        c = self._client()
        c.set("alpha_factors:program:a", json.dumps(_program(1.0, 0)))
        c.set("alpha_factors:program:b", json.dumps(_program(2.0, 1)))
        c.set("alpha_factors:program:c", json.dumps(_program(3.0, 1)))
        records = pem.records_from_redis(0, client=c)
        groups = pem.group_records(records)
        assert sorted(groups) == [0, 1]
        assert len(groups[1]) == 2

    def test_invalid_counted_but_flagged(self):
        c = self._client()
        c.set("alpha_factors:program:a", json.dumps(_program(1.0, 2)))
        c.set("alpha_factors:program:b", json.dumps(_program(-10.0, 2, is_valid=0.0)))
        groups = pem.group_records(pem.records_from_redis(0, client=c))
        assert len(groups[2]) == 2
        assert sum(r["valid"] for r in groups[2]) == 1

    def test_string_metrics_coerced(self):
        c = self._client()
        c.set("alpha_factors:program:a", json.dumps(_program(1.5, 3, as_str=True)))
        (rec,) = pem.records_from_redis(0, client=c)
        assert rec["valid"] and rec["fitness"] == pytest.approx(1.5)

    def test_missing_iteration_maps_to_zero(self):
        c = self._client()
        c.set("alpha_factors:program:a", json.dumps(_program(1.0, None)))
        (rec,) = pem.records_from_redis(0, client=c)
        assert rec["epoch"] == 0 and not rec["epoch_explicit"]

    def test_limit(self):
        c = self._client()
        for i in range(10):
            c.set(f"alpha_factors:program:{i}", json.dumps(_program(1.0, i)))
        assert len(pem.records_from_redis(0, client=c, limit=4)) == 4

    def test_broken_json_skipped(self):
        c = self._client()
        c.set("alpha_factors:program:a", "{not json")
        c.set("alpha_factors:program:b", json.dumps(_program(1.0, 1)))
        assert len(pem.records_from_redis(0, client=c)) == 1


class TestArchiveSource:
    def _write(self, root: Path, sid: str, metrics: dict, metadata: dict) -> None:
        d = root / "all_elites" / sid
        d.mkdir(parents=True)
        (d / "metrics.json").write_text(json.dumps(metrics))
        (d / "metadata.json").write_text(json.dumps(metadata))

    def test_groups_from_metadata_iteration(self, tmp_path):
        self._write(tmp_path, "aaaa", {"fitness": 1.0, "is_valid": 1.0}, {"iteration": 0})
        self._write(tmp_path, "bbbb", {"fitness": 2.0, "is_valid": 1.0}, {"iteration": 5})
        groups = pem.group_records(pem.records_from_archive(str(tmp_path)))
        assert sorted(groups) == [0, 5]

    def test_no_iteration_anywhere_raises(self, tmp_path):
        self._write(tmp_path, "aaaa", {"fitness": 1.0, "is_valid": 1.0}, {})
        with pytest.raises(SystemExit, match="redis"):
            pem.records_from_archive(str(tmp_path))


class TestPanelSeries:
    def test_sentinel_excluded_from_mean(self):
        groups = pem.group_records([
            pem._record({"fitness": 1.0, "is_valid": 1.0, "sharpe": 0.5}, {"iteration": 0}),
            pem._record({"fitness": 1.0, "is_valid": 1.0, "sharpe": -10.0}, {"iteration": 0}),
        ])
        bests, means = pem._panel_series(groups, [0], "sharpe", 1.0)
        assert bests == [0.5] and means == [0.5]

    def test_invalid_excluded(self):
        groups = pem.group_records([
            pem._record({"fitness": 1.0, "is_valid": 1.0, "net_pnl": 0.2}, {"iteration": 0}),
            pem._record({"fitness": -10.0, "is_valid": 0.0, "net_pnl": -1.0}, {"iteration": 0}),
        ])
        bests, means = pem._panel_series(groups, [0], "net_pnl", 100.0)
        assert bests == [pytest.approx(20.0)] and means == [pytest.approx(20.0)]

    def test_scale_applied(self):
        groups = pem.group_records([
            pem._record({"fitness": 1.0, "is_valid": 1.0, "mdd": 0.25}, {"iteration": 1}),
        ])
        bests, _ = pem._panel_series(groups, [1], "mdd", 100.0)
        assert bests == [pytest.approx(25.0)]


class TestRender:
    def test_creates_both_pngs(self, tmp_path):
        records = []
        for ep in range(4):
            for j in range(3):
                records.append(pem._record(
                    {"fitness": 0.5 + 0.1 * ep + 0.01 * j, "is_valid": 1.0,
                     "net_pnl": 0.1 * ep, "sharpe": 0.3, "calmar": 0.7,
                     "mdd": 0.2, "tk_ulcer": 0.04, "tk_martin": 1.1,
                     "rank_ic": 0.015, "coverage": 0.85},
                    {"iteration": ep}))
            records.append(pem._record({"fitness": -10.0, "is_valid": 0.0},
                                       {"iteration": ep}))
        pem.render("exp_test", pem.group_records(records), str(tmp_path))
        fit = tmp_path / "fitness_by_epoch.png"
        met = tmp_path / "metrics_by_epoch.png"
        assert fit.stat().st_size > 0
        assert met.stat().st_size > 0

    def test_empty_groups_raise(self, tmp_path):
        with pytest.raises(SystemExit):
            pem.render("exp_test", {}, str(tmp_path))
