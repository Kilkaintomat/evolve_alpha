"""Optional diverse cell pools, plugged into Hydra without changing gigaevo."""
from __future__ import annotations

import asyncio
import base64
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path

import numpy as np

SIGNATURE_KEY = "cell_signal_v1"
MAX_SAMPLES = 2048
MIN_OVERLAP = 64


def policy() -> dict:
    capacity = int(os.getenv("ALPHA_CELL_CAPACITY", "1"))
    corr = float(os.getenv("ALPHA_CELL_MAX_CORR", "0.95"))
    if not 1 <= capacity <= 32 or not math.isfinite(corr) or not 0 < corr <= 1:
        raise ValueError("cell-capacity: integer 1..32; cell-max-corr: number in (0,1]")
    if capacity == 1:
        return {"capacity": 1}
    return {"capacity": capacity, "max_abs_corr": corr, "samples": MAX_SAMPLES,
            "min_overlap": MIN_OVERLAP,
            "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


@lru_cache(maxsize=1)
def _template():
    """Fixed train coordinates, shared by every candidate in this run."""
    from alpha_factors.context import build_context
    from foundation.splits import SIM_START, TRAIN_END
    from foundation.trading_calendar import metric_mask
    from foundation.universe import liquid_mask

    mask = liquid_mask(build_context()).sort_index().sort_index(axis=1)
    mask = mask.loc[(mask.index >= SIM_START) & (mask.index.normalize() <= TRAIN_END)
                    & metric_mask(mask.index)]
    positions = np.flatnonzero(mask.to_numpy())
    positions = positions[np.linspace(0, len(positions) - 1, min(MAX_SAMPLES, len(positions)), dtype=int)]
    rows, cols = np.unravel_index(positions, mask.shape)
    # Only rank sampled rows, but retain their entire cross-section.
    unique_rows, rows = np.unique(rows, return_inverse=True)
    mask = mask.iloc[unique_rows]
    labels = [(str(mask.index[r]), str(mask.columns[c])) for r, c in zip(rows, cols)]
    digest = hashlib.sha256(repr(labels).encode()).hexdigest()
    return mask, rows, cols, digest


def signal_signature(result) -> dict:
    from factor_research.leakcheck import _to_wide
    mask, rows, cols, digest = _template()
    frame = _to_wide(result).reindex(index=mask.index, columns=mask.columns).where(mask)
    ranks = frame.rank(axis=1, pct=True)
    # Center per bar: sign inversion stays a clone even when universe size varies.
    ranks = ranks.sub(ranks.mean(axis=1), axis=0).to_numpy()[rows, cols].astype("<f4")
    return {"coordinates": digest, "values": base64.b64encode(ranks.tobytes()).decode()}


def _values(signature):
    return np.frombuffer(base64.b64decode(signature["values"], validate=True), dtype="<f4")


def usable(signature):
    if not signature:
        return False
    values = _values(signature)
    finite = values[np.isfinite(values)]
    return len(finite) >= MIN_OVERLAP and np.std(finite) > 1e-8


def distinct(left, right, max_corr):
    """Unknown similarity is not evidence of diversity. Opposite signs are clones."""
    if not left or not right or left["coordinates"] != right["coordinates"]:
        return False
    a, b = _values(left), _values(right)
    if a.shape != b.shape:
        return False
    valid = np.isfinite(a) & np.isfinite(b)
    if valid.sum() < MIN_OVERLAP:
        return False
    a, b = a[valid].astype(float), b[valid].astype(float)
    a -= a.mean(); b -= b.mean()
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return bool(denominator > 1e-12 and abs(a @ b / denominator) < max_corr - 1e-12)


def select_members(current, candidate, capacity, max_corr, is_better):
    """Insert by score, then greedily keep mutually distinct signals; ties stay put."""
    signature = candidate.metadata.get(SIGNATURE_KEY)
    if not usable(signature) or candidate.metrics.get("is_valid", 1) <= 0:
        return current
    ordered = [p for p in current if p.id != candidate.id]
    index = next((i for i, p in enumerate(ordered) if is_better(candidate, p)), len(ordered))
    ordered.insert(index, candidate)
    kept = []
    for p in ordered:
        if all(distinct(p.metadata.get(SIGNATURE_KEY), q.metadata.get(SIGNATURE_KEY), max_corr) for q in kept):
            kept.append(p)
            if len(kept) == capacity:
                break
    return kept


# Keep light helpers above importable by preflight/passport tools without the engine.
from loguru import logger
from gigaevo.evolution.storage.archive_storage import RedisArchiveStorage
from gigaevo.evolution.strategies.island import MapElitesIsland
from gigaevo.evolution.strategies.multi_island import MapElitesMultiIsland
from gigaevo.evolution.strategies.mutant_router import RandomMutantRouter


class CellArchive(RedisArchiveStorage):
    """One Redis field per slot; reverse index/export still enumerate every program.

    The engine owns an exclusive Redis instance lock. An asyncio lock serializes
    local writers; each pool replacement and both indices commit in one transaction.
    The last field component is a storage slot, not a fourth behavior axis.
    """
    def __init__(self, program_storage, key_prefix, capacity, max_corr):
        super().__init__(program_storage, key_prefix)
        self.capacity, self.max_corr = capacity, max_corr
        self._write_lock = asyncio.Lock()
        self._load_lock = asyncio.Lock()

    async def _ensure_cache(self):
        async with self._load_lock:
            await super()._ensure_cache()

    def _fields(self, cell):
        return [self._field((*cell, slot)) for slot in range(self.capacity)]

    async def get_members(self, cell):
        await self._ensure_cache()
        return [self._elite_cache[f] for f in self._fields(cell) if f in self._elite_cache]

    async def get_elite(self, cell):
        members = await self.get_members(cell)
        return members[0] if members else None

    async def add_elite(self, cell, program, is_better):
        async with self._write_lock:
            current = await self.get_members(cell)
            kept = select_members(current, program, self.capacity, self.max_corr, is_better)
            if not any(p is program for p in kept):
                return False
            if not await self._storage.exists(program.id):
                return False
            old_field = self._elite_reverse.get(program.id)
            if old_field and old_field not in self._fields(cell):
                raise ValueError("candidate already occupies another cell; grid must remain frozen")

            async def commit(r):
                async with r.pipeline(transaction=True) as pipe:
                    pipe.hdel(self._hash_key, *self._fields(cell))
                    if current:
                        pipe.hdel(self._reverse_key, *(p.id for p in current))
                    mapping = dict(zip(self._fields(cell), (p.id for p in kept)))
                    pipe.hset(self._hash_key, mapping=mapping)
                    pipe.hset(self._reverse_key, mapping={pid: field for field, pid in mapping.items()})
                    await pipe.execute()

            await self._storage.with_redis("archive:cell_pool", commit)
            for field in self._fields(cell):
                self._cache_remove_field(field)
            for field, p in zip(self._fields(cell), kept):
                self._cache_set(field, p)
            logger.info("Cell {}: accepted {}; members={}/{}", cell, program.short_id, len(kept), self.capacity)
            return True

    async def bulk_remove_elites_by_id(self, program_ids):
        async with self._write_lock:
            await self._ensure_cache()
            ids = [pid for pid in program_ids if pid in self._elite_reverse]
            if not ids:
                return 0
            async def commit(r):
                async with r.pipeline(transaction=True) as pipe:
                    pipe.hdel(self._hash_key, *(self._elite_reverse[pid] for pid in ids))
                    pipe.hdel(self._reverse_key, *ids)
                    await pipe.execute()
            await self._storage.with_redis("archive:cell_remove", commit)
            for pid in ids:
                self._cache_remove_id(pid)
            return len(ids)

    async def remove_elite_by_id(self, program_id):
        return bool(await self.bulk_remove_elites_by_id([program_id]))

    async def remove_elite(self, cell):
        return bool(await self.bulk_remove_elites_by_id([p.id for p in await self.get_members(cell)]))

    async def clear_all_elites(self):
        return await self.bulk_remove_elites_by_id(await self.get_all_elites())


class CellRouter(RandomMutantRouter):
    async def _can_accept_program(self, island, program):
        space = island.config.behavior_space
        if not all(k in program.metrics and math.isfinite(program.metrics[k]) for k in space.behavior_keys):
            return False
        current = await island.archive_storage.get_members(space.get_cell(program.metrics))
        selected = select_members(current, program, island.archive_storage.capacity,
                                  island.archive_storage.max_corr, island.config.archive_selector)
        return any(p is program for p in selected)


class CellIsland(MapElitesIsland):
    async def add(self, program):
        cell = self.config.behavior_space.get_cell(program.metrics)
        if not await self.archive_storage.add_elite(cell, program, self.config.archive_selector):
            return False
        program.metadata.setdefault("home_island", self.config.island_id)
        program.metadata["current_island"] = self.config.island_id
        await self.state_manager.update_program(program)
        await self._enforce_size_limit()
        return True

    async def optimize_space(self):
        pass  # The normalized grid is frozen for the entire run, including resume.


class DiverseMapElites(MapElitesMultiIsland):
    def __init__(self, **kwargs):
        settings = policy()
        if settings["capacity"] == 1:
            raise ValueError("DiverseMapElites requires --cell-capacity > 1")
        super().__init__(**kwargs)
        for name, original in list(self.islands.items()):
            island = CellIsland(original.config, self.program_storage)
            island.archive_storage = CellArchive(self.program_storage, original.config.redis_prefix,
                                                settings["capacity"], settings["max_abs_corr"])
            self.islands[name] = island
        self.mutant_router = CellRouter()
