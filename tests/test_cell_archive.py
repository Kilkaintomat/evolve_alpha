import asyncio
import base64
import json
from pathlib import Path
import subprocess

import fakeredis.aioredis
import numpy as np
import pandas as pd
import pytest

from alpha_runtime import cell_archive as ca
from gigaevo.database.redis_program_storage import RedisProgramStorage, RedisProgramStorageConfig
from gigaevo.programs.program import Program

ROOT = Path(__file__).resolve().parents[1]


def signature(values, coordinates="train"):
    return {"coordinates": coordinates, "values": base64.b64encode(np.asarray(values, dtype="<f4").tobytes()).decode()}


def candidate(score, seed=0, values=None):
    return Program(code="def entrypoint(panel): return panel", metrics={"fitness": score, "is_valid": 1},
                   metadata={ca.SIGNATURE_KEY: signature(np.random.default_rng(seed).normal(size=512) if values is None else values)})


def better(a, b):
    return a.metrics["fitness"] > b.metrics["fitness"]


def test_diverse_weaker_candidate_enters_free_slot_and_quality_wins_when_full():
    a, b, c = candidate(3), candidate(1, 1), candidate(2, 2)
    pool = ca.select_members([a], b, 2, .95, better)
    assert pool == [a, b]
    assert ca.select_members(pool, c, 2, .95, better) == [a, c]
    assert ca.select_members(pool, candidate(0, 3), 2, .95, better) == pool
    # A clone competes with its similar member, not with unrelated weaker members.
    clone = candidate(2, 0)
    assert ca.select_members(pool, clone, 2, .95, better) == pool
    clone.metrics["fitness"] = 4
    assert ca.select_members(pool, clone, 2, .95, better) == [clone, b]
    assert ca.select_members(pool, candidate(3, 0), 2, .95, better) == pool


def test_similarity_ignores_scale_sign_and_uses_only_aligned_observations():
    x = np.random.default_rng(1).normal(size=512)
    for y in (x, x * 15 + 2, -x):
        assert not ca.distinct(signature(x), signature(y), .95)
        assert not ca.distinct(signature(x), signature(y), 1.)
    assert ca.distinct(signature(x), candidate(0).metadata[ca.SIGNATURE_KEY], .95)
    missing = x.copy(); missing[:460] = np.nan
    assert not ca.distinct(signature(x), signature(missing), .95)
    assert not ca.distinct(signature(x), signature(x, "other_grid"), .95)
    assert not ca.distinct(signature(x), signature(np.ones(512)), .95)
    assert ca.select_members([], candidate(10, values=missing), 3, .95, better) == []
    invalid = candidate(10); invalid.metrics["is_valid"] = 0
    assert ca.select_members([], invalid, 3, .95, better) == []


def test_template_is_train_only_calendar_aware_and_output_alignment_is_stable(monkeypatch):
    from alpha_factors import context
    from foundation import splits, universe
    dates = pd.date_range("2020-01-01", periods=120)
    names = list("ABCDEFGH")
    index = pd.MultiIndex.from_product([dates, names], names=["begin", "secid"])
    panel = pd.DataFrame({"ret": 0.}, index=index)
    monkeypatch.setattr(context, "build_context", lambda: panel)
    monkeypatch.setattr(universe, "liquid_mask", lambda p: p.ret.unstack().notna())
    monkeypatch.setattr(splits, "SIM_START", dates[10])
    monkeypatch.setattr(splits, "TRAIN_END", dates[90])
    monkeypatch.setenv("ALPHA_SUNDAY_METRICS", "false")
    ca._template.cache_clear()
    try:
        frame = pd.DataFrame(np.random.default_rng(5).normal(size=(120, 8)), index=dates, columns=names)
        first = ca.signal_signature(frame)
        mask, *_ = ca._template()
        assert mask.index.min() >= dates[10] and mask.index.max() <= dates[90]
        assert not (mask.index.dayofweek == 6).any()
        assert first == ca.signal_signature(frame.iloc[::-1, ::-1])
        frame.iloc[:40, 3:] = np.nan
        assert not ca.distinct(ca.signal_signature(frame), ca.signal_signature(-frame), .9999)
        first = ca.signal_signature(frame)
        frame.loc[dates[91]:] = 999
        assert first == ca.signal_signature(frame)
    finally:
        ca._template.cache_clear()


