"""Unit tests for RoleBasedParentSelector (phase 01-parent-roles, plan 01-01).

Motivation (2026-07 exp_9 audit): under AllCombinationsParentSelector ~90% of
mutations circled a single residual-momentum family. SEL-01/SEL-02 replace the
random elite pair with structured roles: exploit (fitness-weighted, sigmoid
shaping as in WeightedEliteSelector) + explore (lowest lineage.child_count in
the slate) + up to 2 inspirations that ride as prompt context only.

Safety invariants under test (threat register T-1-01..T-1-03):
* inspirations NEVER appear in the yielded parent list — the engine appends
  the child to every yielded parent's lineage (engine/mutation.py:107-112),
  so a yielded inspiration would inflate child_count and corrupt the VER-01
  family metrics;
* roles are tagged on model_copy copies with fresh metadata dicts — the
  shared cached epoch slate (steady_state._cached_elites) must stay untouched;
* everything the selector writes into metadata is JSON-native, keeping the
  child on the fast Redis JSON serialization path (program.py:171-178).
"""

from __future__ import annotations

from itertools import islice
from pathlib import Path
import random
import sys
import uuid

# gigaevo is installed editable from the main checkout; put this checkout's
# copy first so the code under test is the one in this working tree.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

from gigaevo.evolution.mutation.constants import (  # noqa: E402
    MUTATION_CONTEXT_METADATA_KEY,
)
from gigaevo.evolution.mutation.parent_selector import (  # noqa: E402
    AllCombinationsParentSelector,
    ParentSelector,
    RandomParentSelector,
    RoleBasedParentSelector,
)
from gigaevo.programs.program import (  # noqa: E402
    Lineage,
    Program,
    _metadata_is_json_native,
)

FITNESS_KEY = "fitness"

ROLE_KEY = RoleBasedParentSelector.ROLE_METADATA_KEY
INSP_KEY = RoleBasedParentSelector.INSPIRATION_IDS_METADATA_KEY


def _mk_program(
    fitness: float,
    n_children: int = 0,
    context: str | None = None,
) -> Program:
    """Synthetic archive elite with a given fitness and child count."""
    metadata: dict = {}
    if context is not None:
        metadata[MUTATION_CONTEXT_METADATA_KEY] = context
    return Program(
        code="def entrypoint(panel):\n    return panel\n",
        metrics={FITNESS_KEY: fitness},
        metadata=metadata,
        lineage=Lineage(children=[str(uuid.uuid4()) for _ in range(n_children)]),
    )


def _mk_slate(fitnesses: list[float], children: list[int]) -> list[Program]:
    assert len(fitnesses) == len(children)
    return [
        _mk_program(f, n_children=c, context=f"ORIG-CTX-{i}")
        for i, (f, c) in enumerate(zip(fitnesses, children))
    ]


def _selector(**overrides) -> RoleBasedParentSelector:
    kwargs: dict = {"fitness_key": FITNESS_KEY}
    kwargs.update(overrides)
    return RoleBasedParentSelector(**kwargs)


def _take(selector: RoleBasedParentSelector, slate: list[Program], n: int):
    return list(islice(selector.create_parent_iterator(slate), n))


