"""Versioned sequential numeric minute kernel; existing replay.py remains oracle.

Preparation rounds each observed quote independently, never using future rows.
Research mode keeps metrics/state without allocating a per-minute output table.
Python financial rounding is preserved even when executing the Numba kernel.
"""

from __future__ import annotations

import importlib
import math
from dataclasses import dataclass
from functools import lru_cache
from types import FunctionType
from typing import Any

import numpy as np
from .replay import DayInputs, PortfolioState, ReplayConfig, ReplayResult, ReplayStep, TickLike

MAX_ROWS = 1441
MAX_EXACT_INT = 2**53 - 1
TRACE_COLUMNS = 15
# Fixed order reproduces the oracle's action tuple, including loss_closed before
# order_completed_leg and completion before settlement/new-order actions.
ACTIONS = (
    "missing_bbo",
    "loss_closed",
    "order_completed_leg",
    "settle_order",
    "session_end",
    "outside_session",
    "outside_active_window",
    "wait_loss_close",
    "close_order",
    "close_flat",
    "entry_order",
    "entry_flat",
    "hold",
)


@dataclass(frozen=True, slots=True)
class PreparedDay:
    day: str
    rows: Any  # minute,BBO x4,volume x2,value x2,mid x2,ratio
    daily: Any  # avg,std,dividend x2,lot x2,prior volume x2,CR x2
    sessions_left: Any
    sessions_right: Any

    def __post_init__(self) -> None:
        """Validate once, then own immutable bytes (also for dataclasses.replace).

        Native code must never see unchecked float-to-int conversions or buffers
        whose writable owner can change after validation. Warm calls do not scan.
        """
        if len(self.day) != 8 or not self.day.isdigit():
            raise ValueError("invalid prepared day")
        for name, dtype, columns, cap in (
            ("rows", np.float64, 12, MAX_ROWS),
            ("sessions_left", np.int64, 2, 1440),
            ("sessions_right", np.int64, 2, 1440),
        ):
            array = getattr(self, name)
            if (
                not isinstance(array, np.ndarray)
                or array.ndim != 2
                or array.shape[1] != columns
                or len(array) > cap
                or array.dtype != dtype
                or not array.flags.c_contiguous
            ):
                raise ValueError("invalid prepared shape/dtype/cap")
            snapshot = np.frombuffer(array.tobytes(), dtype=dtype).reshape(array.shape)
            object.__setattr__(self, name, snapshot)
        if (
            not isinstance(self.daily, np.ndarray)
            or self.daily.shape != (10,)
            or self.daily.dtype != np.float64
            or not self.daily.flags.c_contiguous
        ):
            raise ValueError("invalid prepared daily shape/dtype")
        object.__setattr__(self, "daily", np.frombuffer(self.daily.tobytes(), dtype=np.float64))
        d = self.daily
        if (
            not np.isfinite(d).all()
            or d[1] < 0
            or np.any(d[4:8] <= 0)
            or np.any(d[8:] < 0)
            or np.any(d[4:6] != np.floor(d[4:6]))
            or np.any(d[4:6] > MAX_EXACT_INT)
        ):
            raise ValueError("invalid prepared daily numeric range")
        for sessions in (self.sessions_left, self.sessions_right):
            if (
                not len(sessions)
                or np.any(sessions[:, 0] < 0)
                or np.any(sessions[:, 1] > 1440)
                or np.any(sessions[:, 0] >= sessions[:, 1])
                or np.any(sessions[:-1, 1] > sessions[1:, 0])
            ):
                raise ValueError("invalid prepared session range/order")
        rows = self.rows
        if (
            not np.isfinite(rows[:, 0]).all()
            or np.any(rows[:, 0] < 0)
            or np.any(rows[:, 0] > 1440)
            or np.any(rows[:, 0] != np.floor(rows[:, 0]))
            or np.any(np.diff(rows[:, 0]) <= 0)
        ):
            raise ValueError("invalid prepared minute order/range")
        if (
            not np.isfinite(rows[:, 5:9]).all()
            or np.any(rows[:, 5:9] < 0)
            or np.any(rows[:, 5:7] != np.floor(rows[:, 5:7]))
            or any(sum(int(v) for v in rows[:, 5 + leg]) > MAX_EXACT_INT for leg in (0, 1))
            or any(not math.isfinite(sum(float(v) for v in rows[:, 7 + leg])) for leg in (0, 1))
        ):
            raise ValueError("invalid prepared volume/value numeric range")
        quotes = rows[:, 1:5]
        if np.isinf(quotes).any():
            raise ValueError("nonfinite prepared quote")
        valid = np.all(np.isfinite(quotes) & (quotes > 0), axis=1)
        if not np.isnan(rows[~valid, 9:12]).all():
            raise ValueError("invalid prepared missing-quote fields")
        # Advanced boolean/index broadcasting is avoided for any valid-row count.
        selected = quotes[valid]
        mids = np.round((selected[:, (0, 2)] + selected[:, (1, 3)]) / 2, 6)
        denominator = mids[:, 1] + d[3]
        if np.any(mids <= 0) or np.any(denominator <= 0) or not np.isfinite(mids).all():
            raise ValueError("invalid prepared midpoint/denominator")
        ratios = np.round((mids[:, 0] + d[2]) / denominator, 5)
        if (
            not np.isfinite(ratios).all()
            or not np.array_equal(rows[valid, 9:11], mids)
            or not np.array_equal(rows[valid, 11], ratios)
        ):
            raise ValueError("prepared quote/ratio cache differs from causal row inputs")


