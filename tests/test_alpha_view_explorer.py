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
