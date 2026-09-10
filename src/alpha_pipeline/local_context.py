"""Draft executor path: keep immutable panels inside workers, send small references."""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from gigaevo.programs.program import Program
from gigaevo.programs.core_types import VoidInput, ProgramStageResult, StageError
from gigaevo.programs.stages.base import Stage
from gigaevo.programs.stages.common import Box
from gigaevo.programs.stages.python_executors.execution import (
    CallProgramFunction, CallValidatorFunction, MissingContextInputError,
)
from gigaevo.programs.stages.python_executors.wrapper import ExecRunnerError
from alpha_pipeline.executor import run_once

_ENV_KEYS = (
    'ALPHA_FITNESS_PARTITION', 'ALPHA_FITNESS_END', 'ALPHA_PANEL_DIR',
    'ALPHA_EVAL_RESAMPLE', 'ALPHA_ROBUST_PROTOCOL', 'ALPHA_ROBUST_PHASE',
    'ALPHA_ROBUST_MANIFEST', 'ALPHA_PREFIX_CUT_FRAC',
)


def context_reference(path: Path, prefix: bool = False) -> dict:
    path = path.resolve()
    dependencies = []
    panel_dir = os.environ.get('ALPHA_PANEL_DIR')
    manifest = os.environ.get('ALPHA_ROBUST_MANIFEST')
    candidates = [Path(manifest)] if manifest else []
    partition = os.environ.get('ALPHA_FITNESS_PARTITION', 'train')
    if panel_dir:
        parts = {'train_val': ['train', 'val'], 'train_val_test': ['train', 'val', 'test']}
        candidates += [Path(panel_dir) / (p+'.parquet') for p in parts.get(partition, [partition])]
    for candidate in candidates:
        if candidate.exists():
            stat = candidate.stat()
            dependencies.append({'path': str(candidate.absolute()), 'size': stat.st_size,
                                 'mtime_ns': stat.st_mtime_ns})
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'prefix': prefix, 'environment': {key: os.environ.get(key) for key in _ENV_KEYS},
            'dependencies': dependencies}


@lru_cache(maxsize=2)
def _cached_panel(key: str):
    # Only invoked in executor processes. Candidate code receives a deep copy.
    spec = json.loads(key)
    scope = {'__name__': 'parallel_context'}
    exec(compile(Path(spec['path']).read_text(), spec['path'], 'exec'), scope)
    function = 'build_prefix_context' if spec['prefix'] else 'build_context'
    return scope[function]()


def worker_panel(spec: dict):
    path = Path(spec['path'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != spec['sha256']:
        raise RuntimeError('Context source changed after the run was configured')
    if any(os.environ.get(k) != v for k, v in spec['environment'].items()):
        raise RuntimeError('Context environment differs from the configured reference')
    for dependency in spec.get('dependencies', []):
        stat = Path(dependency['path']).stat()
        if stat.st_size != dependency['size'] or stat.st_mtime_ns != dependency['mtime_ns']:
            raise RuntimeError('Frozen context data or manifest changed during the run')
    # Preserve the original isolation: entrypoint mutation cannot alter validator
    # input, another candidate, or the cache. Data files remain read-only.
    return _cached_panel(json.dumps(spec, sort_keys=True)).copy(deep=True)


def execute_candidate(code: str, spec: dict):
    scope = {'__name__': 'parallel_candidate'}
    exec(compile(code, 'user_code.py', 'exec'), scope)
    return scope['entrypoint'](worker_panel(spec))


def execute_validator(code: str, spec: dict, factor: Any):
    scope = {'__name__': 'parallel_validator'}
    exec(compile(code, 'validate.py', 'exec'), scope)
    return scope['validate'](worker_panel(spec), factor)


class ContextReferenceStage(Stage):
    InputsModel = VoidInput
    OutputModel = Box[Any]

    def __init__(self, *, reference: dict, **kwargs):
        super().__init__(**kwargs)
        self.reference = reference

    async def compute(self, program: Program):
        return self.OutputModel(data=self.reference)


class LocalContextProgram(CallProgramFunction):
    def __init__(self, **kwargs):
        # Pool waiting uses the outer stage timeout; the shorter execution budget
        # starts only after run_exec_runner has obtained a worker.
        self.execution_timeout = int(kwargs.pop('execution_timeout',
                                    os.environ.get('ALPHA_FACTOR_TIMEOUT_SECONDS', '240')))
        if self.execution_timeout <= 0:
            raise ValueError('Factor execution timeout must be positive')
        kwargs['function_name'] = 'run_local'
        super().__init__(**kwargs)

    def _code_str(self, program: Program) -> str:
        return ('from alpha_pipeline.local_context import execute_candidate\n'
                'def run_local(code, spec):\n'
                '    return execute_candidate(code, spec)\n')

    def _build_call(self, program: Program):
        if self.params.context is None:
            raise MissingContextInputError('Local context reference is missing')
        return [program.code, self.params.context.data], {}

    async def compute(self, program: Program):
        args, kwargs = self._build_call(program)
        try:
            value, _, _ = await run_once(
                code=self._code_str(program), function_name=self.function_name,
                args=args, kwargs=kwargs, python_path=self.python_path,
                env_updates={'GIGAEVO_PROGRAM_ID': program.id,
                             'GIGAEVO_PROGRAM_ID_SHORT': program.id[:8],
                             'GIGAEVO_PROGRAM_CODE': program.code or ''},
                timeout=self.execution_timeout, max_memory_mb=self.max_memory_mb,
                max_output_size=self.max_output_size,
            )
        except ExecRunnerError as exc:
            category = 'SubprocessError'
            if 'MemoryError' in exc.stderr or 'Cannot allocate memory' in exc.stderr:
                category = 'MemoryLimitExceeded'
            elif exc.returncode < 0:
                category = 'WorkerTerminated'
            return ProgramStageResult.failure(error=StageError(
                type=category, message=str(exc), stage=type(self).__name__,
                traceback=exc.stderr,
            ))
        return self.OutputModel(data=self.parse_output(value))


class LocalContextValidator(CallValidatorFunction):
    def __init__(self, **kwargs):
        kwargs['function_name'] = 'run_local'
        super().__init__(**kwargs)

    def _code_str(self, program: Program) -> str:
        return ('from alpha_pipeline.local_context import execute_validator\n'
                'def run_local(code, spec, factor):\n'
                '    return execute_validator(code, spec, factor)\n')

    def _build_call(self, program: Program):
        if self.params.context is None:
            raise MissingContextInputError('Local validator context reference is missing')
        return [self._validator_code, self.params.context.data, self.params.payload.data], {}

    async def compute(self, program: Program):
        # Share the slot gate with formula calls so all waiters recover when a
        # worker is killed. Validation still has its original stage time budget.
        self.execution_timeout = self.timeout
        return await LocalContextProgram.compute(self, program)