@dataclass(frozen=True, slots=True)
class NumericResult:
    day: str
    final_state: PortfolioState
    end_observed: bool
    terminated_by_loss: bool
    steps_observed: int
    final_marked_pl: float | None
    commissions: tuple[float, float]
    peak: float
    sampled_drawdown: float  # zero-initial/explicit carried peak; NOT legacy Drawdown1
    trace: Any

    @property
    def complete(self) -> bool:
        return self.end_observed or self.terminated_by_loss

    def reference_result(self) -> ReplayResult:
        """Materialize diagnostic objects outside timed/research kernel calls."""
        if len(self.trace) != self.steps_observed:
            raise ValueError("research mode has no detailed trace")
        steps = []
        for row in self.trace:
            mask = int(row[4])
            steps.append(
                ReplayStep(
                    self.day,
                    int(row[0]),
                    None if np.isnan(row[1]) else float(row[1]),
                    None if np.isnan(row[2]) else int(row[2]),
                    int(row[3]),
                    tuple(action for i, action in enumerate(ACTIONS) if mask & (1 << i)),
                    (int(row[5]), int(row[6])),
                    (float(row[7]), float(row[8])),
                    (int(row[9]), int(row[10])),
                    (int(row[11]), int(row[12])),
                    float(row[13]),
                    None if np.isnan(row[14]) else float(row[14]),
                )
            )
        return ReplayResult(
            tuple(steps), self.final_state, self.end_observed, self.terminated_by_loss
        )


