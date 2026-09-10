import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import numpy as np
import pandas as pd
import pytest

from factor_research.ic_metrics import (forward_return, ic, ic_series, ic_report,
                                        ic_tstat, icir, pos_ic_bars, rank_ic)
from foundation.blocked_selection import block_nw_test, fdr_mask, hourly_admission_test
from foundation.quality_monitor import plateau_diagnostic, quality_ratios, select_train_candidates


def test_ic_report_reuses_rank_without_changing_missing_pair_semantics():
    rng = np.random.default_rng(191)
    dates = pd.date_range('2020-01-01', periods=160, freq='h')
    f = pd.DataFrame(rng.integers(-3, 4, (160, 20)).astype(float), index=dates)
    ret = pd.DataFrame(rng.normal(0, .01, (160, 20)), index=dates)
    f.iloc[::4, ::3] = np.nan
    ret.iloc[::6, ::4] = np.nan
    f.iloc[20:30] = np.nan
    target = forward_return(ret, skip_bars=1, horizon_bars=10)
    expected = {'rank_ic': rank_ic(f, target), 'ic': ic(f, target),
                'rank_icir': icir(f, target), 'icir': icir(f, target, method='pearson'),
                'ic_tstat': ic_tstat(f, target), 'pos_ic_bars': pos_ic_bars(f, target)}
    for precomputed in (None, ic_series(f, target)):
        actual = ic_report(f, ret, skip_bars=1, horizon_bars=10, rank_series=precomputed)
        for key, value in expected.items():
            assert actual[key] == pytest.approx(value, abs=1e-12)


def test_hourly_inference_preserves_block_gaps_and_requires_both_scales():
    rng = np.random.default_rng(42)
    dates = [pd.date_range(f'{year}-01-01', periods=600, freq='h') for year in range(2014, 2022)]
    blocks = [rng.normal(.01, .2, 600) for _ in dates]
    result = hourly_admission_test(blocks, dates)
    reverse = hourly_admission_test(blocks[::-1], dates[::-1])
    assert result['p'] == max(result['p_hourly'], result['p_session'])
    assert result['p'] == pytest.approx(reverse['p'])
    assert result['n_sessions'] == 8 * 25
    assert block_nw_test(blocks, alternative='greater')['p'] <= 1
    assert not fdr_mask([.03], 1, method='by', q=.01)[0]
    assert fdr_mask([1e-8, .03], 100, method='by').sum() <= fdr_mask([1e-8, .03], 100).sum()


def test_monitor_selection_does_not_read_admission_and_deduplicates_code():
    snapshot = {'programs': [
        {'id': 'a', 'code': 'same', 'metrics': {'fitness': 3., 'is_valid': 1}},
        {'id': 'b', 'code': 'same', 'metrics': {'fitness': 2., 'is_valid': 1}},
        {'id': 'c', 'code': 'other', 'metrics': {'fitness': 1., 'is_valid': 1}},
        {'id': 'd', 'code': 'bad', 'metrics': {'fitness': 10., 'is_valid': 0}}]}
    assert [p['id'] for p in select_train_candidates(snapshot)] == ['a', 'c']
    assert quality_ratios({'rank_ic': -.01}, {'rank_ic': .02})['rank_ic'] is None
    reports = [{'epoch': e, 'ensemble': {'admission': {'block_ic': [.02] * 8}}} for e in (5, 10, 15)]
    assert plateau_diagnostic(reports)['status'] == 'possible_plateau'
    assert plateau_diagnostic(reports)['stops_evolution'] is False


def test_epoch_snapshots_are_immutable_and_core_does_not_increment_past_cap(tmp_path, monkeypatch):
    from alpha_pipeline.observed_engine import ObservedEvolutionEngine
    from gigaevo.evolution.engine.steady_state import SteadyStateEvolutionEngine
    from gigaevo.programs.program import Program
    engine = object.__new__(ObservedEvolutionEngine)
    engine._checkpoint_dir = tmp_path
    engine._manifest = {'sha256': 'test', 'monitor_every_epochs': 5}
    engine._exports = []
    engine.metrics = SimpleNamespace(total_generations=4)
    engine._ss_config = SimpleNamespace(max_generations=30)
    engine._in_flight = {'pending'}
    engine._in_flight_lock = asyncio.Lock()
    engine._drain_scoped = AsyncMock()
    engine.strategy = SimpleNamespace(get_program_ids=AsyncMock(return_value=['x']))
    engine.storage = SimpleNamespace(mget=AsyncMock(return_value=[Program(code='pass')]),
                                     get_all_program_ids=AsyncMock(return_value=['x', 'failed']))
    async def refresh(self):
        self.metrics.total_generations += 1
    monkeypatch.setattr(SteadyStateEvolutionEngine, '_epoch_refresh', refresh)
    async def run():
        await engine._epoch_refresh()
        await asyncio.gather(*engine._exports)
        payload = json.loads((tmp_path/'epoch_005.json').read_text())
        assert payload['n_trials'] == 2
        assert payload['programs'][0]['code'] == 'pass'
        with pytest.raises(RuntimeError, match='Immutable'):
            await engine._capture(5)
        engine.metrics.total_generations = 30
        await engine._epoch_refresh()
        assert engine.metrics.total_generations == 30
        engine._drain_scoped.assert_awaited_once()
    asyncio.run(run())


