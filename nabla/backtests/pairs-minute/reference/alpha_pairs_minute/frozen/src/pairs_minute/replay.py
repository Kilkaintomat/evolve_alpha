"""Fixed-parameter, minute-clock approximation of serial Continuous 1.13.

All daily PT-derived quantities are injected by the caller. This module must
not infer them from future minutes or claim event-level PT equivalence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np


class BarLike(Protocol):
    day: str
    available_at: int
    size_units: int
    traded_value: float


class TickLike(Protocol):
    day: str
    available_at: int
    left_bid: float | None
    left_ask: float | None
    right_bid: float | None
    right_ask: float | None
    left_bar: BarLike | None
    right_bar: BarLike | None


@dataclass(frozen=True, slots=True)
class Session:
    start: int  # minutes after midnight
    end: int

    def __post_init__(self) -> None:
        if not 0 <= self.start < self.end <= 1440:
            raise ValueError("session must have 0 <= start < end <= 1440")


@dataclass(frozen=True, slots=True)
class ReplayConfig:
    c_in: float
    c_out: float
    target_notional: float  # exact serial N, not inferred pair capital
    participation: float
    loss_percent: float
    volume_switch_minutes: float
    stop_buffer_minutes: float
    cost_bps: float
    legacy_left_sessions: bool = True  # serial builds both session arrays from leg 1

    def __post_init__(self) -> None:
        if not (self.c_in >= self.c_out >= 0):
            raise ValueError("expected c_in >= c_out >= 0")
        if self.target_notional <= 0 or not 0 < self.participation <= 1:
            raise ValueError("target and participation must be positive")
        if (
            min(
                self.loss_percent,
                self.volume_switch_minutes,
                self.stop_buffer_minutes,
                self.cost_bps,
            )
            < 0
        ):
            raise ValueError("loss, timing and cost must be non-negative")


MICROSECONDS_PER_MINUTE = 60_000_000


def config_from_serial_constants(
    values: tuple[float, ...], *, target_notional: float
) -> tuple[ReplayConfig, int, float]:
    """Decode the exact nine serial c-fields; c5/c6 are microseconds."""
    if len(values) != 9:
        raise ValueError("serial constants require nine numeric fields")
    window = int(values[2])
    if window <= 0 or values[2] != window:
        raise ValueError("serial history window must be a positive integer")
    config = ReplayConfig(
        c_in=values[0],
        c_out=values[1],
        target_notional=target_notional,
        participation=values[3],
        loss_percent=values[4],
        volume_switch_minutes=values[5] / MICROSECONDS_PER_MINUTE,
        stop_buffer_minutes=values[6] / MICROSECONDS_PER_MINUTE,
        cost_bps=values[7],
    )
    return config, window, values[8]


@dataclass(frozen=True, slots=True)
class DayInputs:
    day: str
    avg_ratio: float
    std_ratio: float
    dividend_sums: tuple[float, float]
    round_lots: tuple[int, int]
    prior_volumes: tuple[float, float]
    commission_rates: tuple[float, float]
    sessions: tuple[tuple[Session, ...], tuple[Session, ...]]

    def __post_init__(self) -> None:
        if self.std_ratio < 0 or any(value <= 0 for value in self.round_lots):
            raise ValueError("invalid ratio dispersion or lot size")
        if any(value <= 0 for value in self.prior_volumes):
            raise ValueError("prior volume must be positive")
        if any(value < 0 for value in self.commission_rates):
            raise ValueError("commission rates must be non-negative")
        if not self.sessions[0] or not self.sessions[1]:
            raise ValueError("both legs need at least one session")
        for segments in self.sessions:
            if any(
                left.end > right.start
                for left, right in zip(segments, segments[1:], strict=False)
            ):
                raise ValueError("sessions must be sorted and non-overlapping")


@dataclass(frozen=True, slots=True)
class PortfolioState:
    cash: float = 0.0
    left_lots: int = 0
    right_lots: int = 0
    target_mode: int = 0
    reentry: int = 0


@dataclass(frozen=True, slots=True)
class ReplayStep:
    day: str
    minute: int
    ratio: float | None
    signal_mode: int | None
    target_mode: int
    actions: tuple[str, ...]
    fill_lots: tuple[int, int]
    commissions: tuple[float, float]
    remaining_lots: tuple[int, int]
    positions: tuple[int, int]
    cash: float
    marked_pl: float | None


@dataclass(frozen=True, slots=True)
class ReplayResult:
    steps: tuple[ReplayStep, ...]
    final_state: PortfolioState
    end_observed: bool
    terminated_by_loss: bool = False

    @property
    def complete(self) -> bool:
        return self.end_observed or self.terminated_by_loss


@dataclass(frozen=True, slots=True)
class CorporateAction:
    day: str
    dividends: tuple[float, float] = (0.0, 0.0)
    splits: tuple[float, float] = (1.0, 1.0)


def rollover_state(
    previous: PortfolioState,
    *,
    previous_day: str,
    execution_day: str,
    actions: tuple[CorporateAction, ...],
    previous_round_lots: tuple[int, int],
    current_round_lots: tuple[int, int],
    dividend_factor: float,
) -> PortfolioState:
    """Apply effective-only CA using the serial OS->OE cash/position order.

    The caller must provide one action per effective day, not future entries
    from a cumulative PT_CA snapshot. Historical *signal* adjustment is a
    separate policy and is not performed here.

    Compatibility policy: cash at effective date, the supplied dividend factor
    for BOTH signs, current-day lots for dividend cash, splits rounded before
    old/new lot conversion. No payment-date ledger or fractional cash-in-lieu.
    """
    if (
        len(previous_day) != 8
        or len(execution_day) != 8
        or previous_day >= execution_day
    ):
        raise ValueError("invalid consecutive replay day boundary")
    if any(lot <= 0 for lot in (*previous_round_lots, *current_round_lots)):
        raise ValueError("round lots must be positive")
    if not 0 <= dividend_factor <= 1:
        raise ValueError("invalid dividend factor")
    cash = previous.cash
    positions = [previous.left_lots, previous.right_lots]
    last_day = previous_day
    for action in actions:
        if not last_day < action.day <= execution_day:
            raise ValueError("corporate actions must be strictly ordered and effective")
        if any(coefficient <= 0 for coefficient in action.splits):
            raise ValueError("split coefficients must be positive")
        for leg in (0, 1):
            cash += (
                current_round_lots[leg]
                * positions[leg]
                * action.dividends[leg]
                * dividend_factor
            )
        cash = round(cash, 6)
        for leg in (0, 1):
            positions[leg] = int(round(positions[leg] * action.splits[leg]))
        last_day = action.day
    for leg in (0, 1):
        if current_round_lots[leg] != previous_round_lots[leg]:
            positions[leg] = int(
                positions[leg] * previous_round_lots[leg] / current_round_lots[leg]
            )
    return PortfolioState(
        cash, positions[0], positions[1], previous.target_mode, previous.reentry
    )


@dataclass(slots=True)
class _WorkingState:
    cash: float
    positions: list[int]
    target_mode: int
    reentry: int


@dataclass(slots=True)
class _Order:
    day: str
    created_at: int
    sides: tuple[int, int]
    remaining: list[int]
    rates: tuple[float, float]
    start_volumes: tuple[int, int]
    start_values: tuple[float, float]


def classify_mode(
    ratio: float, avg: float, std: float, c_in: float, c_out: float
) -> int:
    """Preserve serial's five independent if statements and boundary ties."""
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


