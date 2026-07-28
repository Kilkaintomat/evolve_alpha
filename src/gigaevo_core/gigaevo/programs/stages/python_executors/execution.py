from __future__ import annotations

from collections.abc import Sequence
import os
from pathlib import Path
import sys
from typing import Any, Generic, TypeVar, cast

from loguru import logger

from gigaevo.exceptions import ValidationError
from gigaevo.programs.core_types import (
    ProgramStageResult,
    StageError,
    StageIO,
    VoidInput,
)
from gigaevo.programs.program import Program
from gigaevo.programs.stages.base import Stage
from gigaevo.programs.stages.common import AnyContainer, Box
from gigaevo.programs.stages.python_executors.wrapper import (
    ExecRunnerError,
    run_exec_runner,
)
from gigaevo.programs.stages.stage_registry import StageRegistry
from gigaevo.programs.utils import dedent_code

T = TypeVar("T")

_ALPHA_PAIRS_PARIS_FULL_WF = "paris_full_wf"


class MissingContextInputError(ValidationError):
    """A context input wired in the DAG arrived as None."""


def _alpha_pairs_eval_env() -> dict[str, str]:
    """Return subprocess env vars for the alpha_pairs evaluation contour.

    Only `paris_full_wf` is supported (academic/freeze mode was removed
    2026-05-21). Any other ALPHA_PAIRS_EVAL_MODE value is silently
    normalized to `paris_full_wf`.

    The candidate subprocess is restricted to the `train_val` partition;
    the `test` partition (2025-02-12 to 2026-02-11) is architecturally
    inaccessible. To evaluate the final-holdout test of a champion, use
    scripts/test_eval_db.py or evaluate_strategy_windows.py, which set
    ALPHA_PAIRS_PARTITION=test explicitly outside the evolution loop.
    """
    _ = os.environ.get("ALPHA_PAIRS_EVAL_MODE", _ALPHA_PAIRS_PARIS_FULL_WF)
    return {
        "ALPHA_PAIRS_EVAL_MODE": _ALPHA_PAIRS_PARIS_FULL_WF,
        "ALPHA_PAIRS_PARTITION": "train_val",
    }


