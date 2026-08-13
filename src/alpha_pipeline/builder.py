"""Конвейер контура alpha_factors: обычный контекстный плюс проверка причинности (П-14).

Подключается конфигом src/gigaevo_core/config/pipeline/with_context_prefix.yaml через
_target_, поэтому движок gigaevo остаётся нетронутым.

Добавленные стадии:

    AddPrefixContext          context.build_prefix_context -> панель, обрезанная до 80% дат
    CallProgramFunctionPrefix та же песочница, что и обычный вызов фактора, но на префиксе
    PrefixConsistencyStage    сравнение перекрывающихся строк, метрики prefix_ok и
                              prefix_max_abs_diff, при провале is_valid = 0
    MergePrefixMetrics        метрики проверки поверх карты кандидата (второй словарь
                              перекрывает первый, поэтому провал перекрывает is_valid)
"""
from __future__ import annotations

from gigaevo.entrypoint.constants import (
    DEFAULT_SIMPLE_STAGE_TIMEOUT,
    MAX_MEMORY_MB,
    MAX_OUTPUT_SIZE,
)
from gigaevo.entrypoint.default_pipelines import ContextPipelineBuilder
from gigaevo.entrypoint.evolution_context import EvolutionContext
from gigaevo.problems.layout import ProblemLayout
from gigaevo.programs.dag.automata import ExecutionOrderDependency
from gigaevo.programs.stages.json_processing import MergeDictStage
from gigaevo.programs.stages.python_executors.execution import (
    CallFileFunction,
    CallProgramFunction,
)

from alpha_pipeline.prefix_stage import PrefixConsistencyStage


class PrefixReplayPipelineBuilder(ContextPipelineBuilder):
    """Контекстный конвейер плюс поведенческая проверка причинности."""

    def __init__(self, ctx: EvolutionContext, *, dag_timeout: float = 3600.0):
        super().__init__(ctx, dag_timeout=dag_timeout)
        self._add_prefix_replay()

    def _add_prefix_replay(self) -> None:
        problem_ctx = self.ctx.problem_ctx
        timeout = DEFAULT_SIMPLE_STAGE_TIMEOUT
        problem_dir = problem_ctx.problem_dir.resolve()

        self.add_stage(
            "AddPrefixContext",
            lambda: CallFileFunction(
                path=problem_ctx.problem_dir / ProblemLayout.CONTEXT_FILE,
                function_name="build_prefix_context",
                timeout=timeout,
                # префиксная панель контура intraday_hour в pickle ~170 МБ, классовый
                # дефолт 64 МБ её режет; константа env-переключаемая (GIGAEVO_MAX_OUTPUT_SIZE)
                max_output_size=MAX_OUTPUT_SIZE,
            ),
        )
        self.add_stage(
            "CallProgramFunctionPrefix",
            lambda: CallProgramFunction(
                function_name="entrypoint",
                python_path=[problem_dir, problem_dir.parent],
                timeout=timeout,
                max_memory_mb=MAX_MEMORY_MB,
                max_output_size=MAX_OUTPUT_SIZE,
            ),
        )
        self.add_stage("PrefixConsistencyStage",
                       lambda: PrefixConsistencyStage(timeout=timeout))
        self.add_stage("MergePrefixMetrics",
                       lambda: MergeDictStage[str, float](timeout=timeout))

        self.add_data_flow_edge("AddPrefixContext", "CallProgramFunctionPrefix", "context")
        self.add_data_flow_edge("CallProgramFunction", "PrefixConsistencyStage", "full")
        self.add_data_flow_edge("CallProgramFunctionPrefix", "PrefixConsistencyStage",
                                "prefix")
        # Карта кандидата -> проверка причинности -> контроль полноты метрик. Проверка
        # идёт ВТОРЫМ словарём, поэтому её is_valid = 0 перекрывает значение валидатора.
        self.remove_data_flow_edge("MergeMetricsStage", "EnsureMetricsStage")
        self.add_data_flow_edge("MergeMetricsStage", "MergePrefixMetrics", "first")
        self.add_data_flow_edge("PrefixConsistencyStage", "MergePrefixMetrics", "second")
        self.add_data_flow_edge("MergePrefixMetrics", "EnsureMetricsStage", "candidate")

        self.add_exec_dep("CallProgramFunctionPrefix",
                          ExecutionOrderDependency.on_success("ValidateCodeStage"))
        self.add_exec_dep("PrefixConsistencyStage",
                          ExecutionOrderDependency.always_after("CallProgramFunctionPrefix"))