def test_pool_routing_parent_selection_redis_reload_and_removal(monkeypatch):
    from gigaevo.config.helpers import build_behavior_space
    from gigaevo.evolution.strategies.island import IslandConfig
    from gigaevo.evolution.strategies.selectors import SumArchiveSelector
    from gigaevo.evolution.strategies.elite_selectors import WeightedEliteSelector
    from gigaevo.evolution.strategies.removers import FitnessArchiveRemover
    from gigaevo.evolution.strategies.migrant_selectors import TopFitnessMigrantSelector
    from foundation.behavior_axes import AXES
    monkeypatch.setenv("ALPHA_CELL_CAPACITY", "3")
    monkeypatch.setenv("ALPHA_CELL_MAX_CORR", ".95")
    cfg = IslandConfig(island_id="test", max_size=3,
                      behavior_space=build_behavior_space(list(AXES), [(0, 1)] * 3, [1] * 3, ["linear"] * 3),
                      archive_selector=SumArchiveSelector(fitness_keys=["fitness"], fitness_key_higher_is_better=[True]),
                      elite_selector=WeightedEliteSelector(fitness_key="fitness", fitness_key_higher_is_better=True),
                      archive_remover=FitnessArchiveRemover(fitness_key="fitness", fitness_key_higher_is_better=True),
                      migrant_selector=TopFitnessMigrantSelector(fitness_key="fitness", fitness_key_higher_is_better=True))
    async def run():
        redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
        storage = RedisProgramStorage(RedisProgramStorageConfig())
        async def execute(operation, callback):
            return await callback(redis)
        monkeypatch.setattr(storage._conn, "execute", execute)
        strategy = ca.DiverseMapElites(island_configs=[cfg], program_storage=storage, enable_migration=False)
        pool = [candidate(i, i) for i in range(10)]
        for p in pool:
            p.metrics.update(dict.fromkeys(AXES, .5))
            await storage.add(p)
        # Route a worse candidate into a free slot; the core's best-only gate would reject it.
        assert await strategy.add(pool[9])
        assert await strategy.add(pool[0])
        await asyncio.gather(*(strategy.add(p) for p in pool[1:9]))
        expected = {p.id for p in pool[7:]}
        assert {p.id for p in await strategy.select_elites(10)} == expected
        restored = ca.DiverseMapElites(island_configs=[cfg], program_storage=storage, enable_migration=False)
        archive = restored.islands["test"].archive_storage
        assert set(await archive.get_all_elites()) == expected
        assert (await archive.get_elite((0, 0, 0))).id == pool[9].id
        assert all(ca.SIGNATURE_KEY in p.metadata for p in await restored.select_elites(10))
        reverse = await redis.hgetall("island_test:archive:reverse")
        mapping = await redis.hgetall("island_test:archive")
        assert reverse == {pid: field for field, pid in mapping.items()}
        assert await archive.remove_elite_by_id(pool[9].id)
        assert (await archive.get_elite((0, 0, 0))).id == pool[8].id
        assert await archive.add_elite((0, 0, 0), pool[6], better)
        assert len(await archive.get_members((0, 0, 0))) == 3
        assert await archive.remove_elite((0, 0, 0))
        assert await archive.size() == 0 and await redis.hlen("island_test:archive:reverse") == 0
        await redis.aclose()
    asyncio.run(run())