def participation_rates(
    *,
    now: int,
    start: float,
    threshold: float,
    volume: tuple[int, int],
    prior_volume: tuple[float, float],
    lots: tuple[int, int],
    prices: tuple[float, float],
    round_lots: tuple[int, int],
    base: float,
) -> tuple[float, float]:
    """Port serial calc_PR, including its 0.01 floor and two-decimal tie rule."""
    if now - start > threshold and volume[0] > 0 and volume[1] > 0:
        need1, need2 = lots[0] / volume[0], lots[1] / volume[1]
    else:
        need1 = round_lots[0] * lots[0] * prices[0] / prior_volume[0]
        need2 = round_lots[1] * lots[1] * prices[1] / prior_volume[1]
    if need1 > need2:
        rate1 = base
        rate2 = max(0.01, round(base * need2 / need1, 2)) if need1 > 0 else 0.01
    else:
        rate2 = base
        rate1 = max(0.01, round(base * need1 / need2, 2)) if need2 > 0 else 0.01
    return rate1, rate2


def _segment(now: int, sessions: tuple[Session, ...]) -> Session | None:
    return next((part for part in sessions if part.start < now < part.end), None)


def _sign(value: float | int) -> int:
    return (value > 0) - (value < 0)


def _marked(state: _WorkingState, daily: DayInputs, quotes: tuple[float, ...]) -> float:
    bid1, ask1, bid2, ask2 = quotes
    p1, p2 = state.positions
    r1, r2 = daily.round_lots
    return (
        state.cash
        + r1 * max(0, p1) * bid1
        + r1 * min(0, p1) * ask1
        + r2 * max(0, p2) * bid2
        + r2 * min(0, p2) * ask2
    )


