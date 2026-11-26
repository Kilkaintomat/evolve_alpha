"""Execute absolute share targets under the historical two-leg interval POV model."""
import numpy as np
import pandas as pd

from .cli import ROOT

REFERENCE = ROOT / "backtests/pairs-minute/reference"
SYMBOLS = ("CHMF", "NLMK")
MODEL = "minute-pair-interval-pov-v1"
TRACE = ["minute", "filled_left_lots", "filled_right_lots", "fee_left", "fee_right",
         "pending_left_lots", "pending_right_lots", "left_lots", "right_lots", "cash", "marked_pl"]
REF_COLUMNS = [0, *range(5, 15)]
FILL_COLUMNS = ["decision_id", "day", "minute_msk", "symbol", "shares", "price", "fee"]


def day_replay(day, events, initial, config, spread):
    """events maps Moscow minutes to validated decisions for this one session."""
    from alpha_pairs_candles import execution
    from alpha_pairs_minute.frozen.src.pairs_minute import fast_replay as base

    # Use exactly the pinned spread, cash and rounding implementation. The
    # historical mode kernel is never called. Its helpers index cost at c[7].
    fill = execution._clone(execution._fill, dict(vars(execution), HALF_SPREAD=spread / 20000))
    constants = np.zeros(8)
    constants[[3, 5, 6, 7]] = (config.participation, config.volume_switch_minutes,
                                config.stop_buffer_minutes, config.cost_bps)
    state = np.array([initial.cash, initial.left_lots, initial.right_lots], dtype=float)
    lots = tuple(map(int, day.daily[4:6]))
    volumes, values = np.zeros(2, dtype=np.int64), np.zeros(2)
    order, rates = np.zeros(8, dtype=np.int64), np.zeros(4)
    left = day.sessions_left
    right = left if config.legacy_left_sessions else day.sessions_right
    end = min(left[-1, 1], right[-1, 1])
    trace, ledger, submissions = [], [], []
    seen = set()
    active = None
    complete = False
    for row in day.rows:
        now = int(row[0])
        volumes += row[5:7].astype(np.int64)
        values += row[7:9]
        filled, fees = np.zeros(2, dtype=np.int64), np.zeros(2)
        decision = events.get(now)
        valid = np.isfinite(row[1:5]).all()
        seg1, seg2 = base._segment(now, left), base._segment(now, right)
        start = max(left[seg1, 0], right[seg2, 0]) + config.stop_buffer_minutes
        stop = min(left[seg1, 1], right[seg2, 1]) - config.stop_buffer_minutes
        tradable = valid and seg1 >= 0 and seg2 >= 0 and start <= now <= stop
        if active is not None:
            settle = not tradable or decision is not None or now >= deadline
            if valid:
                capacities = [base._capacity(order, rates, leg, volumes) for leg in (0, 1)]
                ready = [leg for leg in (0, 1) if order[4 + leg] and capacities[leg] >= order[4 + leg]]
                # A tradable minute books complete legs first. On replacement/expiry,
                # only then settle the remaining legs, preserving cash posting order.
                legs = ready if tradable else []
                if settle:
                    legs = legs + [leg for leg in (0, 1) if leg not in legs]
                for leg in legs:
                    symbol = SYMBOLS[leg]
                    quantity = min(capacities[leg], order[4 + leg])
                    fill(order, rates, leg, quantity, state, day.daily, constants,
                         volumes, values, row, filled, fees)
                    if filled[leg]:
                        # Same two price roundings as the pinned interval-HLC3 fill.
                        price = base._py_round((values[leg] - rates[2 + leg]) / (volumes[leg] - order[6 + leg]), 6)
                        side = int(order[2 + leg])
                        price = base._py_round(price * (1 + side * (spread / 20000)), 6)
                        ledger.append((active.id, day.day, now, symbol,
                                       side * int(filled[leg]) * lots[leg], price, fees[leg]))
            if (valid and not tradable) or now >= deadline or not order[4:6].any() or decision:
                active = None
        if decision:
            if not tradable:
                raise ValueError(f"Pair decision outside a common tradable bar: {day.day} {now}")
            seen.add(now)
            # A pair order always expires at the session boundary or earlier.
            until = decision.until.tz_convert("Europe/Moscow")
            deadline = end if until.strftime("%Y%m%d") > day.day else until.hour * 60 + until.minute
            deltas = []
            for leg, symbol in enumerate(SYMBOLS):
                target = decision.targets[symbol]
                delta = target // lots[leg] - int(state[1 + leg])
                if target % lots[leg] or max(abs(target), abs(delta) * lots[leg]) > base.MAX_EXACT_INT:
                    raise ValueError(f"Unrepresentable share target for {symbol}")
                deltas.append(delta)
            sides = tuple(np.sign(deltas))
            sizes = tuple(map(abs, deltas))
            base._new_order(order, rates, now, sides, sizes, day.daily, constants, volumes, values, row, start)
            if order[0] and deadline > now:
                active = decision
                submissions.append((decision.id, float(rates[0]), float(rates[1])))
        pending = order[4:6] if active else (0, 0)
        marked = base._marked(state, day.daily, row) if valid else np.nan
        trace.append((now, *filled, *fees, *pending, state[1], state[2], state[0], marked))
        if valid and now > end - config.stop_buffer_minutes:
            complete = True
            break
    if not complete or seen != set(events):
        raise ValueError(f"Incomplete session or unconsumed pair decision on {day.day}")
    return np.asarray(trace), ledger, submissions


def simulate(days, actions, signals, config, spread):
    from alpha_pairs_minute.frozen.src.pairs_minute.replay import PortfolioState, rollover_state
    from .target_shares import schedule

    by_day = {}
    # Validate packet structure here, and enforce the effective lot on its decision day.
    schedule_lots = dict.fromkeys(SYMBOLS, 1)
    for stamp, decision in schedule(signals, schedule_lots).items():
        local = stamp.tz_convert("Europe/Moscow")
        by_day.setdefault(local.strftime("%Y%m%d"), {})[local.hour * 60 + local.minute] = decision
    state = PortfolioState()
    previous = None
    traces, daily, fills, rates = {}, [], [], []
    for day in days:
        lots = tuple(map(int, day.daily[4:6]))
        before_cash = state.cash
        if previous:
            effective = tuple(a for a in actions if previous < a.day <= day.day)
            state = rollover_state(state, previous_day=previous, execution_day=day.day, actions=effective,
                                   previous_round_lots=previous_lots, current_round_lots=lots, dividend_factor=0.87)
        dividend = state.cash - before_cash
        trace, ledger, submitted = day_replay(day, by_day.pop(day.day, {}), state, config, spread)
        last = trace[-1]
        state = PortfolioState(float(last[9]), int(last[7]), int(last[8]))
        daily.append(dict(day=day.day, marked_pl=last[10], cash=state.cash,
                          positions=[state.left_lots, state.right_lots], dividend_cash=dividend,
                          commissions=[round(float(sum(trace[:, i])), 2) for i in (3, 4)]))
        fills.extend(ledger)
        rates.extend(submitted)
        traces[day.day] = trace
        previous, previous_lots = day.day, lots
    if by_day:
        raise ValueError("Decisions outside replay dates")
    ledger = pd.DataFrame(fills, columns=FILL_COLUMNS).astype({
        "decision_id": "string", "day": "string", "minute_msk": "int64", "symbol": "string",
        "shares": "int64", "price": "float64", "fee": "float64"})
    return traces, daily, ledger, rates
