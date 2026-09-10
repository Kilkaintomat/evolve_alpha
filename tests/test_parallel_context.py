"""The worker-local path must preserve factor values, isolation and causality checks."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pandas as pd
import pytest

from alpha_pipeline.local_context import (
    _cached_panel, context_reference, execute_candidate, execute_validator, worker_panel,
    LocalContextProgram,
)
from factor_research.leakcheck import compare_prefix_frames
from gigaevo.programs.stages.python_executors.wrapper import run_exec_runner, default_exec_runner_pool


@pytest.fixture
def reference(tmp_path):
    path = tmp_path / 'context.py'
    path.write_text('''import pandas as pd
def build_context():
    dates=pd.date_range('2020-01-01',periods=50,freq='h')
    index=pd.MultiIndex.from_product([dates,['a','b']],names=['begin','secid'])
    return pd.DataFrame({'close':[float(i+1) for i in range(100)]},index=index)
def build_prefix_context():
    return build_context().iloc[:80].copy()
''')
    _cached_panel.cache_clear()
    yield context_reference(path)
    _cached_panel.cache_clear()


def test_mutating_candidate_cannot_change_other_candidates_or_validator(reference):
    original = worker_panel(reference)
    code = "def entrypoint(panel):\n panel['close'] = -5.0\n return panel['close'].unstack('secid')\n"
    result = execute_candidate(code, reference)
    assert (result == -5.0).all().all()
    pd.testing.assert_frame_equal(worker_panel(reference), original)
    validator = "def validate(panel, factor):\n return {'total':float(panel['close'].sum())}\n"
    assert execute_validator(validator, reference, result) == {'total': original['close'].sum()}
    pd.testing.assert_frame_equal(worker_panel(reference), original)


@pytest.mark.parametrize('leaky', [False, True])
def test_values_and_prefix_rejection_match_original_execution(reference, leaky):
    code = ("def entrypoint(panel):\n x=panel['close'].unstack('secid')\n return "
            + ("x / x.mean()\n" if leaky else "x.pct_change(3, fill_method=None)\n"))
    scope = {}
    exec(code, scope)
    full = execute_candidate(code, reference)
    pd.testing.assert_frame_equal(full, scope['entrypoint'](worker_panel(reference)))
    prefix = dict(reference, prefix=True)
    short = execute_candidate(code, prefix)
    pd.testing.assert_frame_equal(short, scope['entrypoint'](worker_panel(prefix)))
    assert bool(compare_prefix_frames(full, short)['ok']) is (not leaky)


def test_cache_rejects_context_source_or_environment_drift(reference, monkeypatch):
    worker_panel(reference)
    monkeypatch.setenv('ALPHA_FITNESS_END', '2099-01-01')
    with pytest.raises(RuntimeError, match='environment'):
        worker_panel(reference)
    monkeypatch.undo()
    Path(reference['path']).write_text('def build_context(): return None\n')
    with pytest.raises(RuntimeError, match='source changed'):
        worker_panel(reference)


def test_real_persistent_executor_reuses_panel_without_mutation_leaks(reference):
    async def run():
        pool = default_exec_runner_pool()
        pool.max_workers = 1
        code = ('from alpha_pipeline.local_context import execute_candidate\n'
                'def run(code,spec): return execute_candidate(code,spec)\n')
        try:
            await run_exec_runner(code=code, function_name='run', args=[
                "def entrypoint(panel):\n panel['close']=0.0\n return panel['close'].unstack('secid')\n",
                reference], timeout=30)
            result, _, _ = await run_exec_runner(code=code, function_name='run', args=[
                "def entrypoint(panel): return panel['close'].unstack('secid')\n",
                reference], timeout=30)
            pd.testing.assert_frame_equal(result, worker_panel(reference)['close'].unstack('secid'))
        finally:
            await pool.shutdown()
            default_exec_runner_pool.cache_clear()
    asyncio.run(run())


def test_cache_rejects_changed_data_fingerprint(reference, tmp_path):
    dependency = tmp_path / 'train.parquet'
    dependency.write_bytes(b'first')
    stat = dependency.stat()
    reference['dependencies'] = [{'path': str(dependency), 'size': stat.st_size,
                                  'mtime_ns': stat.st_mtime_ns}]
    worker_panel(reference)
    dependency.write_bytes(b'changed file')
    with pytest.raises(RuntimeError, match='Frozen context data'):
        worker_panel(reference)


def test_factor_timeout_kills_stuck_worker_and_next_candidate_still_runs(reference):
    from gigaevo.programs.program import Program
    from gigaevo.programs.core_types import StageState
    from gigaevo.programs.stages.common import Box

    async def run():
        pool = default_exec_runner_pool()
        pool.max_workers = 1
        try:
            stage = LocalContextProgram(timeout=30, execution_timeout=1)
            stage.attach_inputs({'context': Box(data=reference)})
            stuck = await stage.execute(Program(code='def entrypoint(panel):\n while True: pass\n'))
            assert stuck.status == StageState.FAILED
            good = LocalContextProgram(timeout=30, execution_timeout=10)
            good.attach_inputs({'context': Box(data=reference)})
            result = await good.execute(Program(code="def entrypoint(panel): return panel['close'].unstack('secid')\n"))
            assert result.status == StageState.COMPLETED
            pd.testing.assert_frame_equal(result.output.data, worker_panel(reference)['close'].unstack('secid'))
        finally:
            await pool.shutdown()
            default_exec_runner_pool.cache_clear()
    asyncio.run(run())
