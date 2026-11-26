"""Versioned execution kernel for externally supplied causal modes.

Accounting/order/fill body is copied from fast_replay._kernel. The only intentional
changes are the mode-vector argument and the single mode assignment. The
qualified baseline kernel remains unchanged and separately callable.
"""

from __future__ import annotations

import importlib
import math
from functools import lru_cache
from types import FunctionType
from typing import Any

import numpy as np

from . import fast_replay as fast
from .fast_replay import MAX_EXACT_INT, TRACE_COLUMNS, NumericResult, PreparedDay
from .replay import PortfolioState, ReplayConfig

_sign = fast._sign
_segment = fast._segment
_marked = fast._marked
_capacity = fast._capacity
_fill = fast._fill
_settle = fast._settle
_new_order = fast._new_order
_py_round = fast._py_round


def _kernel_modes(
    rows: Any,
    daily: Any,
    left: Any,
    right: Any,
    c: Any,
    seed: Any,
    modes: Any,
    diagnostic: bool,
    peak_before: float,
) -> Any:
    state = seed.copy()
    order = np.zeros(8, dtype=np.int64)
    rates = np.zeros(4)
    volumes = np.zeros(2, dtype=np.int64)
    values = np.zeros(2)
    fills = np.zeros(2, dtype=np.int64)
    fees = np.zeros(2)
    totals = np.zeros(2)
    out = np.empty((len(rows) if diagnostic else 0, TRACE_COLUMNS))
    peak, drawdown = peak_before, 0.0
    n = 0
    end_observed = terminated = loss_triggered = loss_pending = False
    last_mark = np.nan
    for row in rows:
        now = int(row[0])
        for leg in (0, 1):
            volumes[leg] += int(row[5 + leg])
            values[leg] += row[7 + leg]
            fills[leg] = 0
            fees[leg] = 0
        mask = 0
        mode = 0
        valid = not np.isnan(row[11])
        if not valid:
            mask |= 1 << 0
        else:
            mode = int(modes[n])
            final_end = min(left[-1, 1], right[-1, 1])
            seg1, seg2 = _segment(now, left), _segment(now, right)
            terminal = now > final_end - c[6]
            outside = seg1 < 0 or seg2 < 0
            inactive = False
            if not outside:
                inactive = (
                    now < max(left[seg1, 0], right[seg2, 0]) + c[6]
                    or now > min(left[seg1, 1], right[seg2, 1]) - c[6]
                )
            if terminal or outside or inactive:
                if order[0]:
                    _settle(
                        order, rates, state, daily, c, volumes, values, row, fills, fees
                    )
                    order[0] = 0
                    mask |= 1 << 3
                    state[4] = -1 if loss_triggered else 1
                if terminal:
                    mask |= 1 << 4
                    end_observed = True
                elif outside:
                    mask |= 1 << 5
                else:
                    mask |= 1 << 6
            else:
                if order[0] and (
                    (order[4] > 0 and _capacity(order, rates, 0, volumes) >= order[4])
                    or (
                        order[5] > 0 and _capacity(order, rates, 1, volumes) >= order[5]
                    )
                ):
                    for leg in (0, 1):
                        if (
                            order[4 + leg] > 0
                            and _capacity(order, rates, leg, volumes) >= order[4 + leg]
                        ):
                            _fill(
                                order,
                                rates,
                                leg,
                                order[4 + leg],
                                state,
                                daily,
                                c,
                                volumes,
                                values,
                                row,
                                fills,
                                fees,
                            )
                    if order[4] == 0 and order[5] == 0:
                        order[0] = 0
                        if loss_pending and state[1] == 0 and state[2] == 0:
                            terminated = True
                            mask |= 1 << 1
                    mask |= 1 << 2
                marked = _marked(state, daily, row)
                if marked + c[4] * c[2] / 100 < 0:
                    loss_triggered = True
                close = (
                    loss_triggered
                    or (abs(state[3]) == 2 and abs(mode - state[3]) in (2, 3))
                    or (state[4] == 1 and state[3] == 0 and abs(mode) != 2)
                )
                entry = (abs(mode) == 2 and state[3] != mode) or (
                    state[4] == 1 and _sign(state[3]) == _sign(mode)
                )
                if terminated:
                    pass
                elif loss_pending and order[0]:
                    mask |= 1 << 7
                elif close or entry:
                    state[4] = 0
                    if order[0]:
                        _settle(
                            order,
                            rates,
                            state,
                            daily,
                            c,
                            volumes,
                            values,
                            row,
                            fills,
                            fees,
                        )
                        order[0] = 0
                        mask |= 1 << 3
                    if close:
                        sizes = (abs(int(state[1])), abs(int(state[2])))
                        sides = (-_sign(state[1]), -_sign(state[2]))
                        state[3] = 0
                    else:
                        delta1 = (
                            -_sign(mode) * c[2] - int(state[1]) * int(daily[4]) * row[9]
                        )
                        delta2 = (
                            _sign(mode) * c[2] - int(state[2]) * int(daily[5]) * row[10]
                        )
                        size1, size2 = (
                            abs(delta1) / (daily[4] * row[9]),
                            abs(delta2) / (daily[5] * row[10]),
                        )
                        if (
                            not np.isfinite(size1)
                            or not np.isfinite(size2)
                            or size1 > MAX_EXACT_INT / daily[4]
                            or size2 > MAX_EXACT_INT / daily[5]
                        ):
                            raise ValueError("order outside exact integer range")
                        sizes = (int(size1), int(size2))
                        sides = (_sign(delta1), _sign(delta2))
                        state[3] = mode
                    _new_order(
                        order,
                        rates,
                        now,
                        sides,
                        sizes,
                        daily,
                        c,
                        volumes,
                        values,
                        row,
                        max(left[seg1, 0], right[seg2, 0]) + c[6],
                    )
                    if close:
                        loss_pending = loss_triggered and bool(order[0])
                        mask |= 1 << (8 if order[0] else 9)
                    else:
                        mask |= 1 << (10 if order[0] else 11)
                else:
                    mask |= 1 << 12
        last_mark = _marked(state, daily, row) if valid else np.nan
        if not np.isfinite(state[0]) or (valid and not np.isfinite(last_mark)):
            raise ValueError("accounting outside finite numeric range")
        if valid:
            peak = max(peak, last_mark)
            drawdown = max(drawdown, peak - last_mark)
        totals += fees
        if diagnostic:
            out[n, 0] = now
            out[n, 1] = row[11]
            out[n, 2] = mode if valid else np.nan
            out[n, 3] = state[3]
            out[n, 4] = mask
            out[n, 5:7] = fills
            out[n, 7:9] = fees
            out[n, 9:11] = order[4:6] if order[0] else np.zeros(2, dtype=np.int64)
            out[n, 11:13] = state[1:3]
            out[n, 13] = state[0]
            out[n, 14] = last_mark
        n += 1
        if end_observed or terminated:
            break
    return (
        state,
        out[:n] if diagnostic else out,
        np.array(
            [
                n,
                end_observed,
                terminated,
                last_mark,
                totals[0],
                totals[1],
                peak,
                drawdown,
            ]
        ),
    )


