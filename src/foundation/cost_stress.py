"""Fixed admission cost stress. No rate is estimated or selected from test results."""
from __future__ import annotations
import numpy as np
from foundation.portfolio_evaluation import simulate_evaluation


def admission_cost_stress(book, factor, segments, manifest):
    fee=manifest.get('selection_stress_fee')
    if fee is None:return {}
    sim=simulate_evaluation(book,factor,segments,liquidate=True,fee=float(fee))
    pnl=np.asarray([b['net_pnl'] for b in sim['blocks']],dtype=float)
    passed=(len(pnl)==len(segments) and len(pnl)>0 and np.isfinite(pnl).all()
            and pnl.mean()>0 and np.mean(pnl>0)>=.5)
    return {'stress_fee':float(fee),'stress_block_pnl':pnl.tolist(),
            'stress_cost_pass':bool(passed),'stress_metrics':sim['metrics'],
            'borrow_cost_modeled':False}
