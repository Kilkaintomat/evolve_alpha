"""Exercise the real score dispatcher on all frozen quarters, not mocked metrics."""
import numpy as np
import pandas as pd
import pytest
from foundation import robust_evaluation
from foundation.development_protocol import make_manifest


def test_robust_b2_changes_book_but_keeps_the_same_ic_objective(monkeypatch):
    manifest = make_manifest()
    manifest['purge_bars'] = 2
    monkeypatch.setattr(robust_evaluation, 'load_manifest', lambda: manifest)
    dates = pd.bdate_range('2013-01-01', '2021-12-31')
    names = [f'S{i:02d}' for i in range(20)]
    rng = np.random.default_rng(19)
    market = rng.normal(0, .003, len(dates))
    alpha = np.linspace(-.001, .001, 20)
    returns = market[:, None] + alpha + rng.normal(0, .0005, (len(dates), 20))
    index = pd.MultiIndex.from_product([dates, names], names=['begin', 'secid'])
    panel = pd.DataFrame({'ret': returns.ravel(), 'close': np.tile(np.arange(1., 21.), len(dates)),
                          'open': 10., 'value': 1e9, 'volume': 1e8, 'high': 21., 'low': 1.,
                          'mkt_ret': np.repeat(market, 20), 'ruonia': 0.}, index=index)
    factor = panel['close'].unstack('secid')
    result = {}
    for book in ['b1', 'b2']:
        monkeypatch.setenv('ALPHA_FITNESS_BOOK', book)
        result[book] = robust_evaluation.score_factor(panel, factor, {'is_valid': 0., 'fitness': -10.})
        assert result[book]['is_valid'] == 1
        assert result[book]['robust_fit_blocks'] == 24
    b1, b2 = result['b1'], result['b2']
    assert b1['fitness_core'] == pytest.approx(b2['fitness_core'])
    assert b2['b2_ok'] == 1 and b2['fitness_book'] == 2
    assert b1['b2_ok'] == 0 and b1['fitness_book'] == 1
    assert b2['net_pnl'] == b2['b2_net_pnl']
    assert b2['fitness'] == pytest.approx(b2['fitness_core'] - .0025*b2['b2_turnover_ann'])
    assert b1['net_pnl'] != pytest.approx(b2['net_pnl'])