@lru_cache(maxsize=1)
def compiled_kernel_modes() -> Any:
    """Compile the fixed execution body with externally supplied mode bytes."""
    numba = importlib.import_module("numba")

    def exact_round(value: float, digits: int) -> float:
        with numba.objmode(result="float64"):
            result = round(float(value), int(digits))
        return result

    namespace = dict(vars(fast))
    namespace["_py_round"] = numba.njit(cache=False, boundscheck=True)(exact_round)
    for name in (
        "_sign",
        "_segment",
        "_marked",
        "_capacity",
        "_fill",
        "_settle",
        "_new_order",
        "_kernel_modes",
    ):
        original = _kernel_modes if name == "_kernel_modes" else getattr(fast, name)
        function = FunctionType(
            original.__code__, namespace, name, original.__defaults__
        )
        namespace[name] = numba.njit(cache=False, boundscheck=True)(function)
    return namespace["_kernel_modes"]


def run_prepared_modes(
    prepared: PreparedDay,
    modes: np.ndarray,
    config: ReplayConfig,
    initial: PortfolioState | None = None,
    *,
    diagnostic: bool = False,
    compiled: bool = True,
    peak_before: float = 0.0,
) -> NumericResult:
    """Replay a complete immutable mode vector without changing accounting."""
    if (
        type(prepared) is not PreparedDay
        or type(modes) is not np.ndarray
        or modes.shape != (len(prepared.rows),)
        or modes.dtype != np.int8
        or not modes.flags.c_contiguous
        or modes.flags.writeable
    ):
        raise ValueError("invalid immutable signal modes")
    # A read-only view may still point at a mutable bytearray. Snapshot before
    # checking content and before entering native code, as PreparedDay does.
    modes = np.frombuffer(modes.tobytes(), dtype=np.int8)
    if not np.isin(modes, (-2, -1, 0, 1, 2)).all() or np.any(
        np.isnan(prepared.rows[:, 11]) & (modes != 0)
    ):
        raise ValueError("invalid immutable signal modes")
    for array, dtype, columns in (
        (prepared.rows, np.float64, 12),
        (prepared.sessions_left, np.int64, 2),
        (prepared.sessions_right, np.int64, 2),
    ):
        if (
            not isinstance(array, np.ndarray)
            or array.ndim != 2
            or array.shape[1] != columns
            or array.dtype != dtype
            or not array.flags.c_contiguous
            or array.flags.writeable
        ):
            raise ValueError("invalid/read-write prepared array")
    if (
        len(prepared.rows) > fast.MAX_ROWS
        or prepared.daily.shape != (10,)
        or prepared.daily.dtype != np.float64
        or not prepared.daily.flags.c_contiguous
        or prepared.daily.flags.writeable
        or not len(prepared.sessions_left)
        or not len(prepared.sessions_right)
    ):
        raise ValueError("invalid prepared daily/session input")
    seed = initial if initial is not None else PortfolioState()
    if any(
        type(v) is not int
        for v in (seed.left_lots, seed.right_lots, seed.target_mode, seed.reentry)
    ):
        raise ValueError("integer initial state required")
    for leg, position in enumerate((seed.left_lots, seed.right_lots)):
        if abs(position) > MAX_EXACT_INT // int(prepared.daily[4 + leg]):
            raise ValueError("initial position outside exact integer range")
    values = (
        config.c_in,
        config.c_out,
        config.target_notional,
        config.participation,
        config.loss_percent,
        config.volume_switch_minutes,
        config.stop_buffer_minutes,
        config.cost_bps,
    )
    if not all(math.isfinite(v) for v in (*values, seed.cash, peak_before)):
        raise ValueError("nonfinite config/state/peak")
    right = (
        prepared.sessions_left
        if config.legacy_left_sessions
        else prepared.sessions_right
    )
    kernel = compiled_kernel_modes() if compiled else _kernel_modes
    final, trace, metrics = kernel(
        prepared.rows,
        prepared.daily,
        prepared.sessions_left,
        right,
        np.array(values, dtype=np.float64),
        np.array(
            [
                seed.cash,
                seed.left_lots,
                seed.right_lots,
                seed.target_mode,
                seed.reentry,
            ],
            dtype=np.float64,
        ),
        modes,
        diagnostic,
        peak_before,
    )
    return NumericResult(
        prepared.day,
        PortfolioState(
            float(final[0]), int(final[1]), int(final[2]), int(final[3]), int(final[4])
        ),
        bool(metrics[1]),
        bool(metrics[2]),
        int(metrics[0]),
        None if np.isnan(metrics[3]) else float(metrics[3]),
        (round(float(metrics[4]), 2), round(float(metrics[5]), 2)),
        float(metrics[6]),
        float(metrics[7]),
        trace,
    )
