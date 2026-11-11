# Trading-specific extension by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin.
# Not part of upstream GigaEvo (MIT, Copyright (c) 2025 AI Research).
"""Role-aware LLM mutation operator (phase 01-parent-roles, SEL-05).

Thin, additive subclass of :class:`LLMMutationOperator`: delegates the whole
mutation to the parent class, then stamps the parents' selection roles
(exploit / explore / inspirations) into ``spec.metadata['parent_roles']``.
``Program.from_mutation_spec`` copies ``spec.metadata`` into the child, so
the roles land in the mutant's persisted metadata and are readable as plain
JSON from Redis by offline diversity tooling (VER-01/VER-02).

Pairs with :class:`RoleBasedParentSelector`, which tags roles on parent
copies (``metadata['parent_role']``) and stashes inspiration ids
(``metadata['inspiration_ids']``). Degrades gracefully for untagged parents
(positional fallback: parents[0]=exploit, parents[1]=explore).

Part of the sanctioned additive exception to the core-v1 freeze: a NEW file
only; ``mutation_operator.py`` stays byte-identical.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

from gigaevo.evolution.mutation.base import MutationSpec
from gigaevo.evolution.mutation.mutation_operator import LLMMutationOperator
from gigaevo.evolution.mutation.parent_selector import RoleBasedParentSelector
from gigaevo.programs.program import Program

#: Metadata key under which the child's parent roles are stored.
PARENT_ROLES_METADATA_KEY = "parent_roles"


class RoleAwareLLMMutationOperator(LLMMutationOperator):
    """LLMMutationOperator that records parent roles in child metadata."""

    def __init__(self, *, num_inspirations: int = 2, **kwargs: Any):
        """Accept all LLMMutationOperator kwargs plus ``num_inspirations``.

        ``num_inspirations`` mirrors the RoleBasedParentSelector config knob
        for log context only — the actual inspiration choice happens in the
        selector. Everything else is forwarded to ``LLMMutationOperator``.
        """
        super().__init__(**kwargs)
        self.num_inspirations = num_inspirations
        logger.info(
            "[RoleAwareLLMMutationOperator] Role stamping enabled "
            "(num_inspirations={})",
            num_inspirations,
        )

    @staticmethod
    def _build_parent_roles(parents: list[Program]) -> dict[str, Any]:
        """Map parent ids to their selection roles (pure helper, no LLM).

        Reads the ``parent_role`` tags and stashed ``inspiration_ids`` set by
        RoleBasedParentSelector on the parent copies; falls back to
        positional roles (parents[0]=exploit, parents[1]=explore) when tags
        are missing. Values are JSON-native only (strings / list of strings /
        None) so the child stays on the fast JSON serialization path.
        """
        exploit_id: str | None = None
        explore_id: str | None = None
        inspiration_ids: list[str] = []

        for parent in parents:
            role = parent.metadata.get(RoleBasedParentSelector.ROLE_METADATA_KEY)
            if role == RoleBasedParentSelector.ROLE_EXPLOIT and exploit_id is None:
                exploit_id = parent.id
            elif role == RoleBasedParentSelector.ROLE_EXPLORE and explore_id is None:
                explore_id = parent.id
            stashed = parent.metadata.get(
                RoleBasedParentSelector.INSPIRATION_IDS_METADATA_KEY
            )
            if stashed:
                for inspiration_id in stashed:
                    text = str(inspiration_id)
                    if text not in inspiration_ids:
                        inspiration_ids.append(text)

        # Positional fallback keeps stamping robust for untagged parents.
        if exploit_id is None and parents:
            exploit_id = parents[0].id
        if explore_id is None:
            for parent in parents:
                if parent.id != exploit_id:
                    explore_id = parent.id
                    break

        return {
            "exploit": exploit_id,
            "explore": explore_id,
            "inspirations": inspiration_ids,
        }

    async def mutate_single(
        self,
        selected_parents: list[Program],
        memory_instructions: str | None = None,
    ) -> MutationSpec | None:
        """Delegate to LLMMutationOperator, then stamp ``parent_roles``."""
        spec = await super().mutate_single(selected_parents, memory_instructions)
        if spec is None:
            return None

        roles = self._build_parent_roles(selected_parents)
        spec.metadata[PARENT_ROLES_METADATA_KEY] = roles

        exploit_id = roles.get("exploit") or ""
        explore_id = roles.get("explore") or ""
        logger.info(
            "[RoleAwareLLMMutationOperator] roles: exploit={} explore={} "
            "inspirations={}",
            exploit_id[:8] or "?",
            explore_id[:8] or "?",
            len(roles.get("inspirations", [])),
        )
        return spec
