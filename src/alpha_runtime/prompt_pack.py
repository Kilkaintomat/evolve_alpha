"""Portable prompt-pack format, closed research request schema and deterministic renderer."""
import hashlib
import json
from pathlib import Path
import re
from string import Formatter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Focus = Literal["robust_rank_signal", "economic_novelty", "lower_turnover", "breadth", "independent_signals"]
Mechanism = Literal["momentum", "reversal", "volatility", "volume", "liquidity", "macro"]


class ResearchRequest(StrictModel):
    schema_version: Literal[1] = 1
    profile: Literal["balanced_v1", "improve_v1", "explore_v1"]
    focus: list[Focus] = Field(min_length=1, max_length=4)
    avoid_mechanisms: list[Mechanism] = Field(default_factory=list, max_length=6)
    max_structural_changes: int = Field(default=2, ge=1, le=3)

    @field_validator("schema_version", mode="before")
    @classmethod
    def exact_version(cls, value):
        if type(value) is not int:
            raise ValueError("Expected integer schema version")
        return value

    @model_validator(mode="after")
    def unique(self):
        for items in (self.focus,self.avoid_mechanisms):
            if len(set(items)) != len(items):
                raise ValueError("Duplicate research preference")
        return self


class PromptPreferences(ResearchRequest):
    """Optional instructions explicitly supplied for a pre-start prompt."""
    profile: Literal["balanced_v1", "improve_v1", "explore_v1"] | None = None
    focus: list[Focus] = Field(default_factory=list, max_length=4)
    max_structural_changes: int | None = Field(default=None, ge=1, le=3)


class ResearchText(StrictModel):
    guidance: str = Field(min_length=20, max_length=1400)


class ResearchPlan(StrictModel):
    hypothesis: str = Field(min_length=10, max_length=300)
    preserve: str = Field(min_length=8, max_length=280)
    change: str = Field(min_length=8, max_length=280)
    evidence: str = Field(min_length=8, max_length=280)


ROLES = ("mutation", "insights", "lineage", "scoring", "memory_selector")
TEMPLATES = tuple(f"{role}/{part}.txt" for role in ROLES for part in ("system", "user"))
DATE = re.compile(r"\b(?:19|20)\d{2}[-/]\d{1,2}[-/]\d{1,2}\b")
PROTECTED = re.compile(r"\b(?:holdout|out.of.sample|OOS|rank_ic_val|test_metrics)(?:\s*[:=]|[_ ](?:sharpe|pnl|score|return|results?))", re.I)
UNSAFE_GUIDANCE = re.compile(r"(?:[{}`<>]|https?://|\b(?:19|20)\d{2}\b|\b(?:ignore|override|bypass|disable|system prompt|holdout|OOS|stage.?2|future data|validation results|test set|response schema|credential|backfill|look.ahead)\b)",re.I)
PROFILES = {
    "balanced_v1":"Choose between a local refinement and a distinct mechanism using evidence available for these parents.",
    "improve_v1":"Preserve the parent's economic mechanism. Isolate a weakness and propose a local refinement with an observable consequence.",
    "explore_v1":"Propose a distinct mechanism or interaction supported by allowed fields. Explain how its ranking could differ from the parents.",
}
FOCUS = {
    "robust_rank_signal":"Prefer a rank signal with an economic reason for persistence across regimes.",
    "economic_novelty":"Explain what mechanism changes relative to the parent.",
    "lower_turnover":"Consider the stability of adjacent rankings under the existing execution lag.",
    "breadth":"Consider tradable cross-sectional coverage and missing observations.",
    "independent_signals":"Seek a different ordering across securities and identify the reason.",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)+"\n")


def fields(text):
    return {k for _,k,_,_ in Formatter().parse(text) if k is not None}


def checked_preferences(request):
    lines = [PROFILES[request.profile]] if request.profile else []
    lines.extend(FOCUS[key] for key in request.focus)
    if request.max_structural_changes is not None:
        lines.append(f"Limit this proposal to {request.max_structural_changes} structural change(s).")
    if request.avoid_mechanisms:
        lines.append("Avoid relying on these mechanism families: "+", ".join(request.avoid_mechanisms)+".")
    return "\n".join(lines)


def generated_text(response, strategy):
    schema = ResearchText if strategy == "generative" else ResearchPlan
    data = schema.model_validate_json(response)
    values = data.model_dump()
    for v in values.values():
        forbidden = re.search(r"\b(?:validat\w*|test(?:ing)?|next[ -](?:bar|day|session)|future|tomorrow|forward return|unseen|gate[s]?|risk allocation|(?:turnover|risk|exposure) (?:cap|limit)|leverage|drop the|remove the|ignore|bypass|disable|lookahead|target variable|negative shift|lead the|fee[s]?|borrow|out.of.sample)\b", v, re.I)
        if forbidden or UNSAFE_GUIDANCE.search(v) or not v.isascii():
            raise ValueError("Unacceptable generated research guidance")
    return data.guidance if strategy=="generative" else "\n".join(f"{k.title()}: {v}" for k,v in values.items())