def _capacity(order: _Order, leg: int, volumes: list[int]) -> int:
    return int((volumes[leg] - order.start_volumes[leg]) * order.rates[leg])


def _fill(
    order: _Order,
    leg: int,
    quantity: int,
    state: _WorkingState,
    daily: DayInputs,
    config: ReplayConfig,
    volumes: list[int],
    values: list[float],
    midpoint: float,
) -> float:
    if quantity <= 0:
        return 0.0
    interval_volume = volumes[leg] - order.start_volumes[leg]
    price = (
        round((values[leg] - order.start_values[leg]) / interval_volume, 6)
        if interval_volume > 0
        else midpoint
    )
    notional = round(daily.round_lots[leg] * quantity * price, 2)
    fee = round(notional * daily.commission_rates[leg] * config.cost_bps / 10000, 2)
    state.positions[leg] += order.sides[leg] * quantity
    state.cash -= order.sides[leg] * notional + fee
    order.remaining[leg] -= quantity
    return fee


@dataclass(slots=True)
class _TickExecution:
    state: _WorkingState
    daily: DayInputs
    config: ReplayConfig
    volumes: list[int]
    values: list[float]
    mids: tuple[float, float]
    fills: list[int]
    fees: list[float]

    def fill(self, order: _Order, leg: int, quantity: int) -> None:
        self.fees[leg] += _fill(
            order,
            leg,
            quantity,
            self.state,
            self.daily,
            self.config,
            self.volumes,
            self.values,
            self.mids[leg],
        )
        self.fills[leg] += quantity

    def settle(self, order: _Order) -> None:
        for leg in (0, 1):
            quantity = min(_capacity(order, leg, self.volumes), order.remaining[leg])
            if quantity > 0:
                self.fill(order, leg, quantity)


def _new_order(
    *,
    day: str,
    now: int,
    sides: tuple[int, int],
    sizes: tuple[int, int],
    config: ReplayConfig,
    daily: DayInputs,
    volumes: list[int],
    values: list[float],
    mids: tuple[float, float],
    session_start: float,
) -> _Order | None:
    if sizes == (0, 0):
        return None
    rates = participation_rates(
        now=now,
        start=session_start,
        threshold=config.volume_switch_minutes,
        volume=(volumes[0], volumes[1]),
        prior_volume=daily.prior_volumes,
        lots=sizes,
        prices=mids,
        round_lots=daily.round_lots,
        base=config.participation,
    )
    return _Order(
        day,
        now,
        sides,
        [*sizes],
        rates,
        (volumes[0], volumes[1]),
        (values[0], values[1]),
    )


