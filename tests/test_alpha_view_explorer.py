"""Research adapter boundaries and accounting, without the external data pack."""
from dataclasses import asdict
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from alpha_view import explorer
from alpha_view import open_study_engine as engine
from alpha_view.sdk import RunWriter
from alpha_view.server import API
from scripts.open_study_vwap_20261103 import Execution
from tests.test_open_study_vwap_20261103 import sample


def test_capacity_counts_unconstrained_demand_separately_from_actual_fills():
    panel = sample(n=8)
    weights = np.tile([1., 0.], (8, 1))
    costs = Execution(capital=1e6, participation=.05, commission_bps=0, impact_coefficient=0,
                      charge_spread=False, charge_carry=False)
    attribution = {}
    curve, _, _ = engine.replay(weights, panel, '2025-01-07', '2025-01-15', costs, attribution=attribution)
    assert curve.desired_pov5_count.sum() == 1
    assert curve.capacity_limited_orders.sum() == 1
    assert curve.actual_pov5_count.sum() == 0
    assert curve.filled_notional.sum() == pytest.approx(1e6)
    assert curve.weekend_trades.sum() == 0


def test_stock_attribution_reconciles_after_fees_borrow_dividends_and_funding():
    panel = sample(n=15)
    panel['close'].iloc[4:, 0] = 106
    panel['execution_vwap'].iloc[4:, 0] = 105
    panel['div'].iloc[7, 0] = 1.5
    target = np.tile([1.5, -.25], (15, 1)); target[9:] = 0
    attribution = {}
    curve, _, _ = engine.replay(target, panel, panel['close'].index[1], panel['close'].index[-1],
                               Execution(capital=1e6), attribution=attribution)
    np.testing.assert_allclose(attribution['stock_returns'].sum(axis=1)+attribution['cash_returns'], curve.net, atol=1e-12)
    assert curve.borrow_cost.sum() > 0 and curve.funding_cost.sum() > 0
    growth = np.r_[1., np.cumprod(1+curve.net.to_numpy())[:-1]]
    contributions = (attribution['stock_returns']*growth[:, None]).sum() + np.dot(attribution['cash_returns'], growth)
    assert contributions == pytest.approx((1+curve.net).prod()-1)


def test_original_universe_is_rebuilt_before_top_n_and_keeps_liq40():
    panel = sample(n=160, stocks=100)
    panel['f_ta'] = panel['close']*0+1
    panel['med_value'].iloc[:] = np.arange(100)*1e6+4e6
    panel['U'].iloc[:, 20:] = False
    original = engine.universe_panel(panel, 'original')
    assert original['U'].iloc[-1].sum() == 100
    assert original['U_liq'].iloc[-1].sum() == 40
    assert engine.universe_panel(panel, 90)['U'].iloc[-1].sum() == 90
    event_panel = engine.execution_panel(original, 'original', ['E01_liq40'])
    assert event_panel['U'].iloc[-1].sum() == 40
    assert engine.execution_panel(original, 'original', ['E01_liq40', 'F20_SN'])['U'].iloc[-1].sum() == 100


def test_event_alpha_keeps_event_weights_in_both_execution_schedules():
    panel = sample(); book = np.ones(panel['close'].shape)
    with patch.object(engine.v.h, 'books_for', return_value=({'weekly': book}, None, None)):
        for cadence in ['weekly', 'monthly']:
            np.testing.assert_array_equal(engine.targets_for('E01_liq40', panel, cadence), book)


def test_capital_ids_are_validated_and_separate_from_base_results(tmp_path):
    c = config(tmp_path); c['explorer'].update(capacity=True, universes=[90, 'original'])
    assert explorer.parse_request('A.uoriginal.hard.c1000000', c) == ('original', 'hard', ['A'], 1000000)
    assert explorer.parse_request('pool.u90.hard.A.B.c3000000', c) == (90, 'hard', ['A', 'B'], 3000000)
    for name in ['A.u90.hard.c1', 'A.u90.hard.c0100000', 'A.u90.hard.c1000000001', 'C.u90.hard.c1000000']:
        with pytest.raises((KeyError, ValueError)): explorer.parse_request(name, c)