def prepare_day(ticks: tuple[TickLike, ...], daily: DayInputs) -> PreparedDay:
    if len(ticks) > MAX_ROWS:
        raise ValueError("minute row cap exceeded")
    values = [
        daily.avg_ratio,
        daily.std_ratio,
        *daily.dividend_sums,
        *daily.round_lots,
        *daily.prior_volumes,
        *daily.commission_rates,
    ]
    if not all(math.isfinite(v) for v in values):
        raise ValueError("nonfinite daily input")
    if any(type(lot) is not int or not 0 < lot <= MAX_EXACT_INT for lot in daily.round_lots):
        raise ValueError("daily round lots outside exact integer range")
    if any(
        type(boundary) is not int
        for parts in daily.sessions
        for s in parts
        for boundary in (s.start, s.end)
    ):
        raise ValueError("native session boundaries must be integer minutes")
    if any(len(parts) > 1440 for parts in daily.sessions):
        raise ValueError("session cap exceeded")
    rows = np.zeros((len(ticks), 12), dtype=np.float64)
    previous = -1
    units = [0, 0]
    totals = [0.0, 0.0]
    for i, tick in enumerate(ticks):
        now = tick.available_at
        if tick.day != daily.day or type(now) is not int or not previous < now <= 1440:
            raise ValueError("ticks must be one day in strictly increasing minute order")
        previous = now
        rows[i, 0] = now
        quotes = (tick.left_bid, tick.left_ask, tick.right_bid, tick.right_ask)
        if any(q is not None and not math.isfinite(q) for q in quotes):
            raise ValueError("nonfinite quote")
        rows[i, 1:5] = [np.nan if q is None else q for q in quotes]
        for leg, bar in enumerate((tick.left_bar, tick.right_bar)):
            if bar is None:
                continue
            if bar.day != daily.day or bar.available_at != now:
                raise ValueError("bar/day/boundary mismatch")
            if (
                type(bar.size_units) is not int
                or bar.size_units < 0
                or not math.isfinite(bar.traded_value)
                or bar.traded_value < 0
            ):
                raise ValueError("invalid bar volume/value")
            units[leg] += bar.size_units
            totals[leg] += bar.traded_value
            if units[leg] > MAX_EXACT_INT or not math.isfinite(totals[leg]):
                raise ValueError("cumulative input outside numeric range")
            rows[i, 5 + leg] = bar.size_units
            rows[i, 7 + leg] = bar.traded_value
        if all(q is not None and q > 0 for q in quotes):
            # Same scalar NumPy operations as the reference, once per preparation.
            assert quotes[0] is not None and quotes[1] is not None
            assert quotes[2] is not None and quotes[3] is not None
            mid1 = float(np.round((float(quotes[0]) + float(quotes[1])) / 2, 6))
            mid2 = float(np.round((float(quotes[2]) + float(quotes[3])) / 2, 6))
            divisor = mid2 + daily.dividend_sums[1]
            if divisor <= 0:
                raise ValueError("nonpositive adjusted denominator")
            ratio = float(np.round((mid1 + daily.dividend_sums[0]) / divisor, 5))
            if not all(math.isfinite(v) for v in (mid1, mid2, ratio)) or min(mid1, mid2) <= 0:
                raise ValueError("invalid rounded midpoint/ratio")
            rows[i, 9:12] = (mid1, mid2, ratio)
        else:
            rows[i, 9:12] = np.nan
    packed = np.array(values, dtype=np.float64)
    left, right = [
        np.array([(s.start, s.end) for s in parts], dtype=np.int64) for parts in daily.sessions
    ]
    for array in (rows, packed, left, right):
        array.setflags(write=False)
    return PreparedDay(daily.day, rows, packed, left, right)


def _py_round(value: float, digits: int) -> float:
    return round(float(value), digits)


def _sign(value: float) -> int:
    return int(value > 0) - int(value < 0)


def _mode(ratio: float, avg: float, std: float, c_in: float, c_out: float) -> int:
    mode = 0
    if avg + c_in * std <= ratio:
        mode = 2
    if avg + c_out * std < ratio < avg + c_in * std:
        mode = 1
    if avg - c_out * std <= ratio <= avg + c_out * std:
        mode = 0
    if avg - c_in * std < ratio < avg - c_out * std:
        mode = -1
    if ratio <= avg - c_in * std:
        mode = -2
    return mode


def _segment(now: int, sessions: Any) -> int:
    for i in range(len(sessions)):
        if sessions[i, 0] < now < sessions[i, 1]:
            return i
    return -1


def _marked(state: Any, daily: Any, row: Any) -> float:
    p1, p2 = int(state[1]), int(state[2])
    r1, r2 = int(daily[4]), int(daily[5])
    return float(
        state[0]
        + r1 * max(0, p1) * row[1]
        + r1 * min(0, p1) * row[2]
        + r2 * max(0, p2) * row[3]
        + r2 * min(0, p2) * row[4]
    )