def run_day(
    ticks: tuple[TickLike, ...],
    daily: DayInputs,
    config: ReplayConfig,
    initial: PortfolioState | None = None,
) -> ReplayResult:
    """Replay one day from fresh mutable state; never mutate the input seed."""
    seed = initial if initial is not None else PortfolioState()
    state = _WorkingState(
        seed.cash, [seed.left_lots, seed.right_lots], seed.target_mode, seed.reentry
    )
    order: _Order | None = None
    volumes = [0, 0]
    values = [0.0, 0.0]
    steps: list[ReplayStep] = []
    end_observed = False
    terminated_by_loss = False
    last_minute = -1
    loss_triggered = False
    loss_close_pending = False
    sessions = (
        (daily.sessions[0], daily.sessions[0])
        if config.legacy_left_sessions
        else daily.sessions
    )

    for tick in ticks:
        now = tick.available_at
        if tick.day != daily.day or now <= last_minute:
            raise ValueError(
                "ticks must be one day in strictly increasing minute order"
            )
        last_minute = now
        for leg, bar in enumerate((tick.left_bar, tick.right_bar)):
            if bar is not None:
                if bar.day != daily.day or bar.available_at != now:
                    raise ValueError("bar/day/boundary mismatch")
                volumes[leg] += bar.size_units
                values[leg] += bar.traded_value

        actions: list[str] = []
        fills = [0, 0]
        fees = [0.0, 0.0]
        ratio: float | None = None
        mode: int | None = None
        quotes_raw = (tick.left_bid, tick.left_ask, tick.right_bid, tick.right_ask)
        quotes_valid = all(q is not None and q > 0 for q in quotes_raw)
        if quotes_valid:
            bid1, ask1, bid2, ask2 = quotes_raw
            assert bid1 is not None and ask1 is not None
            assert bid2 is not None and ask2 is not None
            quotes = (bid1, ask1, bid2, ask2)
            mid1 = float(np.round((bid1 + ask1) / 2, 6))
            mid2 = float(np.round((bid2 + ask2) / 2, 6))
            divisor = mid2 + daily.dividend_sums[1]
            if divisor <= 0:
                raise ValueError("nonpositive adjusted denominator")
            ratio = float(np.round((mid1 + daily.dividend_sums[0]) / divisor, 5))
            mode = classify_mode(
                ratio, daily.avg_ratio, daily.std_ratio, config.c_in, config.c_out
            )
            mids = (mid1, mid2)
        else:
            quotes = None
            mids = None
            actions.append("missing_bbo")

        if quotes is not None and mids is not None and mode is not None:
            execution = _TickExecution(
                state, daily, config, volumes, values, mids, fills, fees
            )
            final_end = min(sessions[0][-1].end, sessions[1][-1].end)
            if now > final_end - config.stop_buffer_minutes:
                if order is not None:
                    execution.settle(order)
                    order = None
                    actions.append("settle_order")
                    state.reentry = -1 if loss_triggered else 1
                actions.append("session_end")
                end_observed = True
            else:
                seg1 = _segment(now, sessions[0])
                seg2 = _segment(now, sessions[1])
                if seg1 is None or seg2 is None:
                    if order is not None:
                        execution.settle(order)
                        order = None
                        actions.append("settle_order")
                        state.reentry = -1 if loss_triggered else 1
                    actions.append("outside_session")
                elif (
                    now < max(seg1.start, seg2.start) + config.stop_buffer_minutes
                    or now > min(seg1.end, seg2.end) - config.stop_buffer_minutes
                ):
                    if order is not None:
                        execution.settle(order)
                        order = None
                        actions.append("settle_order")
                        state.reentry = -1 if loss_triggered else 1
                    actions.append("outside_active_window")
                else:
                    if order is not None and any(
                        order.remaining[leg] > 0
                        and _capacity(order, leg, volumes) >= order.remaining[leg]
                        for leg in (0, 1)
                    ):
                        for leg in (0, 1):
                            if (
                                order.remaining[leg] > 0
                                and _capacity(order, leg, volumes)
                                >= order.remaining[leg]
                            ):
                                execution.fill(order, leg, order.remaining[leg])
                        if order.remaining == [0, 0]:
                            order = None
                            if loss_close_pending and state.positions == [0, 0]:
                                terminated_by_loss = True
                                actions.append("loss_closed")
                        actions.append("order_completed_leg")

                    marked = _marked(state, daily, quotes)
                    if marked + config.loss_percent * config.target_notional / 100 < 0:
                        loss_triggered = True
                    close = (
                        loss_triggered
                        or (
                            abs(state.target_mode) == 2
                            and abs(mode - state.target_mode) in (2, 3)
                        )
                        or (
                            state.reentry == 1
                            and state.target_mode == 0
                            and abs(mode) != 2
                        )
                    )
                    entry = (abs(mode) == 2 and state.target_mode != mode) or (
                        state.reentry == 1 and _sign(state.target_mode) == _sign(mode)
                    )
                    if terminated_by_loss:
                        pass  # serial stops after a fully filled loss close
                    elif loss_close_pending and order is not None:
                        actions.append("wait_loss_close")
                    elif close:
                        state.reentry = 0
                        if order is not None:
                            execution.settle(order)
                            order = None
                            actions.append("settle_order")
                        sizes = (abs(state.positions[0]), abs(state.positions[1]))
                        sides = (-_sign(state.positions[0]), -_sign(state.positions[1]))
                        state.target_mode = 0
                        order = _new_order(
                            day=daily.day,
                            now=now,
                            sides=sides,
                            sizes=sizes,
                            config=config,
                            daily=daily,
                            volumes=volumes,
                            values=values,
                            mids=mids,
                            session_start=max(seg1.start, seg2.start)
                            + config.stop_buffer_minutes,
                        )
                        loss_close_pending = loss_triggered and order is not None
                        actions.append("close_order" if order else "close_flat")
                    elif entry:
                        state.reentry = 0
                        if order is not None:
                            execution.settle(order)
                            order = None
                            actions.append("settle_order")
                        target_sides = (-_sign(mode), _sign(mode))
                        delta1 = (
                            target_sides[0] * config.target_notional
                            - state.positions[0] * daily.round_lots[0] * mid1
                        )
                        delta2 = (
                            target_sides[1] * config.target_notional
                            - state.positions[1] * daily.round_lots[1] * mid2
                        )
                        sizes = (
                            int(abs(delta1) / (daily.round_lots[0] * mid1)),
                            int(abs(delta2) / (daily.round_lots[1] * mid2)),
                        )
                        sides = (_sign(delta1), _sign(delta2))
                        state.target_mode = mode
                        order = _new_order(
                            day=daily.day,
                            now=now,
                            sides=sides,
                            sizes=sizes,
                            config=config,
                            daily=daily,
                            volumes=volumes,
                            values=values,
                            mids=mids,
                            session_start=max(seg1.start, seg2.start)
                            + config.stop_buffer_minutes,
                        )
                        actions.append("entry_order" if order else "entry_flat")
                    else:
                        actions.append("hold")

        steps.append(
            ReplayStep(
                daily.day,
                now,
                ratio,
                mode,
                state.target_mode,
                tuple(actions),
                (fills[0], fills[1]),
                (fees[0], fees[1]),
                (order.remaining[0], order.remaining[1]) if order else (0, 0),
                (state.positions[0], state.positions[1]),
                state.cash,
                _marked(state, daily, quotes) if quotes is not None else None,
            )
        )
        if end_observed or terminated_by_loss:
            break

    return ReplayResult(
        tuple(steps),
        PortfolioState(
            state.cash,
            state.positions[0],
            state.positions[1],
            state.target_mode,
            state.reentry,
        ),
        end_observed,
        terminated_by_loss,
    )
