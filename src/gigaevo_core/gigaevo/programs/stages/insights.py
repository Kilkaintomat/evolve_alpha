# gigaevo/programs/stages/insights.py
from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_openai import ChatOpenAI

from loguru import logger

from gigaevo.llm.agents.factories import create_insights_agent
from gigaevo.llm.agents.insights import ProgramInsights
from gigaevo.llm.models import MultiModelRouter
from gigaevo.programs.core_types import StageIO, VoidInput
from gigaevo.programs.metrics.context import MetricsContext
from gigaevo.programs.program import Program
from gigaevo.programs.stages.langgraph_stage import LangGraphStage
from gigaevo.programs.stages.stage_registry import StageRegistry


class InsightsOutput(StageIO):
    """Single-field wrapper so downstream stages get a strict schema."""

    insights: ProgramInsights


@StageRegistry.register(description="LLM insights for a single program")
class InsightsStage(LangGraphStage):
    """
    Runs the Insights agent on the current Program.

    - InputsModel: none (DAG provides no inputs here)
    - OutputModel: InsightsOutput (wraps ProgramInsights)
    - Injects the live Program into the agent call as `program`
    """

    InputsModel: type[StageIO] = VoidInput
    OutputModel: type[StageIO] = InsightsOutput

    def __init__(
        self,
        *,
        llm: ChatOpenAI | MultiModelRouter,
        task_description: str,
        metrics_context: MetricsContext,
        max_insights: int = 7,
        prompts_dir: str | Path | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            agent=create_insights_agent(
                llm,
                task_description,
                metrics_context,
                max_insights,
                prompts_dir=prompts_dir,
            ),
            program_kwarg="program",
            **kwargs,
        )

    async def compute(self, program: Program) -> InsightsOutput:
        try:
            return InsightsOutput(insights=await self.agent.arun(program))
        except Exception as exc:
            # LLM sometimes returns truncated JSON (output cut at max_tokens),
            # which Pydantic can't parse → InsightsStage Failed → insights lost
            # for that candidate. Evolution still continues, but ERROR-level
            # noise pollutes logs and metrics. Graceful degradation: empty
            # insights instead of propagating the exception.
            logger.warning(
                "[InsightsStage] {} insights generation failed ({}): {} — "
                "returning empty insights, evolution continues",
                program.id, type(exc).__name__, str(exc)[:200],
            )
            return InsightsOutput(insights=ProgramInsights(insights=[]))