class PythonCodeExecutor(Stage, Generic[T]):
    """
    Execute a user function from dynamic code in an isolated subprocess.

    The subprocess has resource limits applied for safety:
    - Memory limits (via resource.RLIMIT_AS) prevent RAM exhaustion
    - Timeout limits prevent infinite loops
    - Output size limits prevent excessive data generation

    The output is a Box[T] containing the result of the function call.

    Args:
        function_name: Name of the function to call in the user code
        python_path: Additional paths to add to sys.path
        max_output_size: Maximum size of output in bytes (default: 64MB)
        max_memory_mb: Maximum memory in MB (default: None = unlimited)
        timeout: Maximum execution time in seconds (inherited from Stage)

    Subclasses must implement `_build_call(self, program) -> (args, kwargs)`.
    """

    InputsModel: type[StageIO] = VoidInput
    OutputModel = Box[T]  # type: ignore[valid-type]  # bound TypeVar used as generic alias in base class

    def __init__(
        self,
        *,
        function_name: str = "run_code",
        python_path: list[Path] | None = None,
        max_output_size: int = 64 * 1024 * 1024,
        max_memory_mb: int | None = None,
        **kwargs: Any,
    ):
        super().__init__(**kwargs)
        self.function_name = function_name
        self.python_path = python_path or []
        self.max_output_size = int(max_output_size)
        self.max_memory_mb = int(max_memory_mb) if max_memory_mb is not None else None

    def _code_str(self, program: Program) -> str:
        return program.code

    def _build_call(self, program: Program) -> tuple[Sequence[Any], dict[str, Any]]:
        return (), {}

    def parse_output(self, x: Any) -> T:
        """Parse raw subprocess return value; override in subclasses."""
        return cast(T, x)

    def _alpha_pairs_preexec_error(self, code_str: str) -> StageError | None:
        """Run the alpha_pairs_final contract guard before executing candidate code.

        The problem-level validate.py guard still runs after entrypoint(), but
        for alpha_pairs_final we also fail fast here so non-contract code never
        gets a chance to run and produce a payload.
        """
        if self.__class__.__name__ != "CallProgramFunction":
            return None
        if os.environ.get("ALPHA_PAIRS_PREEXEC_GUARD", "1").strip().lower() in {
            "0", "false", "no", "off",
        }:
            return None
        if not any(path.name == "alpha_pairs_final" for path in self.python_path):
            return None

        inserted: list[str] = []
        for path in self.python_path:
            for candidate in (path, path.parent):
                s = str(candidate)
                if s not in sys.path:
                    sys.path.insert(0, s)
                    inserted.append(s)
        try:
            from foundation.ast_guard import AstViolation, validate_strategy_code

            validate_strategy_code(code_str, require_cost_aware_objective=True)
            if os.environ.get("ALPHA_PAIRS_CAUSALITY_PREFLIGHT", "1").strip().lower() not in {
                "0", "false", "no", "off",
            }:
                from foundation.causality_preflight import (
                    format_preflight_failure,
                    run_causality_preflight,
                )

                report = run_causality_preflight(
                    code_str,
                    strategy_path="strategy.py",
                    initial_window=int(os.environ.get("ALPHA_PAIRS_PARIS_INITIAL_WINDOW", "100")),
                    step=int(os.environ.get("ALPHA_PAIRS_PARIS_STEP", "30")),
                    performance_window=int(os.environ.get("ALPHA_PAIRS_PARIS_PERFORMANCE_WINDOW", "50")),
                    pairs=int(os.environ.get("ALPHA_PAIRS_PREFLIGHT_PAIRS", "1")),
                    partition=os.environ.get("ALPHA_PAIRS_PARTITION", "train_val"),
                )
                if not report.get("ok"):
                    return StageError(
                        type="CausalityPreflightViolation",
                        message=format_preflight_failure(report),
                        stage=self.__class__.__name__,
                        traceback=None,
                    )
        except Exception as e:
            err_type = "AstGuardViolation"
            try:
                if not isinstance(e, AstViolation):  # type: ignore[name-defined]
                    err_type = "AstGuardError"
            except NameError:
                err_type = "AstGuardError"
            return StageError(
                type=err_type,
                message=str(e),
                stage=self.__class__.__name__,
                traceback=None,
            )
        finally:
            for s in inserted:
                try:
                    sys.path.remove(s)
                except ValueError:
                    pass
        return None

    async def compute(self, program: Program) -> ProgramStageResult | Box[Any]:
        stage_name = self.__class__.__name__
        code_str = self._code_str(program)
        args, kwargs = self._build_call(program)

        preexec_error = self._alpha_pairs_preexec_error(code_str)
        if preexec_error is not None:
            logger.warning(
                "[{}] {} rejected before execution: {}",
                stage_name,
                program.id[:8],
                preexec_error.message[:200],
            )
            return ProgramStageResult.failure(error=preexec_error)

        logger.debug(
            "[{}] calling '{}' with {} arg(s), {} kwarg(s)",
            stage_name,
            self.function_name,
            len(args),
            len(kwargs),
        )

        try:
            value, stdout_bytes, stderr_text = await run_exec_runner(
                code=dedent_code(code_str),
                function_name=self.function_name,
                args=args,
                kwargs=kwargs,
                python_path=self.python_path,
                env_updates={
                    "GIGAEVO_PROGRAM_ID": program.id,
                    "GIGAEVO_PROGRAM_ID_SHORT": program.id[:8],
                    # alpha_pairs: enable validate.py's AST guard and route the
                    # candidate through the selected evaluation contract.
                    "GIGAEVO_PROGRAM_CODE": program.code or "",
                    # Paris mode is the default contour for alpha_pairs_final:
                    # it exposes the full visible research span and lets the
                    # foundation walk-forward re-tune through it. Academic
                    # mode remains available as an explicit opt-in.
                    **_alpha_pairs_eval_env(),
                },
                timeout=int(self.timeout),
                max_memory_mb=self.max_memory_mb,
                max_output_size=self.max_output_size,
            )

            value_parsed = self.parse_output(value)

            logger.debug(
                "[{}] {} ok | result_type={}",
                stage_name,
                program.id[:8],
                type(value_parsed).__name__,
            )

            del stdout_bytes
            del stderr_text

            return self.__class__.OutputModel(data=value_parsed)

        except ExecRunnerError as e:
            # Detect memory limit errors
            error_type = "SubprocessError"
            error_msg = str(e)

            if e.stderr and (
                "MemoryError" in e.stderr or "Cannot allocate memory" in e.stderr
            ):
                error_type = "MemoryLimitExceeded"
                error_msg = (
                    f"Process exceeded memory limit of {self.max_memory_mb} MB"
                    if self.max_memory_mb
                    else "Process ran out of memory"
                )

            logger.warning(
                "[{}] {} FAILED for {}: {}",
                stage_name,
                error_type,
                program.id[:8],
                error_msg[:200],
            )
            return ProgramStageResult.failure(
                error=StageError(
                    type=error_type,
                    message=error_msg,
                    stage=stage_name,
                    traceback=e.stderr,
                )
            )
        except Exception as e:
            logger.warning(
                "[{}] Exception for {}: {}",
                stage_name,
                program.id[:8],
                str(e)[:200],
            )
            return ProgramStageResult.failure(
                error=StageError.from_exception(e, stage=stage_name)
            )


class ContextInputModel(StageIO):
    context: AnyContainer | None


