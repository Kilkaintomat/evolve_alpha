"""Read-only epoch exports, separate from the fitness/prompt pipeline."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from gigaevo.evolution.engine.steady_state import SteadyStateEvolutionEngine
from gigaevo.programs.program import EXCLUDE_FOR_ANALYTICS
from foundation.development_protocol import load_manifest


def write_json_atomic(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    with temp.open('w') as stream:
        json.dump(payload, stream, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


class ObservedEvolutionEngine(SteadyStateEvolutionEngine):
    """Keep core-v1 unchanged. Expensive validation runs in another process.

    Snapshots represent the online archive immediately after each refresh, not
    a stopped population. Pending exports are awaited before run completion.
    Stragglers are drained at shutdown without inventing an extra generation.
    """

    def __init__(self, **kwargs):
        seed=os.environ.get("ALPHA_EXPERIMENT_RANDOM_SEED")
        if seed is not None:
            import random
            import numpy as np
            random.seed(int(seed));np.random.seed(int(seed))
        super().__init__(**kwargs)
        self._exports = []
        self._checkpoint_dir = Path(os.environ['ALPHA_CHECKPOINT_DIR'])
        self._manifest = load_manifest()

    async def _create_single_mutant(self, elites):
        # Keep provider-failure backoff in the domain rather than editing core-v1.
        ids = await super()._create_single_mutant(elites)
        if ids:
            self._consecutive_mutation_failures = 0
        else:
            failures = getattr(self, '_consecutive_mutation_failures', 0) + 1
            self._consecutive_mutation_failures = failures
            await asyncio.sleep(min(60., 2. ** min(failures, 5)))
        return ids

    async def _capture(self, epoch):
        started = datetime.now(timezone.utc).isoformat()
        ids = sorted(await self.strategy.get_program_ids())
        programs = await self.storage.mget(ids, exclude=EXCLUDE_FOR_ANALYTICS)
        trials = len(await self.storage.get_all_program_ids())
        payload = {
            'epoch': epoch, 'capture_started_utc': started,
            'captured_at_utc': datetime.now(timezone.utc).isoformat(),
            'manifest_sha256': self._manifest['sha256'],
            'n_trials': trials, 'archive_ids': ids,
            'programs': [{**p.model_dump(mode='json', exclude={'metadata', 'stage_results'}),
                          'generation_origin': {k:p.metadata[k] for k in
                              ('generation_kind','attempt','mechanism') if k in p.metadata}}
                         for p in programs],
        }
        path = self._checkpoint_dir / f'epoch_{epoch:03d}.json'
        if path.exists():
            raise RuntimeError(f'Immutable checkpoint already exists: {path}')
        await asyncio.to_thread(write_json_atomic, path, payload)

    async def _epoch_refresh(self):
        if self.metrics.total_generations >= self._ss_config.max_generations:
            async with self._in_flight_lock:
                remaining = set(self._in_flight)
            if remaining:
                await self._drain_scoped(remaining, timeout_sec=None)
            return
        before = self.metrics.total_generations
        await super()._epoch_refresh()
        epoch = self.metrics.total_generations
        if epoch > before and epoch % self._manifest['monitor_every_epochs'] == 0:
            self._exports.append(asyncio.create_task(self._capture(epoch)))

    async def _mutation_loop(self):
        await super()._mutation_loop()
        # Reaching the cap can happen while ingestion is still persisting the
        # last refresh. Do not let FIRST_COMPLETED cancel that final export.
        if self._reached_generation_cap() and self._ingestion_task is not None:
            await asyncio.shield(self._ingestion_task)

    async def run(self):
        error = None
        try:
            await super().run()
        except BaseException as exc:
            error = repr(exc)
            raise
        finally:
            results = await asyncio.gather(*self._exports, return_exceptions=True)
            export_errors = [repr(x) for x in results if isinstance(x, BaseException)]
            write_json_atomic(self._checkpoint_dir / 'engine_finished.json', {
                'generations': self.metrics.total_generations, 'error': error,
                'export_errors': export_errors,
                'finished_at_utc': datetime.now(timezone.utc).isoformat(),
            })
            if export_errors and error is None:
                raise RuntimeError(f'Checkpoint export failed: {export_errors}')
