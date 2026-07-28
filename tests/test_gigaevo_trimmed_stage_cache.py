"""Archive corruption 2026-07-24: a trimmed stage output was still a DAG cache hit.

Commit 43762b6 set ``output = None`` on any stage result whose serialized output
exceeded 2 MB before writing a program to Redis, and left ``status = COMPLETED``.
``DAGAutomata.get_ready_stages`` reads that status plus the stored ``input_hash``,
so on the next epoch refresh AddContext was reported cached, the market panel was
never rebuilt, ``CallProgramFunction`` called the candidate with 0 arguments,
and ``validate()`` wrote sentinel metrics (fitness = -100) over an accepted elite.

Verified case, ``experiments/logs/exp_17_run.log``: program 6bdad0a3 scored
fitness 4.0150 and filled new MAP cell (7, 8, 0) at 12:55:42; its refresh at
12:57:39 logged "Stages CACHED (skipped execution): ['AddContext', ...]" and
"CallProgramFunction SubprocessError FAILED (exit=1)"; at 12:58:05 the archive
selector compared it as new=-100.000, current=-100.000. Blast radius across the
July 24 runs: 492 / 455 / 415 sentinel assignments in exp_17 / exp_18 / exp_19.

Contracts under test:
1. A stage result whose output was dropped for persistence never satisfies a DAG
   cache hit, while an untouched result still does.
2. ``CallProgramFunction`` refuses to run when the DAG wires a context input and
   the value arrives as None, and still calls with zero arguments when no context
   edge exists.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

from gigaevo.database.redis_program_storage import (  # noqa: E402
    _MAX_PERSIST_OUTPUT_BYTES,
    _drop_oversized_stage_results,
)
from gigaevo.programs.dag.automata import DAGAutomata, DataFlowEdge  # noqa: E402
from gigaevo.programs.program import (  # noqa: E402
    Program,
    ProgramStageResult,
    StageState,
)
from gigaevo.programs.stages.common import Box  # noqa: E402
from gigaevo.programs.stages.python_executors.execution import (  # noqa: E402
    CallFileFunction,
    CallProgramFunction,
)
from gigaevo.utils.json import dumps as _dumps  # noqa: E402
from gigaevo.utils.json import loads as _loads  # noqa: E402

# Size of the fake panel carried by the AddContext stage result. Its base64
# pickle lands above 4 MB, so it crosses the 2 MB persist threshold the same way
# the real ~13 MB market panel does.
_PANEL_BYTES = 3 * 1024 * 1024

_CANDIDATE_CODE = "def entrypoint(panel):\n    return panel\n"
_CONTEXT_FILE = "def build_context():\n    return {}\n"


def _context_path(tmp_path: Path) -> Path:
    """Write the file CallFileFunction reads at construction time."""
    path = tmp_path / "context.py"
    path.write_text(_CONTEXT_FILE, encoding="utf-8")
    return path


def _automata(tmp_path: Path, *, with_context_edge: bool) -> DAGAutomata:
    """Build the two-node slice of the alpha_factors pipeline that carries the bug.

    with_context_edge=False registers only CallProgramFunction, which is the
    topology DefaultPipelineBuilder produces for non-contextual problems.
    """
    call = CallProgramFunction(function_name="entrypoint", timeout=5.0)
    if not with_context_edge:
        return DAGAutomata.build(
            nodes={"CallProgramFunction": call}, data_flow_edges=[]
        )
    return DAGAutomata.build(
        nodes={
            "AddContext": CallFileFunction(path=_context_path(tmp_path), timeout=5.0),
            "CallProgramFunction": call,
        },
        data_flow_edges=[
            DataFlowEdge.create(
                source="AddContext",
                destination="CallProgramFunction",
                input_name="context",
            )
        ],
    )


def _program_with_panel() -> Program:
    """A DONE program whose AddContext result is a cache hit before persistence.

    input_hash carries what InputHashCache.on_complete stores in production, and
    that value is what makes should_rerun return False on the next refresh.
    """
    res = ProgramStageResult.success(output=Box[Any](data="x" * _PANEL_BYTES))
    res.input_hash = CallFileFunction.compute_hash_from_inputs({})
    return Program(code=_CANDIDATE_CODE, stage_results={"AddContext": res})


class TestTrimmedStageOutputIsNotCached:
    def test_untrimmed_result_is_reported_cached(self, tmp_path):
        """Control: the cache mechanism itself is unchanged by this fix."""
        automata = _automata(tmp_path, with_context_edge=True)
        ready, cached = automata.get_ready_stages(
            _program_with_panel(), set(), set(), set()
        )
        assert "AddContext" in cached
        assert "AddContext" not in ready

    def test_oversized_output_entry_is_dropped_from_payload(self):
        raw = _program_with_panel().to_dict()
        assert (
            len(_dumps(raw["stage_results"]["AddContext"]["output"]))
            > _MAX_PERSIST_OUTPUT_BYTES
        )

        payload = _drop_oversized_stage_results(_program_with_panel().to_dict())
        assert "AddContext" not in payload["stage_results"]

    def test_redis_size_win_preserved(self):
        """The 43762b6 payload reduction survives: 4 MB in memory, under 1 MB persisted."""
        assert len(_dumps(_program_with_panel().to_dict())) > 3_000_000

        payload = _drop_oversized_stage_results(_program_with_panel().to_dict())
        assert len(_dumps(payload)) < 1_000_000

    def test_trimmed_program_reschedules_the_stage(self, tmp_path):
        automata = _automata(tmp_path, with_context_edge=True)
        payload = _drop_oversized_stage_results(_program_with_panel().to_dict())
        restored = Program.from_dict(_loads(_dumps(payload)))

        ready, cached = automata.get_ready_stages(restored, set(), set(), set())
        assert "AddContext" in ready
        assert "AddContext" not in cached


class TestMissingWiredContextFailsLoudly:
    def test_wired_inputs_populated_from_topology(self, tmp_path):
        automata = _automata(tmp_path, with_context_edge=True)
        assert automata.topology is not None
        assert automata.topology.nodes["CallProgramFunction"].wired_inputs == {"context"}

    def test_execute_fails_when_wired_context_is_none(self, tmp_path):
        """The guard raises before run_exec_runner, so no subprocess starts."""
        automata = _automata(tmp_path, with_context_edge=True)
        assert automata.topology is not None
        stage = automata.topology.nodes["CallProgramFunction"]
        stage.attach_inputs({})

        result = asyncio.run(stage.execute(Program(code=_CANDIDATE_CODE)))

        assert result.status is StageState.FAILED
        assert result.error is not None
        assert result.error.type == "MissingContextInputError"
        assert "context" in result.error.message
        assert "CallProgramFunction" in result.error.message

    def test_unwired_context_still_calls_with_zero_args(self, tmp_path):
        """Non-contextual problems keep working: entrypoint() takes no arguments."""
        automata = _automata(tmp_path, with_context_edge=False)
        assert automata.topology is not None
        stage = automata.topology.nodes["CallProgramFunction"]
        assert stage.wired_inputs == set()
        stage.attach_inputs({})

        args, kwargs = stage._build_call(Program(code="def entrypoint():\n    return 1\n"))

        assert list(args) == []
        assert kwargs == {}