class TestRoleBasedParentSelector:
    def test_existing_selectors_still_present(self):
        """Additive freeze guard: existing ABC and impls remain importable."""
        assert issubclass(RandomParentSelector, ParentSelector)
        assert issubclass(AllCombinationsParentSelector, ParentSelector)
        assert issubclass(RoleBasedParentSelector, ParentSelector)

    def test_empty_slate_yields_nothing(self):
        assert list(_selector().create_parent_iterator([])) == []

    def test_single_parent_yielded_once(self):
        """Degradation as in AllCombinationsParentSelector: one yield, stop."""
        program = _mk_program(1.0)
        got = list(_selector().create_parent_iterator([program]))
        assert len(got) == 1
        assert [p.id for p in got[0]] == [program.id]

    def test_yields_exactly_two_parents_with_roles(self):
        random.seed(7)
        slate = _mk_slate([3.0, 2.0, 1.0, 0.5, 0.1], [4, 3, 2, 1, 0])
        for selection in _take(_selector(), slate, 10):
            assert len(selection) == 2
            exploit_copy, explore_copy = selection
            assert exploit_copy.metadata[ROLE_KEY] == "exploit"
            assert explore_copy.metadata[ROLE_KEY] == "explore"
            assert exploit_copy.id != explore_copy.id
            slate_ids = {p.id for p in slate}
            assert exploit_copy.id in slate_ids
            assert explore_copy.id in slate_ids

    def test_explore_has_min_child_count_among_remaining(self):
        """SEL-01: explore = lowest lineage.child_count excluding exploit."""
        random.seed(11)
        slate = _mk_slate([5.0, 4.0, 3.0, 2.0, 1.0], [7, 5, 3, 1, 9])
        children_of = {p.id: p.lineage.child_count for p in slate}
        for exploit_copy, explore_copy in _take(_selector(), slate, 30):
            remaining = [p for p in slate if p.id != exploit_copy.id]
            expected_min = min(children_of[p.id] for p in remaining)
            assert children_of[explore_copy.id] == expected_min

    def test_inspirations_never_in_yielded_parents(self):
        """T-1-02 / VER-01 guard: inspiration ids stay out of the parent list.

        Every yielded parent gets the child added to its lineage by the
        engine; a yielded inspiration would inflate its child_count.
        """
        random.seed(13)
        slate = _mk_slate(
            [6.0, 5.0, 4.0, 3.0, 2.0, 1.0], [0, 1, 2, 3, 4, 5]
        )
        slate_ids = {p.id for p in slate}
        saw_inspirations = False
        for selection in _take(_selector(num_inspirations=2), slate, 40):
            assert len(selection) == 2
            yielded_ids = {p.id for p in selection}
            inspiration_ids = selection[0].metadata[INSP_KEY]
            assert isinstance(inspiration_ids, list)
            assert len(inspiration_ids) <= 2
            for insp_id in inspiration_ids:
                assert isinstance(insp_id, str)
                assert insp_id in slate_ids
                assert insp_id not in yielded_ids
            if inspiration_ids:
                saw_inspirations = True
        assert saw_inspirations

    def test_slate_originals_not_mutated(self):
        """T-1-01 guard: role tags live on copies, cached slate untouched."""
        random.seed(17)
        slate = _mk_slate([4.0, 3.0, 2.0, 1.0], [3, 2, 1, 0])
        original_contexts = {
            p.id: p.metadata[MUTATION_CONTEXT_METADATA_KEY] for p in slate
        }
        selections = _take(_selector(), slate, 20)
        for exploit_copy, explore_copy in selections:
            # Copies are distinct objects with their own metadata dicts.
            for copy in (exploit_copy, explore_copy):
                original = next(p for p in slate if p.id == copy.id)
                assert copy is not original
                assert copy.metadata is not original.metadata
        for program in slate:
            assert ROLE_KEY not in program.metadata
            assert INSP_KEY not in program.metadata
            assert (
                program.metadata[MUTATION_CONTEXT_METADATA_KEY]
                == original_contexts[program.id]
            )

    def test_copy_metadata_json_native(self):
        """T-1-03 guard: fast JSON path, no Program objects in metadata."""
        random.seed(19)
        slate = _mk_slate([5.0, 4.0, 3.0, 2.0, 1.0], [0, 1, 2, 3, 4])
        for exploit_copy, explore_copy in _take(_selector(), slate, 10):
            assert _metadata_is_json_native(exploit_copy.metadata)
            assert _metadata_is_json_native(explore_copy.metadata)

    def test_role_header_in_both_copies(self):
        """01-04 prompt-dump contract: distinguishing ROLE lines per copy."""
        random.seed(23)
        slate = _mk_slate([3.0, 2.0, 1.0], [2, 1, 0])
        for exploit_copy, explore_copy in _take(_selector(), slate, 10):
            assert "ROLE: exploit" in exploit_copy.metadata[
                MUTATION_CONTEXT_METADATA_KEY
            ]
            assert "ROLE: explore" in explore_copy.metadata[
                MUTATION_CONTEXT_METADATA_KEY
            ]

    def test_existing_mutation_context_preserved(self):
        """Role header is added on top of, not instead of, the rich context."""
        random.seed(29)
        slate = _mk_slate([3.0, 2.0, 1.0, 0.5], [3, 2, 1, 0])
        for exploit_copy, explore_copy in _take(_selector(), slate, 10):
            for copy in (exploit_copy, explore_copy):
                index = next(
                    i for i, p in enumerate(slate) if p.id == copy.id
                )
                assert (
                    f"ORIG-CTX-{index}"
                    in copy.metadata[MUTATION_CONTEXT_METADATA_KEY]
                )

    def test_inspirations_block_marked_and_exploit_only(self):
        """SEL-02: labelled INSPIRATIONS block on the exploit copy only."""
        random.seed(31)
        slate = _mk_slate(
            [6.0, 5.0, 4.0, 3.0, 2.0, 1.0], [0, 0, 0, 0, 0, 0]
        )
        marker = "INSPIRATIONS (context only"
        for exploit_copy, explore_copy in _take(
            _selector(num_inspirations=2), slate, 10
        ):
            assert marker in exploit_copy.metadata[MUTATION_CONTEXT_METADATA_KEY]
            assert (
                marker not in explore_copy.metadata[MUTATION_CONTEXT_METADATA_KEY]
            )

    def test_two_parent_slate_has_no_inspirations(self):
        """With len(slate)==2 nothing is left over for inspirations."""
        random.seed(37)
        slate = _mk_slate([2.0, 1.0], [1, 0])
        for exploit_copy, explore_copy in _take(_selector(), slate, 10):
            assert exploit_copy.metadata[INSP_KEY] == []
            assert (
                "INSPIRATIONS"
                not in exploit_copy.metadata[MUTATION_CONTEXT_METADATA_KEY]
            )

    def test_num_inspirations_zero(self):
        random.seed(41)
        slate = _mk_slate([4.0, 3.0, 2.0, 1.0], [0, 0, 0, 0])
        for exploit_copy, _ in _take(_selector(num_inspirations=0), slate, 5):
            assert exploit_copy.metadata[INSP_KEY] == []
            assert (
                "INSPIRATIONS"
                not in exploit_copy.metadata[MUTATION_CONTEXT_METADATA_KEY]
            )

    def test_iterator_is_infinite(self):
        """Like RandomParentSelector: consumer controls the limit."""
        random.seed(43)
        slate = _mk_slate([3.0, 2.0, 1.0], [0, 0, 0])
        assert len(_take(_selector(), slate, 50)) == 50

    def test_exploit_resampled_across_yields(self):
        """Each yield re-samples exploit — pairs vary within an epoch."""
        random.seed(47)
        slate = _mk_slate([1.0, 1.0, 1.0, 1.0, 1.0], [0, 0, 0, 0, 0])
        exploit_ids = {
            exploit.id for exploit, _ in _take(_selector(), slate, 50)
        }
        assert len(exploit_ids) > 1

    def test_exploit_prefers_high_fitness(self):
        """Sigmoid weighting: higher fitness is exploited more often."""
        random.seed(53)
        slate = _mk_slate([1.0, 0.0, -1.0], [0, 0, 0])
        counts = {p.id: 0 for p in slate}
        for exploit, _ in _take(_selector(lambda_=10.0), slate, 300):
            counts[exploit.id] += 1
        top, mid, low = (counts[p.id] for p in slate)
        assert top > mid > low

    def test_fitness_sign_respected_when_lower_is_better(self):
        """fitness_key_higher_is_better=False flips the exploit preference."""
        random.seed(59)
        slate = _mk_slate([1.0, 0.0, -1.0], [0, 0, 0])
        counts = {p.id: 0 for p in slate}
        selector = _selector(fitness_key_higher_is_better=False, lambda_=10.0)
        for exploit, _ in _take(selector, slate, 300):
            counts[exploit.id] += 1
        top, mid, low = (counts[p.id] for p in slate)
        assert low > mid > top

    def test_num_parents_accepted_but_ignored(self):
        """Hydra-composition compatibility (integration finding, 01-02 gate).

        The composed parent_selector node inherits
        ``num_parents: ${num_parents}`` from config/evolution/default.yaml,
        so the constructor must accept it — while ALWAYS yielding exactly
        2 real parents regardless of the value.
        """
        random.seed(61)
        slate = _mk_slate([3.0, 2.0, 1.0, 0.5], [3, 2, 1, 0])
        for num_parents in (2, 3):
            selector = _selector(num_parents=num_parents)
            assert selector.num_parents == num_parents
            for selection in _take(selector, slate, 5):
                assert len(selection) == 2

    def test_missing_fitness_key_raises(self):
        """Same contract as WeightedEliteSelector: missing key is an error."""
        broken = Program(
            code="def entrypoint(panel):\n    return panel\n",
            metrics={"other": 1.0},
        )
        slate = [_mk_program(1.0), broken]
        iterator = _selector().create_parent_iterator(slate)
        try:
            next(iterator)
        except ValueError as exc:
            assert FITNESS_KEY in str(exc)
        else:  # pragma: no cover - defensive
            raise AssertionError("expected ValueError for missing fitness key")
