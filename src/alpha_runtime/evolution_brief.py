"""The single pre-start mutation instruction and the task facts supplied by the operator."""
import json
import os
from pathlib import Path
import tempfile
from typing import Annotated

from pydantic import Field, StringConstraints, field_validator

from .prompt_pack import DATE, PROTECTED, StrictModel, digest


BASE_PROMPT = (
    "Use the supplied parents and available training feedback. "
    "Within the task's scope, refine the existing mechanism or explore a structural change. "
    "Use only declared inputs available at decision time. "
    "Keep the objective, direction, constraints, data splits and execution rules fixed. "
    "Return one candidate with the required interface and format. Let the evaluator measure its effect."
)
B2_FINAL = ("Final selection combines admitted signals in the beta-neutral long-short B2 portfolio. "
            "Rank both tails so higher-ranked stocks outperform lower-ranked stocks.")
F2_OBJECTIVE = "Maximize TRAIN F2 = 100 × mean cross-sectional RankIC − λ × annual signal turnover."


def default_alpha_brief():
    from foundation.trading_calendar import execution_indicators, policy

    return EvolutionBrief(subject="Cross-sectional stock alpha. " + B2_FINAL, objective=F2_OBJECTIVE,
                          output="One continuous factor value per stock per bar.",
                          mutable="The parent factor calculation.", constraints=[execution_indicators(policy())])


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class EvolutionBrief(StrictModel):
    subject: Text | None = None
    inputs: Text | None = None
    output: Text | None = None
    objective: Text | None = None
    mutable: Text | None = None
    constraints: list[Text] = Field(default_factory=list)

    @field_validator("subject", "inputs", "output", "objective", "mutable", "constraints")
    @classmethod
    def allowed_context(cls, value):
        for text in value if isinstance(value, list) else [value]:
            if text and (DATE.search(text) or PROTECTED.search(text)):
                raise ValueError("Use task specifications without protected observations")
        return value


def compose(brief):
    labels = {"subject": "Task", "inputs": "Available inputs", "output": "Candidate output",
              "objective": "Objective", "mutable": "Allowed changes"}
    lines = [f"{label}: {getattr(brief, key)}" for key, label in labels.items() if getattr(brief, key)]
    if brief.constraints:
        lines.extend(["Constraints:", *("- " + item for item in brief.constraints)])
    return BASE_PROMPT + ("\n\n" + "\n".join(lines) if lines else "") + "\n"


def load_pool(path, supplied):
    doc = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(doc, dict) or not str(doc.get("format_version", "")).startswith("nabla-evolution-pool/"):
        raise ValueError("Expected a Nabla evolution pool manifest")
    evaluation = doc.get("evaluation") or {}
    problem = doc.get("problem") or {}
    datasets = doc.get("datasets") or []
    if not isinstance(problem, dict) or not isinstance(evaluation, dict) or not isinstance(datasets, list):
        raise ValueError("Invalid pool problem, evaluation or datasets")
    if any(not isinstance(d, dict) for d in datasets):
        raise ValueError("Invalid dataset descriptor in pool")
    names = [d["id"] for d in datasets if d.get("id")]
    if any(not isinstance(name, str) for name in names):
        raise ValueError("Invalid dataset identifier")
    facts = dict(subject=problem.get("id"), inputs=", ".join(names) or None,
                 output=evaluation.get("signal_contract"), objective=evaluation.get("objective"),
                 mutable=doc.get("mutation_scope"))
    if doc.get("constraints"):
        if not isinstance(doc["constraints"], list) or not all(isinstance(v, str) for v in doc["constraints"]):
            raise ValueError("Invalid constraints in pool")
        facts["constraints"] = doc["constraints"]
    for field in ("output", "objective"):
        if isinstance(facts[field], (dict, list)):
            facts[field] = json.dumps(facts[field], ensure_ascii=False, sort_keys=True)
    def placeholder(value):
        return isinstance(value, str) and value.strip().casefold() in {"fitness", "supplied evaluator fitness"}

    if placeholder(facts["objective"]):
        facts["objective"] = None
    for field, value in supplied.model_dump(exclude_none=True).items():
        if field == "objective" and placeholder(value):
            raise ValueError("Supply the evaluator objective, for example net PnL in RUB")
        if field in ("objective", "output", "mutable") and facts[field] and facts[field] != value:
            raise ValueError(f"{field} conflicts with the pool contract")
        if field in ("subject", "inputs") and facts[field] and facts[field] != value:
            value = f"{facts[field]} — {value}"
        if field == "constraints":
            value = list(dict.fromkeys([*facts.get(field, []), *value]))
        facts[field] = value
    missing = [key for key in ("subject", "objective", "output") if not facts[key]]
    if missing:
        raise ValueError("Complete pool.json or supply --task fields: " + ", ".join(missing))
    direction = evaluation.get("direction")
    if direction:
        if not isinstance(direction, str): raise ValueError("Invalid objective direction")
        facts["objective"] = f"{facts['objective']} ({direction})"
    revision = evaluation.get("revision") or evaluation.get("implementation_sha256")
    if revision:
        if not isinstance(revision, str):
            raise ValueError("Invalid evaluator revision")
        evaluator = evaluation.get("backend") or "evaluator"
        facts["objective"] += f" [evaluator: {evaluator} @ {revision}]"
    name = doc.get("prompt_file", "prompt.md")
    if not isinstance(name, str) or Path(name).name != name or Path(name).suffix != ".md":
        raise ValueError("prompt_file must name a Markdown file within the handoff directory")
    return EvolutionBrief.model_validate(facts), name


def write_prompt(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = content.encode("utf-8")
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    scratch = Path(handle.name)
    try:
        with handle:
            handle.write(raw)
        try:
            os.link(scratch, path)
        except FileExistsError:
            if path.is_symlink() or not path.is_file() or path.read_bytes() != raw:
                raise ValueError(f"Different content already exists at {path}; use a fresh destination")
        return digest(raw)
    finally:
        scratch.unlink(missing_ok=True)
