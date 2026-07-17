"""Unit tests for RoleAwareLLMMutationOperator (phase 01-parent-roles, 01-01).

SEL-05: parent roles (exploit / explore / inspirations) must land in the
child's persisted metadata under ``parent_roles`` so offline diversity
tooling can attribute every mutant exactly.

No LLM and no network involved: ``_build_parent_roles`` is a pure helper,
and ``mutate_single`` is exercised by monkeypatching the parent class method
to return a canonical MutationSpec (async driven via asyncio.run — no
pytest-asyncio in this environment).
"""

from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import uuid

# gigaevo is installed editable from the main checkout; put this checkout's
# copy first so the code under test is the one in this working tree.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

from gigaevo.evolution.mutation.base import MutationSpec  # noqa: E402
from gigaevo.evolution.mutation.mutation_operator import (  # noqa: E402
    LLMMutationOperator,
)
from gigaevo.evolution.mutation.parent_selector import (  # noqa: E402
    RoleBasedParentSelector,
)
from gigaevo.evolution.mutation.role_operator import (  # noqa: E402
    PARENT_ROLES_METADATA_KEY,
    RoleAwareLLMMutationOperator,
)
from gigaevo.programs.program import (  # noqa: E402
    Program,
    _metadata_is_json_native,
)

ROLE_KEY = RoleBasedParentSelector.ROLE_METADATA_KEY
INSP_KEY = RoleBasedParentSelector.INSPIRATION_IDS_METADATA_KEY

CANONICAL_CODE = "def entrypoint(panel):\n    return panel\n"


def _mk_parent(
    role: str | None = None,
    inspiration_ids: list[str] | None = None,
) -> Program:
    metadata: dict = {}
    if role is not None:
        metadata[ROLE_KEY] = role
    if inspiration_ids is not None:
        metadata[INSP_KEY] = inspiration_ids
    return Program(code=CANONICAL_CODE, metadata=metadata)


def _operator() -> RoleAwareLLMMutationOperator:
    """Instance without running the heavy __init__ (agent/LLM wiring)."""
    return RoleAwareLLMMutationOperator.__new__(RoleAwareLLMMutationOperator)


def _patch_super_mutate(monkeypatch, spec_metadata: dict | None = None):
    """Replace LLMMutationOperator.mutate_single with a canonical stub."""

    async def fake_mutate_single(self, selected_parents, memory_instructions=None):
        return MutationSpec(
            code=CANONICAL_CODE,
            parents=selected_parents,
            name="LLM Mutation: stub",
            metadata=dict(spec_metadata or {}),
        )

    monkeypatch.setattr(LLMMutationOperator, "mutate_single", fake_mutate_single)


class TestRoleAwareLLMMutationOperator:
    def test_is_thin_subclass(self):
        assert issubclass(RoleAwareLLMMutationOperator, LLMMutationOperator)

    def test_build_parent_roles_from_tags(self):
        """Tags win over position: parents deliberately passed reversed."""
        insp_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        exploit = _mk_parent(role="exploit", inspiration_ids=insp_ids)
        explore = _mk_parent(role="explore")
        roles = RoleAwareLLMMutationOperator._build_parent_roles(
            [explore, exploit]
        )
        assert roles == {
            "exploit": exploit.id,
            "explore": explore.id,
            "inspirations": insp_ids,
        }
        assert _metadata_is_json_native({PARENT_ROLES_METADATA_KEY: roles})

    def test_build_parent_roles_positional_fallback(self):
        """Untagged parents degrade to exploit=parents[0], explore=parents[1]."""
        first = _mk_parent()
        second = _mk_parent()
        roles = RoleAwareLLMMutationOperator._build_parent_roles([first, second])
        assert roles == {
            "exploit": first.id,
            "explore": second.id,
            "inspirations": [],
        }

    def test_build_parent_roles_single_parent(self):
        """Degraded 1-parent slate: explore is absent (None), no crash."""
        only = _mk_parent()
        roles = RoleAwareLLMMutationOperator._build_parent_roles([only])
        assert roles["exploit"] == only.id
        assert roles["explore"] is None
        assert roles["inspirations"] == []
        assert _metadata_is_json_native({PARENT_ROLES_METADATA_KEY: roles})

    def test_mutate_single_stamps_parent_roles(self, monkeypatch):
        insp_ids = [str(uuid.uuid4())]
        exploit = _mk_parent(role="exploit", inspiration_ids=insp_ids)
        explore = _mk_parent(role="explore")
        _patch_super_mutate(monkeypatch, {"mutation_model": "stub-model"})

        spec = asyncio.run(_operator().mutate_single([exploit, explore]))

        assert spec is not None
        assert spec.metadata[PARENT_ROLES_METADATA_KEY] == {
            "exploit": exploit.id,
            "explore": explore.id,
            "inspirations": insp_ids,
        }
        # Existing operator metadata must survive the stamping.
        assert spec.metadata["mutation_model"] == "stub-model"

    def test_mutate_single_none_passthrough(self, monkeypatch):
        """If the parent operator produced nothing, stamp nothing."""

        async def fake_none(self, selected_parents, memory_instructions=None):
            return None

        monkeypatch.setattr(LLMMutationOperator, "mutate_single", fake_none)
        result = asyncio.run(
            _operator().mutate_single([_mk_parent("exploit"), _mk_parent("explore")])
        )
        assert result is None

    def test_child_carries_parent_roles_json_native(self, monkeypatch):
        """SEL-05 end-to-end seam: spec.metadata -> Program.from_mutation_spec.

        The child must carry parent_roles and stay on the fast JSON
        serialization path (program.py:171-178) so the smoke script can read
        plain JSON from Redis.
        """
        insp_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        exploit = _mk_parent(role="exploit", inspiration_ids=insp_ids)
        explore = _mk_parent(role="explore")
        _patch_super_mutate(monkeypatch, {"mutation_model": "stub-model"})

        spec = asyncio.run(_operator().mutate_single([exploit, explore]))
        child = Program.from_mutation_spec(spec)

        assert child.metadata[PARENT_ROLES_METADATA_KEY] == {
            "exploit": exploit.id,
            "explore": explore.id,
            "inspirations": insp_ids,
        }
        assert _metadata_is_json_native(child.metadata)
        assert set(child.lineage.parents) == {exploit.id, explore.id}