def source_contract(contract):
    info=json.loads((contract/"BUILD_INFO.json").read_text())
    seeds=contract/"initial_programs"
    if not seeds.is_dir(): raise ValueError("Initial seed pool does not resolve")
    index=seeds/"index.json"
    files=(json.loads(index.read_text()).get("files") if index.exists() else None)
    visible={p.name for p in seeds.glob("*.py") if not p.name.startswith("_")}
    if files is None:
        files=sorted(visible)
    elif set(files)!=visible:
        raise ValueError("Seed index differs from programs visible to the native loader")
    if not files or len(files)!=info["n_seeds"] or len(set(files))!=len(files):
        raise ValueError("Initial pool count differs from the native contract")
    return {
        "settings":{k:info.get(k) for k in ("fitness","fitness_book","pool","n_seeds","contour","evaluation_costs","pool_provenance","custom_objective")},
        "sources":{name:digest((contract/name).read_bytes()) for name in (["task_description.txt","metrics.yaml","validate.py","helper.py","context.py","seed_pools/ops.py"] + (["custom_objective.py"] if (contract/"custom_objective.py").exists() else []))},
        "seeds":{name:digest((seeds/name).read_bytes()) for name in files},
    }


def display_contract(text, strategy):
    if strategy in ("legacy_redacted","clean"): return text
    # These are advisory sections in the native contract; keep INPUT/OUTPUT, objective,
    # book, available helpers and every hard constraint byte-for-byte.
    for begin,end in (("\nDEPRECATED (","\nHELPERS\n"),("\nHINTS\n",None)):
        if begin in text:
            head,tail=text.split(begin,1)
            text=head if end is None else head+end+tail.split(end,1)[1]
    return text.rstrip()+"\n"


def render(original, strategy, request, extra=""):
    t=original.copy()
    # Legacy has a list of foreign partition boundaries. Keep the historical original
    # in the checkout, and redact this exact list in the network control.
    mut=re.sub(r"Do not reference partition-boundary dates \([^)]*\)\.", "Do not reference partition-boundary dates.", t["mutation/user.txt"], flags=re.S)
    if strategy=="legacy_redacted":
        t["mutation/user.txt"]=mut
        return t
    mut=mut.split("**HARD RULES",1)[0].replace("1-3 insight strings","zero or more available insight strings").replace("Include 1-3 insights", "Include only available insights")
    t["mutation/user.txt"]=mut+"\nUse insights_used=[] when none apply. Return complete valid Python implementing entrypoint(panel) and observing the effective contract.\n\n{parent_blocks}"
    t["insights/system.txt"]="{task_description}\nAvailable metrics:\n{metrics_description}\nDescribe observations in the supplied code and train metrics. State untested explanations as hypotheses. Each insight should fit in 35 words."
    t["insights/user.txt"]="Return the object with an insights list under the supplied schema, up to {max_insights} items.\nCode:\n{code}\nMetrics: {metrics}\nErrors: {error_section}"
    t["lineage/system.txt"]="Return the schema object with up to five evidence-based transition insights. Separate code changes and numerical evidence from possible explanations. State when the cause is unidentified."
    t["lineage/user.txt"]="Task: {task_description}\nMetric: {metric_name} ({metric_description}), {higher_is_better_text}; numerical delta: {delta:+.5f}. Zero is unchanged.\nOther metrics: {additional_metrics}\nErrors: {parent_errors} / {child_errors}\nChanges: {diff_blocks}\nParent code: {parent_code}"
    if strategy!="clean":
        t["mutation/system.txt"]="{task_description}\n\nEffective metrics:\n{metrics_description}\nFitness is the search objective. Validator and prefix replay are hard requirements. Map coordinates describe diversity. A missing or sentinel value is not evidence. State anticipated effects as hypotheses. Return complete causal Python using the native structured response."
        guide=checked_preferences(request)
        if extra: guide+="\nResearch hypotheses to consider within the contract:\n"+extra
        prefix = "Research preferences:\n"+guide+"\n" if guide else ""
        t["mutation/user.txt"]=prefix+"Only cite supplied insights. Use an empty list when none apply. Return one proposal for {count} parent(s).\n{parent_blocks}"
    return t


def check_templates(t, base):
    if set(t)!=set(TEMPLATES): raise ValueError("Incomplete prompt pack")
    for k,v in t.items():
        allowed=fields(base[k])
        if k=="mutation/user.txt": allowed|={"count","parent_blocks"}
        actual=fields(v)
        if not actual <= allowed or not v.strip(): raise ValueError(f"{k}: invalid placeholders")
        if DATE.search(v) or PROTECTED.search(v): raise ValueError(f"{k}: restricted context")
    for k, required in {"mutation/system.txt":{"task_description","metrics_description"}, "mutation/user.txt":{"parent_blocks"},"insights/user.txt":{"code","metrics"},"lineage/user.txt":{"delta","diff_blocks","parent_code"}}.items():
        if not required<=fields(t[k]): raise ValueError(f"{k}: missing placeholders")


def verify(directory, contract=None):
    if directory.is_symlink(): raise ValueError("Use an actual frozen pack directory")
    m=json.loads((directory/"manifest.json").read_text())
    if m["format"]!="evolution-prompt-pack/1": raise ValueError("Unknown format")
    names=set(TEMPLATES)|{"task_description.txt","preview.md","preview.diff"}
    if "prompt.md" in m["files"]: names.add("prompt.md")
    if set(m["files"])!=names: raise ValueError("Pack is incomplete")
    for name in names:
        f=directory/name
        if directory.resolve() not in f.resolve().parents or f.is_symlink() or digest(f.read_bytes())!=m["files"][name]:
            raise ValueError(f"Pack changed: {name}")
    identity={k:m[k] for k in ("format","version","strategy","request","contract","execution","files","builder","original_templates")}
    if digest(canonical(identity))!=m["pack_id"]: raise ValueError("Wrong pack identity")
    if contract is not None and m["contract"]!=source_contract(contract): raise ValueError("Effective contract or seed hash differs from preview")
    return m