def test_observer_evaluates_a_frozen_checkpoint_without_test_or_evolution_feedback(monkeypatch, tmp_path):
    import importlib.util
    from pathlib import Path
    from foundation.development_protocol import make_manifest
    from foundation.market_series import ic_target
    from factor_portfolio.prepared_b1 import prepare_book
    path = Path(__file__).parents[1] / 'scripts/observe_robust.py'
    spec = importlib.util.spec_from_file_location('observer_test', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.syspath_prepend(str(tmp_path))  # Restore all path changes at teardown.
    monkeypatch.setattr(mod, 'ROOT', tmp_path)
    contract = tmp_path/'contract'
    contract.mkdir()
    (contract/'helper.py').write_text('def RANK(x): return x.rank(axis=1,pct=True)\n')
    (tmp_path/'run_meta.json').write_text(json.dumps({'contract_dir': str(contract)}))
    assert mod.configure_contract(tmp_path) == contract
    import sys
    assert sys.path[0] == str(contract)
    manifest = make_manifest()
    manifest['purge_bars'] = 10
    dates = pd.DatetimeIndex(np.concatenate([pd.date_range('2013-01-01', periods=400, freq='h').to_numpy()] +
                                          [pd.date_range(b['start'], periods=100, freq='h').to_numpy()
                                           for b in manifest['blocks']]))
    names = [f'S{i:02}' for i in range(20)]
    index = pd.MultiIndex.from_product([dates, names], names=['begin', 'secid'])
    rng = np.random.default_rng(70)
    returns = np.tile(np.linspace(-.002, .002, 20), (len(dates), 1)) + rng.normal(0, .003, (len(dates), 20))
    panel = pd.DataFrame({'ret': returns.ravel(), 'close': np.tile(np.arange(1,21), len(dates)),
                          'open': 10., 'ruonia': 0., 'mkt_ret': 0.}, index=index)
    panel['mkt_ret'] = np.repeat(rng.normal(0, .001, len(dates)), len(names))
    panel['ret'] += panel['mkt_ret']
    code = "def entrypoint(panel):\n return panel['close'].unstack('secid')\n"
    snapshot = {'epoch': 5, 'captured_at_utc': 'fixture', 'manifest_sha256': manifest['sha256'],
                'n_trials': 25, 'archive_ids': ['a'], 'programs': [
                    {'id': 'a', 'code': code, 'metrics': {'is_valid': 1., 'fitness': 1.}}]}
    def forbidden(*args, **kwargs):
        raise AssertionError('A checkpoint evaluator must use the supplied TRAIN panel only')
    monkeypatch.setattr(mod, 'load_panel', forbidden)
    book = prepare_book(panel)
    target = forward_return(ic_target(panel['ret'].unstack('secid'), panel), horizon_bars=10, skip_bars=1)
    report = mod.report_checkpoint(snapshot, panel, book, target, manifest, {})
    assert report['candidate_ids_fixed_on_train'] == ['a']
    assert report['ensemble'], report['errors']
    assert report['ensemble']['admission']['rank_ic'] > 0
    assert len(report['ensemble']['admission']['block_ic']) == 8
    assert report['test_data_opened'] is False
    assert report['feeds_evolution'] is False

    # A valid IC does not imply the portfolio could be liquidated. Preserve
    # the diagnostic without silently substituting other candidates.
    original_quality = mod.role_quality
    def failed_simulation(*args, **kwargs):
        result = original_quality(*args, **kwargs)
        result['simulation_error'] = 'Block cannot liquidate a suspended holding'
        return result
    monkeypatch.setattr(mod, 'role_quality', failed_simulation)
    failed = mod.report_checkpoint(snapshot, panel, book, target, manifest, {})
    assert failed['candidate_ids_fixed_on_train'] == ['a']
    assert len(failed['simulation_errors']) == 4
    assert {r['id'] for r in failed['simulation_errors']} == {'a', 'ensemble'}


def test_mutation_failure_backoff_resets_after_success(monkeypatch):
    import asyncio
    from alpha_pipeline.observed_engine import ObservedEvolutionEngine
    from gigaevo.evolution.engine.steady_state import SteadyStateEvolutionEngine
    engine = object.__new__(ObservedEvolutionEngine)
    responses = iter([[], [], ['good'], []])
    delays = []
    async def mutate(self, elites):
        return next(responses)
    async def sleep(delay):
        delays.append(delay)
    monkeypatch.setattr(SteadyStateEvolutionEngine, '_create_single_mutant', mutate)
    monkeypatch.setattr(asyncio, 'sleep', sleep)
    async def run():
        for _ in range(4):
            await engine._create_single_mutant([])
    asyncio.run(run())
    assert delays == [2., 4., 2.]


def test_archive_refresh_preserves_checkpoint_and_monitor_artifacts(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    path = Path(__file__).parents[1]/'scripts/build_experiment.py'
    spec = importlib.util.spec_from_file_location('archive_refresh_test', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, 'EXPERIMENTS_DIR', tmp_path)
    monkeypatch.setattr(mod, 'load_programs', lambda *a: [])
    monkeypatch.setattr(mod, 'load_done_ids', lambda *a: set())
    monkeypatch.setattr(mod, '_niche_coverage', lambda *a: None)
    out = tmp_path/'exp_34'
    for relative in ['checkpoints/epoch_005.json', 'monitor/epoch_005.json',
                     'launch_verified.json', 'run_meta.json', 'observer.log', 'observer.pid']:
        p = out/relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('immutable fixture')
    stale = out/'all_elites/stale'
    stale.mkdir(parents=True)
    for _ in range(2):
        mod.build(34, redis_db=0)
        assert (out/'checkpoints/epoch_005.json').read_text() == 'immutable fixture'
        assert (out/'monitor/epoch_005.json').read_text() == 'immutable fixture'
        assert (out/'launch_verified.json').read_text() == 'immutable fixture'
        assert (out/'observer.pid').read_text() == 'immutable fixture'
        assert not stale.exists()
