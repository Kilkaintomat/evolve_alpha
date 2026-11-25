"""Freeze development inputs at the steady-state engine's drained archive boundary."""
import asyncio
import logging
import os
from pathlib import Path

from alpha_runtime.reproducibility import write_json
from gigaevo.evolution.engine.steady_state import SteadyStateEvolutionEngine
from gigaevo.programs.program import EXCLUDE_FOR_ANALYTICS


class PortfolioEpochEngine(SteadyStateEvolutionEngine):
    async def run(self):
        self._inputs = Path(os.environ["ALPHA_PORTFOLIO_DIR"]) / "inputs"
        self._inputs.mkdir(parents=True, exist_ok=True)
        self._interval = int(os.environ["ALPHA_PORTFOLIO_EVERY"])
        # A process can stop between persisting the generation and publishing its input.
        for path in self._inputs.glob("*.pending"):
            if int(path.stem) <= min(self.metrics.total_generations, self._ss_config.max_generations):
                path.replace(path.with_suffix(".json"))
        await super().run()

    async def _refresh_archive_programs(self):
        # The mutation gate is closed here, before the stock engine requeues its elites.
        epoch = self.metrics.total_generations + 1
        pending = self._inputs / f"{epoch:08d}.pending"
        due = epoch % self._interval == 0
        if due and not pending.with_suffix(".json").exists():
            try:
                snapshot = await self._snapshot(epoch)
            except Exception as exc:
                logging.exception("Cannot capture portfolio epoch %s", epoch)
                snapshot = {"epoch": epoch, "capture_error": str(exc)}
            await asyncio.to_thread(write_json, pending, snapshot)
        return await super()._refresh_archive_programs()

    async def _snapshot(self, epoch):
        done, archive, tried = await asyncio.gather(
            self.storage.get_ids_by_status("done"), self.strategy.get_program_ids(),
            self.storage.get_all_program_ids(),
        )
        ids = sorted(set(done) | set(archive))
        factors = []
        for start in range(0, len(ids), 32):
            chunk = ids[start:start + 32]
            batch = await self.storage.mget(chunk, exclude=EXCLUDE_FOR_ANALYTICS)
            if len(batch) != len(chunk):
                raise ValueError("Incomplete portfolio archive read")
            for p in batch:
                if p.metrics.get("is_valid") == 1:
                    factors.append(dict(id=p.short_id, code=p.code, metrics=p.metrics,
                                        source="evolved" if p.lineage.parents else "seed"))
        if len({row["id"] for row in factors}) != len(factors):
            raise ValueError("Duplicate short factor ID in portfolio checkpoint")
        return dict(epoch=epoch, programs_stored=len(tried), factors=factors)

    async def _epoch_refresh(self):
        before = self.metrics.total_generations
        try:
            await super()._epoch_refresh()
        finally:
            # The final refresh can be cancelled after the generation counter advanced.
            epoch = self.metrics.total_generations
            pending = self._inputs / f"{epoch:08d}.pending"
            # Core can drain a final batch beyond the requested horizon. Keep that
            # input pending for a later resume, without reporting an extra epoch.
            if before < epoch <= self._ss_config.max_generations and pending.exists():
                pending.replace(pending.with_suffix(".json"))
