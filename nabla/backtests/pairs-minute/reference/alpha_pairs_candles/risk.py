"""Optional Python risk hook over the SAME private monetary kernel, not a new engine.

Two exact trusted AST anchors only. No candidate transformation/DSL/JIT per trial.
The old compiled vector path is untouched when risk_fn is absent.
"""
import ast
import inspect
from functools import lru_cache
from types import MappingProxyType
from contextvars import ContextVar

import numpy as np

from . import execution
from alpha_pairs_minute.frozen.src.pairs_minute import signal_kernel

# Synchronous invocation binding, NOT candidate/array state captured in JIT globals.
# ContextVar tokens restore nested calls and isolate independent Python threads.
_ACTIVE = ContextVar('candle_risk_invocation')


def _call_risk(index,state,row,daily,mode,order):
    return _ACTIVE.get()[0](index,state,row,daily,mode,order)


def _record_fill(leg,old,new,price):
    _ACTIVE.get()[1].fill(leg,old,new,price)


@lru_cache(maxsize=4)
def _compiled_runner(spread_bps):
    """One fixed native bridge per worker/spread, never per callback/day/trial."""
    import numba
    namespace=dict(execution._runner(True,spread_bps).__globals__)
    native_fill=namespace['_fill']
    py_round=namespace['_py_round']
    @numba.njit(cache=False,boundscheck=True,fastmath=False)
    def tracked_fill(order,rates,leg,quantity,state,daily,c,volumes,values,row,fills,fees):
        old=int(state[1+leg])
        native_fill(order,rates,leg,quantity,state,daily,c,volumes,values,row,fills,fees)
        new=int(state[1+leg])
        if old != new:
            price=py_round((values[leg]-rates[2+leg])/(volumes[leg]-order[6+leg]),6)
            price=py_round(price*(1+order[2+leg]*spread_bps/20000),6)
            with numba.objmode():
                _record_fill(leg,old,new,price)
    @numba.njit(cache=False,boundscheck=True,fastmath=False)
    def bridge(index,state,row,daily,mode,order):
        with numba.objmode(next_mode='int64',close='boolean'):
            next_mode,close=_call_risk(index,state,row,daily,mode,order)
        return next_mode,close
    namespace['_fill']=tracked_fill
    namespace['_settle']=numba.njit(cache=False,boundscheck=True,fastmath=False)(
        execution._clone(execution.base._settle,namespace))
    namespace['_risk_mode']=bridge
    exec(_risk_kernel_code(),namespace)
    kernel=numba.njit(cache=False,boundscheck=True,fastmath=False)(namespace['_kernel_modes'])
    return execution._clone(signal_kernel.run_prepared_modes,
        {**namespace,'compiled_kernel_modes':lambda:kernel})


class FillBasis:
    def __init__(self, prices=None, close_requested=False):
        self.prices = list(prices or (None, None))
        self.close_requested = close_requested

    def fill(self, leg, old, new, price):
        if new == 0:
            self.prices[leg] = None
        elif old == 0 or np.sign(new) != np.sign(old):
            self.prices[leg] = price
        elif abs(new) > abs(old):
            previous = self.prices[leg]
            self.prices[leg] = (None if previous is None else
                (abs(old)*previous + abs(new-old)*price)/abs(new))
        # Reduction leaves the remaining shares' basis unchanged.

    def rollover(self, actions, positions):
        for event in actions:
            self.prices = [None if price is None else price/event.splits[i]
                           for i,price in enumerate(self.prices)]
        self.prices = [price if positions[i] else None for i,price in enumerate(self.prices)]


@lru_cache(maxsize=1)
def _risk_kernel_code():
    tree = ast.parse(inspect.getsource(signal_kernel._kernel_modes))
    counts = [0,0]
    class Insert(ast.NodeTransformer):
        def visit_Assign(self,node):
            if len(node.targets) == 1 and isinstance(node.targets[0],ast.Name):
                name = node.targets[0].id
                if name == 'mode' and ast.unparse(node.value) == 'int(modes[n])':
                    counts[0] += 1
                    return [node, *ast.parse('mode, risk_close = _risk_mode(n, state, row, daily, mode, order)').body]
                if name == 'close':
                    expected = ('loss_triggered or (abs(state[3]) == 2 and abs(mode - state[3]) in (2, 3)) '
                                'or (state[4] == 1 and state[3] == 0 and abs(mode) != 2)')
                    if ast.dump(node.value) != ast.dump(ast.parse(expected,mode='eval').body):
                        raise ValueError('risk close anchor changed')
                    counts[1] += 1
                    node.value = ast.BoolOp(op=ast.Or(), values=[ast.Name(id='risk_close',ctx=ast.Load()),node.value])
            return node
    tree = Insert().visit(tree)
    if counts != [1,1]:
        raise ValueError('risk requires exactly two qualified kernel anchors')
    return compile(ast.fix_missing_locations(tree),'trusted_candle_risk_kernel','exec')


