"""Single-attempt timeout, concurrent recovery and actionable worker diagnostics."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from alpha_pipeline.executor import run_once
from alpha_pipeline.local_context import LocalContextProgram, context_reference
from gigaevo.programs.core_types import StageState
from gigaevo.programs.program import Program
from gigaevo.programs.stages.common import Box
from gigaevo.programs.stages.python_executors.wrapper import default_exec_runner_pool


def test_timeout_does_not_execute_candidate_twice_and_queued_work_recovers(tmp_path):
    marker = tmp_path / 'attempts'
    code = f"def run():\n with open({str(marker)!r}, 'a') as f: f.write('attempt\\n')\n while True: pass\n"

    async def exercise():
        pool = default_exec_runner_pool()
        pool.max_workers = 1
        try:
            results = await asyncio.wait_for(asyncio.gather(
                run_once(code=code, function_name='run', timeout=1),
                run_once(code='def run(): return 42', function_name='run', timeout=10),
                return_exceptions=True,
            ), timeout=20)
            assert isinstance(results[0], TimeoutError)
            assert results[1][0] == 42
            assert marker.read_text().splitlines() == ['attempt']
        finally:
            await pool.shutdown()
            default_exec_runner_pool.cache_clear()

    asyncio.run(exercise())


def test_stage_preserves_original_python_error_and_reuses_worker(tmp_path):
    context = tmp_path / 'context.py'
    context.write_text('import pandas as pd\ndef build_context(): return pd.DataFrame()\n')
    reference = context_reference(context)

    async def exercise():
        pool = default_exec_runner_pool()
        pool.max_workers = 1
        try:
            stage = LocalContextProgram(timeout=30, execution_timeout=10)
            stage.attach_inputs({'context': Box(data=reference)})
            failed = await stage.execute(Program(code='def entrypoint(panel): return UNKNOWN_OPERATOR(panel)'))
            assert failed.status == StageState.FAILED
            assert failed.error.type == 'SubprocessError'
            assert 'NameError' in failed.error.traceback
            assert 'UNKNOWN_OPERATOR' in failed.error.traceback
            stage = LocalContextProgram(timeout=30, execution_timeout=10)
            stage.attach_inputs({'context': Box(data=reference)})
            good = await stage.execute(Program(code='def entrypoint(panel): return 17'))
            assert good.status == StageState.COMPLETED
            assert good.output.data == 17
        finally:
            await pool.shutdown()
            default_exec_runner_pool.cache_clear()

    asyncio.run(exercise())