@StageRegistry.register(
    description="Call a function defined in Program.code, wiring optional DAG input."
)
class CallProgramFunction(PythonCodeExecutor):
    """Calls the user function in Program.code. Accepts optional input from DAG wiring."""

    InputsModel = ContextInputModel
    OutputModel = Box[Any]

    def _build_call(self, program: Program) -> tuple[Sequence[Any], dict[str, Any]]:
        params = cast(ContextInputModel, self.params)
        context: AnyContainer | None = params.context
        if "context" in self.wired_inputs and context is None:
            raise MissingContextInputError(
                f"[{self.stage_name}] input 'context' is wired in the DAG but arrived "
                f"as None: the producing stage has no usable output (dropped for "
                f"persistence, or failed). Refusing to call '{self.function_name}' "
                f"with 0 arguments."
            )
        args: list[Any] = []
        if context is not None:
            args.append(context.data)
        return args, {}


@StageRegistry.register(
    description="Call a function in Program.code with fixed args provided at construction."
)
class CallProgramFunctionWithFixedArgs(PythonCodeExecutor):
    """Calls the user function in Program.code with fixed args (and/or kwargs) supplied when building the stage."""

    OutputModel = Box[Any]

    def __init__(
        self,
        *,
        args: Sequence[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
        **kw: Any,
    ):
        super().__init__(**kw)
        self._fixed_args = list(args or [])
        self._fixed_kwargs = dict(kwargs or {})

    def _build_call(self, program: Program) -> tuple[Sequence[Any], dict[str, Any]]:
        return self._fixed_args, self._fixed_kwargs


@StageRegistry.register(
    description="Call a function defined in a Python file (no DAG inputs)."
)
class CallFileFunction(PythonCodeExecutor):
    """Loads Python code from a file and calls a function (default: build_context)."""

    OutputModel = Box[Any]

    def __init__(
        self, *, path: Path, function_name: str = "build_context", **kwargs: Any
    ):
        super().__init__(
            function_name=function_name, python_path=[Path(path).parent], **kwargs
        )
        p = Path(path)
        if not p.exists():
            raise ValidationError(f"Python file not found: {p}")
        try:
            self._file_code = p.read_text(encoding="utf-8")
        except OSError as e:
            raise ValidationError(f"Failed to read file: {e}") from e

    def _code_str(self, program: Program) -> str:
        return self._file_code

    def _build_call(self, program: Program) -> tuple[Sequence[Any], dict[str, Any]]:
        return [], {}


class ValidatorInput(StageIO):
    payload: AnyContainer
    context: AnyContainer | None


ValidatorOutput = Box[tuple[dict[str, float], Any]]


@StageRegistry.register(
    description="Call a validator function from a Python file on program output (+ optional context)."
)
class CallValidatorFunction(PythonCodeExecutor):
    """Loads validator file and calls function `validate(context?, program_output)`."""

    InputsModel = ValidatorInput
    OutputModel = ValidatorOutput  # metrics dict and execution artifact

    def __init__(self, *, path: Path, function_name: str = "validate", **kwargs: Any):
        super().__init__(
            function_name=function_name,
            python_path=[Path(path).parent, Path(path).parent.parent],
            **kwargs,
        )
        p = Path(path)
        if not p.exists():
            raise ValidationError(f"Validator file not found: {p}")
        try:
            self._validator_code = p.read_text(encoding="utf-8")
        except OSError as e:
            raise ValidationError(f"Failed to read validator file: {e}") from e

    def _code_str(self, program: Program) -> str:
        return self._validator_code

    def parse_output(self, x: Any) -> tuple[dict[str, float], Any]:
        # Validate the return type early to give a clear error pointing back to
        # validate().  Allowing None or non-dict/tuple values through produces
        # cryptic downstream errors (e.g. "TypeError: {**None}") with no hint
        # that the problem is in the researcher's validate() return value.
        if isinstance(x, tuple):
            return x
        if not isinstance(x, dict):
            raise ValueError(
                f"validate() must return a dict or (dict, artifact) tuple, "
                f"got {type(x).__name__!r}: {x!r}"
            )
        return (x, None)

    def _build_call(self, program: Program) -> tuple[Sequence[Any], dict[str, Any]]:
        params = cast(ValidatorInput, self.params)
        payload = params.payload.data
        if params.context is not None:
            context = params.context.data
        else:
            context = None
        return ([context, payload] if context is not None else [payload]), {}


class ValidationResult(StageIO):
    validation_result: ValidatorOutput


@StageRegistry.register(
    description="Extract metrics dict from a validation result (ValidatorOutput)."
)
class FetchMetrics(Stage):
    InputsModel = ValidationResult
    OutputModel = Box[dict[str, float]]

    async def compute(self, program: Program) -> Box[dict[str, float]]:
        params = cast(ValidationResult, self.params)
        metrics = params.validation_result.data[0]
        logger.info(
            "[FetchMetrics] {} metrics={}",
            program.id[:8],
            {k: f"{v:.4f}" if isinstance(v, float) else v for k, v in metrics.items()},
        )
        return Box[dict[str, float]](data=metrics)


@StageRegistry.register(
    description="Extract execution artifact from a validation result (ValidatorOutput)."
)
class FetchArtifact(Stage):
    InputsModel = ValidationResult
    OutputModel = Box[Any]

    async def compute(self, program: Program) -> Box[Any]:
        params = cast(ValidationResult, self.params)
        return Box[Any](data=params.validation_result.data[1])