def test_weekdays_only_is_default_and_rejects_sunday_market_rows():
    panel = sample(); index = pd.date_range('2025-01-03', periods=6)
    for value in panel.values(): value.index = index
    assert Execution().weekdays_only is True
    with pytest.raises(ValueError, match='weekend'):
        engine.replay(np.zeros((6, 2)), panel, index[1], index[-1])


def test_api_uses_derived_capital_for_nav_and_keeps_holdings_lazy(tmp_path):
    c = config(tmp_path/'bundle'); c['explorer']['capacity'] = True
    with RunWriter.create(tmp_path/'store', 'Capacity', c, run_id='capacity') as writer:
        writer.entity('A.u20.hard', 'A')
        writer.append('A.u20.hard', [{'time': '2025-01-07', 'net_return': .01, 'turnover': .5}])
    api = API(tmp_path/'store')
    meta = {'id': 'A.u20.hard.c3000000', 'kind': 'alpha', 'metadata': {'initial_capital': 3e6}}
    rows = [{'time': '2025-01-07', 'net_return': .01, 'turnover': .5}]
    with patch.object(explorer, 'derived', return_value=(meta, rows)), patch.object(explorer, 'holdings', return_value={'available': True}) as positions:
        result = api.route('/api/runs/capacity/entities/A.u20.hard.c3000000', {})
        assert result['entity']['metrics']['equity'] == pytest.approx(3_030_000)
        assert result['series'][0]['turnover_cash'] == pytest.approx(1_500_000)
        assert result['holdings']['deferred'] and not positions.called
        result = api.route('/api/runs/capacity/entities/A.u20.hard.c3000000.holdings', {})
        assert result['holdings']['available'] and positions.call_count == 1
    assert len(api.store.entities('capacity')) == 1


def test_new_capital_reexecutes_targets_and_keeps_base_cache(tmp_path):
    c = config(tmp_path); panel = sample(n=40)
    pd.to_pickle(panel, tmp_path/'market.pkl.gz', compression='gzip')
    weights = np.tile([1., 0.], (40, 1))
    np.savez_compressed(tmp_path/'targets_u20.npz', A=weights, universe=panel['U'].to_numpy())
    base, _, base_curve, _, _ = engine.execute(c, panel, weights, 'A.u20.hard', ['A'], 20, 'hard')
    eid = 'A.u20.hard.c10000000'
    derived, rows = engine.compute_pool(c, 20, 'hard', ['A'], 1e7, eid)
    assert derived['metadata']['initial_capital'] == 1e7
    assert sum(r['desired_pov5_count'] for r in rows) > base_curve.desired_pov5_count.sum()
    assert (tmp_path/'curves/A.u20.hard.json').exists()
    with patch.object(engine, 'replay', side_effect=AssertionError('must reuse capital-specific cache')):
        _, reused = engine.compute_pool(c, 20, 'hard', ['A'], 1e7, eid)
    assert rows == reused


def test_completed_run_metadata_uses_saved_metrics_without_loading_every_curve(tmp_path):
    c = config(tmp_path/'bundle'); c['explorer']['capacity'] = True
    (tmp_path/'bundle').mkdir()
    rows = [{'time': '2025-01-07', 'net_return': .01, 'turnover': .5}]
    with RunWriter.create(tmp_path/'store', 'Completed', c, run_id='complete') as writer:
        writer.entity('A.u20.hard', 'A'); writer.append('A.u20.hard', rows)
    historical_metrics = engine.summarize(rows, initial_capital=1e6)
    del historical_metrics['calmar']  # An already published run, before this metric existed.
    pd.DataFrame([{'entity_id': 'A.u20.hard', 'universe': 20, 'scenario': 'hard',
                   **historical_metrics}]).to_csv(tmp_path/'bundle/metrics.csv', index=False)
    api = API(tmp_path/'store')
    with patch.object(api.store, 'snapshot', side_effect=AssertionError('must not scan full curves')):
        result = api.route('/api/runs/complete', {})
    assert result['entities'][0]['metrics']['total_return'] == pytest.approx(.01)
    assert result['entities'][0]['metrics']['calmar'] is None
    assert explorer.saved_summary(c, 'A.u20.hard', ['unpublished_plugin_metric']) is None


