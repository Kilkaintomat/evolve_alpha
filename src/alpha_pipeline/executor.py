"""Bounded single-attempt execution using the frozen core worker protocol."""
from __future__ import annotations

import asyncio
from functools import lru_cache
import os
from pathlib import Path

import cloudpickle

from gigaevo.programs.stages.python_executors.wrapper import (
    ExecRunnerError, _find_runner_script, _run_via_worker, default_exec_runner_pool,
)


@lru_cache(maxsize=4)
def _slots(pool):
    # A released slot re-enters get_worker, which can replace a killed worker.
    # Waiting directly on the core queue can otherwise strand waiters after a kill.
    return asyncio.BoundedSemaphore(pool.max_workers)


async def run_once(*, code, function_name, args=(), kwargs=None, python_path=(),
                   env_updates=None, timeout=240, max_memory_mb=None,
                   max_output_size=None, pool=None):
    """Start the execution timeout after acquiring a worker; never rerun a timeout."""
    pool = pool or default_exec_runner_pool()
    env = os.environ.copy()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    env.setdefault('PYTHONUNBUFFERED', '1')
    paths = [str(Path(p)) for p in python_path]
    if paths:
        env['PYTHONPATH'] = os.pathsep.join(paths + [env.get('PYTHONPATH', '')])
    payload = cloudpickle.dumps({
        'code': code, 'function_name': function_name, 'args': list(args),
        'kwargs': dict(kwargs or {}), 'python_path': paths,
        'env': dict(env_updates or {}),
    })
    async with _slots(pool):
        worker = await pool.get_worker(str(_find_runner_script()), env, None)
        try:
            result = await _run_via_worker(
                worker, payload, timeout=timeout, max_memory_mb=max_memory_mb,
                max_output_size=max_output_size,
            )
        except ExecRunnerError:
            # The worker protocol transports ordinary Python exceptions without
            # terminating the worker; preserve stderr and keep healthy workers.
            await pool.return_worker(worker)
            raise
        except BaseException:
            await pool.discard_worker(worker)
            raise
        else:
            await pool.return_worker(worker)
            return result
