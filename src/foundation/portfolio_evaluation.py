"""One portfolio choice for robust fitness, checkpoint reports and admission."""
from __future__ import annotations

from dataclasses import dataclass
import os
from factor_portfolio.prepared_b1 import prepare_book, simulate_prepared
from factor_portfolio.prepared_b2 import PreparedB2, prepare_b2, simulate_prepared_b2
from foundation.fitness_book import fitness_book


@dataclass
class B2EvaluationBook:
    data: PreparedB2

    @property
    def dates(self): return self.data.book.dates

    @property
    def names(self): return self.data.book.names

    @property
    def universe(self): return self.data.book.universe

    @property
    def ruonia(self): return self.data.book.ruonia


def prepare_evaluation_book(panel, name=None):
    name = fitness_book() if name is None else name
    if name == 'b1': return prepare_book(panel)
    if name == 'b2': return B2EvaluationBook(prepare_b2(panel))
    raise ValueError(f'Unknown portfolio book: {name}')


def execution_parameters():
    params=dict(top_k=3,n_drop=2,rebalance_every=10,fee=.0003,rank_buffer=0)
    if os.environ.get('ALPHA_INTRADAY_STUDY') == '1':
        from foundation.development_protocol import load_manifest
        manifest=load_manifest()
        registered=manifest['execution']
        if set(registered)-set(params)-{'weighting','suspension_policy'} or not set(params)<=set(registered):
            raise ValueError('Incomplete or unknown registered B2 execution parameters')
        if (registered['rebalance_every']!=manifest['rebalance_bars']
                or int(os.environ['ALPHA_TK_REBALANCE'])!=manifest['rebalance_bars']
                or int(os.environ['ALPHA_EVAL_HORIZON_BARS'])!=manifest['horizon_bars']):
            raise ValueError('Intraday execution, target and manifest disagree')
        params.update(registered)
    return params


def simulate_evaluation(book, factor, segments=None, *, liquidate=True, trace=False, fee=None):
    if isinstance(book, B2EvaluationBook):
        params=execution_parameters()
        if fee is not None:params['fee']=fee
        return simulate_prepared_b2(book.data, factor, segments, **params, liquidate=liquidate,
                                    trace=trace, annual_bars=2458)
    if fee is not None:raise ValueError('Cost stress override is registered only for B2')
    return simulate_prepared(book, factor, segments, k=10, n_drop=1, fee=.0003,
                             rebalance_every=10, liquidate=liquidate,
                             absolute_adv_cap=True)
