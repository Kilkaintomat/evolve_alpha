"""Orphan-loop fix 2026-07-03: status-set drift repair (exp_9 wedge).

A crash or lost write between the program-object update and the status-set
update leaves an id in a stale set (running) while the object already says
discarded. The DagScheduler then re-detects the same orphan every launch cycle,
set_program_state skips ("already in state discarded"), nothing repairs the
set, and epochs wedge behind the phantom in-flight ids (exp_9 2026-07-03:
8 ids x 287 cycles, 40+ min without an epoch).

The contract under test: a SKIPPED transition must still reconcile status-set
membership with the object state.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

REDIS_URL = "redis://localhost:6391/63"
PREFIX = "testrepair"


def _redis_up() -> bool:
    import redis as sync_redis
    try:
        sync_redis.Redis(port=6391, socket_connect_timeout=1).ping()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _redis_up(), reason="redis :6391 not running")


@pytest.fixture()
def clean_db():
    import redis as sync_redis
    r = sync_redis.Redis(port=6391, db=63)
    for k in r.scan_iter(f"{PREFIX}:*"):
        r.delete(k)
    yield
    for k in r.scan_iter(f"{PREFIX}:*"):
        r.delete(k)


def test_skipped_transition_repairs_stale_running_set(clean_db):
    from gigaevo.database.redis.config import RedisProgramStorageConfig
    from gigaevo.database.redis_program_storage import RedisProgramStorage
    from gigaevo.database.state_manager import ProgramStateManager
    from gigaevo.programs.program import Program
    from gigaevo.programs.program_state import ProgramState

    async def scenario():
        import redis.asyncio as aioredis

        cfg = RedisProgramStorageConfig(redis_url=REDIS_URL, key_prefix=PREFIX)
        storage = RedisProgramStorage(cfg)
        p = Program(code="x = 1", state=ProgramState.DISCARDED)
        await storage.add(p)

        # Simulate the observed drift: object says discarded, id ALSO sits in
        # the running set (the scheduler's orphan detector reads this set).
        r = aioredis.from_url(REDIS_URL)
        await r.sadd(f"{PREFIX}:status:running", p.id)

        # The orphan handler's exact call: discard an already-discarded program.
        mgr = ProgramStateManager(storage)
        await mgr.set_program_state(p, ProgramState.DISCARDED)

        in_running = await r.sismember(f"{PREFIX}:status:running", p.id)
        in_discarded = await r.sismember(f"{PREFIX}:status:discarded", p.id)
        await r.aclose()
        await storage.close()
        return bool(in_running), bool(in_discarded)

    in_running, in_discarded = asyncio.run(scenario())
    assert not in_running, "skipped transition must srem the stale running entry"
    assert in_discarded, "object-state set membership must be preserved"


class TestMetricsTrackerChunkedMget:
    """exp_10 startup wedge 2026-07-03: the tracker's first drain MGETs every
    program in one command (1656 x 9.6MB = 16GB reply) and the main thread
    grinds on the parse for tens of minutes. The contract: storage.mget from
    the tracker is called in bounded chunks."""

    def test_first_drain_mgets_in_bounded_chunks(self):
        from gigaevo.utils.metrics_tracker import MGET_CHUNK, MetricsTracker

        calls: list[int] = []

        class StubStorage:
            async def get_all_program_ids(self):
                return [f"id{i}" for i in range(437)]

            async def mget(self, ids, exclude=None):
                calls.append(len(ids))
                return []  # nothing processed; we only assert call shapes

        class StubWriter:
            def bind(self, **kw):
                return self

            def write(self, *a, **kw):
                pass

        tracker = MetricsTracker.__new__(MetricsTracker)
        tracker._storage = StubStorage()
        tracker._seen_ids = set()
        tracker._seen_fitness = {}
        asyncio.run(tracker._drain_once())

        assert calls, "drain must fetch the new ids"
        assert max(calls) <= MGET_CHUNK
        assert sum(calls) == 437
