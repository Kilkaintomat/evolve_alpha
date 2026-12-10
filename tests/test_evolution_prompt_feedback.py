"""Check the messages emitted by the native agents, including both metric directions."""
import pytest
from langchain_openai import ChatOpenAI

from gigaevo.llm.agents.factories import create_insights_agent, create_lineage_agent
from gigaevo.llm.agents.insights import ProgramInsights
from gigaevo.llm.agents.lineage import TransitionInsights
from gigaevo.llm.agents.mutation import MutationChange
from gigaevo.programs.metrics.context import MetricsContext
from gigaevo.programs.program import Program


@pytest.fixture
def model():
    return ChatOpenAI(model="fixture", api_key="fixture", base_url="http://localhost.invalid/v1")


@pytest.mark.parametrize("higher,child,label", [
    (True, 1, "UNCHANGED"), (False, 1, "UNCHANGED"),
    (True, 2, "IMPROVEMENT"), (False, 0, "IMPROVEMENT"),
    (True, 0, "REGRESSION"), (False, 2, "REGRESSION"),
])
def test_lineage_measured_change(model, higher, child, label):
    metrics = MetricsContext.model_validate({"specs": {
        "score": {"description": "score", "is_primary": True, "higher_is_better": higher},
        "cost": {"description": "cost", "higher_is_better": False},
    }})
    agent = create_lineage_agent(model, "Task", metrics)
    parent = Program(code="score = 1", metrics={"score": 1, "cost": 1})
    candidate = Program(code=f"score = {child}", metrics={"score": child, "cost": 1})
    state = agent.build_prompt({"parent": parent, "child": candidate})
    message = state["messages"][-1].content
    assert f"{child-1:+.5f} ({label}" in message
    assert "no change" in message
    if child == 1:
        state["llm_response"] = TransitionInsights(insights=[])
        assert agent.parse_response(state)["full_analysis"].insights.insights == []


def test_observations_and_mutation_schema_agree_with_prompts(model):
    metrics = MetricsContext.model_validate({"specs": {
        "score": {"description": "score", "is_primary": True, "higher_is_better": True},
    }})
    agent = create_insights_agent(model, "Task", metrics, max_insights=2)
    state = agent.build_prompt({"program": Program(code="score = 1", metrics={"score": 1})})
    assert "object with an insights list of up to 2" in state["messages"][-1].content
    state["llm_response"] = ProgramInsights.model_validate({"insights": []})
    assert agent.parse_response(state)["insights"].insights == []
    assert "expected effect" in MutationChange.model_json_schema()["properties"]["explanation"]["description"]


def test_default_mutation_on_seed_without_observations(model):
    from alpha_runtime.prompt_pack import DATE
    from gigaevo.llm.agents.factories import create_mutation_agent
    from gigaevo.llm.agents.mutation import MutationStructuredOutput

    context = MetricsContext.model_validate({"specs": {
        "score": {"description": "train objective", "is_primary": True, "higher_is_better": True}
    }})
    agent = create_mutation_agent(model, "Improve the supplied candidate", context)
    code = "def entrypoint(panel):\n    return panel.close"
    message = agent.build_user_prompt([Program(code=code)])
    assert message.count(code) == 1 and not DATE.search(message)
    assert "run_strategy_on_partition" not in message
    proposed = MutationStructuredOutput(archetype="refinement", justification="test", code=code)
    assert proposed.insights_used == []
