"""Base class for LangGraph agents.

This module provides the abstract LangGraphAgent base class that all
LLM-based agents inherit from. Each agent defines its own domain-specific
state schema using TypedDict.
"""

import asyncio
import json
import os
from abc import ABC, abstractmethod
from typing import Any

from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from loguru import logger
from pydantic import ValidationError

from gigaevo.llm.models import MultiModelRouter, get_selected_model

# Ответ модели, разобранный в схему, иногда приходит оборванным на середине строки:
# `with_structured_output` поднимает ValidationError с текстом «Invalid JSON: EOF while
# parsing a string». Замер на серии 2026-07-29: один обрыв на 578-608 вызовов LineageStage,
# то есть 0.17%, причём max_tokens=12000 и до потолка ответ не доходит. Обрыв случайный,
# поэтому лечится повтором того же запроса, а не увеличением лимита.
LLM_PARSE_RETRIES = int(os.environ.get("GIGAEVO_LLM_PARSE_RETRIES", "3"))
LLM_PARSE_RETRY_DELAY = float(os.environ.get("GIGAEVO_LLM_PARSE_RETRY_DELAY", "2.0"))
# Ловим ТОЛЬКО разбор ответа. Сетевые отказы и отмену задачи повторять здесь нельзя:
# первые уже повторяет клиент OpenAI, вторая обязана дойти до вызывающего кода.
PARSE_FAILURES = (ValidationError, OutputParserException, json.JSONDecodeError)


class LangGraphAgent(ABC):
    """Abstract base for all LLM agents using LangGraph.

    Each agent must:
    1. Define its own StateSchema (TypedDict) with domain-specific fields
    2. Implement build_prompt() to create LangChain messages
    3. Implement parse_response() to extract structured output

    The base class provides:
    - Generic async LLM invocation (acall_llm)
    - Graph construction (build_prompt → call_llm → parse_response)
    - Agent execution (arun method)

    Example:
        >>> class MyState(TypedDict):
        ...     data: str
        ...     messages: list[BaseMessage]
        ...     llm_response: AIMessage
        ...     result: str
        >>>
        >>> class MyAgent(LangGraphAgent):
        ...     StateSchema = MyState
        ...
        ...     def build_prompt(self, state):
        ...         state["messages"] = [HumanMessage(state["data"])]
        ...         return state
        ...
        ...     def parse_response(self, state):
        ...         state["result"] = state["llm_response"].content
        ...         return state
    """

    # Subclasses must define their StateSchema
    StateSchema: type

    def __init__(self, llm: ChatOpenAI | MultiModelRouter | Runnable):
        """Initialize agent with LLM.

        Args:
            llm: LangChain chat model, multi-model router, or structured output runnable
        """
        self.llm = llm
        self.graph = self._build_graph()
        logger.info(f"[{self.__class__.__name__}] Initialized")

    @abstractmethod
    def build_prompt(self, state: Any) -> Any:
        """Build LangChain messages from domain state.

        Must populate state["messages"] with appropriate message list.

        Args:
            state: Domain-specific state dict

        Returns:
            Updated state with messages populated
        """
        pass

    async def _ainvoke_with_retry(self, messages: Any) -> Any:
        """Вызвать модель, повторив запрос, если ответ не разобрался в схему.

        Точка одна на все агенты движка, поэтому повтор получают и мутации, и разбор
        происхождения. Задержка растёт линейно с номером попытки. Исчерпав попытки, метод
        поднимает последнее исключение: стадия падает, как падала раньше, и DAG изолирует
        её, не трогая остальных кандидатов. При трёх попытках и частоте обрыва 0.17%
        вероятность дойти до этой ветки около одной миллиардной на вызов.
        """
        for attempt in range(1, LLM_PARSE_RETRIES + 1):
            try:
                return await self.llm.ainvoke(messages)
            except PARSE_FAILURES as exc:
                if attempt >= LLM_PARSE_RETRIES:
                    logger.error(
                        f"[{self.__class__.__name__}] ответ модели не разобрался "
                        f"в схему за {LLM_PARSE_RETRIES} попыт(ки): {type(exc).__name__}")
                    raise
                logger.warning(
                    f"[{self.__class__.__name__}] попытка {attempt}/{LLM_PARSE_RETRIES}: "
                    f"ответ модели не разобрался в схему ({type(exc).__name__}), повтор")
                await asyncio.sleep(LLM_PARSE_RETRY_DELAY * attempt)
        # недостижимо: последняя попытка либо возвращает, либо поднимает исключение
        raise AssertionError("retry loop fell through")

    async def acall_llm(self, state: Any) -> Any:
        """Generic async LLM call.

        Invokes the LLM with messages from state and stores response.
        Also tracks which model was used for debugging.

        Args:
            state: State with messages field

        Returns:
            Updated state with llm_response field
        """
        response = await self._ainvoke_with_retry(state["messages"])
        state["llm_response"] = response

        # Track metadata
        if "metadata" not in state:
            state["metadata"] = {}
        model_used = get_selected_model()
        if model_used is None and hasattr(self.llm, "model_name"):
            model_used = getattr(self.llm, "model_name")
        if model_used:
            state["metadata"]["model_used"] = model_used

        return state

    @abstractmethod
    def parse_response(self, state: Any) -> Any:
        """Parse LLM response into domain output.

        Extracts relevant information from state["llm_response"]
        and stores it in a domain-specific output field.

        Args:
            state: State with llm_response field

        Returns:
            Updated state with parsed output
        """
        pass

    def _build_graph(self) -> CompiledStateGraph:
        """Build LangGraph execution graph.

        Creates a simple 3-node linear graph:
        build_prompt → call_llm → parse_response → END

        Returns:
            Compiled LangGraph
        """
        workflow: StateGraph = StateGraph(self.StateSchema)

        workflow.add_node("build_prompt", self.build_prompt)
        workflow.add_node("call_llm", self.acall_llm)
        workflow.add_node("parse_response", self.parse_response)

        workflow.set_entry_point("build_prompt")
        workflow.add_edge("build_prompt", "call_llm")
        workflow.add_edge("call_llm", "parse_response")
        workflow.add_edge("parse_response", END)

        return workflow.compile()

    @abstractmethod
    async def arun(self, *args, **kwargs) -> Any:
        """Execute agent and return result.

        Each agent defines its own signature based on domain needs.
        For example:
        - InsightsAgent.arun(program: Program) -> list[dict]
        - LineageAgent.arun(parent: Program, child: Program) -> list[dict]

        This method should:
        1. Create initial state with domain-specific fields
        2. Invoke the graph
        3. Return the parsed output
        """
        pass