def _capacity(order: Any, rates: Any, leg: int, volumes: Any) -> int:
    return int((volumes[leg] - order[6 + leg]) * rates[leg])


def _fill(
    order: Any,
    rates: Any,
    leg: int,
    quantity: int,
    state: Any,
    daily: Any,
    c: Any,
    volumes: Any,
    values: Any,
    row: Any,
    fills: Any,
    fees: Any,
) -> None:
    if quantity <= 0:
        return
    interval = volumes[leg] - order[6 + leg]
    price = (
        _py_round((values[leg] - rates[2 + leg]) / interval, 6) if interval > 0 else row[9 + leg]
    )
    lot = int(daily[4 + leg])
    if quantity > MAX_EXACT_INT // lot:
        raise ValueError("fill outside exact integer range")
    new_position = int(state[1 + leg]) + order[2 + leg] * quantity
    if abs(new_position) > MAX_EXACT_INT // lot:
        raise ValueError("resulting position outside exact integer range")
    notional = _py_round(lot * quantity * price, 2)
    fee = _py_round(notional * daily[8 + leg] * c[7] / 10000, 2)
    state[1 + leg] = new_position
    state[0] -= order[2 + leg] * notional + fee
    order[4 + leg] -= quantity
    fills[leg] += quantity
    fees[leg] += fee


def _settle(
    order: Any,
    rates: Any,
    state: Any,
    daily: Any,
    c: Any,
    volumes: Any,
    values: Any,
    row: Any,
    fills: Any,
    fees: Any,
) -> None:
    for leg in (0, 1):
        quantity = min(_capacity(order, rates, leg, volumes), order[4 + leg])
        if quantity > 0:
            _fill(order, rates, leg, quantity, state, daily, c, volumes, values, row, fills, fees)


def _new_order(
    order: Any,
    rates: Any,
    now: int,
    sides: Any,
    sizes: Any,
    daily: Any,
    c: Any,
    volumes: Any,
    values: Any,
    row: Any,
    start: float,
) -> None:
    order[0] = int(sizes[0] != 0 or sizes[1] != 0)
    if not order[0]:
        return
    if now - start > c[5] and volumes[0] > 0 and volumes[1] > 0:
        need1, need2 = sizes[0] / volumes[0], sizes[1] / volumes[1]
    else:
        need1 = int(daily[4]) * sizes[0] * row[9] / daily[6]
        need2 = int(daily[5]) * sizes[1] * row[10] / daily[7]
    if need1 > need2:
        rates[0] = c[3]
        rates[1] = max(0.01, _py_round(c[3] * need2 / need1, 2)) if need1 > 0 else 0.01
    else:
        rates[1] = c[3]
        rates[0] = max(0.01, _py_round(c[3] * need1 / need2, 2)) if need2 > 0 else 0.01
    order[1] = now
    for leg in (0, 1):
        order[2 + leg] = sides[leg]
        order[4 + leg] = sizes[leg]
        order[6 + leg] = volumes[leg]
        rates[2 + leg] = values[leg]


def _kernel(
    rows: Any,
    daily: Any,
    left: Any,
    right: Any,
    c: Any,
    seed: Any,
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
            mode = _mode(row[11], daily[0], daily[1], c[0], c[1])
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
                    _settle(order, rates, state, daily, c, volumes, values, row, fills, fees)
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
                    or (order[5] > 0 and _capacity(order, rates, 1, volumes) >= order[5])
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
                        _settle(order, rates, state, daily, c, volumes, values, row, fills, fees)
                        order[0] = 0
                        mask |= 1 << 3
                    if close:
                        sizes = (abs(int(state[1])), abs(int(state[2])))
                        sides = (-_sign(state[1]), -_sign(state[2]))
                        state[3] = 0
                    else:
                        delta1 = -_sign(mode) * c[2] - int(state[1]) * int(daily[4]) * row[9]
                        delta2 = _sign(mode) * c[2] - int(state[2]) * int(daily[5]) * row[10]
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
        np.array([n, end_observed, terminated, last_mark, totals[0], totals[1], peak, drawdown]),
    )


