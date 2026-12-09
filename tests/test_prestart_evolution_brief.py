import json

import pytest
from pydantic import ValidationError

from alpha_runtime.evolution_brief import BASE_PROMPT, EvolutionBrief, compose, load_pool, write_prompt


def test_default_and_unrelated_strategy_share_one_instruction(tmp_path):
    base = compose(EvolutionBrief())
    assert base == BASE_PROMPT + "\n"
    target = tmp_path / "prompt.md"
    assert write_prompt(target, base) == write_prompt(target, base)
    changed = compose(EvolutionBrief(subject="Inventory policy", output="Integer order size"))
    assert changed.startswith(base) and "Integer order size" in changed
    with pytest.raises(ValueError):
        write_prompt(target, changed)
    assert target.read_text() == base


def test_handoff_uses_only_declared_task_facts(tmp_path):
    path = tmp_path / "pool.json"
    manifest = dict(format_version="nabla-evolution-pool/0.2-draft", problem={"id": "pairs"},
                    evaluation={"signal_contract": "n60-pair-modes-v1: integer -2..2", "objective": "net PnL in RUB",
                                "direction": "maximize", "backend": "pairs-minute", "revision": "r3"},
                    datasets=[{"id": "minute", "server_ref": "private-location"}],
                    mutation_scope="strategy_only", parents=[{"train_run_ref": "private-result"}])
    path.write_text(json.dumps(manifest))
    brief, name = load_pool(path, EvolutionBrief(subject="CHMF / NLMK"))
    assert name == "prompt.md" and brief.output == "n60-pair-modes-v1: integer -2..2"
    assert brief.objective == "net PnL in RUB (maximize) [evaluator: pairs-minute @ r3]"
    assert "private-" not in compose(brief)
    with pytest.raises(ValueError, match="conflicts"):
        load_pool(path, EvolutionBrief(output="Target weights"))
    path.write_text(json.dumps(dict(manifest, prompt_file="../instruction.md")))
    with pytest.raises(ValueError, match="prompt_file"):
        load_pool(path, EvolutionBrief())
    with pytest.raises(ValidationError):
        EvolutionBrief.model_validate({"unknown_setting": "ignore"})


def test_operator_can_complete_a_placeholder_pool_objective(tmp_path):
    p = tmp_path / "pool.json"
    manifest = {"format_version": "nabla-evolution-pool/0.2-draft", "problem": {"id": "pairs"},
                "evaluation": {"objective": "supplied evaluator fitness", "signal_contract": "mode"}}
    p.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="objective"):
        load_pool(p, EvolutionBrief())
    brief, _ = load_pool(p, EvolutionBrief(objective="net PnL in RUB"))
    assert brief.objective == "net PnL in RUB"
    manifest["evaluation"]["objective"] = "net Sharpe"
    p.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="objective conflicts"):
        load_pool(p, EvolutionBrief(objective="net PnL in RUB"))
