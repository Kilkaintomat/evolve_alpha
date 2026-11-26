"""Interval-HLC3 fills over the unmodified frozen monetary body.

Only trusted local functions are rebound in a private namespace, never candidate
text. This does not implement a strategy language or a multi-day WF host.
"""
from functools import lru_cache
from types import FunctionType

import numpy as np

from alpha_pairs_minute.frozen.src.pairs_minute import fast_replay as base
from alpha_pairs_minute.frozen.src.pairs_minute import signal_kernel as signal


def _fill(order, rates, leg, quantity, state, daily, c, volumes, values, row, fills, fees):
    # Transferred from finam_interval_vwap_v1._fill: exclude pre-order value and
    # the activation candle, then apply the synthetic spread by execution side.
    if quantity <= 0 or row[5 + leg] <= 0 or row[0] <= order[1]:
        return
    interval = volumes[leg] - order[6 + leg]
    if interval <= 0:
        raise ValueError("positive fresh flow without post-anchor interval")
    price = _py_round((values[leg] - rates[2 + leg]) / interval, 6)
    price = _py_round(price * (1 + order[2 + leg] * HALF_SPREAD), 6)
    lot = int(daily[4 + leg])
    if quantity > MAX_EXACT_INT // lot:
        raise ValueError("fill outside exact integer range")
    position = int(state[1 + leg]) + order[2 + leg] * quantity
    if abs(position) > MAX_EXACT_INT // lot:
        raise ValueError("resulting position outside exact integer range")
    notional = _py_round(lot * quantity * price, 2)
    fee = _py_round(notional * daily[8 + leg] * c[7] / 10000, 2)
    state[1 + leg] = position
    state[0] -= order[2 + leg] * notional + fee
    order[4 + leg] -= quantity
    fills[leg] += quantity
    fees[leg] += fee


_py_round = base._py_round
MAX_EXACT_INT = base.MAX_EXACT_INT
HALF_SPREAD = 0.0  # only a function clone's private namespace varies this


def _clone(function, namespace):
    result = FunctionType(function.__code__, namespace, function.__name__, function.__defaults__)
    result.__kwdefaults__ = function.__kwdefaults__
    return result


@lru_cache(maxsize=8)
def _runner(compiled, spread_bps):
    if spread_bps not in (0, 2, 5, 10):
        raise ValueError("unsupported synthetic spread")
    namespace = {**vars(base), "HALF_SPREAD": spread_bps / 20000}
    if compiled:
        import numba

        def exact_round(value, digits):
            with numba.objmode(result="float64"):
                result = round(float(value), int(digits))
            return result

        namespace["_py_round"] = numba.njit(cache=False, boundscheck=True)(exact_round)
    for name in ("_sign", "_segment", "_marked", "_capacity", "_fill", "_settle",
                 "_new_order", "_kernel_modes"):
        original = (_fill if name == "_fill" else
                    signal._kernel_modes if name == "_kernel_modes" else getattr(base, name))
        function = _clone(original, namespace)
        namespace[name] = numba.njit(cache=False, boundscheck=True)(function) if compiled else function
    kernel = namespace["_kernel_modes"]
    namespace["compiled_kernel_modes"] = lambda: kernel
    return _clone(signal.run_prepared_modes, {**vars(signal), **namespace})


def run_day(prepared, modes, config, initial=None, *, spread_bps=5, compiled=True,
            diagnostic=False, peak_before=0.0):
    """Same money body for future IS/OOS; modes are host-supplied signed regimes.

    Pending orders reset at every day boundary, as in SimOps. Caller must handle
    effective CA, carried peak/DD and absorbing loss termination across days.
    Pass the same spread_bps to prepare_day and run_day. This primitive trusts
    host-supplied modes/context; it does not validate strategy prefix causality.
    No candidate source is parsed or executed by this function.
    """
    codes = np.asarray(modes)
    if (codes.shape != (len(prepared.rows),) or codes.dtype.kind not in "iu"
            or not np.isin(codes, (-2, -1, 0, 1, 2)).all()):
        raise ValueError("expected one integer mode in -2..2 per minute")
    codes = np.frombuffer(codes.astype(np.int8).tobytes(), dtype=np.int8)
    return _runner(compiled, spread_bps)(prepared, codes, config, initial,
        compiled=compiled, diagnostic=diagnostic, peak_before=peak_before)