def config(folder, cadence='weekly'):
    return {'initial_capital': 1e6, 'periods_per_year': 252, 'cadence': cadence,
            'start': '2025-01-07', 'end': '2025-02-28',
            'execution': asdict(Execution(capital=1e6, weekly_only=cadence == 'weekly', monthly_only=cadence == 'monthly')),
            'explorer': {'engine': 'open_study_weekly_v1', 'bundle': str(folder),
                         'signals': ['A', 'B'], 'universes': [90, 50, 40, 20], 'scenarios': ['hard', 'stress2x']}}


def test_pool_ids_cannot_request_unknown_signals_or_mix_universes(tmp_path):
    c = config(tmp_path)
    assert explorer.pool_id(20, 'hard', ['B', 'A']) == 'pool.u20.hard.A.B'
    assert explorer.parse_pool('pool.u20.hard.A.B', c) == (20, 'hard', ['A', 'B'])
    for name in ['pool.u10.hard.A', 'pool.u90.free.A', 'pool.u90.hard.A.A',
                 'pool.u90.hard.B.A', 'pool.u90.hard.unknown', 'pool.u90.hard']:
        with pytest.raises((KeyError, ValueError)):
            explorer.parse_pool(name, c)


def test_trading_method_is_fixed_and_borrow_is_not_stressed(tmp_path):
    for cadence in ['weekly', 'monthly']:
        c = config(tmp_path, cadence)
        costs = engine.settings_for(c, 20, 'stress2x')
        assert costs.borrow_rate == .02 and costs.cost_multiplier == 2
        assert costs.max_names == 20
        assert costs.weekly_only == (cadence == 'weekly')
        assert costs.monthly_only == (cadence == 'monthly')
        c['cadence'] = 'monthly' if cadence == 'weekly' else 'weekly'
        with pytest.raises(ValueError, match='method'):
            engine.settings_for(c, 20, 'hard')


def test_custom_cost_requests_are_bounded_canonical_and_preserve_borrow(tmp_path):
    c = config(tmp_path)
    with pytest.raises(ValueError): explorer.parse_request('A.u20.cost150', c)
    c['explorer']['capacity'] = True
    for token, multiplier in [('cost0', 0), ('cost50', .5), ('cost150', 1.5), ('cost1000', 10)]:
        assert explorer.parse_request('A.u20.' + token + '.c3000000', c) == (20, token, ['A'], 3000000)
        assert explorer.parse_request('pool.u20.' + token + '.A.B', c) == (20, token, ['A', 'B'], None)
        costs = engine.settings_for(c, 20, token)
        assert costs.cost_multiplier == multiplier and costs.borrow_rate == .02
    for token in ['cost1001', 'cost0150', 'cost100', 'cost200', 'cost-1', 'costnan', 'cost1e2']:
        with pytest.raises(ValueError): explorer.parse_request('A.u20.' + token, c)


def test_weekly_entrypoint_delegates_full_history_without_weakening_protocol(tmp_path):
    c = config(tmp_path)
    with patch.object(engine, 'run') as full_history:
        engine.weekly.run(None, c)
        full_history.assert_called_once_with(None, c)
    c['execution']['borrow_rate'] = .03
    with patch.object(engine, 'run') as full_history, pytest.raises(ValueError, match='2%'):
        engine.weekly.run(None, c)
    assert not full_history.called


def test_custom_costs_replay_execution_and_have_a_separate_durable_cache(tmp_path):
    c = config(tmp_path); c['explorer']['capacity'] = True
    panel = sample(n=40)
    pd.to_pickle(panel, tmp_path/'market.pkl.gz', compression='gzip')
    weights = np.tile([.5, -.5], (40, 1))
    np.savez_compressed(tmp_path/'targets_u20.npz', A=weights, universe=panel['U'].to_numpy())
    base, base_rows, _, _, _ = engine.execute(c, panel, weights, 'A.u20.hard', ['A'], 20, 'hard')
    with patch.object(engine, 'replay', wraps=engine.replay) as replay:
        custom, rows = engine.compute_pool(c, 20, 'cost150', ['A'], entity_id='A.u20.cost150')
        assert replay.call_count == 1
    assert custom['metadata']['execution']['cost_multiplier'] == 1.5
    assert custom['metadata']['execution']['borrow_rate'] == .02
    assert engine.summarize(rows)['total_return'] < engine.summarize(base_rows)['total_return']
    assert sum(r['weekend_trades'] for r in rows) == 0
    with patch.object(engine, 'replay', side_effect=AssertionError('must reuse cost-specific cache')):
        _, reused = engine.compute_pool(c, 20, 'cost150', ['A'], entity_id='A.u20.cost150')
    assert rows == reused and base['metadata']['execution']['cost_multiplier'] == 1