@lru_cache(maxsize=1)
def compiled_kernel() -> Any:
    """Optional Numba lives only in a separate environment; no oracle mutation."""
    numba = importlib.import_module("numba")

    def exact_round(value: float, digits: int) -> float:
        # Numba native round differs from CPython at ties (e.g. 2.675 -> 2.67).
        # Financial rounding occurs only at orders/fills, not at every minute.
        with numba.objmode(result="float64"):
            result = round(float(value), int(digits))
        return result

    namespace = dict(globals())
    namespace["_py_round"] = numba.njit(cache=False, boundscheck=True)(exact_round)
    for name in (
        "_sign",
        "_mode",
        "_segment",
        "_marked",
        "_capacity",
        "_fill",
        "_settle",
        "_new_order",
        "_kernel",
    ):
        original = globals()[name]
        function = FunctionType(original.__code__, namespace, name, original.__defaults__)
        namespace[name] = numba.njit(cache=False, boundscheck=True)(function)
    return namespace["_kernel"]


def run_prepared(
    prepared: PreparedDay,
    config: ReplayConfig,
    initial: PortfolioState | None = None,
    *,
    diagnostic: bool = False,
    compiled: bool = True,
    peak_before: float = 0.0,
) -> NumericResult:
    seed = initial if initial is not None else PortfolioState()
    for array, columns in (
        (prepared.rows, 12),
        (prepared.sessions_left, 2),
        (prepared.sessions_right, 2),
    ):
        if (
            not isinstance(array, np.ndarray)
            or array.ndim != 2
            or array.shape[1] != columns
            or not array.flags.c_contiguous
            or array.flags.writeable
        ):
            raise ValueError("invalid/read-write prepared array")
    if (
        prepared.rows.dtype != np.float64
        or len(prepared.rows) > MAX_ROWS
        or prepared.daily.shape != (10,)
        or prepared.daily.dtype != np.float64
        or prepared.daily.flags.writeable
        or not prepared.daily.flags.c_contiguous
        or prepared.sessions_left.dtype != np.int64
        or prepared.sessions_right.dtype != np.int64
        or not len(prepared.sessions_left)
        or not len(prepared.sessions_right)
    ):
        raise ValueError("invalid prepared shape/dtype")
    if any(
        type(v) is not int
        for v in (seed.left_lots, seed.right_lots, seed.target_mode, seed.reentry)
    ):
        raise ValueError("integer initial state required")
    for leg, position in enumerate((seed.left_lots, seed.right_lots)):
        if abs(position) > MAX_EXACT_INT // int(prepared.daily[4 + leg]):
            raise ValueError("initial position outside exact integer range")
    values = [
        config.c_in,
        config.c_out,
        config.target_notional,
        config.participation,
        config.loss_percent,
        config.volume_switch_minutes,
        config.stop_buffer_minutes,
        config.cost_bps,
    ]
    if not all(math.isfinite(v) for v in (*values, seed.cash, peak_before)):
        raise ValueError("nonfinite config/state/peak")
    c = np.array(values, dtype=np.float64)
    state = np.array(
        [seed.cash, seed.left_lots, seed.right_lots, seed.target_mode, seed.reentry],
        dtype=np.float64,
    )
    right = prepared.sessions_left if config.legacy_left_sessions else prepared.sessions_right
    kernel = compiled_kernel() if compiled else _kernel
    final, trace, metrics = kernel(
        prepared.rows,
        prepared.daily,
        prepared.sessions_left,
        right,
        c,
        state,
        diagnostic,
        peak_before,
    )
    return NumericResult(
        prepared.day,
        PortfolioState(float(final[0]), int(final[1]), int(final[2]), int(final[3]), int(final[4])),
        bool(metrics[1]),
        bool(metrics[2]),
        int(metrics[0]),
        None if np.isnan(metrics[3]) else float(metrics[3]),
        (round(float(metrics[4]), 2), round(float(metrics[5]), 2)),
        float(metrics[6]),
        float(metrics[7]),
        trace,
    )
