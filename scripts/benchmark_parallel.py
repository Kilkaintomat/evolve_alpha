"""Fixed TRAIN-only executor benchmark, with the same full/prefix/validator stages."""
from __future__ import annotations

import argparse
import asyncio
import cProfile
import hashlib
import json
import os
from pathlib import Path
import pstats
import time

from loguru import logger
import pandas as pd
import psutil

from gigaevo.programs.program import Program
from gigaevo.programs.core_types import StageState
from gigaevo.programs.stages.python_executors.execution import (
    CallFileFunction, CallProgramFunction, CallValidatorFunction,
)
from gigaevo.programs.stages.python_executors.wrapper import default_exec_runner_pool
from alpha_pipeline.prefix_stage import PrefixConsistencyStage
from alpha_pipeline.local_context import (
    ContextReferenceStage, LocalContextProgram, LocalContextValidator, context_reference,
)

ROOT = Path(__file__).resolve().parents[1]
# Real, fixed pool members, repeated without stage caching to exercise two waves
# at 40 concurrent candidates. This measures evaluation/transport, excluding LLM.
CASES = ['seed_a158_sump20', 'seed_a158_roc10', 'seed_a158_ma20', 'seed_a158_vstd60',
         'seed_a158_imax10', 'seed_a191_071', 'seed_a191_040', 'seed_a191_110']


async def main(args):
    logger.remove()
    logger.add(lambda message: print(message, end='', flush=True), level='WARNING')
    directory = (ROOT / args.contract).resolve()
    pool = default_exec_runner_pool()
    pool.max_workers = args.workers
    sem = asyncio.Semaphore(args.dags)
    out = ROOT / 'reports/parallel'
    out.mkdir(exist_ok=True, parents=True)
    options = {'timeout': 600, 'max_memory_mb': 32768, 'max_output_size': 1024**3}
    references = [context_reference(directory / 'context.py', prefix) for prefix in [False, True]]
    samples = []
    sampling = True

    async def monitor():
        while sampling:
            parent = psutil.Process()
            group = [parent] + parent.children(recursive=True)
            rss = 0
            for p in group:
                try:
                    rss += p.memory_info().rss
                except psutil.NoSuchProcess:
                    pass
            samples.append({'seconds': time.perf_counter()-start, 'rss_gb': rss/1024**3,
                            'processes': len(group)})
            await asyncio.sleep(1)

    async def execute(stage, program, **inputs):
        if inputs:
            stage.attach_inputs(inputs)
        result = await stage.execute(program)
        if result.status != StageState.COMPLETED:
            raise RuntimeError(str(result.error))
        return result.output

    async def one(i):
        name = CASES[i % len(CASES)]
        code = (ROOT / 'src/seed_pools/alpha_448_hourly' / (name+'.py')).read_text()
        program = Program(code=code)
        async with sem:
            t0 = time.perf_counter()
            async def branch(prefix):
                if args.mode == 'baseline':
                    context_stage = CallFileFunction(path=directory/'context.py',
                        function_name='build_prefix_context' if prefix else 'build_context', **options)
                    call = CallProgramFunction(function_name='entrypoint',
                        python_path=[directory, directory.parent], **options)
                else:
                    context_stage = ContextReferenceStage(reference=references[int(prefix)], timeout=600)
                    call = LocalContextProgram(python_path=[directory, directory.parent],
                        **dict(options, max_memory_mb=args.factor_memory_mb))
                context = await execute(context_stage, program)
                factor = await execute(call, program, context=context)
                if prefix:
                    return factor
                cls = CallValidatorFunction if args.mode == 'baseline' else LocalContextValidator
                validator = cls(path=directory/'validate.py', **options)
                result = await execute(validator, program, context=context, payload=factor)
                return factor, result
            try:
                branches = await asyncio.gather(branch(False), branch(True), return_exceptions=True)
                for value in branches:
                    if isinstance(value, BaseException):
                        raise value
                (full, result), prefix = branches
                consistency = await execute(PrefixConsistencyStage(timeout=600), program,
                                            full=full, prefix=prefix)
                metrics, _ = result.data
                metrics.update(consistency.data)
                frame = full.data
                digest = hashlib.sha256(pd.util.hash_pandas_object(frame, index=True).values.tobytes()
                                        + str(frame.columns.tolist()).encode()).hexdigest()
                row = {'case': name, 'metrics': metrics, 'factor_sha256': digest}
            except Exception as exc:
                row = {'case': name, 'error': str(exc)}
            row.update(index=i, seconds=time.perf_counter()-t0)
            print(json.dumps({'finished': i, 'case': name, 'seconds': row['seconds'],
                              'error': row.get('error')}) ,flush=True)
            return row

    start = time.perf_counter()
    cpu_before = os.times()
    watcher = asyncio.create_task(monitor())
    try:
        rows = await asyncio.gather(*(one(i) for i in range(args.cases)))
    finally:
        sampling = False
        await watcher
        await pool.shutdown()
    seconds = time.perf_counter()-start
    cpu_after = os.times()
    main_cpu = cpu_after.user + cpu_after.system - cpu_before.user - cpu_before.system
    worker_cpu = cpu_after.children_user + cpu_after.children_system \
        - cpu_before.children_user - cpu_before.children_system
    result = {'mode': args.mode, 'dags': args.dags, 'workers': args.workers,
              'profiled': args.profile, 'factor_memory_mb': args.factor_memory_mb,
              'cpu_affinity': sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None,
              'cases': args.cases, 'seconds': seconds, 'cases_per_hour': len(rows)*3600/seconds,
              'parent_cpu_seconds': main_cpu, 'worker_cpu_seconds': worker_cpu,
              'mean_cpu_cores': (main_cpu+worker_cpu)/seconds,
              'sampled_peak_rss_gb': max((s['rss_gb'] for s in samples), default=0),
              'llm_used': False, 'data_partition': 'train', 'results': rows, 'samples': samples}
    (out/(args.label+'.json')).write_text(json.dumps(result, indent=2))
    print('BENCHMARK_DONE',json.dumps({k:v for k,v in result.items() if k not in ['results','samples']}),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['baseline', 'local'], required=True)
    parser.add_argument('--dags', type=int, required=True)
    parser.add_argument('--workers', type=int, required=True)
    parser.add_argument('--cases', type=int, default=80)
    parser.add_argument('--contract', default='.runtime/benchmark_contract')
    parser.add_argument('--label', required=True)
    parser.add_argument('--profile', action='store_true')
    parser.add_argument('--factor-memory-mb', type=int, default=32768)
    args = parser.parse_args()
    profile = cProfile.Profile()
    if args.profile:
        profile.enable()
    try:
        asyncio.run(main(args))
    finally:
        if args.profile:
            profile.disable()
            with (ROOT/'reports/parallel'/(args.label+'_profile.txt')).open('w') as stream:
                pstats.Stats(profile, stream=stream).sort_stats('tottime').print_stats(50)
