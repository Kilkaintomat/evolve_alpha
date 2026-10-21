from abc import ABC, abstractmethod
from collections.abc import Iterator
from itertools import combinations
import random

from loguru import logger

from gigaevo.programs.program import Program


class ParentSelector(ABC):
    """Abstract base class for selecting parents for mutation."""

    @abstractmethod
    def create_parent_iterator(
        self, available_parents: list[Program]
    ) -> Iterator[list[Program]]:
        """Create an iterator that yields parent selections.

        Args:
            available_parents: List of programs available for selection

        Returns:
            Iterator that yields selected parents for mutation
        """


class RandomParentSelector(ParentSelector):
    """Randomly selects parents from the available pool."""

    def __init__(self, num_parents: int = 1):
        if num_parents < 1:
            raise ValueError(f"num_parents must be at least 1, got {num_parents}")
        self.num_parents = num_parents

    def create_parent_iterator(
        self, available_parents: list[Program]
    ) -> Iterator[list[Program]]:
        """Create iterator for random parent selection.

        Yields infinite random selections of parents (consumer controls limit via break).
        If fewer parents are available than requested, returns all available.
        """
        if not available_parents:
            return
        while True:
            yield random.sample(
                available_parents, min(self.num_parents, len(available_parents))
            )


class AllCombinationsParentSelector(ParentSelector):
    """Exhaustively iterates through all combinations of parents."""

    def __init__(self, num_parents: int = 1):
        if num_parents < 1:
            raise ValueError(f"num_parents must be at least 1, got {num_parents}")
        self.num_parents = num_parents

    def create_parent_iterator(
        self, available_parents: list[Program]
    ) -> Iterator[list[Program]]:
        """Create iterator for all combinations of parents.

        Yields all possible combinations of the requested number of parents.
        Combinations are shuffled for randomness.
        If fewer parents are available than requested, yields all available parents once.
        """
        if not available_parents:
            return

        parents_copy = available_parents.copy()
        random.shuffle(parents_copy)

        if len(parents_copy) < self.num_parents:
            logger.info(
                f"[AllCombinationsParentSelector] Only {len(parents_copy)} parents available, yielding all"
            )
            yield parents_copy
            return

        for combo in combinations(parents_copy, self.num_parents):
            yield list(combo)