def test_prefix_stage_attaches_signature_and_keeps_default_work_unchanged(monkeypatch):
    from alpha_pipeline.prefix_stage import PrefixConsistencyStage
    from gigaevo.programs.stages.common import Box
    expected = candidate(0).metadata[ca.SIGNATURE_KEY]
    calls = []
    monkeypatch.setattr(ca, "signal_signature", lambda full: calls.append(full) or expected)
    full = pd.DataFrame({"A": np.arange(100.)}, index=pd.bdate_range("2020-01-01", periods=100))
    for capacity, prefix, attached in ((1, full.iloc[:80], False), (3, full.iloc[:80], True), (3, full.iloc[:80] + 1, False)):
        monkeypatch.setenv("ALPHA_CELL_CAPACITY", str(capacity))
        stage = PrefixConsistencyStage(timeout=5)
        stage.attach_inputs({"full": Box(data=full), "prefix": Box(data=prefix)})
        p = Program(code="def entrypoint(panel): return panel")
        asyncio.run(stage.compute(p))
        saved = Program.from_dict(p.to_dict())
        assert (ca.SIGNATURE_KEY in saved.metadata) == attached
    assert len(calls) == 1


@pytest.mark.parametrize("key,value", [("cell_capacity", 0), ("cell_capacity", 33), ("cell_capacity", True), ("cell_max_corr", 0), ("cell_max_corr", 1.1), ("cell_max_corr", float("nan"))])
def test_bad_settings_rejected(key, value):
    import run_config
    with pytest.raises(SystemExit):
        run_config.render({"evolution": {key: value}})


def test_cli_overrides_yaml_and_wires_capacity_into_archive_limit():
    args = ["bash", "scripts/run_alpha.sh", "--config", "configs/demo.yaml",
            "--panel-dir", "data/panel_iss_last", "--name", "100006", "--dry-run"]
    run = subprocess.run(args + ["--cell-capacity", "3", "--cell-max-corr", "0.8", "--archive-grid", "2,3,4"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "cell_capacity=3 cell_max_corr=0.8" in run.stdout
    assert "island_max_size=72" in run.stdout and "alpha_runtime.cell_archive.DiverseMapElites" in run.stdout
    assert "--cell-capacity 3 --cell-max-corr 0.8" in run.stdout
    default = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert default.returncode == 0 and "DiverseMapElites" not in default.stdout
    assert "island_max_size=480" in default.stdout
    overflow = subprocess.run(args + ["--cell-capacity", "32", "--archive-grid", "100,100,1"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert overflow.returncode != 0 and "100000" in overflow.stderr
    assert "redis :" not in overflow.stdout


def test_resume_rejects_pool_policy_change_and_accepts_legacy_single_cell(monkeypatch, tmp_path):
    import check_resume
    import panel_fingerprint
    import foundation.panel_contract
    stamp = {"panel": {"digest": "x", "unit_contract": {}}, "evaluation_contract": {}}
    monkeypatch.setattr(panel_fingerprint, "run_stamp", lambda *a: stamp)
    monkeypatch.setattr(foundation.panel_contract, "verify_certificate", lambda *a, **k: {})
    monkeypatch.setenv("ALPHA_RANDOM_SEED", "42")
    meta = tmp_path / "run_meta.json"
    meta.write_text(json.dumps({**stamp, "random_seed": 42}))
    monkeypatch.setenv("ALPHA_CELL_CAPACITY", "1")
    check_resume.check(meta, tmp_path, "examples")
    monkeypatch.setenv("ALPHA_CELL_CAPACITY", "3")
    with pytest.raises(ValueError, match="cell capacity"):
        check_resume.check(meta, tmp_path, "examples")
    meta.write_text(json.dumps({**stamp, "random_seed": 42, "cell_archive": ca.policy()}))
    check_resume.check(meta, tmp_path, "examples")
    monkeypatch.setenv("ALPHA_CELL_MAX_CORR", ".8")
    with pytest.raises(ValueError, match="similarity threshold"):
        check_resume.check(meta, tmp_path, "examples")