@pytest.mark.parametrize('cadence', ['weekly', 'monthly'])
def test_joint_pool_nets_before_fills_costs_and_maximum_weights(tmp_path, cadence):
    c = config(tmp_path, cadence)
    panel = sample(n=40)
    a = np.tile([.5, -.5], (40, 1))
    b = -a
    _, _, first, _, _ = engine.execute(c, panel, a, 'A.u20.hard', ['A'], 20, 'hard')
    _, _, second, _, _ = engine.execute(c, panel, b, 'B.u20.hard', ['B'], 20, 'hard')
    entity, rows, pool, held, fills = engine.execute(c, panel, (a + b) / 2,
        'pool.u20.hard.A.B', ['A', 'B'], 20, 'hard')
    assert not held.any() and not fills.any()
    assert (pool.net == 0).all() and (pool.cost == 0).all()
    assert (pool.max_abs_weight == 0).all() and (pool.names == 0).all()
    assert (first.net + second.net).sum() < 0
    h = explorer.holdings(c, entity)
    assert h['available'] and len(h['dates']) == len(rows)
    assert all(not day for day in h['weights'])


def test_single_signal_pool_equals_single_execution_and_reuses_disk_cache(tmp_path):
    c = config(tmp_path)
    panel = sample(n=40)
    weights = np.tile([.5, -.5], (40, 1))
    entity, rows, _, _, _ = engine.execute(c, panel, weights, 'pool.u20.hard.A', ['A'], 20, 'hard')
    single, single_rows, _, _, _ = engine.execute(c, panel, weights, 'A.u20.hard', ['A'], 20, 'hard')
    assert rows == single_rows
    with patch.object(engine, 'replay', side_effect=AssertionError('should use the durable cache')):
        cached, cached_rows = engine.compute_pool(c, 20, 'hard', ['A'])
    assert cached_rows == rows and cached['kind'] == 'pool'


def test_holdings_keep_zero_days_and_reject_paths_outside_run(tmp_path):
    c = config(tmp_path)
    path = tmp_path / 'holdings.npz'
    np.savez_compressed(path, held_weights=np.array([[.5, -.2], [0., 0.], [-.1, 0.]]),
                        dates=np.array(['2025-01-01', '2025-01-02', '2025-01-03']), tickers=np.array(['A', 'B']))
    result = explorer.holdings(c, {'metadata': {'holdings_path': str(path)}})
    assert result['weights'] == [[[0, .5], [1, -.2]], [], [[0, -.1]]]
    assert len(result['dates']) == 3
    with pytest.raises(ValueError, match='outside'):
        explorer.holdings(c, {'metadata': {'holdings_path': '/etc/passwd'}})
    assert explorer.holdings({}, {}) == {'available': False}


def test_api_pending_then_ready_does_not_modify_completed_run(tmp_path):
    c = config(tmp_path / 'bundle')
    with RunWriter.create(tmp_path / 'store', 'Research', c, run_id='run') as writer:
        writer.entity('A.u20.hard', 'A')
        writer.append('A.u20.hard', [{'time': '2025-01-07', 'net_return': .01, 'turnover': .5}])
    api = API(tmp_path / 'store')
    path = '/api/runs/run/entities/pool.u20.hard.A'
    with patch.object(explorer, 'derived', return_value=None):
        assert api.route(path, {})['pending']
    meta = {'id': 'pool.u20.hard.A', 'kind': 'pool', 'metadata': {}}
    rows = [{'time': '2025-01-07', 'net_return': .01, 'turnover': .5}]
    with patch.object(explorer, 'derived', return_value=(meta, rows)):
        result = api.route(path, {})
        assert result['entity']['metrics']['total_return'] == pytest.approx(.01)
    assert len(api.store.entities('run')) == 1
    assert api.store.get_run('run')['status'] == 'completed'