class RoleBasedParentSelector(ParentSelector):
    """Role-structured parent selection: exploit + explore (+ inspirations).

    Motivated by ShinkaEvolve / AlphaEvolve parent sampling (2026-07 exp_9
    audit: ~90% of mutations circled one residual-momentum family under
    random pairing). Every selection yields EXACTLY two real parents,
    role-tagged on copies:

    * exploit — sampled stochastically with weight
      ``s_i = sigmoid(lambda_ * (F_i - median(F)))`` over the slate
      (same fitness shaping as ``WeightedEliteSelector``);
    * explore — the remaining slate program with the lowest
      ``lineage.child_count`` (ties broken randomly), i.e. the rarest-used
      mutation source in the epoch slate;
    * inspirations — up to ``num_inspirations`` further slate programs
      (1 top-fitness + random others) serialized as *context only* into the
      exploit copy's ``mutation_context`` metadata. They are NEVER yielded:
      the engine appends the child to every yielded parent's lineage
      (engine/mutation.py), so yielding an inspiration would inflate its
      child_count and corrupt family/novelty metrics.

    Roles are tagged on ``model_copy`` copies carrying FRESH metadata dicts;
    the shared cached slate objects (steady-state ``_cached_elites``) are
    never mutated. Everything written into metadata is JSON-native
    (strings / lists of strings) so children stay on the fast JSON
    serialization path.
    """

    # Canonical metadata keys written on parent copies (read by
    # RoleAwareLLMMutationOperator) — use these instead of bare strings.
    ROLE_METADATA_KEY = "parent_role"
    INSPIRATION_IDS_METADATA_KEY = "inspiration_ids"

    ROLE_EXPLOIT = "exploit"
    ROLE_EXPLORE = "explore"

    INSPIRATIONS_HEADER = (
        "INSPIRATIONS (context only — do NOT treat as parents):"
    )

    def __init__(
        self,
        fitness_key: str,
        fitness_key_higher_is_better: bool = True,
        num_inspirations: int = 2,
        lambda_: float = 10.0,
        num_parents: int = 2,
    ):
        if num_inspirations < 0:
            raise ValueError(
                f"num_inspirations must be >= 0, got {num_inspirations}"
            )
        self.fitness_key = fitness_key
        self.higher_is_better = fitness_key_higher_is_better
        self.num_inspirations = num_inspirations
        self.lambda_ = lambda_
        # Accepted for Hydra-composition compatibility only: the composed
        # parent_selector node inherits ``num_parents: ${num_parents}`` from
        # config/evolution/default.yaml, and recursive instantiation passes
        # it here. The selector ALWAYS yields exactly 2 real parents
        # (exploit + explore) regardless of this value.
        self.num_parents = num_parents
        if num_parents != 2:
            logger.warning(
                "[RoleBasedParentSelector] num_parents={} is ignored — this "
                "selector always yields exactly 2 real parents "
                "(exploit + explore)",
                num_parents,
            )

    def create_parent_iterator(
        self, available_parents: list[Program]
    ) -> Iterator[list[Program]]:
        """Create an infinite iterator yielding ``[exploit_copy, explore_copy]``.

        Degrades like AllCombinationsParentSelector: yields nothing for an
        empty slate; yields the single program once for a 1-element slate.
        The fitness median and the child-count snapshot are computed once per
        call; each yield re-samples exploit and inspirations (the engine
        consumes ``limit=1`` per mutation, so per-epoch pair diversity comes
        from re-sampling).
        """
        # Deferred imports keep module import light (repo convention).
        import numpy as np
        from scipy.special import expit

        from gigaevo.evolution.strategies.utils import (
            weighted_sample_without_replacement,
        )

        if not available_parents:
            return

        if len(available_parents) == 1:
            logger.info(
                "[RoleBasedParentSelector] Only 1 parent available, yielding it once"
            )
            yield [available_parents[0]]
            return

        slate = list(available_parents)
        fitnesses = np.asarray(
            [self._signed_fitness(p) for p in slate], dtype=np.float64
        )
        median_f = float(np.median(fitnesses))
        # Exploit weighting reuses the WeightedEliteSelector fitness shaping:
        # s_i = sigmoid(lambda_ * (F_i - median(F))).
        exploit_weights = expit(self.lambda_ * (fitnesses - median_f)).tolist()
        # Snapshot child counts once per call — the slate is frozen for the
        # epoch and selection must not depend on mid-epoch lineage updates.
        children_of = {p.id: p.lineage.child_count for p in slate}

        while True:
            exploit = weighted_sample_without_replacement(
                slate, exploit_weights, 1
            )[0]
            remaining = [p for p in slate if p.id != exploit.id]
            min_children = min(children_of[p.id] for p in remaining)
            explore = random.choice(
                [p for p in remaining if children_of[p.id] == min_children]
            )
            rest = [p for p in remaining if p.id != explore.id]
            inspirations = self._pick_inspirations(rest)

            logger.debug(
                "[RoleBasedParentSelector] exploit={} explore={} inspirations={}",
                exploit.short_id,
                explore.short_id,
                [p.short_id for p in inspirations],
            )

            yield [
                self._tagged_copy(exploit, self.ROLE_EXPLOIT, inspirations),
                self._tagged_copy(explore, self.ROLE_EXPLORE, None),
            ]

    def _signed_fitness(self, program: Program) -> float:
        """Fitness value oriented so that higher is always better."""
        if self.fitness_key not in program.metrics:
            raise ValueError(
                f"Missing fitness key '{self.fitness_key}' in program {program.id}"
            )
        value = program.metrics[self.fitness_key]
        return value if self.higher_is_better else -value

    def _pick_inspirations(self, pool: list[Program]) -> list[Program]:
        """Up to ``num_inspirations`` context programs: 1 top-fitness + random."""
        if self.num_inspirations <= 0 or not pool:
            return []
        top = max(pool, key=self._signed_fitness)
        picked = [top]
        rest = [p for p in pool if p.id != top.id]
        extra = min(self.num_inspirations - 1, len(rest))
        if extra > 0:
            picked.extend(random.sample(rest, extra))
        return picked

    def _tagged_copy(
        self,
        program: Program,
        role: str,
        inspirations: list[Program] | None,
    ) -> Program:
        """Copy *program* with role-tagged, JSON-native metadata.

        The copy gets a FRESH metadata dict (a bare ``model_copy`` would
        share the dict with the cached slate object). The existing rich
        ``mutation_context`` survives: the role header is prepended and the
        INSPIRATIONS block (exploit copy only) is appended.
        """
        from gigaevo.evolution.mutation.constants import (
            MUTATION_CONTEXT_METADATA_KEY,
        )

        parts = [self._role_header(role)]
        existing_context = program.metadata.get(MUTATION_CONTEXT_METADATA_KEY)
        if existing_context:
            parts.append(str(existing_context))

        new_metadata: dict = {
            **program.metadata,
            self.ROLE_METADATA_KEY: role,
        }
        if inspirations is not None:
            if inspirations:
                parts.append(self._inspirations_block(inspirations))
            new_metadata[self.INSPIRATION_IDS_METADATA_KEY] = [
                p.id for p in inspirations
            ]
        new_metadata[MUTATION_CONTEXT_METADATA_KEY] = "\n\n".join(parts)
        return program.model_copy(update={"metadata": new_metadata})

    def _role_header(self, role: str) -> str:
        """Distinguishing role line rendered at the top of the parent block."""
        if role == self.ROLE_EXPLOIT:
            return (
                "ROLE: exploit — high-fitness parent (fitness-weighted pick). "
                "Primary target: refine and strengthen this program."
            )
        return (
            "ROLE: explore — rarely-used parent (lowest child count in the "
            "slate). Mine it for mechanisms underrepresented in recent "
            "mutations."
        )

    def _inspirations_block(self, inspirations: list[Program]) -> str:
        """Serialize inspirations (id + fitness + code) as prompt context."""
        lines = [self.INSPIRATIONS_HEADER]
        for i, program in enumerate(inspirations):
            fitness = program.metrics.get(self.fitness_key)
            fitness_text = f"{fitness:.4f}" if fitness is not None else "n/a"
            lines.append(
                f"\n[Inspiration {i + 1}] id={program.short_id} "
                f"{self.fitness_key}={fitness_text}\n"
                f"```python\n{program.code}\n```"
            )
        return "\n".join(lines)