def _tracking_fill(fill,basis,spread_bps):
    py_round = fill.__globals__['_py_round']
    def tracked_fill(order,rates,leg,quantity,state,daily,c,volumes,values,row,fills,fees):
        old = int(state[1+leg])
        fill(order,rates,leg,quantity,state,daily,c,volumes,values,row,fills,fees)
        new = int(state[1+leg])
        if old != new:
            # The same actual per-share execution price as the qualified _fill,
            # not inferred from rounded cash, intended order prices or close.
            price = py_round((values[leg]-rates[2+leg])/(volumes[leg]-order[6+leg]),6)
            price = py_round(price*(1+order[2+leg]*spread_bps/20000),6)
            basis.fill(leg,old,new,price)
    return tracked_fill


def run_day(prepared, modes, config, initial, *, decide, basis, spread_bps=5,
            diagnostic=False, peak_before=0.0, compiled=False):
    """Pre-current-fill immutable snapshots; ordinary delayed close/settlement.

    decide(index, current position mapping) -> bool. WAC includes simulated spread,
    excludes fees/dividends; unknown entry basis stays None. Python path is explicit.
    """
    # Reuse the original strict mode/day validation and result construction.
    runner = execution._runner(False,spread_bps)
    namespace = dict(runner.__globals__)
    namespace['_fill'] = _tracking_fill(namespace['_fill'],basis,spread_bps)
    # _settle must resolve our tracked fill in the same private namespace.
    namespace['_settle'] = execution._clone(namespace['_settle'],namespace)

    def risk_mode(index,state,row,daily,mode,order):
        positions = (int(state[1]),int(state[2]))
        position = MappingProxyType({'left_lots':positions[0], 'right_lots':positions[1],
            'left_shares':positions[0]*int(daily[4]), 'right_shares':positions[1]*int(daily[5]),
            'left_avg_price':basis.prices[0], 'right_avg_price':basis.prices[1],
            'target_mode':int(state[3]), 'cash':float(state[0]),
            'marked_pl':float(namespace['_marked'](state,daily,row))})
        request = decide(index,position)
        if not isinstance(request,(bool,np.bool_)):
            raise ValueError('risk_fn must return bool')
        # At this point flat+no order means the PREVIOUS row fully drained.
        # Never release a stop merely because an entry is still unfilled.
        if not any(positions) and not order[0] and not request:
            basis.close_requested = False
        basis.close_requested |= bool(request)
        if not basis.close_requested:
            return mode,False
        # Keep the old active close order; do not re-anchor it each minute.
        force_close = (any(positions) or bool(order[0])) and (state[3] != 0 or not order[0])
        return 0,bool(force_close)
    namespace['_risk_mode'] = risk_mode
    exec(_risk_kernel_code(),namespace)
    kernel = namespace['_kernel_modes']
    private = execution._clone(signal_kernel.run_prepared_modes,{**namespace,'_kernel_modes':kernel})
    codes = np.asarray(modes)
    if (codes.shape != (len(prepared.rows),) or codes.dtype.kind not in 'iu'
            or not np.isin(codes,(-2,-1,0,1,2)).all()):
        raise ValueError('expected integer modes -2..2')
    codes = np.frombuffer(codes.astype(np.int8).tobytes(),dtype=np.int8)
    if compiled:
        token=_ACTIVE.set((risk_mode,basis))
        try:
            return _compiled_runner(spread_bps)(prepared,codes,config,initial,compiled=True,
                diagnostic=diagnostic,peak_before=peak_before)
        finally:
            _ACTIVE.reset(token)
    return private(prepared,codes,config,initial,compiled=False,diagnostic=diagnostic,peak_before=peak_before)
