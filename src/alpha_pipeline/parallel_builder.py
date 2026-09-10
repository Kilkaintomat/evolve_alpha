"""Optional domain pipeline; core-v1 and factor/validation formulas stay unchanged."""
from __future__ import annotations

import os

from gigaevo.entrypoint.constants import DEFAULT_SIMPLE_STAGE_TIMEOUT, MAX_MEMORY_MB, MAX_OUTPUT_SIZE
from gigaevo.programs.stages.python_executors.wrapper import default_exec_runner_pool

from alpha_pipeline.builder import PrefixReplayPipelineBuilder
from alpha_pipeline.local_context import (
    ContextReferenceStage, LocalContextProgram, LocalContextValidator, context_reference,
)


class ParallelContextPipelineBuilder(PrefixReplayPipelineBuilder):
    def __init__(self, ctx, *, dag_timeout=3600.0):
        super().__init__(ctx, dag_timeout=dag_timeout)
        workers = int(os.environ.get('ALPHA_EXECUTOR_WORKERS', '40'))
        if not 1 <= workers <= 80:
            raise ValueError('ALPHA_EXECUTOR_WORKERS must be in [1, 80]')
        # Use the existing pool object so normal core shutdown still owns every
        # worker. Configure before any DAG starts, without editing frozen core.
        pool = default_exec_runner_pool()
        if pool._count:
            raise RuntimeError('Configure executor capacity before starting workers')
        pool.max_workers = workers
        directory = ctx.problem_ctx.problem_dir.resolve()
        options = {'timeout': DEFAULT_SIMPLE_STAGE_TIMEOUT,
                   'max_memory_mb': MAX_MEMORY_MB, 'max_output_size': MAX_OUTPUT_SIZE}
        program_options = dict(options, max_memory_mb=int(os.environ.get('ALPHA_FACTOR_MEMORY_MB', '8192')))
        if not 512 <= program_options['max_memory_mb'] <= MAX_MEMORY_MB:
            raise ValueError('Factor memory limit must be between 512 and 32768 MiB')
        for prefix, stage_name, call_name in (
            (False, 'AddContext', 'CallProgramFunction'),
            (True, 'AddPrefixContext', 'CallProgramFunctionPrefix'),
        ):
            reference = context_reference(directory / 'context.py', prefix)
            self.replace_stage(stage_name, lambda ref=reference: ContextReferenceStage(
                reference=ref, timeout=DEFAULT_SIMPLE_STAGE_TIMEOUT))
            self.replace_stage(call_name, lambda: LocalContextProgram(
                python_path=[directory, directory.parent], **program_options))
        self.replace_stage('CallValidatorFunction', lambda: LocalContextValidator(
            path=directory / 'validate.py', **options))
