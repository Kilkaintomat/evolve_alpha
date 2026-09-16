"""Explicit fresh-mechanism attempts and diverse TRAIN parent pairing."""
from __future__ import annotations
import ast
import json
import math
import os
import random
from pathlib import Path
import numpy as np
from gigaevo.evolution.mutation.base import MutationSpec
from gigaevo.evolution.mutation.role_operator import RoleAwareLLMMutationOperator
from gigaevo.evolution.mutation.parent_selector import RoleBasedParentSelector
from gigaevo.llm.agents.mutation import MutationAgent
from gigaevo.exceptions import MutationError

MECHANISMS = (
    "liquidity or volume response conditioned on price movement",
    "volatility compression or expansion with a causal regime filter",
    "short-horizon reversal and delayed price adjustment",
    "relative trend strength with a mechanism for trend exhaustion",
    "cross-sectional dispersion or market-relative dislocation",
    "price range, close location and asymmetric buying/selling pressure",
    "interaction of market sensitivity with liquidity or volatility",
    "an independently motivated mechanism of your choice, not a window tweak",
)
AXES = ("ic_decay_horizon", "factor_autocorr", "style_max_corr")


def code_features(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    features = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            features.add("call:"+name)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value)<40:
            features.add("field:"+node.value)
    return features


def parent_distance(a, b):
    av = np.array([a.metrics.get(k, 0.) for k in AXES], float)
    bv = np.array([b.metrics.get(k, 0.) for k in AXES], float)
    behavior = float(np.mean(np.abs(np.nan_to_num(av)-np.nan_to_num(bv))))
    fa, fb = code_features(a.code), code_features(b.code)
    structure = 1.-len(fa & fb)/max(1, len(fa | fb))
    return behavior + .5*structure


class DiverseParentSelector(RoleBasedParentSelector):
    """Exploit as before; explore from three most distant available parents.

    Distance is a TRAIN behavior/structural proxy, not a claim of independent
    trading signals. Does not inspect admission/test metrics or returns.
    """
    def create_parent_iterator(self, available_parents):
        if len(available_parents)<2:
            yield from super().create_parent_iterator(available_parents)
            return
        for original in super().create_parent_iterator(available_parents):
            exploit = original[0]
            rest = [p for p in available_parents if p.id != exploit.id]
            rest.sort(key=lambda p: (-parent_distance(exploit,p), p.id))
            choices = rest[:min(3,len(rest))]
            weights = [1/math.sqrt(1+p.lineage.child_count) for p in choices]
            explore = random.choices(choices, weights=weights, k=1)[0]
            # Deliberately no top-fitness inspirations anchoring every proposal.
            yield [self._tagged_copy(next(p for p in available_parents if p.id==exploit.id),
                                     self.ROLE_EXPLOIT, []),
                   self._tagged_copy(explore,self.ROLE_EXPLORE,None)]


class MechanismMutationOperator(RoleAwareLLMMutationOperator):
    def __init__(self, *, fresh_every=4, **kwargs):
        super().__init__(**kwargs)
        if not isinstance(fresh_every,int) or fresh_every<2:
            raise ValueError("fresh_every must be an integer >=2")
        self.fresh_every = fresh_every
        path = os.environ.get("ALPHA_MECHANISM_LEDGER")
        self.attempt_ledger = Path(path) if path else None
        self.attempt = 0
        if self.attempt_ledger and self.attempt_ledger.exists():
            for line in self.attempt_ledger.read_text().splitlines():
                row=json.loads(line)
                self.attempt=max(self.attempt,int(row["attempt"]))
        self.fresh_agents = []
        for theme in MECHANISMS:
            system = ("Design one NEW alpha from first principles. There are NO parent "
                      "programs, inherited insights, or performance examples. Explain "
                      "the economic mechanism and use only the permitted trailing inputs. "
                      "Explore: "+theme+". Return the complete executable code in the "
                      "structured code field; insights_used must be empty.\n\n"+
                      self.problem_context.task_description)
            self.fresh_agents.append(MutationAgent(
                llm=self.llm_wrapper, system_prompt=system,
                user_prompt_template="Create one independent alpha. Parent count: {count}.\n{parent_blocks}",
                mutation_mode="rewrite",task_description=self.problem_context.task_description,
                metrics_context=self.metrics_context))

    def _record(self, row):
        if self.attempt_ledger:
            self.attempt_ledger.parent.mkdir(parents=True,exist_ok=True)
            with self.attempt_ledger.open("a") as f:
                f.write(json.dumps(row,sort_keys=True)+"\n")

    async def mutate_single(self, selected_parents, memory_instructions=None):
        # Before the first await: a single engine assigns unique concurrent slots.
        self.attempt += 1
        attempt = self.attempt
        fresh = attempt % self.fresh_every == 0
        kind = "fresh_mechanism" if fresh else "parent_mutation"
        index = (attempt//self.fresh_every-1) % len(MECHANISMS)
        info = {"attempt":attempt,"generation_kind":kind,
                "mechanism":MECHANISMS[index] if fresh else None}
        self._record({**info,"event":"started"})
        try:
            if not fresh:
                spec = await super().mutate_single(selected_parents,memory_instructions)
                if spec:
                    spec.metadata.update(info)
            else:
                result = await self.fresh_agents[index].arun(input=[],mutation_mode="rewrite")
                code = result.get("code","").strip()
                if not code:
                    raise MutationError("Fresh mechanism response contained no code")
                if self.strip_comments_and_docstrings:
                    code = self._canonicalize_code(code)
                metadata = {**info, "parent_roles":{"exploit":None,"explore":None,"inspirations":[]},
                            "memory_used":False}
                for key,value in [(MutationSpec.META_MODEL,result.get("model_used") or self.llm_wrapper.get_last_model()),
                                  (MutationSpec.META_OUTPUT,result.get("structured_output")),
                                  (MutationSpec.META_PROMPT_ID,result.get("prompt_id"))]:
                    if value is not None:metadata[key]=value
                spec = MutationSpec(code=code,parents=[],name="Independent mechanism",metadata=metadata)
            self._record({**info,"event":"generated" if spec else "empty"})
            return spec
        except BaseException as exc:
            self._record({**info,"event":"failed","error_type":type(exc).__name__})
            raise
