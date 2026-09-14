import numpy as np
import pytest

from tests.test_prepared_b2 import fixture
from factor_portfolio.prepared_b1 import simulate_prepared
from factor_portfolio.prepared_b2 import simulate_prepared_b2


@pytest.mark.parametrize('book', ['b1', 'b2'])
def test_delayed_exit_waits_for_first_available_open_with_correct_cash(book):
    data, factor = fixture(8)
    data.book.tradeable[3:5, 0] = False
    data.book.ret[4, 0] = .10
    data.book.ret[5, 0] = .20
    kwargs = dict(liquidate=True, liquidation_starts={'test': 3}, trace=True, fee=.001)
    if book == 'b2':
        result = simulate_prepared_b2(data, factor, [('test', np.arange(1, 7))], **kwargs)
    else:
        result = simulate_prepared(data.book, factor, [('test', np.arange(1, 7))], k=3, **kwargs)
    exit_trades = [t for t in result['trades'] if t['reason'] == 'block_exit']
    a = [t for t in exit_trades if t['symbol'] == 'A']
    assert len(a) == 1 and a[0]['time'] == data.book.dates[5]
    assert all(t['time'] == data.book.dates[3] for t in exit_trades if t['symbol'] != 'A')
    assert not result['terminal_states'][0]['holdings']
    assert result['metrics']['liquidated_at_block_end']
    for position, equity in zip(result['positions'], result['equity']):
        assert position['cash'] + sum(position['holdings'].values()) == pytest.approx(equity)
    assert len(result['net']) == 6


@pytest.mark.parametrize('book', ['b1', 'b2'])
def test_calendar_end_keeps_unresolved_position_and_never_reads_later_prices(book):
    data, factor = fixture(8)
    data.book.tradeable[3, 0] = False
    kwargs = dict(liquidate=True, trace=True, fee=.001)
    run = (lambda: simulate_prepared_b2(data, factor, [('test', np.arange(1, 4))], **kwargs)) if book=='b2' else (
        lambda: simulate_prepared(data.book, factor, [('test', np.arange(1, 4))], k=3, **kwargs))
    first = run()
    data.book.ret[4:] = 99.
    data.book.tradeable[4:] = False
    second = run()
    np.testing.assert_array_equal(first['equity'], second['equity'])
    assert first['terminal_states'] == second['terminal_states']
    assert first['terminal_states'][0]['pending_exit_symbols'] == ['A']
    assert first['terminal_states'][0]['holdings']['A'] > 0
    assert first['metrics']['unresolved_exit_count'] == 1
    assert first['metrics']['liquidated_at_block_end'] is False
    assert not any(t['symbol']=='A' and t['reason']=='block_exit' for t in first['trades'])


def test_short_liability_is_carried_and_costs_cash_to_cover():
    data, factor = fixture(8)
    data.book.tradeable[3:5, 7] = False
    data.book.ret[4, 7] = .10
    result = simulate_prepared_b2(data, factor, [('test', np.arange(1, 7))],
                                 liquidate=True, liquidation_starts={'test': 3}, trace=True, fee=0.)
    before = result['positions'][3]
    after = result['positions'][4]
    assert before['holdings']['H'] < 0
    assert after['cash'] < before['cash']
    assert result['equity'].iloc[-1] == pytest.approx(1-.1/6)
    assert result['terminal_states'][0]['liquidation_complete']


def test_settlement_start_cannot_be_outside_supplied_segment():
    data, factor = fixture()
    with pytest.raises(ValueError, match='inside its segment'):
        simulate_prepared_b2(data, factor, [('test', np.arange(1, 4))],
                             liquidate=True, liquidation_starts={'test': 5})
